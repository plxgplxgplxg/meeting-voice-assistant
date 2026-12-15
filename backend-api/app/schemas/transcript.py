import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.services.redaction import visible_text

EXPECTED_REVISION_DESCRIPTION = (
    "Transcript revision the edit is based on. A stale value is rejected with 409 "
    "TRANSCRIPT_REVISION_CONFLICT; omit it to edit regardless of concurrent changes."
)


class TranscriptSegmentUpdate(BaseModel):
    """Schema for updating an individual transcript segment."""
    content: str | None = Field(default=None, min_length=1)
    speaker_label: str | None = Field(default=None, min_length=1, max_length=100)
    speaker_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Move the segment to this existing speaker; speaker_label is then ignored.",
    )
    expected_revision: int | None = Field(
        default=None, ge=0, description=EXPECTED_REVISION_DESCRIPTION
    )


class BulkRenameSpeakerRequest(BaseModel):
    """Schema for updating a speaker's name across all segments in a meeting."""
    old_speaker_label: str = Field(min_length=1, max_length=100)
    new_speaker_label: str = Field(min_length=1, max_length=100)
    speaker_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Rename only this speaker; omitted, every speaker named old_speaker_label is renamed.",
    )
    expected_revision: int | None = Field(
        default=None, ge=0, description=EXPECTED_REVISION_DESCRIPTION
    )


class DeleteSegmentsRequest(BaseModel):
    """Schema for deleting multiple transcript segments."""
    segment_ids: list[uuid.UUID] = Field(min_length=1)
    expected_revision: int | None = Field(
        default=None, ge=0, description=EXPECTED_REVISION_DESCRIPTION
    )


class TranscriptSegmentResponse(BaseModel):
    """Schema representing an individual chronological transcript turn."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    meeting_id: uuid.UUID
    speaker_label: str
    speaker_id: str
    start_time: float
    end_time: float
    content: str
    sequence_order: int
    version: int = 1
    created_at: datetime
    redacted: bool = False
    turn_id: uuid.UUID | None = None

    @model_validator(mode="before")
    @classmethod
    def _mask_redacted_text(cls, data: object) -> object:
        """Return the visible text for segments with redactions; the original never leaves here."""
        if isinstance(data, dict):
            spans = data.get("redacted_spans")
            if spans:
                data = {**data, "content": visible_text(data["content"], spans), "redacted": True}
            return data
        spans = getattr(data, "redacted_spans", None)
        if not spans:
            return data
        values = {name: getattr(data, name) for name in cls.model_fields if hasattr(data, name)}
        values["content"] = visible_text(data.content, spans)
        values["redacted"] = True
        return values


class TranscriptSegmentUpdateResponse(TranscriptSegmentResponse):
    """Updated segment plus the transcript revision after the edit."""
    transcript_revision: int


class RenameSpeakerResponse(BaseModel):
    """Outcome of renaming a speaker across the transcript."""
    affected_segments: int
    new_speaker_label: str
    transcript_revision: int


class DeleteSegmentsResponse(BaseModel):
    """Outcome of deleting segments."""
    deleted_segments: int
    transcript_revision: int
