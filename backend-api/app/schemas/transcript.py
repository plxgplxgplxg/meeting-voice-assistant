import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

EXPECTED_REVISION_DESCRIPTION = (
    "Transcript revision the edit is based on. A stale value is rejected with 409 "
    "TRANSCRIPT_REVISION_CONFLICT; omit it to edit regardless of concurrent changes."
)


class TranscriptSegmentUpdate(BaseModel):
    """Schema for updating an individual transcript segment."""
    content: str | None = Field(default=None, min_length=1)
    speaker_label: str | None = Field(default=None, min_length=1, max_length=100)
    expected_revision: int | None = Field(
        default=None, ge=0, description=EXPECTED_REVISION_DESCRIPTION
    )


class BulkRenameSpeakerRequest(BaseModel):
    """Schema for updating a speaker's name across all segments in a meeting."""
    old_speaker_label: str = Field(min_length=1, max_length=100)
    new_speaker_label: str = Field(min_length=1, max_length=100)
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
    start_time: float
    end_time: float
    content: str
    sequence_order: int
    version: int = 1
    created_at: datetime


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
