"""Meeting digests (summary-level index) and summary topics and category.

Revision ID: 0019
Revises: 0018
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the digest table and the summary columns it is filled from."""
    op.add_column(
        "meeting_summaries", sa.Column("topics", postgresql.JSONB(), nullable=False, server_default="[]")
    )
    op.add_column(
        "meeting_summaries", sa.Column("category", sa.String(40), nullable=False, server_default="other")
    )
    op.create_table(
        "meeting_digests",
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transcript_revision", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duration_seconds", sa.Float(), nullable=False, server_default="0"),
        sa.Column("speakers", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("executive_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("key_points", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("topics", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("category", sa.String(40), nullable=False, server_default="other"),
        sa.Column("embedding", postgresql.JSONB(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["meeting_id"], ["meetings.id"], name=op.f("fk_meeting_digests_meeting_id_meetings"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("meeting_id", name=op.f("pk_meeting_digests")),
    )
    op.create_index(op.f("ix_meeting_digests_category"), "meeting_digests", ["category"])


def downgrade() -> None:
    """Drop the digest table and summary columns."""
    op.drop_index(op.f("ix_meeting_digests_category"), table_name="meeting_digests")
    op.drop_table("meeting_digests")
    op.drop_column("meeting_summaries", "category")
    op.drop_column("meeting_summaries", "topics")
