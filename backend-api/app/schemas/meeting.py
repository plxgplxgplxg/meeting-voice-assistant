import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.room import ParticipantInvite, ParticipantResponse, TurnResponse


class MeetingBase(BaseModel):
    """Base schema for meeting properties."""
    title: str = Field(min_length=1, max_length=255)


class MeetingCreate(MeetingBase):
    """Schema for creating a meeting, optionally scheduled, with people, tags and agenda."""

    project_id: uuid.UUID | None = None
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    location: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    participants: list[ParticipantInvite] = Field(default_factory=list, max_length=50)
    tags: list[str] = Field(default_factory=list, max_length=10)
    send_invites: bool = True
    start_now: bool = False
    follows_meeting_id: uuid.UUID | None = None
    agenda: list[str] = Field(default_factory=list, max_length=50)


class MeetingUpdate(BaseModel):
    """Schema for updating meeting attributes."""
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    location: str | None = Field(default=None, max_length=255)
    ai_enabled: bool | None = None
    lobby_enabled: bool | None = None


class MeetingResponse(MeetingBase):
    """Schema representing meeting session details."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: str
    duration_seconds: float
    created_by: uuid.UUID | None = None
    is_deleted: bool = False
    summary_status: str = "none"
    index_status: str = "none"
    transcript_revision: int = 0
    failure_stage: str | None = None
    failure_reason: str | None = None
    is_demo: bool = False
    host_id: uuid.UUID | None = None
    phase: str = "draft"
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    cancelled_at: datetime | None = None
    location: str | None = None
    description: str | None = None
    join_code: str | None = None
    lobby_enabled: bool = True
    ai_enabled: bool = True
    follows_meeting_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


class ProcessingProgressResponse(BaseModel):
    """Estimated progress of a meeting that is being processed.

    The speech provider reports no percentage, so ``percent`` is an estimate that never reaches 100
    before the meeting is ready (see ``app.services.processing.progress``).
    """
    percent: int = Field(ge=0, le=100)
    stage: Literal["queued", "transcribing", "finalizing"]


class ProjectRef(BaseModel):
    """Project a meeting belongs to."""

    id: uuid.UUID
    name: str


class TagRef(BaseModel):
    """Tag attached to a meeting."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    label: str
    color: str | None = None


class MeetingDetailResponse(MeetingResponse):
    """Meeting plus what the requesting actor may do with it.

    The UI must derive every edit, delete, share and assistant control from these two
    fields instead of guessing from whether the user is signed in.
    """
    my_permission: Literal["view", "edit", "manage"]
    can_use_agent_tools: bool
    progress: ProcessingProgressResponse | None = None
    project: ProjectRef | None = None
    tags: list[TagRef] = Field(default_factory=list)
    participants: list[ParticipantResponse] = Field(default_factory=list)
    turns: list[TurnResponse] = Field(default_factory=list)


class RelatedMeetingResponse(BaseModel):
    """A meeting related to the one being viewed, with the reason it was picked."""

    id: uuid.UUID
    title: str
    phase: str
    why: Literal["same_series", "same_project", "same_tag", "similar"]
    score: float
    created_at: datetime


class MeetingShareLinkResponse(BaseModel):
    """Schema returning a freshly created share link.

    The plain token is only available in this response; the server keeps its hash.
    """
    id: uuid.UUID
    meeting_id: uuid.UUID
    share_token: str
    share_url: str
    share_permission: str
    expires_at: datetime | None = None


class ShareLinkInfo(BaseModel):
    """Schema describing an issued share link without its secret."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    permission: str
    created_at: datetime
    expires_at: datetime | None = None
    revoked_at: datetime | None = None


class MeetingIdsRequest(BaseModel):
    """A batch of meetings to move to the trash, restore or delete for good."""
    meeting_ids: list[uuid.UUID] = Field(min_length=1, max_length=200)


class MeetingBatchResult(BaseModel):
    """How many meetings of a batch were changed; ones the caller does not own are skipped."""
    affected: int


class DeletedMeetingResponse(BaseModel):
    """A meeting in the trash, restorable until ``purge_at``."""
    id: uuid.UUID
    title: str
    status: str
    duration_seconds: float
    created_at: datetime
    deleted_at: datetime
    purge_at: datetime
