"""Sign-in sessions (one per device), their revocation and the login history."""

import uuid
from datetime import timedelta

from redis.exceptions import RedisError
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.config import settings
from app.core.ephemeral_store import EphemeralStore
from app.core.errors import NotFoundError
from app.models.auth_session import AuthSessionModel, LoginHistoryModel
from app.models.refresh_token import RefreshTokenModel
from app.services.device_info import DeviceInfo

REVOKED_KEY = "session-revoked:"
LOGIN_HISTORY_LIMIT = 50
ACTIVITY_TOUCH_INTERVAL = timedelta(minutes=1)


class SessionService:
    """Creates, lists and revokes the sessions of a user.

    A revoked session id is kept in the shared ephemeral store for the access token lifetime, so every
    worker rejects its access tokens at once without a database round trip; the database row stays the
    source of truth when the store is unavailable.
    """

    def __init__(self, session: AsyncSession, store: EphemeralStore) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            store: Shared store holding revoked session ids.
        """
        self.session = session
        self.store = store

    async def start(
        self, user_id: uuid.UUID, family_id: str, device: DeviceInfo, method: str
    ) -> AuthSessionModel:
        """Record a new signed-in device.

        Args:
            user_id: Owner of the session.
            family_id: Id of the refresh token family, which doubles as the session id in tokens.
            device: Facts about the client.
            method: ``password`` or ``google``.

        Returns:
            The persisted session.
        """
        record = AuthSessionModel(
            family_id=family_id,
            user_id=user_id,
            device_name=device.device_name,
            browser=device.browser,
            os=device.os,
            ip_address=device.ip_address,
            user_agent=device.user_agent,
            login_method=method,
        )
        self.session.add(record)
        await self.session.flush()
        return record

    async def touch(self, family_id: str) -> None:
        """Mark the session as active now, at most once a minute to keep writes cheap."""
        threshold = utc_now() - ACTIVITY_TOUCH_INTERVAL
        await self.session.execute(
            update(AuthSessionModel)
            .where(AuthSessionModel.family_id == family_id, AuthSessionModel.last_active_at < threshold)
            .values(last_active_at=utc_now())
        )

    async def list_active(
        self, user_id: uuid.UUID, current_family: str | None
    ) -> list[tuple[AuthSessionModel, bool]]:
        """Active sessions of a user, most recently used first.

        Args:
            user_id: Session owner.
            current_family: Session of the request, flagged as the current device.

        Returns:
            Pairs of session and whether it is the current one.
        """
        rows = await self.session.scalars(
            select(AuthSessionModel)
            .where(AuthSessionModel.user_id == user_id, AuthSessionModel.revoked_at.is_(None))
            .order_by(AuthSessionModel.last_active_at.desc())
        )
        return [(row, row.family_id == current_family) for row in rows]

    async def revoke(self, user_id: uuid.UUID, session_id: uuid.UUID) -> str:
        """Sign one device out.

        Args:
            user_id: Owner, so one user cannot end another's session.
            session_id: Session to end.

        Returns:
            The family id that was revoked.

        Raises:
            NotFoundError: If the user has no active session with this id.
        """
        record = await self.session.scalar(
            select(AuthSessionModel).where(
                AuthSessionModel.id == session_id,
                AuthSessionModel.user_id == user_id,
                AuthSessionModel.revoked_at.is_(None),
            )
        )
        if record is None:
            raise NotFoundError("Session not found.", code="SESSION_NOT_FOUND")
        await self.revoke_family(record.family_id)
        return record.family_id

    async def revoke_family(self, family_id: str) -> None:
        """End a session by token family: mark it, revoke its refresh tokens and deny its access tokens."""
        now = utc_now()
        await self.session.execute(
            update(AuthSessionModel)
            .where(AuthSessionModel.family_id == family_id, AuthSessionModel.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await self.session.execute(
            update(RefreshTokenModel)
            .where(RefreshTokenModel.family_id == family_id, RefreshTokenModel.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await self._deny(family_id)

    async def revoke_others(self, user_id: uuid.UUID, current_family: str | None) -> int:
        """Sign out every device except the current one.

        Returns:
            How many sessions were ended.
        """
        query = select(AuthSessionModel.family_id).where(
            AuthSessionModel.user_id == user_id, AuthSessionModel.revoked_at.is_(None)
        )
        if current_family:
            query = query.where(AuthSessionModel.family_id != current_family)
        families = list(await self.session.scalars(query))
        for family in families:
            await self.revoke_family(family)
        return len(families)

    async def is_active(self, family_id: str) -> bool:
        """Whether a session may still use its access tokens.

        Args:
            family_id: The ``sid`` claim of the token.

        Returns:
            False once the session was revoked. Falls back to the database when the store is down.
        """
        try:
            if await self.store.get(f"{REVOKED_KEY}{family_id}") is not None:
                return False
            return True
        except (RedisError, OSError):
            revoked_at = await self.session.scalar(
                select(AuthSessionModel.revoked_at).where(AuthSessionModel.family_id == family_id)
            )
            return revoked_at is None

    async def record_login(
        self,
        email: str,
        user_id: uuid.UUID | None,
        device: DeviceInfo,
        method: str,
        failure_reason: str | None = None,
    ) -> None:
        """Append a sign-in attempt to the history.

        Args:
            email: Address used in the attempt.
            user_id: The account, when the address matched one.
            device: Facts about the client.
            method: ``password`` or ``google``.
            failure_reason: Why the attempt failed, or None for a success.
        """
        self.session.add(
            LoginHistoryModel(
                user_id=user_id,
                email=email.lower(),
                status="failed" if failure_reason else "success",
                failure_reason=failure_reason,
                method=method,
                device_name=device.device_name,
                browser=device.browser,
                os=device.os,
                ip_address=device.ip_address,
            )
        )
        await self.session.flush()

    async def login_history(self, user_id: uuid.UUID) -> list[LoginHistoryModel]:
        """The latest sign-in attempts of a user, newest first."""
        rows = await self.session.scalars(
            select(LoginHistoryModel)
            .where(LoginHistoryModel.user_id == user_id)
            .order_by(LoginHistoryModel.created_at.desc())
            .limit(LOGIN_HISTORY_LIMIT)
        )
        return list(rows)

    async def _deny(self, family_id: str) -> None:
        ttl = settings.access_token_expire_minutes * 60 + 60
        try:
            await self.store.put(f"{REVOKED_KEY}{family_id}", "1", ttl)
        except (RedisError, OSError):
            return
