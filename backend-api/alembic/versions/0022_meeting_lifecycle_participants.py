"""Meeting lifecycle fields, participants and one-project-per-meeting.

Revision ID: 0022
Revises: 0021
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0022"
down_revision: str | None = "0021"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)
TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    """Add lifecycle columns, the participants table and the unique project link."""
    op.add_column("meetings", sa.Column("host_id", UUID, nullable=True))
    for name in ("scheduled_start", "scheduled_end", "started_at", "ended_at", "cancelled_at"):
        op.add_column("meetings", sa.Column(name, TS, nullable=True))
    op.add_column("meetings", sa.Column("location", sa.String(255), nullable=True))
    op.add_column("meetings", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("meetings", sa.Column("join_code", sa.String(8), nullable=True))
    op.add_column(
        "meetings", sa.Column("lobby_enabled", sa.Boolean(), nullable=False, server_default=sa.true())
    )
    op.add_column(
        "meetings", sa.Column("ai_enabled", sa.Boolean(), nullable=False, server_default=sa.true())
    )
    op.add_column("meetings", sa.Column("follows_meeting_id", UUID, nullable=True))
    op.add_column("meetings", sa.Column("gcal_event_id", sa.String(255), nullable=True))
    op.add_column("meetings", sa.Column("series_id", UUID, nullable=True))
    op.create_foreign_key(
        op.f("fk_meetings_host_id_users"), "meetings", "users", ["host_id"], ["id"], ondelete="SET NULL"
    )
    op.create_foreign_key(
        op.f("fk_meetings_follows_meeting_id_meetings"),
        "meetings", "meetings", ["follows_meeting_id"], ["id"], ondelete="SET NULL",
    )
    op.create_index(op.f("ix_meetings_host_id"), "meetings", ["host_id"])
    op.create_index(op.f("ix_meetings_scheduled_start"), "meetings", ["scheduled_start"])
    op.create_index(op.f("ix_meetings_series_id"), "meetings", ["series_id"])
    op.create_unique_constraint(op.f("uq_meetings_join_code"), "meetings", ["join_code"])
    op.execute("UPDATE meetings SET host_id = created_by WHERE host_id IS NULL")
    op.execute(
        "UPDATE meetings SET started_at = created_at "
        "WHERE started_at IS NULL AND status NOT IN ('draft')"
    )

    op.create_table(
        "meeting_participants",
        sa.Column("id", UUID, nullable=False),
        sa.Column("meeting_id", UUID, nullable=False),
        sa.Column("user_id", UUID, nullable=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(150), nullable=False, server_default=""),
        sa.Column("role", sa.String(20), nullable=False, server_default="member"),
        sa.Column("status", sa.String(20), nullable=False, server_default="invited"),
        sa.Column("invited_by", UUID, nullable=True),
        sa.Column("consent_at", TS, nullable=True),
        sa.Column("joined_at", TS, nullable=True),
        sa.Column("last_seen_at", TS, nullable=True),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("role IN ('host', 'member', 'viewer')", name=op.f("ck_meeting_participants_role")),
        sa.CheckConstraint(
            "status IN ('invited', 'requested', 'joined', 'left', 'declined')",
            name=op.f("ck_meeting_participants_status"),
        ),
        sa.ForeignKeyConstraint(
            ["meeting_id"], ["meetings.id"],
            name=op.f("fk_meeting_participants_meeting_id_meetings"), ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"],
            name=op.f("fk_meeting_participants_user_id_users"), ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["invited_by"], ["users.id"],
            name=op.f("fk_meeting_participants_invited_by_users"), ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_meeting_participants")),
        sa.UniqueConstraint("meeting_id", "user_id", name="uq_meeting_participants_user"),
        sa.UniqueConstraint("meeting_id", "email", name="uq_meeting_participants_email"),
    )
    op.create_index(
        op.f("ix_meeting_participants_meeting_id"), "meeting_participants", ["meeting_id"]
    )
    op.create_index(
        "ix_meeting_participants_user_status", "meeting_participants", ["user_id", "status"]
    )
    op.execute(
        """
        INSERT INTO meeting_participants
            (id, meeting_id, user_id, email, display_name, role, status, joined_at, created_at)
        SELECT gen_random_uuid(), m.id, u.id, lower(u.email), COALESCE(u.full_name, ''),
               'host', 'joined', m.created_at, m.created_at
        FROM meetings m JOIN users u ON u.id = m.created_by
        ON CONFLICT DO NOTHING
        """
    )

    op.execute(
        """
        DELETE FROM project_meetings pm USING project_meetings other
        WHERE pm.meeting_id = other.meeting_id AND pm.id <> other.id
          AND (pm.added_at > other.added_at OR (pm.added_at = other.added_at AND pm.id > other.id))
        """
    )
    op.create_unique_constraint(
        op.f("uq_project_meetings_meeting_id"), "project_meetings", ["meeting_id"]
    )


def downgrade() -> None:
    """Drop the lifecycle columns and the participants table."""
    op.drop_constraint(op.f("uq_project_meetings_meeting_id"), "project_meetings", type_="unique")
    op.drop_table("meeting_participants")
    op.drop_constraint(op.f("uq_meetings_join_code"), "meetings", type_="unique")
    op.drop_index(op.f("ix_meetings_series_id"), table_name="meetings")
    op.drop_index(op.f("ix_meetings_scheduled_start"), table_name="meetings")
    op.drop_index(op.f("ix_meetings_host_id"), table_name="meetings")
    op.drop_constraint(op.f("fk_meetings_follows_meeting_id_meetings"), "meetings", type_="foreignkey")
    op.drop_constraint(op.f("fk_meetings_host_id_users"), "meetings", type_="foreignkey")
    for name in (
        "series_id", "gcal_event_id", "follows_meeting_id", "ai_enabled", "lobby_enabled",
        "join_code", "description", "location", "cancelled_at", "ended_at", "started_at",
        "scheduled_end", "scheduled_start", "host_id",
    ):
        op.drop_column("meetings", name)
