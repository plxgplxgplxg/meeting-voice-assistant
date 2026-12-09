"""Many assistant conversations per meeting, workspace scope, titles, soft delete and answer cards.

Revision ID: 0017
Revises: 0016
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UNIQUE_NAME = "uq_agent_conversations_meeting_id_user_id"
SCOPE_CHECK = "(scope = 'meeting' AND meeting_id IS NOT NULL) OR (scope = 'workspace' AND meeting_id IS NULL)"


def upgrade() -> None:
    """Drop the one-conversation-per-meeting rule and add scope, project, title and soft delete."""
    op.drop_constraint(UNIQUE_NAME, "agent_conversations", type_="unique")
    op.add_column(
        "agent_conversations",
        sa.Column("scope", sa.String(20), nullable=False, server_default="meeting"),
    )
    op.add_column("agent_conversations", sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("agent_conversations", sa.Column("title", sa.String(120), nullable=True))
    op.add_column("agent_conversations", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
    op.alter_column("agent_conversations", "meeting_id", nullable=True)
    op.create_foreign_key(
        op.f("fk_agent_conversations_project_id_projects"),
        "agent_conversations", "projects", ["project_id"], ["id"], ondelete="SET NULL",
    )
    op.create_check_constraint(
        op.f("ck_agent_conversations_scope"), "agent_conversations", "scope IN ('meeting', 'workspace')"
    )
    op.create_check_constraint(op.f("ck_agent_conversations_scope_meeting"), "agent_conversations", SCOPE_CHECK)
    op.create_index(
        "ix_agent_conversations_user_meeting", "agent_conversations", ["user_id", "meeting_id"]
    )
    op.add_column(
        "agent_messages",
        sa.Column("blocks", postgresql.JSONB(), nullable=False, server_default="[]"),
    )
    op.execute(
        """
        UPDATE agent_conversations c
        SET title = left(m.content, 60)
        FROM (
            SELECT DISTINCT ON (conversation_id) conversation_id, content
            FROM agent_messages WHERE role = 'user' ORDER BY conversation_id, created_at
        ) m
        WHERE m.conversation_id = c.id
        """
    )


def downgrade() -> None:
    """Restore one conversation per (meeting, user); extra conversations and workspace threads are removed."""
    op.drop_column("agent_messages", "blocks")
    op.execute("DELETE FROM agent_conversations WHERE scope = 'workspace'")
    op.execute(
        """
        DELETE FROM agent_conversations c USING agent_conversations newer
        WHERE c.meeting_id = newer.meeting_id AND c.user_id IS NOT DISTINCT FROM newer.user_id
          AND (c.created_at, c.id) < (newer.created_at, newer.id)
        """
    )
    op.drop_index("ix_agent_conversations_user_meeting", table_name="agent_conversations")
    op.drop_constraint(op.f("ck_agent_conversations_scope_meeting"), "agent_conversations", type_="check")
    op.drop_constraint(op.f("ck_agent_conversations_scope"), "agent_conversations", type_="check")
    op.drop_constraint(op.f("fk_agent_conversations_project_id_projects"), "agent_conversations", type_="foreignkey")
    op.alter_column("agent_conversations", "meeting_id", nullable=False)
    op.drop_column("agent_conversations", "deleted_at")
    op.drop_column("agent_conversations", "title")
    op.drop_column("agent_conversations", "project_id")
    op.drop_column("agent_conversations", "scope")
    op.create_unique_constraint(UNIQUE_NAME, "agent_conversations", ["meeting_id", "user_id"])
