import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class LiveSessionStartRequest(BaseModel):
    """Start a live recording."""

    title: str | None = Field(default=None, max_length=255)


class LiveSessionResponse(BaseModel):
    """A live recording and how far the server has stored it."""

    meeting_id: uuid.UUID
    session_id: uuid.UUID
    title: str
    status: str
    audio_seconds: float
    last_seq: int
    created_at: datetime
    last_seen_at: datetime


class LiveFinalizeResponse(BaseModel):
    """Result of finishing a live recording."""

    meeting_id: uuid.UUID
    status: str
    audio_file_id: uuid.UUID | None = None
    discarded: bool = False


class DraftSegmentResponse(BaseModel):
    """One sentence of the draft transcript."""

    model_config = {"from_attributes": True}

    id: uuid.UUID
    sequence_order: int
    start_time: float
    end_time: float
    content: str
