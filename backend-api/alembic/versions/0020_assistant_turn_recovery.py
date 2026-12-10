"""Track assistant turn attempts and persisted outcomes.

Revision ID: 0020
Revises: 0019
"""

import sqlalchemy as sa

from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add recovery metadata to the user message of a tracked turn."""
    op.add_column("agent_messages", sa.Column("turn_attempt", sa.Uuid(), nullable=True))
    op.add_column("agent_messages", sa.Column("turn_started", sa.DateTime(timezone=True), nullable=True))
    for name in ("turn_complete", "turn_wrote"):
        op.add_column(
            "agent_messages", sa.Column(name, sa.Boolean(), server_default=sa.false(), nullable=False)
        )


def downgrade() -> None:
    """Remove recovery metadata while preserving the messages."""
    for name in ("turn_wrote", "turn_complete", "turn_started", "turn_attempt"):
        op.drop_column("agent_messages", name)
