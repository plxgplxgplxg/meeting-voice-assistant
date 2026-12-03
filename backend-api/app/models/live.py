import uuid
from datetime import datetime

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utc_now
from app.core.database import Base
from app.domain.enums import LiveSessionStatus
from app.models.constraints import enum_check
from app.models.types import UTCDateTime


class LiveSessionModel(Base):
    """A live recording of a meeting: where the browser's audio stream stands on the server.

    ``last_seq`` is the highest audio frame number already stored in a part, so a client that
    reconnects resends only the frames after it. Parts are stored under ``live/{meeting_id}``.
    """

    __tablename__ = "live_sessions"
    __table_args__ = (enum_check("status", LiveSessionStatus, "status"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("meetings.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), default=LiveSessionStatus.ACTIVE, nullable=False)
    last_seq: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    parts_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    audio_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )
    finalized_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class DraftSegmentModel(Base):
    """One closed sentence of the draft transcript produced by the local ASR (no speaker labels).

    Drafts are replaced wholesale by the official transcript and are never used for summaries,
    search, export or the assistant (BR-12).
    """

    __tablename__ = "draft_segments"
    __table_args__ = (UniqueConstraint("meeting_id", "sequence_order"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("meetings.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[float] = mapped_column(Float, nullable=False)
    end_time: Mapped[float] = mapped_column(Float, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )
