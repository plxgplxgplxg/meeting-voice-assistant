import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.config import settings
from app.core.errors import AuthenticationError, ConflictError, PermissionDeniedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    hash_password,
    verify_password,
)
from app.models.refresh_token import RefreshTokenModel
from app.models.user import UserModel
from app.schemas.auth import UserLoginRequest, UserRegisterRequest
from app.services.billing.subscription_service import SubscriptionService
from app.services.device_info import DeviceInfo, parse_user_agent
from app.services.session_service import SessionService

UNKNOWN_DEVICE = parse_user_agent(None)


@dataclass(frozen=True, slots=True)
class IssuedTokens:
    """Token pair issued for one sign-in or rotation.

    Attributes:
        access_token: Signed JWT sent in the Authorization header.
        refresh_token: Signed single-use JWT that obtains the next pair.
        expires_in: Access token lifetime in seconds.
    """

    access_token: str
    refresh_token: str
    expires_in: int


class AuthService:
    """Service handling registration, login, and rotating refresh tokens."""

    def __init__(
        self,
        session: AsyncSession,
        sessions: SessionService,
        subscriptions: SubscriptionService | None = None,
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            sessions: Records the device of each sign-in and revokes sessions.
            subscriptions: Creates the Free subscription for new accounts.
        """
        self.session = session
        self.sessions = sessions
        self.subscriptions = subscriptions or SubscriptionService(session)

    async def register(
        self, payload: UserRegisterRequest, device: DeviceInfo = UNKNOWN_DEVICE
    ) -> tuple[UserModel, IssuedTokens]:
        """Register a new user account with a Free subscription.

        Args:
            payload: User registration details.
            device: The client the account is created from.

        Returns:
            Tuple of the created user and a fresh token pair.

        Raises:
            ConflictError: If the email address is already registered.
        """
        email = payload.email.lower()
        existing = await self.session.execute(select(UserModel).where(func.lower(UserModel.email) == email))
        if existing.scalar_one_or_none():
            raise ConflictError(
                f"Email '{payload.email}' is already registered.", code="EMAIL_ALREADY_REGISTERED"
            )

        user = UserModel(
            email=email,
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            role="user",
            is_active=True,
        )
        try:
            async with self.session.begin_nested():
                self.session.add(user)
                await self.session.flush()
        except IntegrityError as exc:
            if "uq_users_email_lower" not in str(exc) and "users.email" not in str(exc):
                raise
            raise ConflictError(
                f"Email '{payload.email}' is already registered.", code="EMAIL_ALREADY_REGISTERED"
            ) from exc
        await self.subscriptions.create_free_subscription(user.id)

        return user, await self.issue_tokens(user, device=device)

    async def login(
        self, payload: UserLoginRequest, device: DeviceInfo = UNKNOWN_DEVICE
    ) -> tuple[UserModel, IssuedTokens]:
        """Authenticate credentials and issue a new token family.

        Args:
            payload: Login credentials.
            device: The client signing in, shown later in the session list and login history.

        Returns:
            Tuple of the authenticated user and a fresh token pair.

        Raises:
            AuthenticationError: If the credentials are wrong.
            PermissionDeniedError: If the account is deactivated.
        """
        result = await self.session.execute(
            select(UserModel).where(func.lower(UserModel.email) == payload.email.lower())
        )
        user = result.scalar_one_or_none()

        if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
            if user:
                await self.sessions.record_login(
                    user.email, user.id, device, "password", "invalid_credentials"
                )
            raise AuthenticationError(
                "Incorrect email or password.", code="INVALID_CREDENTIALS", commit_changes=user is not None
            )
        if not user.is_active:
            await self.sessions.record_login(user.email, user.id, device, "password", "account_disabled")
            raise PermissionDeniedError("Account is inactive.", code="ACCOUNT_DISABLED", commit_changes=True)

        return user, await self.issue_tokens(user, device=device)

    async def refresh_token(self, refresh_token: str | None) -> IssuedTokens:
        """Rotate a refresh token and issue a new token pair.

        Each refresh token is single use. Presenting one that was already used
        revokes the entire token family, which limits the damage of a stolen
        token.

        Args:
            refresh_token: Signed JWT refresh token, or None when the client sent none.

        Returns:
            New token pair in the same family.

        Raises:
            AuthenticationError: If the token is invalid, revoked, reused, or stale.
        """
        invalid = AuthenticationError("Invalid or expired token.", code="INVALID_TOKEN")
        if not refresh_token:
            raise invalid
        payload = decode_jwt_token(refresh_token)
        if payload.get("type") != "refresh" or not payload.get("jti"):
            raise invalid

        record = await self.session.scalar(
            select(RefreshTokenModel).where(RefreshTokenModel.jti == payload["jti"]).with_for_update()
        )
        if record is None:
            raise invalid

        if record.revoked_at is not None:
            await self._revoke_family(record.family_id)
            raise AuthenticationError(
                "Refresh token was already used. Please sign in again.",
                code="REFRESH_TOKEN_REUSED",
                commit_changes=True,
            )

        user = await self.session.get(UserModel, record.user_id)
        if not user or not user.is_active or payload.get("tv") != user.token_version:
            raise invalid

        record.revoked_at = utc_now()
        await self.sessions.touch(record.family_id)
        return await self.issue_tokens(user, family_id=record.family_id)

    async def logout(self, access_token: str | None, refresh_token: str | None) -> None:
        """End the session the caller signed in with.

        Either token is enough, so signing out also works after the access token expired.
        Invalid or expired tokens are ignored: there is no session left to end.

        Args:
            access_token: Encoded access token, if the client sent one.
            refresh_token: Encoded refresh token, if the client sent one.
        """
        access = self._claims(access_token, "access")
        refresh = self._claims(refresh_token, "refresh")
        families = {str(access["sid"])} if access.get("sid") else set()
        if refresh.get("jti"):
            family = await self.session.scalar(
                select(RefreshTokenModel.family_id).where(RefreshTokenModel.jti == refresh["jti"])
            )
            if family:
                families.add(family)
        for family_id in families:
            await self.sessions.revoke_family(family_id)

    async def issue_tokens(
        self,
        user: UserModel,
        family_id: str | None = None,
        device: DeviceInfo = UNKNOWN_DEVICE,
        method: str = "password",
    ) -> IssuedTokens:
        """Create an access token and a persisted, rotatable refresh token.

        A new family is a new signed-in device: it is recorded as a session and in the login history.

        Args:
            user: User the tokens are issued to.
            family_id: Existing token family when rotating, else a new family.
            device: The client the tokens are issued to, used only for a new family.
            method: ``password`` or ``google``, used only for a new family.

        Returns:
            The new token pair.
        """
        jti = uuid.uuid4().hex
        family = family_id or uuid.uuid4().hex
        if family_id is None:
            await self.sessions.start(user.id, family, device, method)
            await self.sessions.record_login(user.email, user.id, device, method)
            user.last_login_at = utc_now()
        lifetime = timedelta(days=settings.refresh_token_expire_days)

        self.session.add(
            RefreshTokenModel(jti=jti, family_id=family, user_id=user.id, expires_at=utc_now() + lifetime)
        )
        await self.session.flush()

        access_token = create_access_token(
            {
                "sub": str(user.id),
                "email": user.email,
                "role": user.role,
                "name": user.full_name,
                "tv": user.token_version,
                "sid": family,
            }
        )
        refresh_token = create_refresh_token(
            {"sub": str(user.id), "jti": jti, "tv": user.token_version}, lifetime
        )
        return IssuedTokens(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.access_token_expire_minutes * 60,
        )

    @staticmethod
    def _claims(token: str | None, kind: str) -> dict[str, Any]:
        if not token:
            return {}
        try:
            payload = decode_jwt_token(token)
        except AuthenticationError:
            return {}
        return payload if payload.get("type") == kind else {}

    async def _revoke_family(self, family_id: str) -> None:
        await self.sessions.revoke_family(family_id)
        await self.session.flush()
