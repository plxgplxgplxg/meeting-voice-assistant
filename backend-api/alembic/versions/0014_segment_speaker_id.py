"""Give transcript segments a stable speaker identity separate from the display name.

Revision ID: 0014
Revises: 0013
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add ``speaker_id`` and start every existing speaker with its current label as identity."""
    op.add_column("transcript_segments", sa.Column("speaker_id", sa.String(100), nullable=True))
    op.execute("UPDATE transcript_segments SET speaker_id = speaker_label")
    op.alter_column("transcript_segments", "speaker_id", nullable=False)


def downgrade() -> None:
    """Drop ``speaker_id``."""
    op.drop_column("transcript_segments", "speaker_id")
