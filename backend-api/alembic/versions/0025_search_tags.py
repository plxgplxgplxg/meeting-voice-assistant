"""Accent-insensitive trigram search indexes, tags and meeting tags.

Revision ID: 0025
Revises: 0024
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0025"
down_revision: str | None = "0024"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)

# unaccent() is only STABLE; wrapping it with an explicit dictionary in an IMMUTABLE SQL
# function is the documented way to allow it inside an index expression.
F_FOLD = """
CREATE OR REPLACE FUNCTION f_fold(text) RETURNS text
LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT AS
$$ SELECT lower(public.unaccent('public.unaccent', replace(replace($1, 'đ', 'd'), 'Đ', 'D'))) $$
"""

INDEXES = (
    ("ix_meetings_title_fold_trgm", "meetings", "title"),
    ("ix_transcript_chunks_text_fold_trgm", "transcript_chunks", "text"),
    ("ix_action_items_description_fold_trgm", "action_items", "description"),
)


def upgrade() -> None:
    """Install extensions and the fold function (PostgreSQL only), then create tag tables."""
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")
    op.execute(F_FOLD)
    for name, table, column in INDEXES:
        op.execute(
            f"CREATE INDEX IF NOT EXISTS {name} ON {table} "
            f"USING gin (f_fold({column}) gin_trgm_ops)"
        )

    op.create_table(
        "tags",
        sa.Column("id", UUID, nullable=False),
        sa.Column("owner_scope", sa.String(10), nullable=False, server_default="workspace"),
        sa.Column("project_id", UUID, nullable=True),
        sa.Column("created_by", UUID, nullable=True),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("label", sa.String(80), nullable=False),
        sa.Column("color", sa.String(20), nullable=True),
        sa.CheckConstraint(
            "owner_scope IN ('workspace', 'project')", name=op.f("ck_tags_owner_scope")
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], name=op.f("fk_tags_project_id_projects"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name=op.f("fk_tags_created_by_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tags")),
        sa.UniqueConstraint("project_id", "name", name="uq_tags_project_name"),
    )
    op.create_index(op.f("ix_tags_created_by"), "tags", ["created_by"])
    op.create_index(
        "uq_tags_workspace_name", "tags", ["created_by", "name"],
        unique=True, postgresql_where=sa.text("project_id IS NULL"),
    )
    op.create_table(
        "meeting_tags",
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("tag_id", UUID, nullable=False),
        sa.Column("source", sa.String(10), nullable=False, server_default="user"),
        sa.CheckConstraint("source IN ('user', 'ai')", name=op.f("ck_meeting_tags_source")),
        sa.ForeignKeyConstraint(
            ["meeting_id"], ["meetings.id"],
            name=op.f("fk_meeting_tags_meeting_id_meetings"), ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tag_id"], ["tags.id"], name=op.f("fk_meeting_tags_tag_id_tags"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("meeting_id", "tag_id", name=op.f("pk_meeting_tags")),
    )
    op.create_index(op.f("ix_meeting_tags_tag_id"), "meeting_tags", ["tag_id"])


def downgrade() -> None:
    """Drop tag tables and search indexes (extensions are left installed)."""
    op.drop_table("meeting_tags")
    op.drop_table("tags")
    for name, _, _ in INDEXES:
        op.execute(f"DROP INDEX IF EXISTS {name}")
    op.execute("DROP FUNCTION IF EXISTS f_fold(text)")
