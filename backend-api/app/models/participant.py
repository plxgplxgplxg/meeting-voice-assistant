import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utc_now
from app.core.database import Base
from app.domain.enums import ParticipantRole, ParticipantStatus
from app.models.constraints import enum_check
from app.models.types import UTCDateTime


class MeetingParticipantModel(Base):
    """A person invited to, waiting for, or present in one meeting.

    ``user_id`` stays empty while the invitee has no account; the lower-cased ``email`` then
    identifies them until they sign in with that address.
    """

    __tablename__ = "meeting_participants"
    __table_args__ = (
        UniqueConstraint("meeting_id", "user_id", name="uq_meeting_participants_user"),
        UniqueConstraint("meeting_id", "email", name="uq_meeting_participants_email"),
        enum_check("role", ParticipantRole, "role"),
        enum_check("status", ParticipantStatus, "status"),
        Index("ix_meeting_participants_user_status", "user_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("meetings.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    role: Mapped[str] = mapped_column(String(20), default=ParticipantRole.MEMBER, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=ParticipantStatus.INVITED, nullable=False)
    invited_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    consent_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    joined_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )
