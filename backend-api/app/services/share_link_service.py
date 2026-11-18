import secrets
import uuid
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import NotFoundError, ValidationFailedError
from app.core.security import hash_share_token
from app.domain.enums import SharePermission
from app.models.meeting import MeetingModel
from app.models.share_link import MeetingShareLinkModel
from app.schemas.meeting import MeetingShareLinkResponse

SHARE_TOKEN_BYTES = 24
MAX_EXPIRY_DAYS = 365


class ShareLinkService:
    """Issues, lists and revokes the share links of a meeting.

    Every link has its own token and a single permission, so creating an editor link
    never widens a viewer link handed out earlier. Callers must authorize MANAGE
    access to the meeting first.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
        """
        self.session = session

    async def create(
        self,
        meeting: MeetingModel,
        permission: str,
        created_by: uuid.UUID | None,
        expires_in_days: int | None = None,
    ) -> MeetingShareLinkResponse:
        """Issue a new share link with its own token.

        Args:
            meeting: Meeting already authorized for management.
            permission: ``viewer`` or ``editor``.
            created_by: User issuing the link.
            expires_in_days: Lifetime of the link; None for a link that never expires.

        Returns:
            The link with its plain token, which is not retrievable afterwards.

        Raises:
            ValidationFailedError: If the permission is unknown or the lifetime is out of range.
        """
        if permission not in {p.value for p in SharePermission}:
            raise ValidationFailedError(f"Unknown share permission '{permission}'.")
        if expires_in_days is not None and not 1 <= expires_in_days <= MAX_EXPIRY_DAYS:
            raise ValidationFailedError(
                f"expires_in_days must be between 1 and {MAX_EXPIRY_DAYS}."
            )

        token = secrets.token_urlsafe(SHARE_TOKEN_BYTES)
        link = MeetingShareLinkModel(
            meeting_id=meeting.id,
            token_hash=hash_share_token(token),
            permission=permission,
            created_by=created_by,
            expires_at=utc_now() + timedelta(days=expires_in_days) if expires_in_days else None,
        )
        self.session.add(link)
        await self.session.flush()
        return MeetingShareLinkResponse(
            id=link.id,
            meeting_id=meeting.id,
            share_token=token,
            share_url=f"/meetings/{meeting.id}?share={token}",
            share_permission=permission,
            expires_at=link.expires_at,
        )

    async def list_links(self, meeting: MeetingModel) -> list[MeetingShareLinkModel]:
        """List every link issued for a meeting, newest first, including revoked ones."""
        result = await self.session.scalars(
            select(MeetingShareLinkModel)
            .where(MeetingShareLinkModel.meeting_id == meeting.id)
            .order_by(MeetingShareLinkModel.created_at.desc())
        )
        return list(result.all())

    async def revoke(self, meeting: MeetingModel, link_id: uuid.UUID) -> None:
        """Revoke a link so its token stops granting access. Revoking twice is a no-op.

        Args:
            meeting: Meeting already authorized for management.
            link_id: Link to revoke.

        Raises:
            NotFoundError: With code ``SHARE_LINK_NOT_FOUND`` if the link is not one of
                this meeting's.
        """
        link = await self.session.get(MeetingShareLinkModel, link_id)
        if link is None or link.meeting_id != meeting.id:
            raise NotFoundError("Share link not found.", code="SHARE_LINK_NOT_FOUND")
        if link.revoked_at is None:
            link.revoked_at = utc_now()
            await self.session.flush()
