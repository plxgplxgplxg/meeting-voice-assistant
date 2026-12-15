import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

ParticipantRoleName = Literal["host", "member", "viewer"]
InviteRoleName = Literal["member", "viewer"]


class ParticipantInvite(BaseModel):
    """One person to invite when creating a meeting or adding participants."""

    email: EmailStr
    role: InviteRoleName = "member"


class InviteParticipantsRequest(BaseModel):
    """Add people to an existing meeting."""

    emails: list[EmailStr] = Field(min_length=1, max_length=50)
    role: InviteRoleName = "member"


class ParticipantUpdateRequest(BaseModel):
    """Change a participant's role."""

    role: InviteRoleName


class ParticipantResponse(BaseModel):
    """A person of a meeting with their attendance state."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID | None = None
    email: str
    display_name: str
    role: ParticipantRoleName
    status: str
    consent_at: datetime | None = None
    joined_at: datetime | None = None
    online: bool = False


class JoinRequest(BaseModel):
    """Code typed on the join screen."""

    code: str = Field(min_length=4, max_length=32)


class JoinResponse(BaseModel):
    """Result of entering a join code."""

    meeting_id: uuid.UUID
    status: Literal["joined", "requested"]
    title: str


class JoinPreviewResponse(BaseModel):
    """What the join screen may show before the user agrees to be recorded."""

    meeting_id: uuid.UUID
    title: str
    host_name: str
    phase: str
    lobby_enabled: bool


class TurnResponse(BaseModel):
    """One recording turn."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    recorder_user_id: uuid.UUID | None = None
    label: str
    started_at: datetime
    ended_at: datetime | None = None
    audio_offset_start: float
    audio_offset_end: float | None = None
    ended_reason: str | None = None


class TurnOpenRequest(BaseModel):
    """Start recording a named part of the meeting."""

    label: str = Field(default="", max_length=120)


class TurnPassRequest(BaseModel):
    """Hand the recording to another participant."""

    to_user_id: uuid.UUID
    label: str | None = Field(default=None, max_length=120)


class TurnRequestResponse(BaseModel):
    """A pending request for the next turn."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime


class MessageCreate(BaseModel):
    """Post a chat message, optionally quoting a transcript line."""

    body: str = Field(min_length=1, max_length=2000)
    quote_segment_order: int | None = Field(default=None, ge=0)


class MessageResponse(BaseModel):
    """A chat message of the room."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    author_id: uuid.UUID | None = None
    author_name: str | None = None
    kind: Literal["user", "ai"]
    asked_by: uuid.UUID | None = None
    asked_by_name: str | None = None
    body: str
    quote_segment_order: int | None = None
    quote_text: str | None = None
    created_at: datetime


class NoteUpdate(BaseModel):
    """Replace the shared note; ``version`` is the one the client edited from."""

    content: str = Field(max_length=100_000)
    version: int = Field(ge=0)


class NoteResponse(BaseModel):
    """The shared note of a meeting."""

    content: str
    version: int
    updated_by: uuid.UUID | None = None
    updated_at: datetime | None = None


class AgendaItemIn(BaseModel):
    """One agenda line sent by the client."""

    title: str = Field(min_length=1, max_length=300)
    state: Literal["next", "now", "done"] = "next"
    owner_user_id: uuid.UUID | None = None
    source: Literal["user", "brief", "agent"] = "user"


class AgendaUpdate(BaseModel):
    """Replace the whole agenda."""

    items: list[AgendaItemIn] = Field(max_length=100)


class AgendaItemResponse(BaseModel):
    """One agenda line."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    position: int
    title: str
    state: str
    owner_user_id: uuid.UUID | None = None
    source: str


class HighlightCreate(BaseModel):
    """Mark or comment on a transcript line."""

    segment_order: int = Field(ge=0)
    kind: Literal["highlight", "comment"] = "highlight"
    body: str | None = Field(default=None, max_length=1000)


class HighlightResponse(BaseModel):
    """A highlight or comment."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    segment_order: int
    kind: str
    body: str | None = None
    author_id: uuid.UUID | None = None
    created_at: datetime


class RoomSnapshot(BaseModel):
    """Everything a client needs to render the room before opening the event stream."""

    meeting_id: uuid.UUID
    phase: str
    ai_enabled: bool
    participants: list[ParticipantResponse]
    open_turn: TurnResponse | None
    turns: list[TurnResponse]
    pending_requests: list[TurnRequestResponse]
    agenda: list[AgendaItemResponse]
    highlights: list[HighlightResponse]
    last_event_id: int
    server_time: datetime


class RoomEventPayload(BaseModel):
    """One room event as delivered over SSE."""

    id: int
    kind: str
    actor_id: uuid.UUID | None = None
    payload: dict[str, Any]
    created_at: datetime
