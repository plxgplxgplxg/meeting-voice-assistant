"""per-permission hashed share links

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-18 17:00:00.000000
"""
import hashlib
import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0007'
down_revision: str | None = '0006'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    share_links = op.create_table('meeting_share_links',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('meeting_id', sa.UUID(), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('permission', sa.String(length=20), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("permission IN ('viewer', 'editor')", name=op.f('ck_meeting_share_links_permission')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_meeting_share_links_created_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['meeting_id'], ['meetings.id'], name=op.f('fk_meeting_share_links_meeting_id_meetings'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_meeting_share_links'))
    )
    op.create_index(op.f('ix_meeting_share_links_meeting_id'), 'meeting_share_links', ['meeting_id'], unique=False)
    op.create_index(op.f('ix_meeting_share_links_token_hash'), 'meeting_share_links', ['token_hash'], unique=True)

    # Existing plain tokens keep working: each becomes one link under its current permission.
    connection = op.get_bind()
    existing = connection.execute(
        sa.text(
            "SELECT id, created_by, share_token, share_permission FROM meetings "
            "WHERE share_token IS NOT NULL"
        )
    ).fetchall()
    if existing:
        op.bulk_insert(
            share_links,
            [
                {
                    'id': uuid.uuid4(),
                    'meeting_id': row.id,
                    'token_hash': hashlib.sha256(row.share_token.encode('utf-8')).hexdigest(),
                    'permission': row.share_permission,
                    'created_by': row.created_by,
                }
                for row in existing
            ],
        )

    op.drop_index(op.f('ix_meetings_share_token'), table_name='meetings')
    op.drop_constraint(op.f('ck_meetings_share_permission'), 'meetings', type_='check')
    op.drop_column('meetings', 'share_token')
    op.drop_column('meetings', 'share_permission')


def downgrade() -> None:
    op.add_column('meetings', sa.Column('share_permission', sa.String(length=20), server_default='viewer', nullable=False))
    op.add_column('meetings', sa.Column('share_token', sa.String(length=64), nullable=True))
    op.alter_column('meetings', 'share_permission', server_default=None)
    op.create_check_constraint(op.f('ck_meetings_share_permission'), 'meetings', "share_permission IN ('viewer', 'editor')")
    op.create_index(op.f('ix_meetings_share_token'), 'meetings', ['share_token'], unique=True)
    op.drop_index(op.f('ix_meeting_share_links_token_hash'), table_name='meeting_share_links')
    op.drop_index(op.f('ix_meeting_share_links_meeting_id'), table_name='meeting_share_links')
    op.drop_table('meeting_share_links')
