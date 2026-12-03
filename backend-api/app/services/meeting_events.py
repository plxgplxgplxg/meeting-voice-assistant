"""Wake-up signal for open event streams of a meeting.

The database stays the source of truth: a stream re-reads the meeting when it is woken or when its
poll interval elapses. Redis only makes the wake-up immediate, so losing a signal costs latency,
never data.
"""

import asyncio
import contextlib
import uuid

import structlog
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings

logger = structlog.get_logger(__name__)


def channel_for(meeting_id: uuid.UUID) -> str:
    """Redis channel carrying wake-ups for one meeting."""
    return f"mva:meeting:{meeting_id}:events"


async def notify_meeting(meeting_id: uuid.UUID) -> None:
    """Wake the open event streams of a meeting; failures are logged and swallowed.

    Args:
        meeting_id: Meeting whose state or draft transcript just changed.
    """
    client = Redis.from_url(settings.redis_url)
    try:
        await client.publish(channel_for(meeting_id), "1")
    except (RedisError, OSError) as exc:
        logger.warning("meeting_notify_failed", error=type(exc).__name__)
    finally:
        await client.aclose()


class MeetingWakeups:
    """Subscription to the wake-ups of one meeting."""

    def __init__(self, meeting_id: uuid.UUID, redis_url: str | None = None) -> None:
        self.meeting_id = meeting_id
        self.client = Redis.from_url(redis_url or settings.redis_url)
        self.pubsub = self.client.pubsub()
        self.subscribed = False

    async def __aenter__(self) -> "MeetingWakeups":
        try:
            await self.pubsub.subscribe(channel_for(self.meeting_id))
            self.subscribed = True
        except (RedisError, OSError) as exc:
            logger.warning("meeting_subscribe_failed", error=type(exc).__name__)
        return self

    async def __aexit__(self, *_: object) -> None:
        with contextlib.suppress(RedisError, OSError):
            await self.pubsub.aclose()
        with contextlib.suppress(RedisError, OSError):
            await self.client.aclose()

    async def wait(self, timeout: float) -> None:
        """Return when a wake-up arrives or the timeout elapses.

        Args:
            timeout: Longest wait in seconds.
        """
        if not self.subscribed:
            await asyncio.sleep(timeout)
            return
        try:
            await self.pubsub.get_message(ignore_subscribe_messages=True, timeout=timeout)
        except (RedisError, OSError):
            self.subscribed = False
            await asyncio.sleep(timeout)
