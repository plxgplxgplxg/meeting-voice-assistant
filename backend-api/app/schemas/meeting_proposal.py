"""Validated payloads for meeting-centric assistant proposals."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.room import AgendaItemIn
from app.schemas.summary import ActionItemCreate, DeliveryChannels


class ProposedTask(ActionItemCreate):
    """A task proposal names a real assignee."""

    assignee_user_id: uuid.UUID


class MeetingProposalData(BaseModel):
    """Fields used by the new proposal kinds."""

    tasks: list[ProposedTask] = Field(default_factory=list, max_length=30)
    item_ids: list[uuid.UUID] = Field(default_factory=list, max_length=100)
    channels: DeliveryChannels = Field(default_factory=DeliveryChannels)
    tags: list[str] = Field(default_factory=list, max_length=10)
    agenda: list[AgendaItemIn] = Field(default_factory=list, max_length=30)
    recipient_ids: list[uuid.UUID] = Field(default_factory=list, max_length=50)
    when_hint: datetime | None = None
