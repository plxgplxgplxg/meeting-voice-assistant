import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

LINE_ORDER = re.compile(r"^\[(\d+)\]", re.MULTILINE)


class ActionItemPayload(BaseModel):
    """One follow-up task extracted from a meeting.

    Attributes:
        description: What has to be done.
        assignee: Display name the model heard, kept for backward compatibility.
        assignee_hint: Name or email of the person responsible when the transcript says so.
        due_hint: Deadline phrase as spoken, for example ``thứ sáu tuần này``.
        segment_order: Transcript line the task was derived from.
    """

    model_config = ConfigDict(extra="ignore")

    description: str = Field(min_length=1)
    assignee: str | None = None
    assignee_hint: str | None = None
    due_hint: str | None = None
    segment_order: int | None = None
    status: str = "pending"


class CitedPoint(BaseModel):
    """A key point or decision with the transcript line that supports it."""

    model_config = ConfigDict(extra="ignore")

    text: str = Field(min_length=1)
    segment_order: int | None = None


class ChapterPayload(BaseModel):
    """A titled section of the meeting."""

    model_config = ConfigDict(extra="ignore")

    title: str = Field(min_length=1)
    start: float | None = None
    segment_order: int | None = None


def _coerce_points(value: Any) -> Any:
    """Accept plain strings so older prompts and models keep working."""
    if not isinstance(value, list):
        return value
    return [{"text": item} if isinstance(item, str) else item for item in value]


class MeetingSummaryPayload(BaseModel):
    """Structured summary the language model must return.

    Unknown keys are ignored so a model adding a field does not break the pipeline, while
    a missing or empty summary is rejected and triggers one corrective retry.
    """

    model_config = ConfigDict(extra="ignore")

    executive_summary: str = Field(min_length=1)
    key_points: list[CitedPoint] = Field(default_factory=list)
    decisions: list[CitedPoint] = Field(default_factory=list)
    chapters: list[ChapterPayload] = Field(default_factory=list)
    action_items: list[ActionItemPayload] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list, max_length=8)
    suggested_tags: list[str] = Field(default_factory=list, max_length=5)
    category: str = "other"

    _coerce_key_points = field_validator("key_points", "decisions", mode="before")(_coerce_points)


def extract_line_orders(transcript: str) -> set[int]:
    """Collect the ``[order]`` markers present in a transcript.

    Args:
        transcript: Transcript with one ``[order] speaker: text`` entry per line.

    Returns:
        The set of line orders that exist.
    """
    return {int(match) for match in LINE_ORDER.findall(transcript)}


def drop_invalid_references(
    payload: MeetingSummaryPayload, valid_orders: set[int]
) -> tuple[MeetingSummaryPayload, int]:
    """Remove entries that cite a transcript line that does not exist.

    Entries without a reference are kept. When the transcript carries no line markers every
    reference is cleared instead, because none of them can be verified.

    Args:
        payload: Summary returned by the model.
        valid_orders: Orders that exist in the transcript.

    Returns:
        The cleaned summary and how many entries were dropped.
    """
    dropped = 0

    def keep(order: int | None) -> bool:
        return order is None or order in valid_orders

    def filtered(items: list[Any]) -> list[Any]:
        nonlocal dropped
        kept = [item for item in items if keep(item.segment_order)]
        dropped += len(items) - len(kept)
        return kept

    if not valid_orders:
        for group in (payload.key_points, payload.decisions, payload.chapters, payload.action_items):
            for item in group:
                item.segment_order = None
        return payload, 0
    cleaned = payload.model_copy(
        update={
            "key_points": filtered(payload.key_points),
            "decisions": filtered(payload.decisions),
            "chapters": filtered(payload.chapters),
            "action_items": filtered(payload.action_items),
        }
    )
    return cleaned, dropped
