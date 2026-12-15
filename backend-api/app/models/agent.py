import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utc_now
from app.core.database import Base
from app.models.constraints import enum_check
from app.models.types import UTCDateTime

ACTION_KINDS = (
    "transcript_ops", "transcript_ops_batch", "action_item_ops", "summary_regenerate",
    "task_create", "task_send", "email_follow_up", "email_remind", "meeting_create",
    "tags_set", "agenda_set",
)
ARTIFACT_KINDS = (
    "minutes_docx", "minutes_txt", "email_draft", "srt", "vtt", "json_export", "custom_md",
    "transcript_docx", "action_items_xlsx", "notes_md",
)
ARTIFACT_ORIGINS = ("agent", "template")
CONVERSATION_SCOPES = ("meeting", "workspace", "live_meeting", "meeting_set")
ACTION_STATUSES = ("proposed", "approved", "rejected", "applied", "failed", "expired")


class AgentConversationModel(Base):
    """One chat thread of a user with the assistant.

    A user can hold many threads per meeting ("new chat") and workspace threads that span every
    meeting they can see. Guests reading through a share link have a NULL user and can only ask
    questions.
    """
    __tablename__ = "agent_conversations"
    __table_args__ = (
        enum_check("scope", CONVERSATION_SCOPES, "scope"),
        CheckConstraint(
            "(scope IN ('meeting', 'live_meeting') AND meeting_id IS NOT NULL)"
            " OR (scope = 'workspace' AND meeting_id IS NULL)"
            " OR (scope = 'meeting_set' AND meeting_ids IS NOT NULL)",
            name="scope_meeting",
        ),
        Index("ix_agent_conversations_user_meeting", "user_id", "meeting_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    scope: Mapped[str] = mapped_column(
        String(20), default="meeting", server_default="meeting", nullable=False
    )
    meeting_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("meetings.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    meeting_ids: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    # A purged project must never turn its conversation into a library-wide conversation.
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    langgraph_thread_id: Mapped[str] = mapped_column(
        String(64), unique=True, default=lambda: uuid.uuid4().hex, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class AgentMessageModel(Base):
    """One message of an assistant conversation (user, assistant, or tool)."""
    __tablename__ = "agent_messages"
    __table_args__ = (
        enum_check("role", ("user", "assistant", "tool"), "role"),
        enum_check("status", ("ok", "error", "cancelled"), "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_conversations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    tool_calls: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    blocks: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ok", nullable=False)
    grounded: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    project_scope_stamp: Mapped[str | None] = mapped_column(String(64), nullable=True)
    turn_attempt: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    turn_started: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    turn_complete: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    turn_wrote: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )


class AgentActionModel(Base):
    """A change the assistant proposes, held until the user approves or rejects it.

    The model never writes directly: tools create proposals, and approval runs the
    same command layer the UI uses, with the user's own rights.
    """
    __tablename__ = "agent_actions"
    __table_args__ = (
        enum_check("kind", ACTION_KINDS, "kind"),
        enum_check("status", ACTION_STATUSES, "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_conversations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    meeting_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("meetings.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    preview: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    base_revision: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="proposed", nullable=False)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    change_set_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("transcript_change_sets.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class MeetingArtifactModel(Base):
    """A generated file (minutes, email draft, subtitles) stored with the meeting."""
    __tablename__ = "meeting_artifacts"
    __table_args__ = (
        enum_check("kind", ARTIFACT_KINDS, "kind"),
        enum_check("origin", ARTIFACT_ORIGINS, "origin"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("meetings.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    source_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    agent_action_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_actions.id", ondelete="SET NULL"), nullable=True
    )
    origin: Mapped[str] = mapped_column(String(20), default="agent", server_default="agent", nullable=False)
    template_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    source_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )


RECIPE_GROUPS = ("before", "during", "after", "across")
RECIPE_SCOPES = ("live", "one", "many")
ROOM_CARD_KINDS = ("turn_recap", "memory", "open_questions")


class AgentRecipeModel(Base):
    """A reusable prompt shown as a one-tap action; built-in recipes have no owner."""

    __tablename__ = "agent_recipes"
    __table_args__ = (
        enum_check("group_name", RECIPE_GROUPS, "group_name"),
        enum_check("scope", RECIPE_SCOPES, "scope"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    key: Mapped[str | None] = mapped_column(String(40), unique=True, nullable=True)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    group_name: Mapped[str] = mapped_column(String(10), nullable=False)
    scope: Mapped[str] = mapped_column(String(10), nullable=False)
    label_vi: Mapped[str] = mapped_column(String(120), nullable=False)
    label_en: Mapped[str] = mapped_column(String(120), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    output_format: Mapped[str | None] = mapped_column(String(40), nullable=True)
    shared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )


class MeetingBriefModel(Base):
    """Cached pre-meeting brief, regenerated only when its source hash changes."""

    __tablename__ = "meeting_briefs"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), primary_key=True
    )
    content: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    source_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)


class AgentRoomCardModel(Base):
    """A proactive card the assistant posted into a live meeting room."""

    __tablename__ = "agent_room_cards"
    __table_args__ = (enum_check("kind", ROOM_CARD_KINDS, "kind"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("meetings.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    turn_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("recording_turns.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, server_default=func.now(), nullable=False
    )


class AgentCardDismissalModel(Base):
    """A user hiding one room card, or muting a whole kind of card for themselves."""

    __tablename__ = "agent_card_dismissals"

    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_room_cards.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    muted_kind: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
