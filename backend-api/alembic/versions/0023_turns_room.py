"""Recording turns, turn requests, room events, chat, notes, agenda and highlights.

Revision ID: 0023
Revises: 0022
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0023"
down_revision: str | None = "0022"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)
JSONB = postgresql.JSONB()
TS = sa.DateTime(timezone=True)


def _fk(table: str, column: str, target: str, ondelete: str) -> sa.ForeignKeyConstraint:
    ref_table = target.split(".")[0]
    return sa.ForeignKeyConstraint(
        [column], [target], name=op.f(f"fk_{table}_{column}_{ref_table}"), ondelete=ondelete
    )


def upgrade() -> None:
    """Create the turn and room tables."""
    op.create_table(
        "recording_turns",
        sa.Column("id", UUID, nullable=False),
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("recorder_user_id", UUID, nullable=True),
        sa.Column("label", sa.String(120), nullable=False, server_default=""),
        sa.Column("started_at", TS, nullable=False),
        sa.Column("ended_at", TS, nullable=True),
        sa.Column("audio_offset_start", sa.Float(), nullable=False, server_default="0"),
        sa.Column("audio_offset_end", sa.Float(), nullable=True),
        sa.Column("ended_reason", sa.String(20), nullable=True),
        sa.CheckConstraint(
            "ended_reason IN ('passed', 'stopped', 'revoked', 'meeting_ended', 'timeout')",
            name=op.f("ck_recording_turns_ended_reason"),
        ),
        _fk("recording_turns", "meeting_id", "meetings.id", "CASCADE"),
        _fk("recording_turns", "recorder_user_id", "users.id", "SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_recording_turns")),
    )
    op.create_index(op.f("ix_recording_turns_meeting_id"), "recording_turns", ["meeting_id"])
    op.create_index(
        "uq_recording_turns_open", "recording_turns", ["meeting_id"],
        unique=True, postgresql_where=sa.text("ended_at IS NULL"),
    )

    op.create_table(
        "turn_requests",
        sa.Column("id", UUID, nullable=False),
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("user_id", UUID, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.Column("resolved_at", TS, nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'granted', 'declined', 'cancelled')",
            name=op.f("ck_turn_requests_status"),
        ),
        _fk("turn_requests", "meeting_id", "meetings.id", "CASCADE"),
        _fk("turn_requests", "user_id", "users.id", "CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_turn_requests")),
    )
    op.create_index(op.f("ix_turn_requests_meeting_id"), "turn_requests", ["meeting_id"])
    op.create_index(
        "uq_turn_requests_pending", "turn_requests", ["meeting_id", "user_id"],
        unique=True, postgresql_where=sa.text("status = 'pending'"),
    )

    op.create_table(
        "meeting_room_events",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("actor_id", UUID, nullable=True),
        sa.Column("payload", JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        _fk("meeting_room_events", "meeting_id", "meetings.id", "CASCADE"),
        _fk("meeting_room_events", "actor_id", "users.id", "SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_meeting_room_events")),
    )
    op.create_index(
        "ix_meeting_room_events_meeting_id_id", "meeting_room_events", ["meeting_id", "id"]
    )

    op.create_table(
        "meeting_messages",
        sa.Column("id", UUID, nullable=False),
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("author_id", UUID, nullable=True),
        sa.Column("kind", sa.String(10), nullable=False, server_default="user"),
        sa.Column("asked_by", UUID, nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("quote_segment_order", sa.Integer(), nullable=True),
        sa.Column("quote_text", sa.Text(), nullable=True),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", TS, nullable=True),
        sa.CheckConstraint("kind IN ('user', 'ai')", name=op.f("ck_meeting_messages_kind")),
        _fk("meeting_messages", "meeting_id", "meetings.id", "CASCADE"),
        _fk("meeting_messages", "author_id", "users.id", "SET NULL"),
        _fk("meeting_messages", "asked_by", "users.id", "SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_meeting_messages")),
    )
    op.create_index(op.f("ix_meeting_messages_meeting_id"), "meeting_messages", ["meeting_id"])

    op.create_table(
        "meeting_notes",
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("content", sa.Text(), nullable=False, server_default=""),
        sa.Column("version", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_by", UUID, nullable=True),
        sa.Column("updated_at", TS, server_default=sa.func.now(), nullable=False),
        _fk("meeting_notes", "meeting_id", "meetings.id", "CASCADE"),
        _fk("meeting_notes", "updated_by", "users.id", "SET NULL"),
        sa.PrimaryKeyConstraint("meeting_id", name=op.f("pk_meeting_notes")),
    )

    op.create_table(
        "agenda_items",
        sa.Column("id", UUID, nullable=False),
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("owner_user_id", UUID, nullable=True),
        sa.Column("state", sa.String(10), nullable=False, server_default="next"),
        sa.Column("source", sa.String(10), nullable=False, server_default="user"),
        sa.CheckConstraint("state IN ('next', 'now', 'done')", name=op.f("ck_agenda_items_state")),
        sa.CheckConstraint(
            "source IN ('user', 'brief', 'agent')", name=op.f("ck_agenda_items_source")
        ),
        _fk("agenda_items", "meeting_id", "meetings.id", "CASCADE"),
        _fk("agenda_items", "owner_user_id", "users.id", "SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agenda_items")),
    )
    op.create_index(op.f("ix_agenda_items_meeting_id"), "agenda_items", ["meeting_id"])

    op.create_table(
        "transcript_highlights",
        sa.Column("id", UUID, nullable=False),
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("segment_order", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("kind", sa.String(10), nullable=False, server_default="highlight"),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("author_id", UUID, nullable=True),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "kind IN ('highlight', 'comment')", name=op.f("ck_transcript_highlights_kind")
        ),
        _fk("transcript_highlights", "meeting_id", "meetings.id", "CASCADE"),
        _fk("transcript_highlights", "author_id", "users.id", "SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_transcript_highlights")),
    )
    op.create_index(
        op.f("ix_transcript_highlights_meeting_id"), "transcript_highlights", ["meeting_id"]
    )


def downgrade() -> None:
    """Drop the turn and room tables."""
    for table in (
        "transcript_highlights", "agenda_items", "meeting_notes", "meeting_messages",
        "meeting_room_events", "turn_requests", "recording_turns",
    ):
        op.drop_table(table)
