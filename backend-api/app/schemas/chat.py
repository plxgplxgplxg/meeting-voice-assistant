import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ChatQueryRequest(BaseModel):
    query: str = Field(min_length=1)


class Citation(BaseModel):
    label: str | None = None
    segment_id: str
    speaker_label: str
    start_time: float
    end_time: float
    quote: str


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: str
    content: str
    citations: list[dict[str, Any]]
    tool_calls: list[dict[str, Any]] = []
    blocks: list[dict[str, Any]] = []
    status: str = "ok"
    grounded: bool | None = Field(
        default=None,
        description=(
            "False when an assistant answer cites no transcript excerpt and is not the standard "
            "refusal; null when not applicable (user, error and agent messages)."
        ),
    )
    created_at: datetime
