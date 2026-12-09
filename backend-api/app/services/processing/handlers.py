import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import IndexStatus, JobKind, SummaryStatus
from app.domain.events import TranscriptEdited, TranscriptReplaced
from app.models.meeting import MeetingModel
from app.models.summary import ActionItemModel, SummaryModel
from app.models.transcript_chunk import TranscriptChunkModel
from app.services.processing.jobs import JobService
from app.services.processing.pipeline import SOURCE_AI
from app.services.workspace_search.digest_indexer import DigestIndexer

EDIT_REINDEX_DELAY_SECONDS = 3.0


class TranscriptEventHandlers:
    """Keeps derived data (summary, retrieval index) consistent with the transcript."""

    def __init__(self, session: AsyncSession, jobs: JobService) -> None:
        """Initialize the handlers.

        Args:
            session: Session of the publishing transaction.
            jobs: Creates follow-up jobs through the outbox.
        """
        self.session = session
        self.jobs = jobs

    async def on_edited(self, event: TranscriptEdited) -> None:
        """Mark derived data stale after an edit and queue a debounced re-index.

        The summary is regenerated automatically only when the edit hides content: the old
        summary may quote the hidden text, so it is cleared at once and rebuilt from the
        visible transcript (BR-13). Otherwise the UI offers a manual regenerate. The index job
        is delayed a few seconds and keyed by revision, and the index step always rebuilds from
        the latest transcript, so a burst of edits collapses into one effective rebuild.

        Args:
            event: The edit that happened.
        """
        meeting = await self.session.get(MeetingModel, event.meeting_id)
        if meeting is None:
            return
        if event.hides_content:
            await self._scrub_summary(meeting)
            # Stale embeddings and chunk text can still expose content while rebuilding.
            # The SQLite unit-test schema omits pgvector's transcript_chunks table.
            if self.session.get_bind().dialect.name == "postgresql":
                await self.session.execute(
                    delete(TranscriptChunkModel).where(TranscriptChunkModel.meeting_id == meeting.id)
                )
            meeting.index_status = IndexStatus.PENDING
            await self.jobs.enqueue(
                meeting.id, JobKind.INDEX, f"index:{meeting.id}:{event.revision}",
                delay_seconds=EDIT_REINDEX_DELAY_SECONDS,
            )
        elif meeting.summary_status == SummaryStatus.READY:
            meeting.summary_status = SummaryStatus.STALE
        await DigestIndexer(self.session).refresh_speakers(
            meeting.id, event.revision
        )
        if not event.hides_content and meeting.index_status == IndexStatus.READY:
            meeting.index_status = IndexStatus.STALE
            await self.jobs.enqueue(
                meeting.id,
                JobKind.INDEX,
                f"index:{meeting.id}:{event.revision}",
                delay_seconds=EDIT_REINDEX_DELAY_SECONDS,
            )

    async def _scrub_summary(self, meeting: MeetingModel) -> None:
        """Remove generated text that may quote hidden content and queue a rebuild."""
        summary = await self.session.scalar(
            select(SummaryModel).where(SummaryModel.meeting_id == meeting.id)
        )
        if summary is not None:
            summary.executive_summary = ""
            summary.key_points = []
            summary.topics = []
        await DigestIndexer(self.session).clear_content(meeting.id)
        await self.session.execute(
            delete(ActionItemModel).where(
                ActionItemModel.meeting_id == meeting.id, ActionItemModel.source == SOURCE_AI
            )
        )
        if meeting.summary_status in (SummaryStatus.READY, SummaryStatus.STALE):
            meeting.summary_status = SummaryStatus.PENDING
            await self.jobs.enqueue(
                meeting.id, JobKind.SUMMARIZE, f"summarize:{meeting.id}:{uuid.uuid4().hex}"
            )

    async def on_replaced(self, event: TranscriptReplaced) -> None:
        """Queue summarization and indexing after a fresh transcription.

        Args:
            event: The replacement that happened.
        """
        meeting = await self.session.get(MeetingModel, event.meeting_id)
        if meeting is None:
            return
        meeting.summary_status = SummaryStatus.PENDING
        meeting.index_status = IndexStatus.PENDING
        await self.jobs.enqueue(
            meeting.id,
            JobKind.SUMMARIZE,
            f"summarize:{meeting.id}:{event.revision}",
            event.audio_file_id,
        )
        await self.jobs.enqueue(
            meeting.id,
            JobKind.INDEX,
            f"index:{meeting.id}:{event.revision}",
            event.audio_file_id,
        )
