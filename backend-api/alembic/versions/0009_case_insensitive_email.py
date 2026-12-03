"""Enforce case-insensitive email uniqueness without merging existing accounts.

Revision ID: 0009
Revises: 0008
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create a unique index; existing case-colliding accounts require reconciliation."""
    connection = op.get_bind()
    duplicate = connection.execute(sa.text(
        "SELECT 1 FROM users GROUP BY lower(email) HAVING count(*) > 1 LIMIT 1"
    )).first()
    if duplicate:
        raise RuntimeError(
            "Cannot enforce email uniqueness: reconcile case-insensitive duplicate accounts first."
        )
    op.create_index("uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True)


def downgrade() -> None:
    """Remove the case-insensitive uniqueness index."""
    op.drop_index("uq_users_email_lower", table_name="users")
