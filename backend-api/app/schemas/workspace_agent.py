import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.agent import AgentSummaryResponse
from app.services.workspace_search.period import Period
from app.services.workspace_search.taxonomy import MEETING_CATEGORIES

CategoryLiteral = Literal[
    "internal_ops",
    "project_tech",
    "sales_customer",
    "hr_recruiting",
    "training_education",
    "finance",
    "entertainment_personal",
    "other",
]
assert set(CategoryLiteral.__args__) == set(MEETING_CATEGORIES)


class MeetingFilter(BaseModel):
    """Filters shared by every cross-meeting question."""

    period: Period | None = Field(default=None, description="Named calendar period of the meeting date.")
    category: CategoryLiteral | None = None
    project_id: uuid.UUID | None = None
    meeting_ids: list[uuid.UUID] | None = Field(default=None, max_length=50)
    speaker: str | None = Field(default=None, max_length=100, description="Part of a speaker name.")


class MeetingSearchRequest(MeetingFilter):
    """Find meetings by topic, or list them by recency when the query is empty."""

    query: str = Field(default="", max_length=500)
    limit: int = Field(default=8, ge=1, le=20)


class MeetingHit(BaseModel):
    """One meeting in a cross-meeting answer; also the data of a meeting card."""

    meeting_id: uuid.UUID
    title: str
    meeting_date: date
    created_at: datetime
    duration_seconds: float
    status: str
    processing: bool
    category: str
    category_label: str
    topics: list[str]
    speakers: list[str]
    summary_snippet: str
    project_names: list[str]
    score: float | None = None


class MeetingSearchResponse(BaseModel):
    """Ranked meetings and the date range that was applied."""

    meetings: list[MeetingHit]
    total_matched: int
    period_start: date | None = None
    period_end: date | None = Field(default=None, description="Last day included.")
    as_of: datetime


class TranscriptSearchRequest(MeetingFilter):
    """Find transcript passages across meetings, summary-first."""

    query: str = Field(min_length=1, max_length=1000)
    meeting_ids: list[uuid.UUID] | None = Field(default=None, max_length=10)
    k: int = Field(default=6, ge=1, le=10)


class TranscriptHit(BaseModel):
    """One transcript passage with the meeting it came from."""

    meeting_id: uuid.UUID
    meeting_title: str
    meeting_date: date
    chunk_id: uuid.UUID
    segment_id: uuid.UUID | None = None
    speaker_label: str
    start_time: float
    end_time: float
    text: str
    score: float


class TranscriptSearchResponse(BaseModel):
    """Passages ranked across the meetings that were searched."""

    hits: list[TranscriptHit]
    searched_meeting_ids: list[uuid.UUID]
    period_start: date | None = None
    period_end: date | None = None
    as_of: datetime


class ActionItemQuery(MeetingFilter):
    """Action items across meetings."""

    status: Literal["pending", "completed", "any"] = "any"
    created_by_me: bool = False
    overdue: bool = Field(default=False, description="Pending items whose due date has passed.")
    assignee: str | None = Field(default=None, max_length=150, description="Part of an assignee name.")
    limit: int = Field(default=50, ge=1, le=100)


class ActionItemHit(BaseModel):
    """One action item with the meeting it belongs to; also the data of a task card."""

    id: uuid.UUID
    description: str
    assignee: str
    status: str
    due_date: datetime | None
    overdue: bool
    meeting_id: uuid.UUID
    meeting_title: str
    meeting_date: date


class ActionItemsResponse(BaseModel):
    """Matching action items and the date range that was applied."""

    items: list[ActionItemHit]
    total: int
    period_start: date | None = None
    period_end: date | None = None
    as_of: datetime


class CategoryStat(BaseModel):
    """Meeting count and duration of one category."""

    category: str
    label: str
    meetings: int
    hours: float


class MeetingStatsResponse(BaseModel):
    """Counts and total duration over the meetings the user can see."""

    meetings: int
    total_hours: float
    by_category: list[CategoryStat]
    period_start: date | None = None
    period_end: date | None = None
    as_of: datetime


class WorkspaceSummaryResponse(AgentSummaryResponse):
    """Summary of one meeting reached from a workspace conversation."""

    meeting_id: uuid.UUID
    title: str
    meeting_date: date
    category: str
    topics: list[str] = Field(default_factory=list)


class TrashSearchRequest(BaseModel):
    """Search recoverable recordings by topic and deletion time."""

    query: str = Field(default="", max_length=500)
    period: Period | None = None
    limit: int = Field(default=8, ge=1, le=20)


class TrashMeetingHit(BaseModel):
    """A recoverable recording owned by the requesting user."""

    meeting_id: uuid.UUID
    title: str
    meeting_date: date
    deleted_at: datetime
    purge_at: datetime
    summary_snippet: str
    category_label: str


class TrashSearchResponse(BaseModel):
    """Matching recoverable recordings ordered by deletion time."""

    meetings: list[TrashMeetingHit]
    total_matched: int
    period_start: date | None = None
    period_end: date | None = None
    as_of: datetime
