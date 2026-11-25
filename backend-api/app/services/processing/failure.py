from collections.abc import Callable
from datetime import datetime

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import InvalidStateError
from app.domain.enums import JobStatus, MeetingStatus
from app.models.meeting import MeetingModel
from app.models.processing_job import ProcessingJobModel
from app.services.processing.state import transition

logger = structlog.get_logger(__name__)

PIPELINE_STAGE = "pipeline"


async def fail_job_and_meeting(
    session: AsyncSession,
    job: ProcessingJobModel,
    reason: str,
    stage: str = PIPELINE_STAGE,
    clock: Callable[[], datetime] = utc_now,
) -> None:
    """Mark a job failed for good and move its meeting to ``failed`` when that is allowed.

    Used when the normal pipeline cannot report the failure itself (an unexpected crash, or
    a job that stopped making progress), so the UI never polls a meeting stuck in processing.
    A meeting that is already ready or failed keeps its state. The caller commits.

    Args:
        session: Session owning ``job``.
        job: Job to fail.
        reason: Message shown to the user and stored on the job.
        stage: Pipeline stage recorded on the meeting.
        clock: Source of the current time, injectable for tests.
    """
    job.status = JobStatus.FAILED
    job.error = reason
    job.finished_at = clock()
    meeting = await session.get(MeetingModel, job.meeting_id)
    if meeting is None:
        return
    try:
        transition(meeting, MeetingStatus.FAILED, failure_stage=stage, failure_reason=reason)
    except InvalidStateError:
        logger.info("meeting_not_failed_after_job_failure", meeting_id=str(meeting.id))
