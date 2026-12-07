"""Record when a meeting was moved to the trash.

Revision ID: 0015
Revises: 0014
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add ``deleted_at`` and show earlier user deletions in the trash.

    Discarded empty live recordings were also marked deleted but never reached the user, so only
    meetings that hold audio or a transcript get a trash date.
    """
    op.add_column("meetings", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        """
        UPDATE meetings SET deleted_at = updated_at
        WHERE is_deleted AND (
            EXISTS (SELECT 1 FROM audio_files a WHERE a.meeting_id = meetings.id)
            OR EXISTS (SELECT 1 FROM transcript_segments s WHERE s.meeting_id = meetings.id)
        )
        """
    )
    op.create_index("ix_meetings_deleted_at", "meetings", ["deleted_at"])


def downgrade() -> None:
    """Drop ``deleted_at``."""
    op.drop_index("ix_meetings_deleted_at", table_name="meetings")
    op.drop_column("meetings", "deleted_at")
