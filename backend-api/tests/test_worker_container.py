import asyncio
import uuid

import httpx
import pytest
from celery.exceptions import Retry
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.models.audio_file import AudioFileModel
from app.models.meeting import MeetingModel
from app.models.processing_job import ProcessingJobModel
from app.models.user import UserModel
from app.services.processing.pipeline import StepOutcome
from app.workers import container, tasks
from app.workers.container import INTERNAL_ERROR_REASON, run_processing_job


class ExplodingPipeline:
    async def run_job(self, job_id: uuid.UUID):
        raise RuntimeError("unexpected bug")


@pytest.mark.asyncio
async def test_unexpected_pipeline_crash_marks_meeting_failed(
    test_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A crash rolls back partial work and leaves a failed meeting, never a stuck processing one."""
    factory = async_sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    async with factory() as setup:
        user = UserModel(email="w@example.com", full_name="W", password_hash="x")
        setup.add(user)
        await setup.flush()
        meeting = MeetingModel(title="m", status="uploaded", created_by=user.id)
        setup.add(meeting)
        await setup.flush()
        audio = AudioFileModel(meeting_id=meeting.id, file_name="a.wav", storage_key="k/a.wav")
        setup.add(audio)
        await setup.flush()
        job = ProcessingJobModel(
            meeting_id=meeting.id, audio_file_id=audio.id, kind="transcribe",
            idempotency_key=f"transcribe:{audio.id}",
        )
        setup.add(job)
        await setup.commit()
        meeting_id, job_id = meeting.id, job.id

    monkeypatch.setattr(container, "async_session_factory", factory)
    monkeypatch.setattr(container, "build_pipeline", lambda session, http: ExplodingPipeline())

    async with httpx.AsyncClient() as http_client:
        with pytest.raises(RuntimeError):
            await run_processing_job(job_id, http_client)

    async with factory() as check:
        stored = await check.get(MeetingModel, meeting_id)
        stored_job = await check.get(ProcessingJobModel, job_id)
    assert stored_job.status == "failed" and stored_job.error == INTERNAL_ERROR_REASON
    assert stored.status == "failed"
    assert stored.failure_stage == "pipeline"
    assert stored.failure_reason == INTERNAL_ERROR_REASON


def test_celery_app_registers_the_processing_task() -> None:
    """The worker entrypoint imports cleanly and exposes the task the dispatcher sends."""
    from app.workers.celery_app import celery_app

    celery_app.loader.import_default_modules()
    assert {"run_processing_job", "dispatch_outbox"} <= set(celery_app.tasks)
    assert celery_app.conf.task_acks_late is True
    assert celery_app.conf.beat_schedule["dispatch-outbox"]["schedule"] == 2.0
    assert celery_app.tasks["run_processing_job"].max_retries is None
    assert "reap_stale_jobs" in celery_app.tasks


def test_celery_limits_are_ordered_so_the_broker_never_redelivers_a_running_task() -> None:
    from app.core.config import settings
    from app.workers.celery_app import celery_app

    conf = celery_app.conf
    visibility = conf.broker_transport_options["visibility_timeout"]
    assert settings.job_step_timeout_seconds < conf.task_time_limit < visibility
    assert settings.max_job_countdown_seconds < visibility
    assert conf.task_ignore_result is True
    assert conf.result_expires == settings.celery_result_expires_seconds
    assert conf.beat_schedule["reap-stale-jobs"]["schedule"] == settings.job_reaper_interval_seconds


def test_the_stale_threshold_outlasts_the_longest_healthy_gap() -> None:
    from app.core.config import settings

    assert settings.job_stale_after_seconds > (
        settings.max_job_countdown_seconds + settings.celery_task_time_limit_seconds
    )


async def never_finishes(http_client: httpx.AsyncClient) -> None:
    await asyncio.sleep(30)


async def quick(http_client: httpx.AsyncClient) -> int:
    return 7


def test_runtime_cancels_a_slow_coroutine_and_stays_usable() -> None:
    runtime = container.WorkerRuntime()
    try:
        with pytest.raises(TimeoutError):
            runtime.run(never_finishes, timeout=0.05)

        assert runtime.run(quick) == 7
    finally:
        runtime.stop()


class ScriptedRuntime:
    """Runtime whose calls return scripted outcomes, or raise them when they are exceptions."""

    def __init__(self, *results: object) -> None:
        self.results = list(results)
        self.timeouts: list[float | None] = []

    def run(self, factory, timeout: float | None = None):
        self.timeouts.append(timeout)
        result = self.results.pop(0)
        if isinstance(result, BaseException):
            raise result
        return result


def test_timed_out_run_is_recorded_and_retried_with_the_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    runtime = ScriptedRuntime(TimeoutError(), StepOutcome(retry_in=10))
    monkeypatch.setattr(tasks, "runtime", runtime)
    retries: list[dict] = []

    def fake_retry(**kwargs):
        retries.append(kwargs)
        return Retry()

    monkeypatch.setattr(tasks.run_processing_job_task, "retry", fake_retry)

    with pytest.raises(Retry):
        tasks.run_processing_job_task.run(str(uuid.uuid4()))

    assert retries == [{"countdown": 10}]
    assert runtime.timeouts == [tasks.settings.job_step_timeout_seconds, None]


def test_finished_job_is_not_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tasks, "runtime", ScriptedRuntime(StepOutcome()))

    assert tasks.run_processing_job_task.run(str(uuid.uuid4())) == "done"


def test_reaper_task_reports_how_many_jobs_it_handled(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services.processing.reaper import ReapResult

    monkeypatch.setattr(tasks, "runtime", ScriptedRuntime(ReapResult(requeued=2, failed=1)))

    assert tasks.reap_stale_jobs_task.run() == 3
