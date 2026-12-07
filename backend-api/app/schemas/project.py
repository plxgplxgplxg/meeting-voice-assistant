import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ProjectCreateRequest(BaseModel):
    """Schema for creating a new workspace project."""

    name: str = Field(min_length=1, max_length=255)
    description: str | None = None


class ProjectUpdateRequest(BaseModel):
    """Schema for updating an existing workspace project."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None


class ProjectMemberResponse(BaseModel):
    """Schema representing a project member and their role."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str  # owner, editor, viewer
    created_at: datetime


class ProjectResponse(BaseModel):
    """Schema for workspace project summary."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None = None
    owner_id: uuid.UUID
    my_role: str | None = None
    members_count: int = 1
    meetings_count: int = 0
    created_at: datetime


class AddProjectMemberRequest(BaseModel):
    """Schema for inviting a member to a project via email."""

    email: EmailStr
    role: str = Field(default="viewer", pattern="^(editor|viewer)$")


class UpdateProjectMemberRoleRequest(BaseModel):
    """Schema for updating a member's project access role."""

    role: str = Field(pattern="^(editor|viewer)$")


class ProjectInviteByEmailRequest(BaseModel):
    """Invite a person to a project by email, whether or not they have an account yet."""

    email: EmailStr
    role: str = Field(default="viewer", pattern="^(editor|viewer)$")


class ProjectInvitationResponse(BaseModel):
    """A pending email invitation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    role: str
    status: str
    expires_at: datetime
    created_at: datetime


class ProjectInviteOutcome(BaseModel):
    """Result of inviting by email: the person was added at once, or an invitation was emailed."""

    added_member: ProjectMemberResponse | None = None
    invitation: ProjectInvitationResponse | None = None


class ProjectInviteLinkResponse(BaseModel):
    """The shareable join link of a project."""

    enabled: bool
    role: str
    token: str | None = None


class ProjectInviteLinkUpdate(BaseModel):
    """Change the join link: switch it on or off, set the role it grants, or issue a new token."""

    enabled: bool | None = None
    role: str | None = Field(default=None, pattern="^(editor|viewer)$")
    regenerate: bool = False


class JoinProjectRequest(BaseModel):
    """Token from an invitation email or a join link."""

    token: str = Field(min_length=16, max_length=128)


class JoinedProjectResponse(BaseModel):
    """The project a person has just joined."""

    project_id: uuid.UUID
    name: str
    role: str


class TransferOwnershipRequest(BaseModel):
    """Give the project to another member."""

    user_id: uuid.UUID


class ProjectActivityResponse(BaseModel):
    """One entry of the project activity feed."""

    id: uuid.UUID
    action: str
    actor_id: uuid.UUID | None
    actor_name: str | None
    payload: dict[str, object]
    created_at: datetime


class DeletedProjectResponse(BaseModel):
    """A project in the trash, restorable until the retention period ends."""

    id: uuid.UUID
    name: str
    deleted_at: datetime
    purge_at: datetime
