import uuid
from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.core.clock import utc_now
from app.domain.enums import JobKind, JobStatus
from app.models.outbox import OutboxEventModel
from app.models.processing_job import ProcessingJobModel
from app.services.processing.jobs import RUN_JOB_TASK, JobService
from app.services.processing.outbox import OutboxService
from app.services.processing.reaper import STALLED_REASON, StaleJobReaper
from tests.test_processing import uploaded_meeting

STALE_AFTER = 460.0
MAX_ATTEMPTS = 3


class Clock:
    def __init__(self) -> None:
        self.now = utc_now()

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def reaper(db_session, clock: Clock) -> StaleJobReaper:
    return StaleJobReaper(
        db_session,
        OutboxService(db_session),
        stale_after_seconds=STALE_AFTER,
        max_attempts=MAX_ATTEMPTS,
        clock=clock,
    )


async def outbox_job_ids(db_session) -> list[str]:
    rows = (
        await db_session.scalars(
            select(OutboxEventModel).where(OutboxEventModel.task_name == RUN_JOB_TASK)
        )
    ).all()
    return [row.payload["args"][0] for row in rows]


async def stalled_job(
    db_session, make_meeting, register_user, clock: Clock, status: str = JobStatus.RUNNING
) -> ProcessingJobModel:
    owner = await register_user(f"{uuid.uuid4().hex[:8]}@example.com")
    _, _, job = await uploaded_meeting(db_session, make_meeting, owner.id)
    job.status = status
    job.heartbeat_at = clock.now - timedelta(seconds=STALE_AFTER + 1)
    await db_session.flush()
    return job


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [JobStatus.RUNNING, JobStatus.PENDING])
async def test_stalled_job_is_published_again_with_a_fresh_heartbeat(
    db_session, make_meeting, register_user, clock, reaper, status
) -> None:
    job = await stalled_job(db_session, make_meeting, register_user, clock, status)
    await db_session.execute(OutboxEventModel.__table__.delete())

    result = await reaper.reap()

    assert (result.requeued, result.failed) == (1, 0)
    assert await outbox_job_ids(db_session) == [str(job.id)]
    assert job.attempts == 1 and job.heartbeat_at == clock.now
    assert job.status == status


@pytest.mark.asyncio
async def test_a_second_pass_does_not_requeue_the_same_job_again(
    db_session, make_meeting, register_user, clock, reaper
) -> None:
    await stalled_job(db_session, make_meeting, register_user, clock)
    await db_session.execute(OutboxEventModel.__table__.delete())

    await reaper.reap()
    second = await reaper.reap()

    assert (second.requeued, second.failed) == (0, 0)
    assert len(await outbox_job_ids(db_session)) == 1


@pytest.mark.asyncio
async def test_a_job_that_is_still_within_a_healthy_gap_is_left_alone(
    db_session, make_meeting, register_user, clock, reaper
) -> None:
    job = await stalled_job(db_session, make_meeting, register_user, clock)
    job.heartbeat_at = clock.now - timedelta(seconds=STALE_AFTER - 5)
    await db_session.flush()
    await db_session.execute(OutboxEventModel.__table__.delete())

    result = await reaper.reap()

    assert (result.requeued, result.failed) == (0, 0)
    assert await outbox_job_ids(db_session) == []


@pytest.mark.asyncio
async def test_jobs_that_never_ran_are_left_to_the_outbox_relay(
    db_session, make_meeting, register_user, clock, reaper
) -> None:
    job = await stalled_job(db_session, make_meeting, register_user, clock, JobStatus.PENDING)
    job.heartbeat_at = None
    await db_session.flush()
    await db_session.execute(OutboxEventModel.__table__.delete())

    assert (await reaper.reap()).requeued == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [JobStatus.SUCCEEDED, JobStatus.FAILED])
async def test_finished_jobs_are_never_touched(
    db_session, make_meeting, register_user, clock, reaper, status
) -> None:
    job = await stalled_job(db_session, make_meeting, register_user, clock, status)
    await db_session.execute(OutboxEventModel.__table__.delete())

    assert (await reaper.reap()) == (await reaper.reap())
    assert job.attempts == 0 and await outbox_job_ids(db_session) == []


@pytest.mark.asyncio
async def test_a_job_that_keeps_stalling_is_failed_with_its_meeting(
    db_session, make_meeting, register_user, clock, reaper
) -> None:
    owner = await register_user("owner@example.com")
    meeting, _, job = await uploaded_meeting(db_session, make_meeting, owner.id)
    meeting.status = "transcribing"
    job.status = JobStatus.RUNNING
    job.attempts = MAX_ATTEMPTS - 1
    job.heartbeat_at = clock.now - timedelta(seconds=STALE_AFTER + 1)
    await db_session.flush()
    await db_session.execute(OutboxEventModel.__table__.delete())

    result = await reaper.reap()

    assert (result.requeued, result.failed) == (0, 1)
    assert job.status == "failed" and job.error == STALLED_REASON and job.finished_at == clock.now
    assert (meeting.status, meeting.failure_stage, meeting.failure_reason) == (
        "failed", "pipeline", STALLED_REASON,
    )
    assert await outbox_job_ids(db_session) == []


@pytest.mark.asyncio
async def test_failing_a_stalled_follow_up_job_keeps_a_ready_meeting_ready(
    db_session, make_meeting, register_user, clock, reaper
) -> None:
    owner = await register_user("owner@example.com")
    meeting = await make_meeting(owner.id, status="ready")
    job, _ = await JobService(db_session).enqueue(meeting.id, JobKind.INDEX, f"index:{meeting.id}:2")
    job.status = JobStatus.RUNNING
    job.attempts = MAX_ATTEMPTS - 1
    job.heartbeat_at = clock.now - timedelta(seconds=STALE_AFTER + 1)
    await db_session.flush()

    await reaper.reap()

    assert job.status == "failed"
    assert meeting.status == "ready"


@pytest.mark.asyncio
async def test_batch_size_limits_one_pass(
    db_session, make_meeting, register_user, clock, reaper
) -> None:
    for _ in range(3):
        await stalled_job(db_session, make_meeting, register_user, clock)
    await db_session.execute(OutboxEventModel.__table__.delete())

    assert (await reaper.reap(batch_size=2)).requeued == 2
    assert (await reaper.reap(batch_size=2)).requeued == 1
