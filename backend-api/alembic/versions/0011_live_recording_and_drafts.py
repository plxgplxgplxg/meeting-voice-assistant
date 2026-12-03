"""Live recording sessions, draft transcript segments and the recording meeting status.

Revision ID: 0011
Revises: 0010
"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MEETING_STATUS_NEW = (
    "draft", "recording", "uploaded", "transcribing", "summarizing", "indexing", "ready", "failed",
)
MEETING_STATUS_OLD = MEETING_STATUS_NEW[:1] + MEETING_STATUS_NEW[2:]
JOB_KINDS_NEW = ("transcribe", "summarize", "index", "agent_artifact", "draft_transcribe")
JOB_KINDS_OLD = JOB_KINDS_NEW[:-1]
LIVE_STATUSES = ("active", "interrupted", "finalized", "abandoned")


def _replace_check(table: str, column: str, name: str, values: tuple[str, ...]) -> None:
    quoted = ", ".join(f"'{value}'" for value in values)
    op.drop_constraint(op.f(name), table, type_="check")
    op.create_check_constraint(op.f(name), table, f"{column} IN ({quoted})")


def upgrade() -> None:
    """Create the live tables and widen the status and job kind value sets."""
    _replace_check("meetings", "status", "ck_meetings_status", MEETING_STATUS_NEW)
    _replace_check("processing_jobs", "kind", "ck_processing_jobs_kind", JOB_KINDS_NEW)
    op.create_table(
        "live_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("last_seq", sa.Integer(), nullable=False),
        sa.Column("parts_count", sa.Integer(), nullable=False),
        sa.Column("audio_seconds", sa.Float(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN (" + ", ".join(f"'{v}'" for v in LIVE_STATUSES) + ")",
            name=op.f("ck_live_sessions_status"),
        ),
        sa.ForeignKeyConstraint(["meeting_id"], ["meetings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("meeting_id"),
    )
    op.create_index(op.f("ix_live_sessions_user_id"), "live_sessions", ["user_id"])
    op.create_table(
        "draft_segments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sequence_order", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Float(), nullable=False),
        sa.Column("end_time", sa.Float(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["meeting_id"], ["meetings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("meeting_id", "sequence_order"),
    )
    op.create_index(op.f("ix_draft_segments_meeting_id"), "draft_segments", ["meeting_id"])


def downgrade() -> None:
    """Drop the live tables; meetings still recording are moved back to draft first."""
    op.drop_index(op.f("ix_draft_segments_meeting_id"), table_name="draft_segments")
    op.drop_table("draft_segments")
    op.drop_index(op.f("ix_live_sessions_user_id"), table_name="live_sessions")
    op.drop_table("live_sessions")
    op.execute("UPDATE meetings SET status = 'draft' WHERE status = 'recording'")
    op.execute("DELETE FROM processing_jobs WHERE kind = 'draft_transcribe'")
    _replace_check("processing_jobs", "kind", "ck_processing_jobs_kind", JOB_KINDS_OLD)
    _replace_check("meetings", "status", "ck_meetings_status", MEETING_STATUS_OLD)
