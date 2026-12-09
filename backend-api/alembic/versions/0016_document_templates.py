"""Document templates: artifact origin, template id and content fingerprint, paid-plan feature flag.

Revision ID: 0016
Revises: 0015
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

KINDS_OLD = ("minutes_docx", "minutes_txt", "email_draft", "srt", "vtt", "json_export", "custom_md")
KINDS_NEW = (*KINDS_OLD, "transcript_docx", "action_items_xlsx", "notes_md")


def _replace_check(table: str, name: str, expression: str) -> None:
    op.drop_constraint(op.f(name), table, type_="check")
    op.create_check_constraint(op.f(name), table, expression)


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def upgrade() -> None:
    """Add template columns, widen the kind check and enable templates on paid plans."""
    op.add_column(
        "meeting_artifacts", sa.Column("origin", sa.String(20), nullable=False, server_default="agent")
    )
    op.add_column("meeting_artifacts", sa.Column("template_id", sa.String(40), nullable=True))
    op.add_column("meeting_artifacts", sa.Column("source_hash", sa.String(64), nullable=True))
    op.create_check_constraint(
        op.f("ck_meeting_artifacts_origin"), "meeting_artifacts", _in("origin", ("agent", "template"))
    )
    _replace_check("meeting_artifacts", "ck_meeting_artifacts_kind", _in("kind", KINDS_NEW))
    op.execute(
        """
        UPDATE plan_configs
        SET features = jsonb_set(features, '{document_templates}', to_jsonb(slug <> 'free'), true)
        WHERE features -> 'document_templates' IS NULL
        """
    )


def downgrade() -> None:
    """Remove template columns; template-only kinds are deleted first."""
    op.execute("DELETE FROM meeting_artifacts WHERE kind NOT IN " + str(KINDS_OLD))
    _replace_check("meeting_artifacts", "ck_meeting_artifacts_kind", _in("kind", KINDS_OLD))
    op.drop_constraint(op.f("ck_meeting_artifacts_origin"), "meeting_artifacts", type_="check")
    op.drop_column("meeting_artifacts", "source_hash")
    op.drop_column("meeting_artifacts", "template_id")
    op.drop_column("meeting_artifacts", "origin")
