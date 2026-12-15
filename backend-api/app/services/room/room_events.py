"""Append-only log of meeting room events with post-commit wake-ups.

Rows are the source of truth: SSE clients read events after a cursor. The Redis wake-up only
shortens the delay, so a lost signal costs at most one poll interval.
"""

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

import structlog
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.models.room import MeetingRoomEventModel
from app.services.meeting_events import notify_meeting

logger = structlog.get_logger(__name__)

Notifier = Callable[[uuid.UUID], Awaitable[None]]
NOTIFY_KEY = "room_notify_meetings"
_notifier: Notifier = notify_meeting
_pending_tasks: set[asyncio.Task[None]] = set()

ROOM_EVENT_KINDS = frozenset(
    {
        "participant.joined", "participant.left", "participant.requested", "participant.admitted",
        "participant.denied", "turn.requested", "turn.request_cancelled", "turn.changed",
        "turn.stopped", "chat.message", "chat.deleted", "note.updated", "agenda.updated",
        "task.created", "task.updated", "highlight.created", "ai.card", "ai.toggled",
        "meeting.ended", "meeting.started",
    }
)


def set_notifier(notifier: Notifier) -> None:
    """Replace the wake-up function, for tests that must not reach Redis."""
    global _notifier
    _notifier = notifier


@event.listens_for(Session, "after_commit")
def _notify_after_commit(session: Session) -> None:
    if session.in_nested_transaction():
        return
    meeting_ids: set[uuid.UUID] = session.info.pop(NOTIFY_KEY, set())
    if not meeting_ids:
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    for meeting_id in meeting_ids:
        task = loop.create_task(_notifier(meeting_id))
        _pending_tasks.add(task)
        task.add_done_callback(_pending_tasks.discard)


@event.listens_for(Session, "after_rollback")
def _forget_on_rollback(session: Session) -> None:
    if not session.in_nested_transaction():
        session.info.pop(NOTIFY_KEY, None)


class RoomEvents:
    """Writes room events inside the caller's transaction."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the writer.

        Args:
            session: Session whose transaction carries the event.
        """
        self.session = session

    async def append(
        self,
        meeting_id: uuid.UUID,
        kind: str,
        actor_id: uuid.UUID | None = None,
        payload: dict[str, Any] | None = None,
    ) -> MeetingRoomEventModel:
        """Record one event and schedule a wake-up for after the commit.

        Args:
            meeting_id: Room the event belongs to.
            kind: One of ``ROOM_EVENT_KINDS``.
            actor_id: User who caused the event.
            payload: JSON-serializable details.

        Returns:
            The persisted event with its cursor id.

        Raises:
            ValueError: If ``kind`` is unknown, which would be a programming error.
        """
        if kind not in ROOM_EVENT_KINDS:
            raise ValueError(f"Unknown room event kind: {kind}")
        row = MeetingRoomEventModel(
            meeting_id=meeting_id, kind=kind, actor_id=actor_id, payload=payload or {}
        )
        self.session.add(row)
        await self.session.flush()
        self.session.sync_session.info.setdefault(NOTIFY_KEY, set()).add(meeting_id)
        return row

    async def since(
        self, meeting_id: uuid.UUID, cursor: int, limit: int = 200
    ) -> list[MeetingRoomEventModel]:
        """Read events after a cursor, oldest first.

        Args:
            meeting_id: Room to read.
            cursor: Highest event id the client already has (0 for none).
            limit: Maximum number of events returned.

        Returns:
            Events with ``id > cursor``.
        """
        rows = await self.session.scalars(
            select(MeetingRoomEventModel)
            .where(MeetingRoomEventModel.meeting_id == meeting_id, MeetingRoomEventModel.id > cursor)
            .order_by(MeetingRoomEventModel.id)
            .limit(limit)
        )
        return list(rows)

    async def latest_id(self, meeting_id: uuid.UUID) -> int:
        """Highest event id of a room, or 0 when it has none."""
        value = await self.session.scalar(
            select(MeetingRoomEventModel.id)
            .where(MeetingRoomEventModel.meeting_id == meeting_id)
            .order_by(MeetingRoomEventModel.id.desc())
            .limit(1)
        )
        return int(value or 0)
