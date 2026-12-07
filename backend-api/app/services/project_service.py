import uuid
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import (
    ConflictError,
    InvalidStateError,
    NotFoundError,
    PermissionDeniedError,
)
from app.domain.actor import Actor
from app.domain.enums import Permission, ProjectRole
from app.models.meeting import MeetingModel
from app.models.project import ProjectMeetingModel, ProjectMemberModel, ProjectModel
from app.models.summary import ActionItemModel
from app.models.user import UserModel
from app.schemas.project import (
    AddProjectMemberRequest,
    DeletedProjectResponse,
    ProjectCreateRequest,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectUpdateRequest,
    UpdateProjectMemberRoleRequest,
)
from app.services.access_policy import MeetingAccessPolicy
from app.services.project_activity_service import ProjectActivityService

TRASH_RETENTION = timedelta(days=30)


class ProjectService:
    """Service handling workspace projects, member authorization, and meeting links."""

    def __init__(
        self,
        session: AsyncSession,
        access_policy: MeetingAccessPolicy | None = None,
        activities: ProjectActivityService | None = None,
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            access_policy: Policy used to authorize access to meetings being linked.
            activities: Feed that records what members do in a project.
        """
        self.session = session
        self.access_policy = access_policy or MeetingAccessPolicy(session)
        self.activities = activities or ProjectActivityService(session)

    async def create_project(self, user: UserModel, payload: ProjectCreateRequest) -> ProjectModel:
        """Create a new project workspace and register creator as owner."""
        project = ProjectModel(
            name=payload.name,
            description=payload.description,
            owner_id=user.id,
        )
        self.session.add(project)
        await self.session.flush()

        member = ProjectMemberModel(
            project_id=project.id,
            user_id=user.id,
            role="owner",
        )
        self.session.add(member)
        await self.session.flush()
        await self.activities.record(project.id, user.id, "project_created", {"name": project.name})
        return project

    async def list_user_projects(self, user: UserModel) -> list[ProjectResponse]:
        """List all projects where user is owner or member with counts."""
        subquery = (
            select(ProjectMemberModel.project_id, ProjectMemberModel.role)
            .where(ProjectMemberModel.user_id == user.id)
            .subquery()
        )

        query = (
            select(
                ProjectModel,
                subquery.c.role,
                func.count(func.distinct(ProjectMemberModel.id)).label("members_count"),
                func.count(func.distinct(ProjectMeetingModel.id)).label("meetings_count"),
            )
            .join(subquery, ProjectModel.id == subquery.c.project_id)
            .where(ProjectModel.deleted_at.is_(None))
            .outerjoin(ProjectMemberModel, ProjectModel.id == ProjectMemberModel.project_id)
            .outerjoin(ProjectMeetingModel, ProjectModel.id == ProjectMeetingModel.project_id)
            .group_by(ProjectModel.id, subquery.c.role)
            .order_by(ProjectModel.created_at.desc())
        )

        result = await self.session.execute(query)
        rows = result.all()

        responses = []
        for project, my_role, members_count, meetings_count in rows:
            res = ProjectResponse.model_validate(project)
            res.my_role = my_role
            res.members_count = members_count
            res.meetings_count = meetings_count
            responses.append(res)

        return responses

    async def get_project_detail(
        self, project_id: uuid.UUID, user: UserModel
    ) -> tuple[ProjectModel, str, list[ProjectMemberResponse], list[MeetingModel]]:
        """Retrieve project with authorized member check, member list, and linked meetings."""
        membership = await self._get_membership(project_id, user.id)
        if not membership:
            raise PermissionDeniedError("You do not have access to this project.")

        project = await self._live_project(project_id)

        # Get members with user profiles
        members_query = (
            select(ProjectMemberModel, UserModel)
            .join(UserModel, ProjectMemberModel.user_id == UserModel.id)
            .where(ProjectMemberModel.project_id == project_id)
            .order_by(ProjectMemberModel.created_at.asc())
        )
        members_result = await self.session.execute(members_query)
        member_responses = [
            ProjectMemberResponse(
                id=pm.id,
                user_id=u.id,
                email=u.email,
                full_name=u.full_name,
                role=pm.role,
                created_at=pm.created_at,
            )
            for pm, u in members_result.all()
        ]

        # Get linked meetings
        meetings_query = (
            select(MeetingModel)
            .join(ProjectMeetingModel, MeetingModel.id == ProjectMeetingModel.meeting_id)
            .where(
                ProjectMeetingModel.project_id == project_id,
                MeetingModel.is_deleted.is_(False),
            )
            .order_by(MeetingModel.created_at.desc())
        )
        meetings_result = await self.session.execute(meetings_query)
        meetings = list(meetings_result.scalars().all())

        return project, membership.role, member_responses, meetings

    async def update_project(
        self, project_id: uuid.UUID, user: UserModel, payload: ProjectUpdateRequest
    ) -> ProjectModel:
        """Update project details (owner only)."""
        project = await self._ensure_owner(project_id, user.id)
        if payload.name is not None:
            project.name = payload.name
        if payload.description is not None:
            project.description = payload.description

        self.session.add(project)
        await self.session.flush()
        await self.activities.record(project_id, user.id, "project_updated", {"name": project.name})
        return project

    async def delete_project(self, project_id: uuid.UUID, user: UserModel) -> None:
        """Move a project to the trash (owner only); it can be restored for 30 days."""
        project = await self._ensure_owner(project_id, user.id)
        project.deleted_at = utc_now()
        await self.activities.record(project_id, user.id, "project_deleted", {"name": project.name})
        await self.session.flush()

    async def list_deleted(self, user: UserModel) -> list[DeletedProjectResponse]:
        """Projects the user owns that are in the trash and still restorable."""
        cutoff = utc_now() - TRASH_RETENTION
        rows = await self.session.scalars(
            select(ProjectModel)
            .where(
                ProjectModel.owner_id == user.id,
                ProjectModel.deleted_at.is_not(None),
                ProjectModel.deleted_at > cutoff,
            )
            .order_by(ProjectModel.deleted_at.desc())
        )
        return [
            DeletedProjectResponse(
                id=p.id, name=p.name, deleted_at=p.deleted_at, purge_at=p.deleted_at + TRASH_RETENTION
            )
            for p in rows
            if p.deleted_at is not None
        ]

    async def restore_project(self, project_id: uuid.UUID, user: UserModel) -> ProjectModel:
        """Bring a trashed project back (owner only, within the retention period)."""
        project = await self._trashed_project(project_id, user.id)
        project.deleted_at = None
        await self.activities.record(project_id, user.id, "project_restored", {"name": project.name})
        await self.session.flush()
        return project

    async def purge_project(self, project_id: uuid.UUID, user: UserModel) -> None:
        """Delete a trashed project for good (owner only)."""
        project = await self._trashed_project(project_id, user.id)
        await self.session.delete(project)
        await self.session.flush()

    async def duplicate_project(self, project_id: uuid.UUID, user: UserModel) -> ProjectModel:
        """Copy a project: same name and description, owned by the caller, with the meetings they can edit.

        Members are not copied, so duplicating never grants access to anyone.
        """
        await self._ensure_role(
            project_id, user.id, {ProjectRole.OWNER, ProjectRole.EDITOR, ProjectRole.VIEWER}
        )
        source = await self._live_project(project_id)
        copy = await self.create_project(
            user, ProjectCreateRequest(name=f"{source.name} (copy)"[:255], description=source.description)
        )
        linked = await self.session.scalars(
            select(ProjectMeetingModel.meeting_id).where(ProjectMeetingModel.project_id == project_id)
        )
        for meeting_id in linked:
            try:
                await self.access_policy.require(Actor(user_id=user.id), meeting_id, Permission.EDIT)
            except (PermissionDeniedError, NotFoundError):
                continue
            self.session.add(ProjectMeetingModel(project_id=copy.id, meeting_id=meeting_id, added_by=user.id))
        await self.session.flush()
        return copy

    async def transfer_ownership(
        self, project_id: uuid.UUID, new_owner_id: uuid.UUID, user: UserModel
    ) -> None:
        """Give the project to another member; the previous owner becomes an editor."""
        project = await self._ensure_owner(project_id, user.id)
        if new_owner_id == user.id:
            raise InvalidStateError("You already own this project.")
        target = await self._get_membership(project_id, new_owner_id)
        if target is None:
            raise NotFoundError("The new owner must already be a member.")
        current = await self._get_membership(project_id, user.id)
        target.role = ProjectRole.OWNER
        if current is not None:
            current.role = ProjectRole.EDITOR
        project.owner_id = new_owner_id
        await self.activities.record(project_id, user.id, "ownership_transferred", {"to": str(new_owner_id)})
        await self.session.flush()

    async def leave_project(self, project_id: uuid.UUID, user: UserModel) -> None:
        """Leave a project as a member; the owner must transfer it first."""
        await self.remove_member(project_id, user.id, user)

    async def remove_meeting_from_project(
        self, project_id: uuid.UUID, meeting_id: uuid.UUID, user: UserModel
    ) -> None:
        """Unlink a meeting from a project (owner or editor); the meeting itself is untouched."""
        await self._ensure_role(project_id, user.id, {ProjectRole.OWNER, ProjectRole.EDITOR})
        link = await self.session.scalar(
            select(ProjectMeetingModel).where(
                ProjectMeetingModel.project_id == project_id, ProjectMeetingModel.meeting_id == meeting_id
            )
        )
        if link is None:
            raise NotFoundError("Meeting is not in this project.")
        await self.session.delete(link)
        await self.activities.record(project_id, user.id, "meeting_removed", {"meeting_id": str(meeting_id)})
        await self.session.flush()

    async def list_action_items(self, project_id: uuid.UUID, user: UserModel) -> list[ActionItemModel]:
        """Action items of every meeting in the project, open ones first."""
        await self._ensure_role(
            project_id, user.id, {ProjectRole.OWNER, ProjectRole.EDITOR, ProjectRole.VIEWER}
        )
        rows = await self.session.scalars(
            select(ActionItemModel)
            .join(ProjectMeetingModel, ProjectMeetingModel.meeting_id == ActionItemModel.meeting_id)
            .join(MeetingModel, MeetingModel.id == ActionItemModel.meeting_id)
            .where(ProjectMeetingModel.project_id == project_id, MeetingModel.is_deleted.is_(False))
            .order_by(ActionItemModel.status.desc(), ActionItemModel.due_date.asc().nulls_last())
        )
        return list(rows)

    async def add_member(
        self, project_id: uuid.UUID, user: UserModel, payload: AddProjectMemberRequest
    ) -> ProjectMemberResponse:
        """Add a registered user to project by email (owner or editor)."""
        await self._ensure_role(project_id, user.id, {ProjectRole.OWNER, ProjectRole.EDITOR})

        target_user = await self.session.scalar(
            select(UserModel).where(func.lower(UserModel.email) == payload.email.lower())
        )
        if not target_user:
            raise NotFoundError(f"User with email '{payload.email}' not found.")

        existing = await self._get_membership(project_id, target_user.id)
        if existing:
            raise ConflictError("User is already a member of this project.")

        member = ProjectMemberModel(
            project_id=project_id,
            user_id=target_user.id,
            role=payload.role,
        )
        self.session.add(member)
        await self.session.flush()
        await self.activities.record(
            project_id, user.id, "member_added", {"name": target_user.full_name, "role": member.role}
        )

        return ProjectMemberResponse(
            id=member.id,
            user_id=target_user.id,
            email=target_user.email,
            full_name=target_user.full_name,
            role=member.role,
            created_at=member.created_at,
        )

    async def update_member_role(
        self,
        project_id: uuid.UUID,
        target_user_id: uuid.UUID,
        user: UserModel,
        payload: UpdateProjectMemberRoleRequest,
    ) -> ProjectMemberModel:
        """Update a member's role (owner only)."""
        await self._ensure_owner(project_id, user.id)

        member = await self._get_membership(project_id, target_user_id)
        if not member:
            raise NotFoundError("Member not found.")
        if member.role == "owner":
            raise InvalidStateError("Cannot modify project owner role.")

        member.role = payload.role
        self.session.add(member)
        await self.session.flush()
        await self.activities.record(
            project_id, user.id, "member_role_changed", {"user_id": str(target_user_id), "role": payload.role}
        )
        return member

    async def remove_member(self, project_id: uuid.UUID, target_user_id: uuid.UUID, user: UserModel) -> None:
        """Remove a member from project (owner only, or member leaving)."""
        is_self_leaving = target_user_id == user.id
        if not is_self_leaving:
            await self._ensure_owner(project_id, user.id)

        member = await self._get_membership(project_id, target_user_id)
        if not member:
            raise NotFoundError("Member not found.")
        if member.role == "owner":
            raise InvalidStateError("Owner cannot be removed from project.")

        await self.session.delete(member)
        await self.activities.record(
            project_id,
            user.id,
            "member_left" if is_self_leaving else "member_removed",
            {"user_id": str(target_user_id)},
        )
        await self.session.flush()

    async def add_meeting_to_project(
        self, project_id: uuid.UUID, meeting_id: uuid.UUID, user: UserModel
    ) -> ProjectMeetingModel:
        """Link an existing meeting to a project.

        The caller must be an owner or editor of the project and must also hold
        EDIT access to the meeting, otherwise any project editor could pull an
        arbitrary meeting into their workspace and gain access to it.

        Args:
            project_id: Target project.
            meeting_id: Meeting to link.
            user: Authenticated caller.

        Returns:
            Existing or newly created link.

        Raises:
            PermissionDeniedError: If the caller lacks project or meeting rights.
            NotFoundError: If the meeting does not exist.
        """
        await self._ensure_role(project_id, user.id, {ProjectRole.OWNER, ProjectRole.EDITOR})
        await self.access_policy.require(Actor(user_id=user.id), meeting_id, Permission.EDIT)

        existing = await self.session.scalar(
            select(ProjectMeetingModel).where(
                ProjectMeetingModel.project_id == project_id,
                ProjectMeetingModel.meeting_id == meeting_id,
            )
        )
        if existing:
            return existing

        link = ProjectMeetingModel(
            project_id=project_id,
            meeting_id=meeting_id,
            added_by=user.id,
        )
        self.session.add(link)
        await self.session.flush()
        await self.activities.record(project_id, user.id, "meeting_added", {"meeting_id": str(meeting_id)})
        return link

    async def require_meeting_add_permission(self, project_id: uuid.UUID, user: UserModel) -> None:
        """Verify that a user can add meetings before starting an upload.

        Args:
            project_id: Target project identifier.
            user: Authenticated uploader.

        Raises:
            PermissionDeniedError: If the user is not an owner or editor.
        """
        await self._ensure_role(project_id, user.id, {ProjectRole.OWNER, ProjectRole.EDITOR})

    async def _get_membership(self, project_id: uuid.UUID, user_id: uuid.UUID) -> ProjectMemberModel | None:
        return await self.session.scalar(
            select(ProjectMemberModel).where(
                ProjectMemberModel.project_id == project_id,
                ProjectMemberModel.user_id == user_id,
            )
        )

    async def require_role(
        self, project_id: uuid.UUID, user_id: uuid.UUID, allowed_roles: set[str]
    ) -> ProjectMemberModel:
        """Membership of ``user_id`` when its role is allowed; used by services layered on projects."""
        return await self._ensure_role(project_id, user_id, allowed_roles)

    async def owned_project(self, project_id: uuid.UUID, user_id: uuid.UUID) -> ProjectModel:
        """The live project when ``user_id`` owns it."""
        return await self._ensure_owner(project_id, user_id)

    async def _live_project(self, project_id: uuid.UUID) -> ProjectModel:
        project = await self.session.get(ProjectModel, project_id)
        if not project or project.deleted_at is not None:
            raise NotFoundError("Project not found.")
        return project

    async def _trashed_project(self, project_id: uuid.UUID, user_id: uuid.UUID) -> ProjectModel:
        project = await self.session.get(ProjectModel, project_id)
        expired = project is not None and (
            project.deleted_at is None or project.deleted_at <= utc_now() - TRASH_RETENTION
        )
        if project is None or expired:
            raise NotFoundError("Project not found in the trash.")
        if project.owner_id != user_id:
            raise PermissionDeniedError("Only project owner can perform this operation.")
        return project

    async def _ensure_owner(self, project_id: uuid.UUID, user_id: uuid.UUID) -> ProjectModel:
        project = await self._live_project(project_id)
        if project.owner_id != user_id:
            raise PermissionDeniedError("Only project owner can perform this operation.")
        return project

    async def _ensure_role(
        self, project_id: uuid.UUID, user_id: uuid.UUID, allowed_roles: set[str]
    ) -> ProjectMemberModel:
        membership = await self._get_membership(project_id, user_id)
        if not membership or membership.role not in allowed_roles:
            raise PermissionDeniedError("Insufficient permissions for this project operation.")
        await self._live_project(project_id)
        return membership
