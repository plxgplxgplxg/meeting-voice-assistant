import uuid
from collections.abc import Sequence

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import NotFoundError, PermissionDeniedError
from app.core.security import hash_share_token
from app.domain.actor import Actor
from app.domain.enums import (
    PERMISSION_RANK,
    ParticipantRole,
    ParticipantStatus,
    Permission,
    ProjectRole,
    SharePermission,
)
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.project import ProjectMeetingModel, ProjectMemberModel, ProjectModel
from app.models.share_link import MeetingShareLinkModel

ACTIVE_PARTICIPANT_STATUSES = (ParticipantStatus.INVITED, ParticipantStatus.JOINED)
PARTICIPANT_PERMISSION: dict[str, Permission] = {
    ParticipantRole.HOST: Permission.MANAGE,
    ParticipantRole.MEMBER: Permission.EDIT,
    ParticipantRole.VIEWER: Permission.VIEW,
}


class MeetingAccessPolicy:
    """Single authority deciding what an actor may do with a meeting.

    Rules (highest granted permission wins):

    - Creator: MANAGE (delete, share). Legacy meetings without a creator can
      never be managed.
    - Project owner or editor of a linked project: EDIT. Project viewer: VIEW.
    - Meeting participant (invited or joined): host MANAGE, member EDIT, viewer VIEW. A
      participant who only asked to join (``requested``), left or declined has no access.
    - Share token: VIEW or EDIT according to the permission of the matching,
      unrevoked and unexpired share link of the meeting, never MANAGE. Agents
      cannot use share tokens.
    - Soft-deleted meetings do not exist for anyone.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the policy.

        Args:
            session: Active SQLAlchemy session used for meeting and membership lookups.
        """
        self.session = session

    async def require(
        self, actor: Actor, meeting_id: uuid.UUID, permission: Permission
    ) -> MeetingModel:
        """Load a meeting and verify the actor holds at least ``permission``.

        Args:
            actor: Identity performing the operation.
            meeting_id: Meeting being accessed.
            permission: Minimum permission required.

        Returns:
            The loaded meeting.

        Raises:
            NotFoundError: If the meeting does not exist or is soft-deleted.
            PermissionDeniedError: If the actor lacks the required permission.
        """
        meeting = await self.session.get(MeetingModel, meeting_id)
        if not meeting or meeting.is_deleted:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")

        granted = await self.granted_permission(actor, meeting)
        if granted is None:
            raise PermissionDeniedError(
                "You do not have permission to access this meeting.", code="MEETING_FORBIDDEN"
            )
        if PERMISSION_RANK[granted] < PERMISSION_RANK[permission]:
            raise PermissionDeniedError(
                f"This action requires '{permission}' access to the meeting.",
                code="MEETING_FORBIDDEN",
            )
        return meeting

    async def require_existing(self, meeting_id: uuid.UUID) -> MeetingModel:
        """Load a meeting without checking the caller, for pre-authorized access.

        Only use this when access was already proven another way, such as a
        valid signed URL.

        Args:
            meeting_id: Meeting being accessed.

        Returns:
            The loaded meeting.

        Raises:
            NotFoundError: If the meeting does not exist or is soft-deleted.
        """
        meeting = await self.session.get(MeetingModel, meeting_id)
        if not meeting or meeting.is_deleted:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")
        return meeting

    async def granted_permission(
        self, actor: Actor, meeting: MeetingModel
    ) -> Permission | None:
        """Compute the highest permission the actor holds on a meeting.

        Args:
            actor: Identity performing the operation.
            meeting: Loaded meeting.

        Returns:
            The highest granted permission, or None when the actor has no access.
        """
        return (await self.granted_permissions(actor, [meeting]))[meeting.id]

    async def granted_permissions(
        self, actor: Actor, meetings: Sequence[MeetingModel]
    ) -> dict[uuid.UUID, Permission | None]:
        """Compute the actor's highest permission on each of several meetings.

        Project memberships are resolved with one query for the whole batch, so listing
        many meetings does not cost one query per meeting.

        Args:
            actor: Identity performing the operation.
            meetings: Loaded meetings.

        Returns:
            Highest granted permission per meeting id, or None where the actor has no access.
        """
        project_grants: dict[uuid.UUID, list[Permission]] = {}
        if actor.user_id is not None:
            others = [m.id for m in meetings if m.created_by != actor.user_id]
            project_grants = await self._project_grants(actor.user_id, others)
            participant_grants = await self._participant_grants(
                actor.user_id, [m.id for m in meetings]
            )
        else:
            participant_grants = {}

        result: dict[uuid.UUID, Permission | None] = {}
        for meeting in meetings:
            grants: list[Permission] = []
            if actor.user_id is not None and meeting.created_by == actor.user_id:
                grants.append(Permission.MANAGE)
            grants.extend(project_grants.get(meeting.id, []))
            if meeting.id in participant_grants:
                grants.append(participant_grants[meeting.id])
            share_grant = await self._share_grant(actor, meeting)
            if share_grant is not None:
                grants.append(share_grant)
            result[meeting.id] = max(grants, key=PERMISSION_RANK.__getitem__, default=None)
        return result

    def visible_meetings_clause(self, user_id: uuid.UUID) -> ColumnElement[bool]:
        """Build the SQL predicate selecting meetings a user can at least view.

        Args:
            user_id: Authenticated user.

        Returns:
            Clause matching meetings the user created, reaches through a project, or was
            invited to or joined as a participant.
        """
        member_projects = (
            select(ProjectMemberModel.project_id)
            .join(ProjectModel, ProjectModel.id == ProjectMemberModel.project_id)
            .where(ProjectMemberModel.user_id == user_id, ProjectModel.deleted_at.is_(None))
        )
        linked_meetings = select(ProjectMeetingModel.meeting_id).where(
            ProjectMeetingModel.project_id.in_(member_projects)
        )
        participating = select(MeetingParticipantModel.meeting_id).where(
            MeetingParticipantModel.user_id == user_id,
            MeetingParticipantModel.status.in_(ACTIVE_PARTICIPANT_STATUSES),
        )
        return or_(
            MeetingModel.created_by == user_id,
            MeetingModel.id.in_(linked_meetings),
            MeetingModel.id.in_(participating),
        )

    async def _participant_grants(
        self, user_id: uuid.UUID, meeting_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, Permission]:
        if not meeting_ids:
            return {}
        rows = await self.session.execute(
            select(MeetingParticipantModel.meeting_id, MeetingParticipantModel.role).where(
                MeetingParticipantModel.user_id == user_id,
                MeetingParticipantModel.status.in_(ACTIVE_PARTICIPANT_STATUSES),
                MeetingParticipantModel.meeting_id.in_(meeting_ids),
            )
        )
        return {meeting_id: PARTICIPANT_PERMISSION[role] for meeting_id, role in rows}

    async def _project_grants(
        self, user_id: uuid.UUID, meeting_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[Permission]]:
        if not meeting_ids:
            return {}
        rows = await self.session.execute(
            select(ProjectMeetingModel.meeting_id, ProjectMemberModel.role)
            .join(
                ProjectMemberModel,
                ProjectMemberModel.project_id == ProjectMeetingModel.project_id,
            )
            .join(ProjectModel, ProjectModel.id == ProjectMemberModel.project_id)
            .where(
                ProjectModel.deleted_at.is_(None),
                ProjectMemberModel.user_id == user_id,
                ProjectMeetingModel.meeting_id.in_(meeting_ids),
            )
        )
        roles: dict[uuid.UUID, set[str]] = {}
        for meeting_id, role in rows:
            roles.setdefault(meeting_id, set()).add(role)

        grants: dict[uuid.UUID, list[Permission]] = {}
        for meeting_id, meeting_roles in roles.items():
            granted: list[Permission] = []
            if meeting_roles & {ProjectRole.OWNER, ProjectRole.EDITOR}:
                granted.append(Permission.EDIT)
            if ProjectRole.VIEWER in meeting_roles:
                granted.append(Permission.VIEW)
            grants[meeting_id] = granted
        return grants

    async def _share_grant(self, actor: Actor, meeting: MeetingModel) -> Permission | None:
        if actor.via == "agent" or not actor.share_token:
            return None
        link_permission = await self.session.scalar(
            select(MeetingShareLinkModel.permission).where(
                MeetingShareLinkModel.meeting_id == meeting.id,
                MeetingShareLinkModel.token_hash == hash_share_token(actor.share_token),
                MeetingShareLinkModel.revoked_at.is_(None),
                or_(
                    MeetingShareLinkModel.expires_at.is_(None),
                    MeetingShareLinkModel.expires_at > utc_now(),
                ),
            )
        )
        if link_permission is None:
            return None
        return Permission.EDIT if link_permission == SharePermission.EDITOR else Permission.VIEW
