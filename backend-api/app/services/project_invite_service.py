"""Joining a project by email invitation or by a shareable link."""

import secrets
import uuid
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.config import settings
from app.core.errors import NotFoundError, PermissionDeniedError, ValidationFailedError
from app.core.security import hash_share_token
from app.domain.enums import ProjectRole
from app.models.project import ProjectInvitationModel, ProjectMemberModel, ProjectModel
from app.models.user import UserModel
from app.schemas.project import (
    AddProjectMemberRequest,
    JoinedProjectResponse,
    ProjectInvitationResponse,
    ProjectInviteLinkResponse,
    ProjectInviteLinkUpdate,
    ProjectInviteOutcome,
)
from app.services.mailer import Mailer
from app.services.project_activity_service import ProjectActivityService
from app.services.project_service import ProjectService

INVITATION_TTL = timedelta(days=7)
INVITE_ROLES = {ProjectRole.OWNER, ProjectRole.EDITOR}


class ProjectInviteService:
    """Adds people to projects through emailed invitations and the project's join link."""

    def __init__(
        self,
        session: AsyncSession,
        projects: ProjectService,
        activities: ProjectActivityService,
        mailer: Mailer,
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            projects: Project rules, used to authorize callers and add members.
            activities: Feed that records joins and invitations.
            mailer: Sends invitation emails.
        """
        self.session = session
        self.projects = projects
        self.activities = activities
        self.mailer = mailer

    async def invite_by_email(
        self, project_id: uuid.UUID, user: UserModel, email: str, role: str
    ) -> ProjectInviteOutcome:
        """Add a registered person at once, or email an invitation to an address without an account.

        Args:
            project_id: Target project.
            user: Caller; must be owner or editor.
            email: Address to invite.
            role: ``editor`` or ``viewer``.

        Returns:
            Either the new member or the pending invitation.
        """
        await self.projects.require_role(project_id, user.id, INVITE_ROLES)
        address = email.lower()
        existing = await self.session.scalar(select(UserModel).where(func.lower(UserModel.email) == address))
        if existing is not None and existing.is_active:
            member = await self.projects.add_member(
                project_id, user, AddProjectMemberRequest(email=address, role=role)
            )
            return ProjectInviteOutcome(added_member=member)
        token = secrets.token_urlsafe(32)
        invitation = await self.session.scalar(
            select(ProjectInvitationModel).where(
                ProjectInvitationModel.project_id == project_id,
                func.lower(ProjectInvitationModel.email) == address,
                ProjectInvitationModel.status == "pending",
            )
        )
        if invitation is None:
            invitation = ProjectInvitationModel(
                project_id=project_id,
                email=address,
                role=role,
                invited_by=user.id,
                token_hash="",
                expires_at=utc_now(),
            )
            self.session.add(invitation)
        invitation.role = role
        invitation.token_hash = hash_share_token(token)
        invitation.expires_at = utc_now() + INVITATION_TTL
        await self.session.flush()
        project = await self.session.get(ProjectModel, project_id)
        link = f"{settings.frontend_url.rstrip('/')}/projects/join?invitation={token}"
        await self.mailer.send(
            address,
            f"{user.full_name} mời bạn tham gia dự án",
            f'{user.full_name} mời bạn tham gia dự án "{project.name if project else ""}" '
            f"với quyền {role}.\nMở liên kết để tham gia (hiệu lực {INVITATION_TTL.days} ngày): {link}",
        )
        await self.activities.record(project_id, user.id, "invitation_sent", {"email": address, "role": role})
        return ProjectInviteOutcome(invitation=ProjectInvitationResponse.model_validate(invitation))

    async def list_invitations(self, project_id: uuid.UUID, user: UserModel) -> list[ProjectInvitationModel]:
        """Pending, unexpired invitations (owner or editor)."""
        await self.projects.require_role(project_id, user.id, INVITE_ROLES)
        rows = await self.session.scalars(
            select(ProjectInvitationModel)
            .where(
                ProjectInvitationModel.project_id == project_id,
                ProjectInvitationModel.status == "pending",
                ProjectInvitationModel.expires_at > utc_now(),
            )
            .order_by(ProjectInvitationModel.created_at.desc())
        )
        return list(rows)

    async def revoke_invitation(
        self, project_id: uuid.UUID, invitation_id: uuid.UUID, user: UserModel
    ) -> None:
        """Cancel a pending invitation (owner or editor)."""
        await self.projects.require_role(project_id, user.id, INVITE_ROLES)
        invitation = await self.session.scalar(
            select(ProjectInvitationModel).where(
                ProjectInvitationModel.id == invitation_id,
                ProjectInvitationModel.project_id == project_id,
                ProjectInvitationModel.status == "pending",
            )
        )
        if invitation is None:
            raise NotFoundError("Invitation not found.")
        invitation.status = "revoked"
        await self.session.flush()

    async def accept_invitation(self, token: str, user: UserModel) -> JoinedProjectResponse:
        """Join a project with an emailed token; it only works for the invited address.

        Args:
            token: Token from the invitation link.
            user: Signed-in person accepting.

        Raises:
            NotFoundError: If the token is unknown, used, revoked or expired.
            PermissionDeniedError: If the invitation was sent to another email address.
        """
        invitation = await self.session.scalar(
            select(ProjectInvitationModel).where(ProjectInvitationModel.token_hash == hash_share_token(token))
        )
        if invitation is None or invitation.status != "pending" or invitation.expires_at <= utc_now():
            raise NotFoundError("Invitation is invalid or expired.", code="INVITATION_INVALID")
        if invitation.email.lower() != user.email.lower():
            raise PermissionDeniedError(
                "This invitation was sent to a different email address.", code="INVITATION_EMAIL_MISMATCH"
            )
        project = await self._live_project(invitation.project_id)
        await self._join(project, user, invitation.role)
        invitation.status = "accepted"
        invitation.accepted_at = utc_now()
        await self.session.flush()
        return JoinedProjectResponse(project_id=project.id, name=project.name, role=invitation.role)

    async def get_link(self, project_id: uuid.UUID, user: UserModel) -> ProjectInviteLinkResponse:
        """Read the join link settings (owner only)."""
        project = await self.projects.owned_project(project_id, user.id)
        return self._link_response(project)

    async def update_link(
        self, project_id: uuid.UUID, user: UserModel, payload: ProjectInviteLinkUpdate
    ) -> ProjectInviteLinkResponse:
        """Switch the join link on or off, set its role, or issue a new token (owner only)."""
        project = await self.projects.owned_project(project_id, user.id)
        if payload.role is not None:
            project.invite_role = payload.role
        if payload.regenerate or (payload.enabled and not project.invite_token):
            project.invite_token = secrets.token_urlsafe(32)
        if payload.enabled is not None:
            project.invite_enabled = payload.enabled
        await self.activities.record(
            project_id,
            user.id,
            "invite_link_updated",
            {"enabled": project.invite_enabled, "role": project.invite_role},
        )
        await self.session.flush()
        return self._link_response(project)

    async def join_by_link(self, token: str, user: UserModel) -> JoinedProjectResponse:
        """Join a project through its join link; the link's role applies.

        Raises:
            NotFoundError: If the link is unknown, switched off, or the project is in the trash.
        """
        project = await self.session.scalar(select(ProjectModel).where(ProjectModel.invite_token == token))
        if project is None or not project.invite_enabled or project.deleted_at is not None:
            raise NotFoundError("Invite link is invalid or disabled.", code="INVITE_LINK_INVALID")
        role = await self._join(project, user, project.invite_role)
        return JoinedProjectResponse(project_id=project.id, name=project.name, role=role)

    async def _join(self, project: ProjectModel, user: UserModel, role: str) -> str:
        if role not in (ProjectRole.EDITOR, ProjectRole.VIEWER):
            raise ValidationFailedError("Invalid role for joining a project.", code="INVALID_ROLE")
        current = await self.session.scalar(
            select(ProjectMemberModel).where(
                ProjectMemberModel.project_id == project.id, ProjectMemberModel.user_id == user.id
            )
        )
        if current is not None:
            return current.role
        self.session.add(ProjectMemberModel(project_id=project.id, user_id=user.id, role=role))
        await self.session.flush()
        await self.activities.record(
            project.id, user.id, "member_joined", {"name": user.full_name, "role": role}
        )
        return role

    async def _live_project(self, project_id: uuid.UUID) -> ProjectModel:
        project = await self.session.get(ProjectModel, project_id)
        if project is None or project.deleted_at is not None:
            raise NotFoundError("Project not found.")
        return project

    @staticmethod
    def _link_response(project: ProjectModel) -> ProjectInviteLinkResponse:
        return ProjectInviteLinkResponse(
            enabled=project.invite_enabled,
            role=project.invite_role,
            token=project.invite_token if project.invite_enabled else None,
        )
