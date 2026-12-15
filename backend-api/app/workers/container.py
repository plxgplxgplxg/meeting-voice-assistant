import asyncio
import uuid
from collections.abc import Callable, Coroutine
from datetime import timedelta
from typing import Any, TypeVar

import httpx
import structlog
from celery.signals import worker_process_init, worker_process_shutdown
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.ai_service_client import HttpAIServiceClient, HttpDraftTranscriptionClient
from app.core.config import settings
from app.core.database import async_session_factory, engine
from app.domain.enums import JobKind, MeetingStatus
from app.models.agent import AgentActionModel
from app.models.meeting import MeetingModel
from app.models.processing_job import ProcessingJobModel
from app.services.assistant.room_cards import RoomCardService
from app.services.audio_normalizer import FfmpegAudioNormalizer
from app.services.audio_probe import FfprobeAudioProbe
from app.services.billing.quota_service import QuotaService
from app.services.delivery.delivery_runner import DeliveryRunner
from app.services.delivery.factory import build_delivery_providers
from app.services.email_ledger import EmailLedger
from app.services.event_bus import build_event_bus
from app.services.live.session_service import LiveSessionService
from app.services.live.turn_service import TurnService
from app.services.mailer import OutgoingEmail, build_mailer
from app.services.meeting_events import notify_meeting
from app.services.meeting_trash_service import MeetingTrashService
from app.services.processing.draft import DraftTranscriber
from app.services.processing.failure import fail_job_and_meeting
from app.services.processing.jobs import JobService
from app.services.processing.outbox import CeleryTaskSender, OutboxRelay, OutboxService
from app.services.processing.pipeline import (
    MeetingProcessingPipeline,
    PipelineSettings,
    StepOutcome,
)
from app.services.processing.reaper import ReapResult, StaleJobReaper
from app.services.recap_service import RecapService
from app.services.retrieval_service import RetrievalService
from app.services.storage_service import StorageService

logger = structlog.get_logger(__name__)

T = TypeVar("T")

INTERNAL_ERROR_REASON = "Internal processing error. Please retry."


class WorkerRuntime:
    """Per-process event loop and shared HTTP client for Celery workers.

    One ``asyncio.Runner`` lives for the whole worker process so connection
    pools and the HTTP client are reused instead of being rebuilt per task.
    """

    def __init__(self) -> None:
        self.runner: asyncio.Runner | None = None
        self.http_client: httpx.AsyncClient | None = None

    def start(self) -> None:
        """Create the event loop and drop DB connections inherited from the parent process."""
        engine.sync_engine.dispose(close=False)
        self.runner = asyncio.Runner()
        self.http_client = self.runner.run(self._create_client())

    def stop(self) -> None:
        """Close the HTTP client, dispose the engine, and close the event loop."""
        if self.runner is None:
            return
        if self.http_client is not None:
            self.runner.run(self.http_client.aclose())
        self.runner.run(engine.dispose())
        self.runner.close()
        self.runner = None
        self.http_client = None

    def run(
        self,
        factory: Callable[[httpx.AsyncClient], Coroutine[Any, Any, T]],
        timeout: float | None = None,
    ) -> T:
        """Run a coroutine on the worker's event loop, starting it on demand.

        Args:
            factory: Builds the coroutine from the process-wide HTTP client.
            timeout: Seconds after which the coroutine is cancelled. Cancellation unwinds
                cleanly (sessions roll back), unlike a signal-based Celery soft time limit
                raised in the middle of the event loop.

        Returns:
            The coroutine result.

        Raises:
            TimeoutError: If ``timeout`` elapsed first.
        """
        if self.runner is None or self.http_client is None:
            self.start()
        assert self.runner is not None and self.http_client is not None
        return self.runner.run(self._bounded(factory(self.http_client), timeout))

    @staticmethod
    async def _bounded(coroutine: Coroutine[Any, Any, T], timeout: float | None) -> T:
        async with asyncio.timeout(timeout):
            return await coroutine

    @staticmethod
    async def _create_client() -> httpx.AsyncClient:
        return httpx.AsyncClient()


