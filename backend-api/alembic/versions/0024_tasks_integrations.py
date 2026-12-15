"""Action item ownership and review, delivery links, integrations and email ledger.

Revision ID: 0024
Revises: 0023
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0024"
down_revision: str | None = "0023"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)
JSONB = postgresql.JSONB()
TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    """Extend action items and summaries and create the delivery tables."""
    op.add_column("action_items", sa.Column("assignee_user_id", UUID, nullable=True))
    op.add_column("action_items", sa.Column("assignee_email", sa.String(255), nullable=True))
    op.add_column("action_items", sa.Column("created_by", UUID, nullable=True))
    op.add_column(
        "action_items",
        sa.Column("review_state", sa.String(12), nullable=False, server_default="approved"),
    )
    op.add_column("action_items", sa.Column("source_segment_order", sa.Integer(), nullable=True))
    op.add_column(
        "action_items", sa.Column("updated_at", TS, server_default=sa.func.now(), nullable=False)
    )
    op.create_foreign_key(
        op.f("fk_action_items_assignee_user_id_users"),
        "action_items", "users", ["assignee_user_id"], ["id"], ondelete="SET NULL",
    )
    op.create_foreign_key(
        op.f("fk_action_items_created_by_users"),
        "action_items", "users", ["created_by"], ["id"], ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_action_items_assignee_user_id"), "action_items", ["assignee_user_id"]
    )
    op.create_check_constraint(
        op.f("ck_action_items_review_state"), "action_items",
        "review_state IN ('suggested', 'approved', 'dismissed')",
    )
    op.execute("UPDATE action_items SET review_state = 'suggested' WHERE source = 'ai'")

    for name in ("decisions", "chapters", "suggested_tags"):
        op.add_column(
            "meeting_summaries", sa.Column(name, JSONB, nullable=False, server_default="[]")
        )

    op.create_table(
        "external_task_links",
        sa.Column("id", UUID, nullable=False),
        sa.Column("action_item_id", UUID, nullable=False),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("external_id", sa.String(255), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("payload_hash", sa.String(64), nullable=True),
        sa.Column("synced_at", TS, nullable=True),
        sa.Column("owner_user_id", UUID, nullable=True),
        sa.Column("last_assignee_email", sa.String(255), nullable=True),
        sa.CheckConstraint(
            "provider IN ('email', 'gcal', 'jira')", name=op.f("ck_external_task_links_provider")
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'sent', 'failed', 'cancelled')",
            name=op.f("ck_external_task_links_status"),
        ),
        sa.ForeignKeyConstraint(
            ["action_item_id"], ["action_items.id"],
            name=op.f("fk_external_task_links_action_item_id_action_items"), ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"], ["users.id"],
            name=op.f("fk_external_task_links_owner_user_id_users"), ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_external_task_links")),
        sa.UniqueConstraint(
            "action_item_id", "provider", name="uq_external_task_links_item_provider"
        ),
    )
    op.create_index(
        op.f("ix_external_task_links_action_item_id"), "external_task_links", ["action_item_id"]
    )

    op.create_table(
        "integration_accounts",
        sa.Column("id", UUID, nullable=False),
        sa.Column("user_id", UUID, nullable=False),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("account_email", sa.String(255), nullable=True),
        sa.Column("access_token_enc", sa.Text(), nullable=True),
        sa.Column("refresh_token_enc", sa.Text(), nullable=True),
        sa.Column("scopes", sa.Text(), nullable=True),
        sa.Column("expires_at", TS, nullable=True),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "provider IN ('google_calendar', 'jira')", name=op.f("ck_integration_accounts_provider")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"],
            name=op.f("fk_integration_accounts_user_id_users"), ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_integration_accounts")),
        sa.UniqueConstraint("user_id", "provider", name="uq_integration_accounts_user_provider"),
    )

    op.create_table(
        "email_deliveries",
        sa.Column("id", UUID, nullable=False),
        sa.Column("idempotency_key", sa.String(255), nullable=False),
        sa.Column("to_email", sa.String(255), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("meeting_id", UUID, nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("sent_at", TS, nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "kind IN ('invite', 'task', 'recap', 'follow_up', 'remind', 'weekly', 'cancel')",
            name=op.f("ck_email_deliveries_kind"),
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'sent', 'failed')", name=op.f("ck_email_deliveries_status")
        ),
        sa.ForeignKeyConstraint(
            ["meeting_id"], ["meetings.id"],
            name=op.f("fk_email_deliveries_meeting_id_meetings"), ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_email_deliveries")),
        sa.UniqueConstraint("idempotency_key", name=op.f("uq_email_deliveries_idempotency_key")),
    )
    op.create_index(op.f("ix_email_deliveries_meeting_id"), "email_deliveries", ["meeting_id"])


def downgrade() -> None:
    """Drop the delivery tables and the added columns."""
    op.drop_table("email_deliveries")
    op.drop_table("integration_accounts")
    op.drop_table("external_task_links")
    for name in ("suggested_tags", "chapters", "decisions"):
        op.drop_column("meeting_summaries", name)
    op.drop_constraint(op.f("ck_action_items_review_state"), "action_items", type_="check")
    op.drop_index(op.f("ix_action_items_assignee_user_id"), table_name="action_items")
    op.drop_constraint(op.f("fk_action_items_created_by_users"), "action_items", type_="foreignkey")
    op.drop_constraint(
        op.f("fk_action_items_assignee_user_id_users"), "action_items", type_="foreignkey"
    )
    for name in (
        "updated_at", "source_segment_order", "review_state", "created_by",
        "assignee_email", "assignee_user_id",
    ):
        op.drop_column("action_items", name)
