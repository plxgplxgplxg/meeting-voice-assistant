import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

MAX_PROPOSAL_OPERATIONS = 200
MAX_BATCH_OPERATIONS = 5000
MAX_REDACTION_TARGETS = 50


class UpdateText(BaseModel):
    """Replace the whole text of one segment."""

    op: Literal["update_text"] = "update_text"
    segment_id: uuid.UUID
    new_text: str = Field(min_length=1)


class ReplaceText(BaseModel):
    """Find and replace text in all segments, or only in the listed ones."""

    op: Literal["replace_text"] = "replace_text"
    find: str = Field(min_length=1)
    replace: str
    scope: Literal["all", "segments"] = "all"
    segment_ids: list[uuid.UUID] | None = None
    case_sensitive: bool = False
    whole_word: bool = False


SpeakerBasis = Literal["label_given", "ordinal_given", "role_with_evidence", "only_one_speaker", "unclear"]


class RenameSpeaker(BaseModel):
    """Rename a speaker label everywhere it appears.

    ``basis`` records how ``old_label`` was identified; it is checked by the tool and not sent on.
    """

    op: Literal["rename_speaker"] = "rename_speaker"
    old_label: str = Field(min_length=1, max_length=100)
    new_label: str = Field(min_length=1, max_length=100)
    basis: SpeakerBasis = Field(
        description=(
            "How you know who old_label is. label_given: the user wrote that exact label. "
            "ordinal_given: the user gave an order number such as speaker 1 or 2. "
            "role_with_evidence: the user named a role and you found who holds it in the transcript. "
            "only_one_speaker: the transcript has a single speaker. "
            "unclear: none of these, for example the user only said 'the speaker' while several speak; "
            "the tool then refuses and you must ask the user which speaker."
        )
    )


class ReassignSpeaker(BaseModel):
    """Attribute specific segments to a different speaker."""

    op: Literal["reassign_speaker"] = "reassign_speaker"
    segment_ids: list[uuid.UUID] = Field(min_length=1)
    new_label: str = Field(min_length=1, max_length=100)


class DeleteSegments(BaseModel):
    """Delete segments, for example greetings at the start of the meeting."""

    op: Literal["delete_segments"] = "delete_segments"
    segment_ids: list[uuid.UUID] = Field(min_length=1)


class SplitSegment(BaseModel):
    """Split one segment into two at a character offset and a timestamp."""

    op: Literal["split_segment"] = "split_segment"
    segment_id: uuid.UUID
    at_char: int = Field(ge=1)
    split_time: float = Field(ge=0)


class MergeSegments(BaseModel):
    """Merge adjacent segments of the same speaker."""

    op: Literal["merge_segments"] = "merge_segments"
    segment_ids: list[uuid.UUID] = Field(min_length=2)


class RedactSpan(BaseModel):
    """A character range of one segment to hide."""

    segment_id: uuid.UUID
    start_char: int = Field(ge=0)
    end_char: int = Field(ge=1)


class Redact(BaseModel):
    """Hide text from the summary, search, exports, sharing and the assistant.

    Use ``segment_ids`` to hide whole segments, ``spans`` for character ranges, or
    ``match_text`` for every occurrence of a phrase. The original is kept and can be restored.
    """

    op: Literal["redact"] = "redact"
    segment_ids: list[uuid.UUID] | None = None
    spans: list[RedactSpan] | None = None
    match_text: str | None = Field(default=None, min_length=1, max_length=500)
    case_sensitive: bool = False
    reason: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def _needs_a_target(self) -> "Redact":
        if not (self.segment_ids or self.spans or self.match_text):
            raise ValueError("redact needs segment_ids, spans or match_text")
        return self


class Unredact(BaseModel):
    """Make hidden segments visible again."""

    op: Literal["unredact"] = "unredact"
    segment_ids: list[uuid.UUID] = Field(min_length=1)


TranscriptOperation = Annotated[
    UpdateText
    | ReplaceText
    | RenameSpeaker
    | ReassignSpeaker
    | DeleteSegments
    | SplitSegment
    | MergeSegments
    | Redact
    | Unredact,
    Field(discriminator="op"),
]


class CreateActionItem(BaseModel):
    """Add an action item."""

    op: Literal["create"] = "create"
    description: str = Field(min_length=1, max_length=2000)
    assignee: str | None = None
    due_date: str | None = Field(default=None, description="ISO 8601 date or datetime")


class UpdateActionItem(BaseModel):
    """Change an existing action item."""

    op: Literal["update"] = "update"
    action_item_id: uuid.UUID
    description: str | None = None
    assignee: str | None = None
    status: Literal["pending", "completed"] | None = None
    due_date: str | None = None


class DeleteActionItem(BaseModel):
    """Remove an action item."""

    op: Literal["delete"] = "delete"
    action_item_id: uuid.UUID


ActionItemOperation = Annotated[
    CreateActionItem | UpdateActionItem | DeleteActionItem, Field(discriminator="op")
]
