from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "meeting_tasks",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_ignore_result=True,
    result_expires=settings.celery_result_expires_seconds,
    task_time_limit=settings.celery_task_time_limit_seconds,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"visibility_timeout": settings.celery_visibility_timeout_seconds},
    beat_schedule={
        "room-cards-tick": {"task": "room_cards_tick", "schedule": 30.0},
        "dispatch-outbox": {"task": "dispatch_outbox", "schedule": 2.0},
        "reap-live-sessions": {
            "task": "reap_live_sessions",
            "schedule": settings.live_reaper_interval_seconds,
        },
        "purge-expired-meetings": {"task": "purge_expired_meetings", "schedule": 3600.0},
        "reap-stale-jobs": {
            "task": "reap_stale_jobs",
            "schedule": settings.job_reaper_interval_seconds,
        },
    },
)
