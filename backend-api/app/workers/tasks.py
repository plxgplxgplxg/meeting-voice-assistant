import uuid

from app.core.config import settings
from app.workers.celery_app import celery_app
from app.workers.container import (
    deliver_task,
    generate_room_cards,
    purge_expired_meetings,
    reap_live_sessions,
    reap_stale_jobs,
    record_step_timeout,
    relay_outbox,
    run_processing_job,
    runtime,
    send_assistant_email,
    send_recap,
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


@celery_app.task(name="deliver_task")
def deliver_task_task(link_id: str) -> str | None:
    """Deliver one action item through one channel (email or calendar).

    Args:
        link_id: ``external_task_links`` row UUID string.

    Returns:
        Resulting link status.
    """
    return runtime.run(lambda _http_client: deliver_task(uuid.UUID(link_id)))


@celery_app.task(name="send_recap")
def send_recap_task(meeting_id: str, revision: int, force: bool = False) -> int:
    """Email the post-meeting recap to the participants.

    Args:
        meeting_id: Meeting UUID string.
        revision: Transcript revision the job was queued for.
        force: Send again even if this revision was already sent.

    Returns:
        Number of emails sent.
    """
    return runtime.run(lambda _http_client: send_recap(uuid.UUID(meeting_id), revision, force))


@celery_app.task(name="room_cards_tick")
def room_cards_tick(meeting_id: str | None = None) -> int:
    """Generate proactive room cards for a room or all live meetings."""
    return runtime.run(lambda _http: generate_room_cards(uuid.UUID(meeting_id) if meeting_id else None))


@celery_app.task(name="send_assistant_email", autoretry_for=(OSError,), retry_backoff=True, max_retries=3)
def send_assistant_email_task(action_id: str, to: str, subject: str, body: str) -> bool:
    """Send an approved assistant email through the delivery ledger."""
    return runtime.run(lambda _http: send_assistant_email(uuid.UUID(action_id), to, subject, body))
