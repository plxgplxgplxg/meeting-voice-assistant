import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utc_now
from app.core.database import Base
from app.models.types import UTCDateTime


class MeetingDigestModel(Base):
    """Summary-level index entry of one meeting, the first tier of cross-meeting search.

    One small row per meeting holds what a person would remember about it: title, who spoke,
    the summary, topics and a fixed category. Workspace questions rank these rows first and only
    then open transcripts of the few meetings that matter.
    """

    __tablename__ = "meeting_digests"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), primary_key=True
    )
    transcript_revision: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    speakers: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    key_points: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    topics: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="other", nullable=False, index=True)
    embedding: Mapped[list[float] | None] = mapped_column(JSONB, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, onupdate=utc_now, nullable=False
    )
