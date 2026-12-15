import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SummaryResponse(BaseModel):
    """Schema representing AI meeting summary."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    meeting_id: uuid.UUID
    executive_summary: str
    key_points: list[Any]
    decisions: list[dict[str, Any]] = Field(default_factory=list)
    chapters: list[dict[str, Any]] = Field(default_factory=list)
    suggested_tags: list[str] = Field(default_factory=list)
    created_at: datetime


class ActionItemUpdate(BaseModel):
    """Schema for updating an action item; fields left out are not changed."""
    status: str | None = Field(default=None, pattern="^(pending|completed)$")
    assignee: str | None = None
    description: str | None = None
    due_date: datetime | None = None
    assignee_user_id: uuid.UUID | None = None
    review_state: str | None = Field(default=None, pattern="^(suggested|approved|dismissed)$")


class ActionItemCreate(BaseModel):
    """Schema for adding an action item by hand or from a transcript line."""
    description: str = Field(min_length=1, max_length=2000)
    assignee_user_id: uuid.UUID | None = None
    due_date: datetime | None = None
    source_segment_order: int | None = Field(default=None, ge=0)


class DeliveryLinkResponse(BaseModel):
    """Where an action item was delivered and whether it worked."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider: str
    status: str
    attempts: int = 0
    last_error: str | None = None
    synced_at: datetime | None = None


class ActionItemResponse(BaseModel):
    """Schema representing an action item checklist task."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    meeting_id: uuid.UUID
    description: str
    assignee: str
    status: str
    due_date: datetime | None = None
    source: str = "user"
    assignee_user_id: uuid.UUID | None = None
    assignee_email: str | None = None
    created_by: uuid.UUID | None = None
    review_state: str = "approved"
    source_segment_order: int | None = None
    links: list[DeliveryLinkResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime | None = None


class MyActionItemResponse(ActionItemResponse):
    """An action item with the meeting and project it came from, for the tasks page."""
    meeting_title: str
    project_id: uuid.UUID | None = None
    project_name: str | None = None
    assignee_name: str | None = None
    created_by_name: str | None = None


class DeliveryChannels(BaseModel):
    """Channels to deliver tasks through; email is always on."""

    email: bool = True
    gcal: bool = False


class SendTasksRequest(BaseModel):
    """Approve and deliver action items."""

    item_ids: list[uuid.UUID] = Field(min_length=1, max_length=100)
    channels: DeliveryChannels = Field(default_factory=DeliveryChannels)


class SkippedItem(BaseModel):
    """An item or channel left out of a delivery, with the reason."""

    id: uuid.UUID
    reason: str


class SendTasksResponse(BaseModel):
    """Outcome of a delivery request."""

    sent: list[uuid.UUID]
    skipped: list[SkippedItem]
