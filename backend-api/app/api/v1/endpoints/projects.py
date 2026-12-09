import uuid
from datetime import datetime

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, ProjectInviteServiceDep, ProjectServiceDep, VerifiedUser
from app.schemas.meeting import MeetingResponse
from app.schemas.project import (
    AddProjectMemberRequest,
    DeletedProjectResponse,
    JoinedProjectResponse,
    JoinProjectRequest,
    ProjectActivityResponse,
    ProjectCreateRequest,
    ProjectInvitationResponse,
    ProjectInviteByEmailRequest,
    ProjectInviteLinkResponse,
    ProjectInviteLinkUpdate,
    ProjectInviteOutcome,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectUpdateRequest,
    TransferOwnershipRequest,
    UpdateProjectMemberRoleRequest,
)
from app.schemas.summary import ActionItemResponse

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("", response_model=list[ProjectResponse])
async def list_my_projects(current_user: CurrentUser, service: ProjectServiceDep) -> list[ProjectResponse]:
    """List all workspace projects where current user is owner or member."""
    return await service.list_user_projects(current_user)


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_new_project(
    payload: ProjectCreateRequest, current_user: CurrentUser, service: ProjectServiceDep
) -> ProjectResponse:
    """Create a new workspace project."""
    project = await service.create_project(current_user, payload)
    res = ProjectResponse.model_validate(project)
    res.my_role = "owner"
    return res


@router.get("/deleted", response_model=list[DeletedProjectResponse])
async def list_deleted_projects(
    current_user: CurrentUser, service: ProjectServiceDep
) -> list[DeletedProjectResponse]:
    """Projects in the trash that the user owns and can still restore."""
    return await service.list_deleted(current_user)


@router.post("/join", response_model=JoinedProjectResponse)
async def accept_project_invitation(
    payload: JoinProjectRequest, current_user: CurrentUser, invites: ProjectInviteServiceDep
) -> JoinedProjectResponse:
    """Join a project with the token from an invitation email (only for the invited address)."""
    return await invites.accept_invitation(payload.token, current_user)


@router.post("/join-by-link", response_model=JoinedProjectResponse)
async def join_project_by_link(
    payload: JoinProjectRequest, current_user: CurrentUser, invites: ProjectInviteServiceDep
) -> JoinedProjectResponse:
    """Join a project with its shareable link; the role is the one the owner chose for the link."""
    return await invites.join_by_link(payload.token, current_user)


@router.get("/{project_id}")
async def get_project_details(
    project_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep
) -> dict:
    """Retrieve detailed workspace information, member list, and linked meetings."""
    project, role, members, meetings = await service.get_project_detail(project_id, current_user)
    return {
        "project": ProjectResponse.model_validate(project),
        "my_role": role,
        "members": members,
        "meetings": [MeetingResponse.model_validate(m) for m in meetings],
    }


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project_info(
    project_id: uuid.UUID,
    payload: ProjectUpdateRequest,
    current_user: CurrentUser,
    service: ProjectServiceDep,
) -> ProjectResponse:
    """Update workspace title and description (Owner only)."""
    updated = await service.update_project(project_id, current_user, payload)
    return ProjectResponse.model_validate(updated)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project_workspace(
    project_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep
) -> None:
    """Move a workspace project to the trash (Owner only); it can be restored for 30 days."""
    await service.delete_project(project_id, current_user)


@router.post("/{project_id}/restore", response_model=ProjectResponse)
async def restore_project_workspace(
    project_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep
) -> ProjectResponse:
    """Bring a trashed project back (Owner only)."""
    project = await service.restore_project(project_id, current_user)
    res = ProjectResponse.model_validate(project)
    res.my_role = "owner"
    return res


@router.delete("/{project_id}/permanent", status_code=status.HTTP_204_NO_CONTENT)
async def purge_project_workspace(
    project_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep
) -> None:
    """Delete a trashed project for good (Owner only)."""
    await service.purge_project(project_id, current_user)


