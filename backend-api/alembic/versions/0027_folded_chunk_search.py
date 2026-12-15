"""Store folded transcript chunk text for lexical retrieval."""

import sqlalchemy as sa

from alembic import op

revision = "0027"
down_revision = "0026"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Build trigram and full-text indexes over folded transcript chunks."""
    op.add_column(
        "transcript_chunks",
        sa.Column("folded_text", sa.Text, sa.Computed("f_fold(text)", persisted=True), nullable=False),
    )
    op.execute("DROP INDEX ix_transcript_chunks_text_fold_trgm")
    op.execute(
        "CREATE INDEX ix_transcript_chunks_folded_trgm ON transcript_chunks "
        "USING gin (folded_text gin_trgm_ops)"
    )
    op.execute(
        "CREATE INDEX ix_transcript_chunks_folded_fts ON transcript_chunks "
        "USING gin (to_tsvector('simple', folded_text))"
    )


def downgrade() -> None:
    """Restore the expression index from the previous revision."""
    op.execute("DROP INDEX ix_transcript_chunks_folded_fts")
    op.execute("DROP INDEX ix_transcript_chunks_folded_trgm")
    op.drop_column("transcript_chunks", "folded_text")
    op.execute(
        "CREATE INDEX ix_transcript_chunks_text_fold_trgm ON transcript_chunks "
        "USING gin (f_fold(text) gin_trgm_ops)"
    )
