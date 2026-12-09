import uuid
from collections.abc import Sequence
from typing import Any

import structlog
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.ai_service_client import AIServiceClient
from app.core.errors import AIUnavailableError
from app.models.digest import MeetingDigestModel
from app.models.meeting import MeetingModel
from app.models.summary import SummaryModel
from app.models.transcript import TranscriptSegmentModel
from app.services.workspace_search.taxonomy import CATEGORY_LABELS, normalize_category

logger = structlog.get_logger(__name__)

MAX_SPEAKERS = 20
MAX_EMBED_CHARS = 4000


def digest_text(
    title: str, summary: str, key_points: Sequence[Any], topics: Sequence[str], category: str
) -> str:
    """Compose the text a digest is embedded from.

    Args:
        title: Meeting title.
        summary: Executive summary.
        key_points: Key point entries; strings or dicts with a ``text`` field.
        topics: Short topic labels.
        category: Taxonomy key.

    Returns:
        One block of text, capped to what an embedding model reads usefully.
    """
    points = [p.get("text", "") if isinstance(p, dict) else str(p) for p in key_points]
    parts = [title, CATEGORY_LABELS.get(category, ""), ", ".join(topics), summary, *points]
    return "\n".join(part for part in parts if part)[:MAX_EMBED_CHARS]


class DigestIndexer:
    """Keeps one ``meeting_digests`` row per meeting in step with its summary and transcript.

    The digest is the summary-level tier of cross-meeting search. It only flushes; the caller
    commits.
    """

    def __init__(self, session: AsyncSession, ai_client: AIServiceClient | None = None) -> None:
        """Initialize the indexer.

        Args:
            session: Active SQLAlchemy session.
            ai_client: Client used to embed the digest text; without it digests stay lexical-only.
        """
        self.session = session
        self.ai_client = ai_client

    async def upsert(self, meeting: MeetingModel, summary: SummaryModel) -> MeetingDigestModel:
        """Write the digest from a finished summary, embedding it when the AI service is up.

        An embedding failure is not fatal: the digest stays searchable lexically and the
        embedding is filled the next time the summary is regenerated.

        Args:
            meeting: Meeting the summary belongs to.
            summary: Freshly generated summary.

        Returns:
            The stored digest.
        """
        digest = await self._get_or_create(meeting.id)
        digest.transcript_revision = meeting.transcript_revision
        digest.duration_seconds = meeting.duration_seconds
        digest.speakers = await self._speakers(meeting.id)
        digest.executive_summary = summary.executive_summary
        digest.key_points = list(summary.key_points)
        digest.topics = list(summary.topics)
        digest.category = normalize_category(summary.category)
        digest.embedding = await self._embed(meeting.title, digest)
        await self.session.flush()
        return digest

    async def clear_content(self, meeting_id: uuid.UUID) -> None:
        """Blank the summary-derived fields of a digest, used when the summary may quote hidden text.

        Args:
            meeting_id: Meeting whose digest is scrubbed.
        """
        digest = await self.session.get(MeetingDigestModel, meeting_id)
        if digest is None:
            return
        digest.executive_summary = ""
        digest.key_points = []
        digest.topics = []
        digest.embedding = None
        await self.session.flush()

    async def refresh_speakers(self, meeting_id: uuid.UUID, revision: int) -> None:
        """Re-read speaker names after a transcript edit such as a speaker rename.

        Args:
            meeting_id: Meeting whose digest is refreshed.
            revision: Transcript revision the digest now reflects.
        """
        digest = await self.session.get(MeetingDigestModel, meeting_id)
        if digest is None:
            return
        digest.speakers = await self._speakers(meeting_id)
        digest.transcript_revision = revision
        await self.session.flush()

    async def delete(self, meeting_id: uuid.UUID) -> None:
        """Drop a meeting's digest.

        Args:
            meeting_id: Meeting to forget.
        """
        await self.session.execute(
            delete(MeetingDigestModel).where(MeetingDigestModel.meeting_id == meeting_id)
        )

    async def _get_or_create(self, meeting_id: uuid.UUID) -> MeetingDigestModel:
        digest = await self.session.get(MeetingDigestModel, meeting_id)
        if digest is None:
            digest = MeetingDigestModel(meeting_id=meeting_id)
            self.session.add(digest)
        return digest

    async def _speakers(self, meeting_id: uuid.UUID) -> list[str]:
        labels = await self.session.scalars(
            select(TranscriptSegmentModel.speaker_label)
            .where(TranscriptSegmentModel.meeting_id == meeting_id)
            .group_by(TranscriptSegmentModel.speaker_label)
            .order_by(TranscriptSegmentModel.speaker_label)
        )
        return list(labels.all())[:MAX_SPEAKERS]

    async def _embed(self, title: str, digest: MeetingDigestModel) -> list[float] | None:
        text = digest_text(
            title, digest.executive_summary, digest.key_points, digest.topics, digest.category
        )
        if self.ai_client is None or not text.strip():
            return None
        try:
            vectors = await self.ai_client.embed([text], "passage")
        except AIUnavailableError as exc:
            logger.warning("digest_embedding_skipped", meeting_id=str(digest.meeting_id), reason=exc.message)
            return None
        return vectors[0] if vectors else None
