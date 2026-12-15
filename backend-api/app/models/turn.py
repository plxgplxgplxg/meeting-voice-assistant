import uuid
from datetime import datetime

from sqlalchemy import Float, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utc_now
from app.core.database import Base
from app.domain.enums import TurnEndReason, TurnRequestStatus
from app.models.constraints import enum_check
from app.models.types import UTCDateTime


class RecordingTurnModel(Base):
    """One stretch of a meeting during which a single participant records.

    At most one turn per meeting is open (``ended_at`` empty); a partial unique index enforces it
    so two concurrent ``open_turn`` calls cannot both succeed.
    """

    __tablename__ = "recording_turns"
    __table_args__ = (
        enum_check("ended_reason", [r.value for r in TurnEndReason], "ended_reason"),
        Index(
            "uq_recording_turns_open",
            "meeting_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
            sqlite_where=text("ended_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("meetings.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    recorder_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    label: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    audio_offset_start: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    audio_offset_end: Mapped[float | None] = mapped_column(Float, nullable=True)
    ended_reason: Mapped[str | None] = mapped_column(String(20), nullable=True)


class TurnRequestModel(Base):
    """A participant asking the current recorder or the host for the next turn."""

    __tablename__ = "turn_requests"
    __table_args__ = (
        enum_check("status", TurnRequestStatus, "status"),
        Index(
            "uq_turn_requests_pending",
            "meeting_id",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
            sqlite_where=text("status = 'pending'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("meetings.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default=TurnRequestStatus.PENDING, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
