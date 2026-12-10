"""Preserve a chat's project scope and record the sources visible when it answered.

Revision ID: 0021
Revises: 0020
"""

import sqlalchemy as sa

from alembic import op

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels = None
depends_on = None

PROJECT_FK = "fk_agent_conversations_project_id_projects"


def upgrade() -> None:
    """Keep the project ID after purge and add a visibility stamp to scoped answers."""
    op.drop_constraint(op.f(PROJECT_FK), "agent_conversations", type_="foreignkey")
    op.add_column("agent_messages", sa.Column("project_scope_stamp", sa.String(64), nullable=True))


def downgrade() -> None:
    """Restore the foreign key and hide chats that can no longer reference their project."""
    op.execute(
        """
        UPDATE agent_conversations c SET project_id = NULL, deleted_at = COALESCE(c.deleted_at, now())
        WHERE c.project_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM projects p WHERE p.id = c.project_id)
        """
    )
    op.create_foreign_key(
        op.f(PROJECT_FK), "agent_conversations", "projects", ["project_id"], ["id"], ondelete="SET NULL"
    )
    op.drop_column("agent_messages", "project_scope_stamp")
