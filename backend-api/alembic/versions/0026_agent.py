"""Assistant scopes for live rooms and meeting sets, recipes, briefs and room cards.

Revision ID: 0026
Revises: 0025
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0026"
down_revision: str | None = "0025"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)
JSONB = postgresql.JSONB()
TS = sa.DateTime(timezone=True)

OLD_KINDS = ("transcript_ops", "transcript_ops_batch", "action_item_ops", "summary_regenerate")
NEW_KINDS = OLD_KINDS + (
    "task_create", "task_send", "email_follow_up", "email_remind", "meeting_create",
    "tags_set", "agenda_set",
)
OLD_SCOPE = "(scope = 'meeting' AND meeting_id IS NOT NULL) OR (scope = 'workspace' AND meeting_id IS NULL)"
NEW_SCOPE = (
    "(scope IN ('meeting', 'live_meeting') AND meeting_id IS NOT NULL)"
    " OR (scope = 'workspace' AND meeting_id IS NULL)"
    " OR (scope = 'meeting_set' AND meeting_ids IS NOT NULL)"
)


def _in(column: str, values: Sequence[str]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def _replace_check(table: str, name: str, condition: str) -> None:
    op.drop_constraint(op.f(name), table, type_="check")
    op.create_check_constraint(op.f(name), table, condition)


def upgrade() -> None:
    """Widen conversation scopes and action kinds and create the assistant tables."""
    op.add_column("agent_conversations", sa.Column("meeting_ids", JSONB, nullable=True))
    op.drop_constraint(
        op.f("ck_agent_conversations_scope_meeting"), "agent_conversations", type_="check"
    )
    _replace_check(
        "agent_conversations", "ck_agent_conversations_scope",
        _in("scope", ("meeting", "workspace", "live_meeting", "meeting_set")),
    )
    op.create_check_constraint(
        op.f("ck_agent_conversations_scope_meeting"), "agent_conversations", NEW_SCOPE
    )
    _replace_check("agent_actions", "ck_agent_actions_kind", _in("kind", NEW_KINDS))
    op.alter_column("agent_actions", "meeting_id", nullable=True)

    op.create_table(
        "agent_recipes",
        sa.Column("id", UUID, nullable=False),
        sa.Column("key", sa.String(40), nullable=True),
        sa.Column("owner_id", UUID, nullable=True),
        sa.Column("project_id", UUID, nullable=True),
        sa.Column("group_name", sa.String(10), nullable=False),
        sa.Column("scope", sa.String(10), nullable=False),
        sa.Column("label_vi", sa.String(120), nullable=False),
        sa.Column("label_en", sa.String(120), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("output_format", sa.String(40), nullable=True),
        sa.Column("shared", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            _in("group_name", ("before", "during", "after", "across")),
            name=op.f("ck_agent_recipes_group_name"),
        ),
        sa.CheckConstraint(
            _in("scope", ("live", "one", "many")), name=op.f("ck_agent_recipes_scope")
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"], name=op.f("fk_agent_recipes_owner_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agent_recipes")),
        sa.UniqueConstraint("key", name=op.f("uq_agent_recipes_key")),
    )

    op.create_table(
        "meeting_briefs",
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("content", JSONB, nullable=False, server_default="{}"),
        sa.Column("source_hash", sa.String(64), nullable=False),
        sa.Column("generated_at", TS, nullable=False),
        sa.ForeignKeyConstraint(
            ["meeting_id"], ["meetings.id"],
            name=op.f("fk_meeting_briefs_meeting_id_meetings"), ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("meeting_id", name=op.f("pk_meeting_briefs")),
    )

    op.create_table(
        "agent_room_cards",
        sa.Column("id", UUID, nullable=False),
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("payload", JSONB, nullable=False, server_default="{}"),
        sa.Column("turn_id", UUID, nullable=True),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            _in("kind", ("turn_recap", "memory", "open_questions")),
            name=op.f("ck_agent_room_cards_kind"),
        ),
        sa.ForeignKeyConstraint(
            ["meeting_id"], ["meetings.id"],
            name=op.f("fk_agent_room_cards_meeting_id_meetings"), ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["turn_id"], ["recording_turns.id"],
            name=op.f("fk_agent_room_cards_turn_id_recording_turns"), ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agent_room_cards")),
    )
    op.create_index(op.f("ix_agent_room_cards_meeting_id"), "agent_room_cards", ["meeting_id"])

    op.create_table(
        "agent_card_dismissals",
        sa.Column("card_id", UUID, nullable=False),
        sa.Column("user_id", UUID, nullable=False),
        sa.Column("muted_kind", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(
            ["card_id"], ["agent_room_cards.id"],
            name=op.f("fk_agent_card_dismissals_card_id_agent_room_cards"), ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"],
            name=op.f("fk_agent_card_dismissals_user_id_users"), ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("card_id", "user_id", name=op.f("pk_agent_card_dismissals")),
    )


def downgrade() -> None:
    """Remove the assistant tables and restore the narrower scopes and kinds."""
    op.drop_table("agent_card_dismissals")
    op.drop_table("agent_room_cards")
    op.drop_table("meeting_briefs")
    op.drop_table("agent_recipes")
    op.execute("DELETE FROM agent_actions WHERE meeting_id IS NULL")
    op.alter_column("agent_actions", "meeting_id", nullable=False)
    op.execute(
        "DELETE FROM agent_actions WHERE kind NOT IN "
        f"({', '.join(repr(v) for v in OLD_KINDS)})"
    )
    _replace_check("agent_actions", "ck_agent_actions_kind", _in("kind", OLD_KINDS))
    op.execute("DELETE FROM agent_conversations WHERE scope IN ('live_meeting', 'meeting_set')")
    op.drop_constraint(
        op.f("ck_agent_conversations_scope_meeting"), "agent_conversations", type_="check"
    )
    _replace_check(
        "agent_conversations", "ck_agent_conversations_scope", _in("scope", ("meeting", "workspace"))
    )
    op.create_check_constraint(
        op.f("ck_agent_conversations_scope_meeting"), "agent_conversations", OLD_SCOPE
    )
    op.drop_column("agent_conversations", "meeting_ids")
