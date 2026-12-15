import uuid
from datetime import datetime

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text, func, true
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.clock import utc_now
from app.core.database import Base
from app.domain.enums import IndexStatus, MeetingPhase, MeetingStatus, SummaryStatus
from app.domain.phase import derive_phase
from app.models.constraints import enum_check
from app.models.types import UTCDateTime


class MeetingModel(Base):
    """Database model representing a meeting session."""
    __tablename__ = "meetings"
    __table_args__ = (
        enum_check("status", MeetingStatus, "status"),
        enum_check("summary_status", SummaryStatus, "summary_status"),
        enum_check("index_status", IndexStatus, "index_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True, index=True)
    summary_status: Mapped[str] = mapped_column(String(20), default="none", nullable=False)
    index_status: Mapped[str] = mapped_column(String(20), default="none", nullable=False)
    transcript_revision: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failure_stage: Mapped[str | None] = mapped_column(String(50), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    host_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    scheduled_start: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True, index=True)
    scheduled_end: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    join_code: Mapped[str | None] = mapped_column(String(8), unique=True, nullable=True)
    lobby_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )
    ai_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )
    follows_meeting_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True
    )
    gcal_event_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    series_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        default=utc_now,
        onupdate=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    creator = relationship("UserModel", foreign_keys=[created_by])
    audio_files = relationship(
        "AudioFileModel", back_populates="meeting", cascade="all, delete-orphan"
    )
    segments = relationship(
        "TranscriptSegmentModel", back_populates="meeting", cascade="all, delete-orphan"
    )
    summary = relationship(
        "SummaryModel", back_populates="meeting", uselist=False, cascade="all, delete-orphan"
    )
    project_links = relationship(
        "ProjectMeetingModel", back_populates="meeting", cascade="all, delete-orphan"
    )

    @property
    def phase(self) -> MeetingPhase:
        """User-facing phase derived from status, schedule and cancellation."""
        return derive_phase(self.status, self.scheduled_start, self.cancelled_at)
