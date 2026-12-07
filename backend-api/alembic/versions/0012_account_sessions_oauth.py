"""Add sign-in sessions, login history, OAuth accounts and richer profile fields.

Revision ID: 0012
Revises: 0011
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _created_at() -> sa.Column:
    return sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def upgrade() -> None:
    """Create the account tables; accounts created through Google have no password."""
    op.alter_column("users", "password_hash", existing_type=sa.String(255), nullable=True)
    op.add_column("users", sa.Column("phone_number", sa.String(20), nullable=True))
    op.add_column("users", sa.Column("bio", sa.String(500), nullable=True))
    op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "auth_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("family_id", sa.String(64), nullable=False, unique=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("device_name", sa.String(255)),
        sa.Column("browser", sa.String(120)),
        sa.Column("os", sa.String(120)),
        sa.Column("ip_address", sa.String(64)),
        sa.Column("user_agent", sa.String(1024)),
        sa.Column("login_method", sa.String(20), nullable=False, server_default="password"),
        _created_at(),
        sa.Column("last_active_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])

    op.create_table(
        "login_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("failure_reason", sa.String(120)),
        sa.Column("method", sa.String(20), nullable=False, server_default="password"),
        sa.Column("device_name", sa.String(255)),
        sa.Column("browser", sa.String(120)),
        sa.Column("os", sa.String(120)),
        sa.Column("ip_address", sa.String(64)),
        _created_at(),
    )
    op.create_index("idx_login_history_user_created", "login_history", ["user_id", "created_at"])

    op.create_table(
        "oauth_accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("provider_user_id", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255)),
        _created_at(),
    )
    op.create_index("ix_oauth_accounts_user_id", "oauth_accounts", ["user_id"])
    op.create_index(
        "uq_oauth_accounts_provider_user", "oauth_accounts", ["provider", "provider_user_id"], unique=True
    )


def downgrade() -> None:
    """Drop the account tables and profile columns."""
    op.drop_table("oauth_accounts")
    op.drop_table("login_history")
    op.drop_table("auth_sessions")
    for column in ("deleted_at", "last_login_at", "bio", "phone_number"):
        op.drop_column("users", column)
    op.alter_column("users", "password_hash", existing_type=sa.String(255), nullable=False)
