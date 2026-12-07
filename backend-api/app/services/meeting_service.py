from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.domain.actor import Actor
from app.domain.enums import MeetingStatus, Permission
from app.models.meeting import MeetingModel
from app.models.user import UserModel
from app.schemas.meeting import (
    MeetingCreate,
    MeetingDetailResponse,
    MeetingResponse,
    MeetingUpdate,
    ProcessingProgressResponse,
)
from app.services.access_policy import MeetingAccessPolicy
from app.services.billing.quota_service import QuotaService
from app.services.processing.progress import ProgressSubject, load_progress


class MeetingService:
    """Service handling meeting lifecycle, listing, and soft deletion.

    Authorization is the caller's responsibility: endpoints resolve the target
    meeting through ``MeetingAccessPolicy`` before invoking mutations here.
    """

    def __init__(
        self,
        session: AsyncSession,
        access_policy: MeetingAccessPolicy | None = None,
        quota: QuotaService | None = None,
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            access_policy: Policy providing the visibility predicate.
            quota: Plan lookups for the assistant capability; defaults to one on ``session``.
        """
        self.session = session
        self.access_policy = access_policy or MeetingAccessPolicy(session)
        self.quota = quota or QuotaService(session)

    async def describe_for_actor(
        self, meetings: Sequence[MeetingModel], actor: Actor, user: UserModel | None
    ) -> list[MeetingDetailResponse]:
        """Attach the actor's permission and assistant capability to meetings.

        Args:
            meetings: Meetings the actor already reached through the access policy.
            actor: Identity making the request, guests included.
            user: Signed-in user, or None for share-link guests.

        Returns:
            One response per meeting, in the same order. A meeting for which the policy
            unexpectedly grants nothing is reported as view-only, the least privilege.
        """
        permissions = await self.access_policy.granted_permissions(actor, meetings)
        can_use_agent = user is not None and await self.quota.agent_tools_enabled(user.id)
        progress = await load_progress(
            self.session,
            [ProgressSubject(m.id, m.status, m.summary_status, m.index_status) for m in meetings],
        )
        return [
            MeetingDetailResponse(
                **MeetingResponse.model_validate(meeting).model_dump(),
                my_permission=(permissions[meeting.id] or Permission.VIEW).value,
                can_use_agent_tools=can_use_agent,
                progress=ProcessingProgressResponse.model_validate(progress[meeting.id], from_attributes=True)
                if meeting.id in progress
                else None,
            )
            for meeting in meetings
        ]

    async def list_meetings(
        self,
        user: UserModel,
        search: str | None = None,
        status_filter: str | None = None,
    ) -> Sequence[MeetingModel]:
        """List the meetings visible to a user, newest first.

        Args:
            user: Authenticated user; only their meetings are returned.
            search: Optional case-insensitive title filter.
            status_filter: Optional meeting status filter.

        Returns:
            Visible, non-deleted meetings.
        """
        query = select(MeetingModel).where(
            MeetingModel.is_deleted.is_(False),
            self.access_policy.visible_meetings_clause(user.id),
        )
        if search:
            query = query.where(MeetingModel.title.ilike(f"%{search}%"))
        if status_filter:
            query = query.where(MeetingModel.status == status_filter)

        result = await self.session.execute(query.order_by(MeetingModel.created_at.desc()))
        return result.scalars().all()

    async def create_meeting(self, payload: MeetingCreate, user: UserModel) -> MeetingModel:
        """Create a new meeting owned by ``user``.

        Args:
            payload: Meeting attributes.
            user: Authenticated creator.

        Returns:
            Persisted meeting.
        """
        meeting = MeetingModel(
            title=payload.title, status=MeetingStatus.DRAFT, created_by=user.id
        )
        self.session.add(meeting)
        await self.session.flush()
        return meeting

    async def update_meeting(self, meeting: MeetingModel, payload: MeetingUpdate) -> MeetingModel:
        """Update client-editable meeting attributes.

        Args:
            meeting: Meeting already authorized for editing.
            payload: Fields to change. Status is system-managed and not accepted.

        Returns:
            The updated meeting.
        """
        if payload.title is not None:
            meeting.title = payload.title
        await self.session.flush()
        return meeting

    async def soft_delete_meeting(self, meeting: MeetingModel) -> None:
        """Move a meeting already authorized for management to the trash."""
        meeting.is_deleted = True
        meeting.deleted_at = utc_now()
        await self.session.flush()
