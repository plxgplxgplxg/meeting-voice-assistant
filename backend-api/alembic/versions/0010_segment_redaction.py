"""Add redacted_spans to transcript segments (masking, BR-13).

Revision ID: 0010
Revises: 0009
"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ACTION_KINDS_NEW = ("transcript_ops", "transcript_ops_batch", "action_item_ops", "summary_regenerate")
ARTIFACT_KINDS_NEW = (
    "minutes_docx", "minutes_txt", "email_draft", "srt", "vtt", "json_export", "custom_md",
)
MESSAGE_STATUS_NEW = ("ok", "error", "cancelled")


def upgrade() -> None:
    """Add the span column; existing segments have no redactions."""
    op.add_column(
        "transcript_segments",
        sa.Column("redacted_spans", postgresql.JSONB(), nullable=False, server_default="[]"),
    )


    _replace_check("agent_actions", "kind", "ck_agent_actions_kind", ACTION_KINDS_NEW)
    _replace_check("meeting_artifacts", "kind", "ck_meeting_artifacts_kind", ARTIFACT_KINDS_NEW)
    _replace_check("agent_messages", "status", "ck_agent_messages_status", MESSAGE_STATUS_NEW)


def downgrade() -> None:
    """Drop the span column (masking information is lost) and restore the old value sets."""
    _replace_check("agent_messages", "status", "ck_agent_messages_status", ("ok", "error"))
    _replace_check(
        "meeting_artifacts", "kind", "ck_meeting_artifacts_kind",
        ("minutes_docx", "email_draft", "srt", "custom_md"),
    )
    _replace_check(
        "agent_actions", "kind", "ck_agent_actions_kind",
        ("transcript_ops", "action_item_ops", "summary_regenerate"),
    )
    op.drop_column("transcript_segments", "redacted_spans")


def _replace_check(table: str, column: str, name: str, values: tuple[str, ...]) -> None:
    quoted = ", ".join(f"'{value}'" for value in values)
    op.drop_constraint(op.f(name), table, type_="check")
    op.create_check_constraint(op.f(name), table, f"{column} IN ({quoted})")
