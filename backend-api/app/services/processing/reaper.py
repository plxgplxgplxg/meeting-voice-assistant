from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.domain.enums import JobKind, JobStatus
from app.models.processing_job import ProcessingJobModel
from app.services.processing.failure import fail_job_and_meeting
from app.services.processing.jobs import RUN_JOB_TASK
from app.services.processing.outbox import OutboxService

logger = structlog.get_logger(__name__)

STALLED_REASON = "Processing stalled and was not recovered. Please retry."
DEFAULT_BATCH_SIZE = 50


@dataclass(frozen=True, slots=True)
class ReapResult:
    """Outcome of one reaper pass.

    Attributes:
        requeued: Jobs published to the broker again.
        failed: Jobs that ran out of attempts and were failed.
    """

    requeued: int = 0
    failed: int = 0


class StaleJobReaper:
    """Recovers jobs whose Celery message was lost or whose worker died.

    A hard time limit or a killed worker acknowledges the message without finishing the job,
    which would leave it ``running`` forever. Every run stamps ``heartbeat_at``; a job that
    has not been touched for longer than a healthy gap is published again through the outbox,
    and fails for good after ``max_attempts`` recoveries. Handlers are idempotent, so a rare
    duplicate run is harmless.
    """

    def __init__(
        self,
        session: AsyncSession,
        outbox: OutboxService,
        stale_after_seconds: float,
        max_attempts: int,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        """Initialize the reaper.

        Args:
            session: Session owned by the polling task; the caller commits.
            outbox: Outbox writer used to republish a job.
            stale_after_seconds: Age of the last heartbeat after which a job counts as stalled.
            max_attempts: Recoveries allowed before the job is failed.
            clock: Source of the current time, injectable for tests.
        """
        self.session = session
        self.outbox = outbox
        self.stale_after = timedelta(seconds=stale_after_seconds)
        self.max_attempts = max_attempts
        self.clock = clock

    async def reap(self, batch_size: int = DEFAULT_BATCH_SIZE) -> ReapResult:
        """Requeue or fail stalled jobs.

        Jobs that never ran have no heartbeat and are left to the outbox relay. Rows are
        claimed with ``FOR UPDATE SKIP LOCKED`` so overlapping reapers do not double-requeue.

        Args:
            batch_size: Maximum jobs handled in one pass.

        Returns:
            How many jobs were requeued and failed.
        """
        now = self.clock()
        stalled = (
            await self.session.scalars(
                select(ProcessingJobModel)
                .where(
                    ProcessingJobModel.status.in_([JobStatus.PENDING, JobStatus.RUNNING]),
                    ProcessingJobModel.kind != JobKind.DRAFT_TRANSCRIBE,
                    ProcessingJobModel.heartbeat_at.is_not(None),
                    ProcessingJobModel.heartbeat_at < now - self.stale_after,
                )
                .order_by(ProcessingJobModel.heartbeat_at)
                .limit(batch_size)
                .with_for_update(skip_locked=True)
            )
        ).all()

        requeued = failed = 0
        for job in stalled:
            job.attempts += 1
            if job.attempts >= self.max_attempts:
                await fail_job_and_meeting(self.session, job, STALLED_REASON, clock=self.clock)
                failed += 1
                logger.warning("stalled_job_failed", job_id=str(job.id), kind=job.kind)
                continue
            job.heartbeat_at = now
            await self.outbox.enqueue(RUN_JOB_TASK, [str(job.id)])
            requeued += 1
            logger.warning("stalled_job_requeued", job_id=str(job.id), kind=job.kind)
        await self.session.flush()
        return ReapResult(requeued=requeued, failed=failed)