@router.post("/{project_id}/duplicate", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def duplicate_project_workspace(
    project_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep
) -> ProjectResponse:
    """Copy a project with the meetings the caller can edit; members are not copied."""
    copy = await service.duplicate_project(project_id, current_user)
    res = ProjectResponse.model_validate(copy)
    res.my_role = "owner"
    return res


@router.post("/{project_id}/transfer", status_code=status.HTTP_204_NO_CONTENT)
async def transfer_project_ownership(
    project_id: uuid.UUID,
    payload: TransferOwnershipRequest,
    current_user: CurrentUser,
    service: ProjectServiceDep,
) -> None:
    """Give the project to another member (Owner only); the previous owner becomes an editor."""
    await service.transfer_ownership(project_id, payload.user_id, current_user)


@router.post("/{project_id}/leave", status_code=status.HTTP_204_NO_CONTENT)
async def leave_project_workspace(
    project_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep
) -> None:
    """Leave a project as a member; the owner must transfer ownership first."""
    await service.leave_project(project_id, current_user)


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
async def invite_project_member(
    project_id: uuid.UUID,
    payload: AddProjectMemberRequest,
    current_user: VerifiedUser,
    service: ProjectServiceDep,
) -> ProjectMemberResponse:
    """Add a registered user to project by email (Owner or Editor)."""
    return await service.add_member(project_id, current_user, payload)


@router.patch("/{project_id}/members/{user_id}")
async def update_member_role(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: UpdateProjectMemberRoleRequest,
    current_user: CurrentUser,
    service: ProjectServiceDep,
) -> dict[str, str]:
    """Update access role of a project member (Owner only)."""
    await service.update_member_role(project_id, user_id, current_user, payload)
    return {"message": "Member role updated successfully."}


@router.delete("/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_project_member(
    project_id: uuid.UUID, user_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep
) -> None:
    """Remove member from workspace (Owner only or self-leave)."""
    await service.remove_member(project_id, user_id, current_user)


@router.post(
    "/{project_id}/invitations", response_model=ProjectInviteOutcome, status_code=status.HTTP_201_CREATED
)
async def invite_by_email(
    project_id: uuid.UUID,
    payload: ProjectInviteByEmailRequest,
    current_user: VerifiedUser,
    invites: ProjectInviteServiceDep,
) -> ProjectInviteOutcome:
    """Invite by email: people with an account are added at once, others get an invitation email."""
    return await invites.invite_by_email(project_id, current_user, payload.email, payload.role)


@router.get("/{project_id}/invitations", response_model=list[ProjectInvitationResponse])
async def list_invitations(
    project_id: uuid.UUID, current_user: CurrentUser, invites: ProjectInviteServiceDep
) -> list[ProjectInvitationResponse]:
    """Pending email invitations (Owner or Editor)."""
    rows = await invites.list_invitations(project_id, current_user)
    return [ProjectInvitationResponse.model_validate(row) for row in rows]


@router.delete("/{project_id}/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_invitation(
    project_id: uuid.UUID,
    invitation_id: uuid.UUID,
    current_user: CurrentUser,
    invites: ProjectInviteServiceDep,
) -> None:
    """Cancel a pending invitation (Owner or Editor)."""
    await invites.revoke_invitation(project_id, invitation_id, current_user)


@router.get("/{project_id}/invite-link", response_model=ProjectInviteLinkResponse)
async def get_invite_link(
    project_id: uuid.UUID, current_user: CurrentUser, invites: ProjectInviteServiceDep
) -> ProjectInviteLinkResponse:
    """Read the shareable join link settings (Owner only)."""
    return await invites.get_link(project_id, current_user)


@router.patch("/{project_id}/invite-link", response_model=ProjectInviteLinkResponse)
async def update_invite_link(
    project_id: uuid.UUID,
    payload: ProjectInviteLinkUpdate,
    current_user: CurrentUser,
    invites: ProjectInviteServiceDep,
) -> ProjectInviteLinkResponse:
    """Turn the join link on or off, set its role, or issue a new link (Owner only)."""
    return await invites.update_link(project_id, current_user, payload)


@router.get("/{project_id}/activities", response_model=list[ProjectActivityResponse])
async def list_project_activities(
    project_id: uuid.UUID,
    current_user: CurrentUser,
    service: ProjectServiceDep,
    limit: int = Query(default=30, ge=1, le=100),
    before: datetime | None = None,
) -> list[ProjectActivityResponse]:
    """The project's activity feed, newest first (any member)."""
    await service.require_role(project_id, current_user.id, {"owner", "editor", "viewer"})
    return await service.activities.list(project_id, limit, before)


@router.get("/{project_id}/action-items", response_model=list[ActionItemResponse])
async def list_project_action_items(
    project_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep
) -> list[ActionItemResponse]:
    """Action items of every meeting in the project (any member)."""
    return [
        ActionItemResponse.model_validate(i)
        for i in await service.list_action_items(project_id, current_user)
    ]


@router.post("/{project_id}/meetings/{meeting_id}")
async def link_meeting_to_project(
    project_id: uuid.UUID, meeting_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep
) -> dict[str, str]:
    """Associate a meeting with this project workspace."""
    await service.add_meeting_to_project(project_id, meeting_id, current_user)
    return {"message": "Meeting successfully linked to project."}


@router.delete("/{project_id}/meetings/{meeting_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_meeting_from_project(
    project_id: uuid.UUID, meeting_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep
) -> None:
    """Remove a meeting from this project; the meeting itself is kept."""
    await service.remove_meeting_from_project(project_id, meeting_id, current_user)
