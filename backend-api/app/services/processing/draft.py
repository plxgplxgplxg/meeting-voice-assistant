import time
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager
from typing import Any, Protocol

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import AIUnavailableError
from app.domain.enums import JobStatus, MeetingStatus
from app.models.audio_file import AudioFileModel
from app.models.meeting import MeetingModel
from app.models.processing_job import ProcessingJobModel
from app.services.draft_service import DraftSegmentService
from app.services.meeting_events import notify_meeting

logger = structlog.get_logger(__name__)

ELIGIBLE_STATES = frozenset({MeetingStatus.UPLOADED, MeetingStatus.TRANSCRIBING})
ERROR_LIMIT = 500


class DraftStream(Protocol):
    """Source of draft sentences for a stored recording."""

    def stream_draft(self, storage_key: str) -> AsyncIterator[dict[str, Any]]:
        """Yield ``final`` sentences and a closing ``done``."""
        ...


class DraftTranscriber:
    """Produces the draft transcript of an uploaded recording while the official one is pending.

    The draft is best effort: it never fails the meeting, stops as soon as the official transcript
    exists, and gives up after ``max_seconds`` so a long file cannot hold a worker.
    """

    def __init__(
        self,
        session_factory: Callable[[], AbstractAsyncContextManager[AsyncSession]],
        client: DraftStream,
        max_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Initialize the transcriber.

        Args:
            session_factory: Opens a short database session per write, so drafts are visible at once.
            client: Draft stream of the AI service.
            max_seconds: Longest time spent on one recording.
            clock: Monotonic clock, injectable for tests.
        """
        self.session_factory = session_factory
        self.client = client
        self.max_seconds = max_seconds
        self.clock = clock

    async def run(self, job_id: uuid.UUID) -> None:
        """Run one ``draft_transcribe`` job to completion; failures are recorded on the job only.

        Args:
            job_id: The job to run.
        """
        loaded = await self._begin(job_id)
        if loaded is None:
            return
        meeting_id, storage_key = loaded
        error: str | None = None
        deadline = self.clock() + self.max_seconds
        try:
            async for update in self.client.stream_draft(storage_key):
                if update.get("type") != "final" or not str(update.get("text", "")).strip():
                    continue
                if self.clock() > deadline or not await self._still_drafting(meeting_id):
                    break
                await self._append(job_id, meeting_id, update)
        except AIUnavailableError as exc:
            error = exc.message
        except Exception as exc:
            logger.exception("draft_transcribe_failed", job_id=str(job_id))
            error = type(exc).__name__
        await self._finish(job_id, error)

    async def _begin(self, job_id: uuid.UUID) -> tuple[uuid.UUID, str] | None:
        async with self.session_factory() as db:
            job = await db.get(ProcessingJobModel, job_id)
            if job is None or job.status in (JobStatus.SUCCEEDED, JobStatus.FAILED):
                return None
            meeting = await db.get(MeetingModel, job.meeting_id)
            audio = await db.get(AudioFileModel, job.audio_file_id) if job.audio_file_id else None
            now = utc_now()
            if (
                meeting is None
                or audio is None
                or meeting.status not in ELIGIBLE_STATES
                or await DraftSegmentService(db).final_exists(meeting.id)
            ):
                job.status = JobStatus.SUCCEEDED
                job.finished_at = now
                await db.commit()
                return None
            job.status = JobStatus.RUNNING
            job.started_at = job.started_at or now
            job.heartbeat_at = now
            await DraftSegmentService(db).clear(meeting.id)
            await db.commit()
            return meeting.id, audio.storage_key

    async def _still_drafting(self, meeting_id: uuid.UUID) -> bool:
        async with self.session_factory() as db:
            meeting = await db.get(MeetingModel, meeting_id)
            return (
                meeting is not None
                and not meeting.is_deleted
                and meeting.status in ELIGIBLE_STATES
                and not await DraftSegmentService(db).final_exists(meeting_id)
            )

    async def _append(self, job_id: uuid.UUID, meeting_id: uuid.UUID, update: dict[str, Any]) -> None:
        async with self.session_factory() as db:
            await DraftSegmentService(db).append(
                meeting_id, str(update["text"]).strip(), float(update["start"]), float(update["end"])
            )
            job = await db.get(ProcessingJobModel, job_id)
            if job is not None:
                job.heartbeat_at = utc_now()
            await db.commit()
        await notify_meeting(meeting_id)

    async def _finish(self, job_id: uuid.UUID, error: str | None) -> None:
        async with self.session_factory() as db:
            job = await db.get(ProcessingJobModel, job_id)
            if job is None:
                return
            job.status = JobStatus.FAILED if error else JobStatus.SUCCEEDED
            job.error = error[:ERROR_LIMIT] if error else None
            job.finished_at = utc_now()
            await db.commit()