runtime = WorkerRuntime()


@worker_process_init.connect
def _on_worker_process_init(**_: object) -> None:
    runtime.start()


@worker_process_shutdown.connect
def _on_worker_process_shutdown(**_: object) -> None:
    runtime.stop()


def build_pipeline(session: AsyncSession, http_client: httpx.AsyncClient) -> MeetingProcessingPipeline:
    """Wire the processing pipeline with its production collaborators.

    Args:
        session: Session owned by the calling task.
        http_client: Shared HTTP client of the worker process.

    Returns:
        A ready-to-run pipeline.
    """
    ai_client = HttpAIServiceClient(settings.ai_service_url, settings.ai_service_token, http_client)
    return MeetingProcessingPipeline(
        session=session,
        ai_client=ai_client,
        quota_service=QuotaService(session),
        probe=FfprobeAudioProbe(),
        normalizer=FfmpegAudioNormalizer(),
        storage=StorageService(),
        indexer=RetrievalService(session, ai_client),
        events=build_event_bus(session),
        settings=PipelineSettings(
            poll_seconds=settings.transcription_poll_seconds,
            max_wait_seconds=settings.transcription_max_wait_seconds,
            max_attempts=settings.job_max_attempts,
            retry_base_seconds=settings.job_retry_base_seconds,
        ),
    )


async def run_processing_job(job_id: uuid.UUID, http_client: httpx.AsyncClient) -> StepOutcome:
    """Run one processing job in its own transaction.

    If an unexpected error escapes the pipeline, its partial writes are rolled
    back and the job and meeting are marked failed in a fresh transaction so the
    UI never polls a meeting that is stuck in a processing state.

    Args:
        job_id: Job to run.
        http_client: Shared HTTP client of the worker process.

    Returns:
        The step outcome, telling the task whether to retry later.
    """
    structlog.contextvars.bind_contextvars(request_id=f"job-{job_id}")
    try:
        async with async_session_factory() as session:
            try:
                job = await session.get(ProcessingJobModel, job_id)
                if job is not None and job.kind == JobKind.DRAFT_TRANSCRIBE:
                    await session.rollback()
                    transcriber = DraftTranscriber(
                        async_session_factory,
                        HttpDraftTranscriptionClient(
                            settings.ai_service_url, settings.ai_service_token, http_client
                        ),
                        max_seconds=settings.draft_max_seconds,
                    )
                    await transcriber.run(job_id)
                    return StepOutcome()
                meeting_id = job.meeting_id if job is not None else None
                outcome = await build_pipeline(session, http_client).run_job(job_id)
                await session.commit()
                if meeting_id is not None:
                    await notify_meeting(meeting_id)
                return outcome
            except Exception:
                await session.rollback()
                logger.exception("processing_job_crashed", job_id=str(job_id))
                await _mark_failed(session, job_id)
                raise
    finally:
        structlog.contextvars.clear_contextvars()


async def _mark_failed(session: AsyncSession, job_id: uuid.UUID) -> None:
    job = await session.get(ProcessingJobModel, job_id)
    if job is None:
        return
    await fail_job_and_meeting(session, job, INTERNAL_ERROR_REASON)
    await session.commit()


async def record_step_timeout(job_id: uuid.UUID, http_client: httpx.AsyncClient) -> StepOutcome:
    """Record a timed-out run in a fresh transaction.

    Args:
        job_id: Job whose run was cancelled.
        http_client: Shared HTTP client of the worker process.

    Returns:
        The step outcome, telling the task whether to retry later.
    """
    async with async_session_factory() as session:
        outcome = await build_pipeline(session, http_client).record_timeout(job_id)
        await session.commit()
        return outcome


