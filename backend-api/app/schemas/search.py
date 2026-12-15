"""API contracts for search."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class SearchFilters(BaseModel):
    """Recognized search terms and filters."""

    terms: list[str]
    period_key: str | None
    period: tuple[datetime, datetime] | None
    tags: list[str]
    people: list[str]
    project_ids: list[uuid.UUID]
    project_labels: list[str]


class SearchHit(BaseModel):
    """A matching meeting, transcript moment, or task."""

    result_id: uuid.UUID
    meeting_id: uuid.UUID
    meeting_title: str
    text: str
    start_time: float | None
    project_id: uuid.UUID | None
    project_name: str | None
    score: float


class SearchGroups(BaseModel):
    """Results grouped by entity type."""

    meetings: list[SearchHit]
    moments: list[SearchHit]
    tasks: list[SearchHit]


class SearchResponse(BaseModel):
    """Search results, recognized filters and measured timings."""

    parsed: SearchFilters
    groups: SearchGroups
    took_ms: dict[str, float]
