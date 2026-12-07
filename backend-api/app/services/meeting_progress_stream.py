"""Server-Sent Events carrying the processing progress of all of a user's meetings.

The meeting list shows a progress bar for every meeting being processed. Opening one stream per row
would exhaust the browser's connection limit, so one stream per user reports them all. Each tick reads
the user's processing meetings; only changes are sent, and a meeting that stops being processed is
announced once so the client can reload it.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator

from sqlalchemy import select

from app.core.database import async_session_factory
from app.models.meeting import MeetingModel
from app.services.access_policy import MeetingAccessPolicy
from app.services.processing.progress import (
    PROCESSING_STATUSES,
    ProcessingProgress,
    ProgressSubject,
    load_progress,
)
from app.services.sse import format_event

BUSY_TICK_SECONDS = 1.0
IDLE_TICK_SECONDS = 3.0

ProgressPayload = dict[str, object]


async def read_processing(user_id: uuid.UUID) -> dict[uuid.UUID, ProgressPayload]:
    """Progress payloads of the meetings the user can see that are being processed right now."""
    async with async_session_factory() as db:
        rows = await db.execute(
            select(
                MeetingModel.id,
                MeetingModel.status,
                MeetingModel.summary_status,
                MeetingModel.index_status,
            ).where(
                MeetingModel.is_deleted.is_(False),
                MeetingModel.status.in_(PROCESSING_STATUSES),
                MeetingAccessPolicy(db).visible_meetings_clause(user_id),
            )
        )
        subjects = [ProgressSubject(*row) for row in rows.all()]
        progress = await load_progress(db, subjects)
    return {
        subject.meeting_id: _payload(subject, progress[subject.meeting_id])
        for subject in subjects
        if subject.meeting_id in progress
    }


def _payload(subject: ProgressSubject, progress: ProcessingProgress) -> ProgressPayload:
    return {
        "meeting_id": str(subject.meeting_id),
        "status": subject.status,
        "summary_status": subject.summary_status,
        "index_status": subject.index_status,
        "progress": {"percent": progress.percent, "stage": progress.stage},
    }


def diff_frames(
    sent: dict[uuid.UUID, ProgressPayload], current: dict[uuid.UUID, ProgressPayload]
) -> list[str]:
    """Frames that bring a client from ``sent`` to ``current``.

    Args:
        sent: Payloads the client already has, by meeting id.
        current: Payloads of the meetings being processed now.

    Returns:
        A ``progress`` frame per new or changed meeting and a ``settled`` frame per meeting that
        left processing.
    """
    frames = [
        format_event("progress", payload)
        for meeting_id, payload in current.items()
        if sent.get(meeting_id) != payload
    ]
    frames.extend(
        format_event("settled", {"meeting_id": str(meeting_id)})
        for meeting_id in sent
        if meeting_id not in current
    )
    return frames


async def stream_user_progress(user_id: uuid.UUID) -> AsyncIterator[str]:
    """Yield SSE frames about the user's processing meetings until the client disconnects.

    Args:
        user_id: Signed-in user whose visible meetings are followed.

    Yields:
        SSE frames.
    """
    sent: dict[uuid.UUID, ProgressPayload] = {}
    while True:
        current = await read_processing(user_id)
        for frame in diff_frames(sent, current):
            yield frame
        sent = current
        await asyncio.sleep(BUSY_TICK_SECONDS if current else IDLE_TICK_SECONDS)