async def reap_stale_jobs() -> ReapResult:
    """Requeue or fail jobs that stopped making progress, in their own transaction.

    Returns:
        How many jobs were requeued and failed.
    """
    async with async_session_factory() as session:
        result = await StaleJobReaper(
            session,
            OutboxService(session),
            stale_after_seconds=settings.job_stale_after_seconds,
            max_attempts=settings.job_max_attempts,
        ).reap()
        await session.commit()
        return result


async def relay_outbox() -> int:
    """Publish pending outbox rows to the broker in their own transaction.

    Returns:
        Number of tasks published.
    """
    async with async_session_factory() as session:
        sent = await OutboxRelay(session, CeleryTaskSender()).dispatch_pending()
        await session.commit()
        return sent


async def reap_live_sessions() -> int:
    """Finish live recordings whose client has been gone longer than ``LIVE_ABANDON_MINUTES``.

    Returns:
        Number of sessions finished or discarded.
    """
    async with async_session_factory() as session:
        service = LiveSessionService(session, StorageService(), QuotaService(session), JobService(session))
        handled = await service.reap(timedelta(minutes=settings.live_abandon_minutes))
        handled += await TurnService(session).reap_idle()
        await session.commit()
        return handled


async def purge_expired_meetings() -> int:
    """Delete meetings whose 30-day trash retention ended, with their stored files.

    Returns:
        Number of meetings deleted.
    """
    async with async_session_factory() as session:
        removed = await MeetingTrashService(session, StorageService()).purge_expired()
        await session.commit()
        return removed


async def deliver_task(link_id: uuid.UUID) -> str | None:
    """Perform one queued task delivery in its own transaction.

    Args:
        link_id: ``external_task_links`` row to deliver.

    Returns:
        The resulting link status, or None when the link no longer exists.
    """
    async with async_session_factory() as session:
        runner = DeliveryRunner(
            session, build_delivery_providers(session, build_mailer()), OutboxService(session)
        )
        link = await runner.run(link_id)
        await session.commit()
        return link.status if link else None


async def send_recap(meeting_id: uuid.UUID, revision: int, force: bool = False) -> int:
    """Send the post-meeting recap in its own transaction.

    Args:
        meeting_id: Meeting that finished processing.
        revision: Transcript revision the job was queued for.
        force: Send again even if this revision was already sent.

    Returns:
        Number of emails sent.
    """
    async with async_session_factory() as session:
        service = RecapService(session, EmailLedger(session, build_mailer()), OutboxService(session))
        sent = await service.send(meeting_id, revision, force)
        await session.commit()
        return sent


async def generate_room_cards(meeting_id: uuid.UUID | None = None) -> int:
    """Process one room or sweep rooms that are currently live."""
    async with async_session_factory() as session:
        ids = (
            [meeting_id]
            if meeting_id
            else list(
                await session.scalars(
                    select(MeetingModel.id).where(
                        MeetingModel.status == MeetingStatus.RECORDING,
                        MeetingModel.is_deleted.is_(False),
                        MeetingModel.ai_enabled.is_(True),
                    )
                )
            )
        )
    count = 0
    for room_id in ids:
        async with async_session_factory() as session:
            if await RoomCardService(session).tick(room_id):
                count += 1
            await session.commit()
    return count


async def send_assistant_email(action_id: uuid.UUID, to: str, subject: str, body: str) -> bool:
    """Deliver a follow-up that an authorized user explicitly approved."""
    async with async_session_factory() as session:
        action = await session.get(AgentActionModel, action_id, with_for_update=True)
        if (
            action is None
            or action.kind not in {"email_follow_up", "email_remind"}
            or action.status != "applied"
        ):
            return False
        ledger = EmailLedger(session, build_mailer())
        sent = await ledger.send_once(
            f"assistant-follow-up:{action.id}:{to}",
            OutgoingEmail(
                to, subject, body, kind="reminder" if action.kind == "email_remind" else "follow_up"
            ),
            action.meeting_id,
        )
        await session.commit()
        return sent
