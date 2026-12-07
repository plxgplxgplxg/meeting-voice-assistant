import uuid

from app.core.config import settings
from app.workers.celery_app import celery_app
from app.workers.container import (
    purge_expired_meetings,
    reap_live_sessions,
    reap_stale_jobs,
    record_step_timeout,
    relay_outbox,
    run_processing_job,
    runtime,
)


@celery_app.task(bind=True, name="run_processing_job", max_retries=None)
def run_processing_job_task(self, job_id: str) -> str:
    """Run one processing job and reschedule it when the step asks to be polled or retried.

    Retry limits live in the job row, not in Celery, so ``max_retries`` is
    unbounded here and the pipeline decides when a job has failed for good. A run
    that exceeds ``JOB_STEP_TIMEOUT_SECONDS`` is cancelled and counted like any other
    transient failure; the Celery hard time limit is only the last resort.

    Args:
        job_id: Processing job UUID string.

    Returns:
        ``done`` once the job finished.
    """
    try:
        outcome = runtime.run(
            lambda http_client: run_processing_job(uuid.UUID(job_id), http_client),
            timeout=settings.job_step_timeout_seconds,
        )
    except TimeoutError:
        outcome = runtime.run(lambda http_client: record_step_timeout(uuid.UUID(job_id), http_client))
    if outcome.retry_in is not None:
        raise self.retry(countdown=outcome.retry_in)
    return "done"


@celery_app.task(name="dispatch_outbox")
def dispatch_outbox_task() -> int:
    """Publish pending outbox rows; scheduled by Celery beat every two seconds.

    Returns:
        Number of tasks published.
    """
    return runtime.run(lambda _http_client: relay_outbox())


@celery_app.task(name="reap_stale_jobs")
def reap_stale_jobs_task() -> int:
    """Requeue or fail jobs that stopped making progress; scheduled by Celery beat.

    Returns:
        Number of jobs requeued or failed.
    """
    result = runtime.run(lambda _http_client: reap_stale_jobs())
    return result.requeued + result.failed


@celery_app.task(name="reap_live_sessions")
def reap_live_sessions_task() -> int:
    """Finish abandoned live recordings; scheduled by Celery beat.

    Returns:
        Number of sessions finished or discarded.
    """
    return runtime.run(lambda _http_client: reap_live_sessions())


@celery_app.task(name="purge_expired_meetings")
def purge_expired_meetings_task() -> int:
    """Remove meetings whose trash retention ended; scheduled by Celery beat.

    Returns:
        Number of meetings deleted.
    """
    return runtime.run(lambda _http_client: purge_expired_meetings())
