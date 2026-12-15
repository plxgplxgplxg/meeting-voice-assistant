import uuid
from collections.abc import Sequence
from datetime import timedelta

from sqlalchemy import ColumnElement, and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import ValidationFailedError
from app.domain.actor import Actor
from app.domain.enums import MeetingPhase, MeetingStatus, Permission
from app.domain.phase import PROCESSING_STATUSES
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.project import ProjectMeetingModel, ProjectModel
from app.models.tag import MeetingTagModel, TagModel
from app.models.turn import RecordingTurnModel
from app.models.user import UserModel
from app.schemas.meeting import (
    MeetingCreate,
    MeetingDetailResponse,
    MeetingResponse,
    MeetingUpdate,
    ProcessingProgressResponse,
    ProjectRef,
    TagRef,
)
from app.schemas.room import ParticipantResponse, TurnResponse
from app.services.access_policy import MeetingAccessPolicy
from app.services.billing.quota_service import QuotaService
from app.services.participant_service import ONLINE_WINDOW_SECONDS
from app.services.processing.progress import ProgressSubject, load_progress
from app.services.tag_service import TagService, slugify


def phase_clause(phase: str) -> ColumnElement[bool]:
    """SQL predicate selecting meetings in a derived phase (mirror of ``derive_phase``).

    Args:
        phase: One of ``MeetingPhase``.

    Returns:
        A WHERE clause over ``meetings``.

    Raises:
        ValidationFailedError: If the phase is unknown.
    """
    not_cancelled = MeetingModel.cancelled_at.is_(None)
    clauses: dict[str, ColumnElement[bool]] = {
        MeetingPhase.CANCELLED: MeetingModel.cancelled_at.is_not(None),
        MeetingPhase.LIVE: and_(not_cancelled, MeetingModel.status == MeetingStatus.RECORDING),
        MeetingPhase.PROCESSING: and_(
            not_cancelled, MeetingModel.status.in_(sorted(PROCESSING_STATUSES))
        ),
        MeetingPhase.READY: and_(not_cancelled, MeetingModel.status == MeetingStatus.READY),
        MeetingPhase.FAILED: and_(not_cancelled, MeetingModel.status == MeetingStatus.FAILED),
        MeetingPhase.SCHEDULED: and_(
            not_cancelled,
            MeetingModel.status == MeetingStatus.DRAFT,
            MeetingModel.scheduled_start.is_not(None),
        ),
        MeetingPhase.DRAFT: and_(
            not_cancelled,
            MeetingModel.status == MeetingStatus.DRAFT,
            MeetingModel.scheduled_start.is_(None),
        ),
    }
    if phase not in clauses:
        raise ValidationFailedError(f"Unknown phase '{phase}'.", code="PHASE_INVALID")
    return clauses[phase]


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
        ids = [m.id for m in meetings]
        projects = await self._projects_of(ids)
        tags = await TagService(self.session).for_meetings(ids)
        people = await self._participants_of(ids)
        turns = await self._turns_of(ids)
        responses: list[MeetingDetailResponse] = []
        for meeting in meetings:
            permission = permissions[meeting.id] or Permission.VIEW
            base = MeetingResponse.model_validate(meeting).model_dump()
            if permission == Permission.VIEW:
                base["join_code"] = None
            responses.append(
                MeetingDetailResponse(
                    **base,
                    my_permission=permission.value,
                    can_use_agent_tools=can_use_agent,
                    progress=ProcessingProgressResponse.model_validate(
                        progress[meeting.id], from_attributes=True
                    )
                    if meeting.id in progress
                    else None,
                    project=projects.get(meeting.id),
                    tags=[TagRef.model_validate(t) for t in tags.get(meeting.id, [])],
                    participants=people.get(meeting.id, []),
                    turns=turns.get(meeting.id, []),
                )
            )
        return responses

    async def _projects_of(self, meeting_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, ProjectRef]:
        if not meeting_ids:
            return {}
        rows = await self.session.execute(
            select(ProjectMeetingModel.meeting_id, ProjectModel.id, ProjectModel.name)
            .join(ProjectModel, ProjectModel.id == ProjectMeetingModel.project_id)
            .where(ProjectMeetingModel.meeting_id.in_(meeting_ids), ProjectModel.deleted_at.is_(None))
        )
        return {mid: ProjectRef(id=pid, name=name) for mid, pid, name in rows}

    async def _turns_of(self, meeting_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, list[TurnResponse]]:
        if not meeting_ids:
            return {}
        rows = await self.session.scalars(
            select(RecordingTurnModel)
            .where(RecordingTurnModel.meeting_id.in_(meeting_ids))
            .order_by(RecordingTurnModel.started_at, RecordingTurnModel.audio_offset_start)
        )
        result: dict[uuid.UUID, list[TurnResponse]] = {}
        for row in rows:
            result.setdefault(row.meeting_id, []).append(TurnResponse.model_validate(row))
        return result

    async def _participants_of(
        self, meeting_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[ParticipantResponse]]:
        if not meeting_ids:
            return {}
        rows = await self.session.scalars(
            select(MeetingParticipantModel)
            .where(MeetingParticipantModel.meeting_id.in_(meeting_ids))
            .order_by(MeetingParticipantModel.created_at)
        )
        online_after = utc_now() - timedelta(seconds=ONLINE_WINDOW_SECONDS)
        result: dict[uuid.UUID, list[ParticipantResponse]] = {}
        for row in rows:
            item = ParticipantResponse.model_validate(row)
            item.online = row.last_seen_at is not None and row.last_seen_at >= online_after
            result.setdefault(row.meeting_id, []).append(item)
        return result

    async def list_meetings(
        self,
        user: UserModel,
        search: str | None = None,
        status_filter: str | None = None,
        phase: str | None = None,
        project_id: uuid.UUID | None = None,
        tag: str | None = None,
    ) -> Sequence[MeetingModel]:
        """List the meetings visible to a user.

        Args:
            user: Authenticated user; only their meetings are returned.
            search: Optional case-insensitive title filter.
            status_filter: Optional meeting status filter.
            phase: Optional derived phase (scheduled, live, ready, ...).
            project_id: Only meetings filed under this project.
            tag: Only meetings carrying the tag with this slug.

        Returns:
            Visible, non-deleted meetings: newest first, or soonest first when listing
            scheduled meetings.
        """
        query = select(MeetingModel).where(
            MeetingModel.is_deleted.is_(False),
            self.access_policy.visible_meetings_clause(user.id),
        )
        if search:
            query = query.where(MeetingModel.title.ilike(f"%{search}%"))
        if status_filter:
            query = query.where(MeetingModel.status == status_filter)
        if phase:
            query = query.where(phase_clause(phase))
        if project_id:
            query = query.where(
                MeetingModel.id.in_(
                    select(ProjectMeetingModel.meeting_id).where(
                        ProjectMeetingModel.project_id == project_id
                    )
                )
            )
        if tag:
            query = query.where(
                MeetingModel.id.in_(
                    select(MeetingTagModel.meeting_id)
                    .join(TagModel, TagModel.id == MeetingTagModel.tag_id)
                    .where(TagModel.name == slugify(tag))
                )
            )
        order = (
            MeetingModel.scheduled_start.asc()
            if phase == MeetingPhase.SCHEDULED
            else MeetingModel.created_at.desc()
        )
        result = await self.session.execute(query.order_by(order))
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
        changes = payload.model_dump(exclude_unset=True)
        for field in ("title", "description", "location", "ai_enabled", "lobby_enabled"):
            if field in changes and changes[field] is not None:
                setattr(meeting, field, changes[field])
        await self.session.flush()
        return meeting

    async def soft_delete_meeting(self, meeting: MeetingModel) -> None:
        """Move a meeting already authorized for management to the trash."""
        meeting.is_deleted = True
        meeting.deleted_at = utc_now()
        await self.session.flush()
