import uuid
from datetime import datetime

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint, event, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.clock import utc_now
from app.core.database import Base
from app.models.types import UTCDateTime


class TranscriptSegmentModel(Base):
    """Database model representing an individual spoken turn in a meeting."""
    __tablename__ = "transcript_segments"
    __table_args__ = (UniqueConstraint("meeting_id", "sequence_order"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("meetings.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    speaker_label: Mapped[str] = mapped_column(String(100), default="Speaker 1", nullable=False)
    speaker_id: Mapped[str] = mapped_column(String(100), nullable=False)
    start_time: Mapped[float] = mapped_column(Float, nullable=False)
    end_time: Mapped[float] = mapped_column(Float, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    redacted_spans: Mapped[list[list[int]]] = mapped_column(
        JSONB, default=list, server_default="[]", nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )

    meeting = relationship("MeetingModel", back_populates="segments")


@event.listens_for(TranscriptSegmentModel, "before_insert")
def _default_speaker_id(_mapper: object, _connection: object, target: TranscriptSegmentModel) -> None:
    """Give a new segment the speaker identity of its label when none was set.

    ``speaker_id`` tells voices apart; ``speaker_label`` is only the display name and may be
    shared by several speakers. Diarization and imports label speakers uniquely, so the label
    is a valid first identity.

    Args:
        _mapper: SQLAlchemy mapper, unused.
        _connection: Database connection, unused.
        target: Segment about to be inserted.
    """
    if not target.speaker_id:
        target.speaker_id = target.speaker_label or "Speaker 1"
