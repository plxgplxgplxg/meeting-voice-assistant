"""Server-Sent Events describing one meeting: status, draft transcript and official transcript.

Each stream is a loop over database snapshots. A wake-up (or the poll interval) triggers a read; only
differences from what the client already has are sent, so a client that connects late first receives
everything that exists, in batches, and then follows changes. Event ids carry the position of the last
segment sent so ``Last-Event-ID`` resumes without repeats.
"""

import time
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass

from sqlalchemy import select, update

from app.core.clock import utc_now
from app.core.config import settings
from app.core.database import async_session_factory
from app.core.errors import NotFoundError, PermissionDeniedError
from app.domain.actor import Actor
from app.domain.enums import Permission
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.transcript import TranscriptSegmentModel
from app.schemas.transcript import TranscriptSegmentResponse
from app.services.access_policy import MeetingAccessPolicy
from app.services.draft_service import DraftSegmentService
from app.services.meeting_events import MeetingWakeups
from app.services.processing.progress import ProcessingProgress, ProgressSubject, load_progress
from app.services.room.room_events import RoomEvents
from app.services.sse import format_event

BATCH_SIZE = 50
PROGRESS_TICK_SECONDS = 1.0
ROOM_BATCH = 200
PRESENCE_SECONDS = 15.0


@dataclass
class StreamPosition:
    """What the client already has.

    Attributes:
        kind: ``draft`` or ``final``: which transcript the order refers to.
        revision: Transcript revision the final segments belong to.
        order: Sequence number of the last segment sent.
    """

    kind: str = "draft"
    revision: int = 0
    order: int = 0
    room: int = 0

    @classmethod
    def parse(cls, last_event_id: str | None) -> "StreamPosition":
        """Parse a ``Last-Event-ID`` ``kind:revision:order[:room]``; anything else starts over."""
        if last_event_id:
            parts = last_event_id.split(":")
            valid = len(parts) in (3, 4) and parts[0] in ("draft", "final")
            if valid and all(part.isdigit() for part in parts[1:]):
                room = int(parts[3]) if len(parts) == 4 else 0
                return cls(parts[0], int(parts[1]), int(parts[2]), room)
        return cls()

    def event_id(self) -> str:
        """The ``id`` to put on the frame that moved the position here."""
        base = f"{self.kind}:{self.revision}:{self.order}"
        return f"{base}:{self.room}" if self.room else base


@dataclass
class MeetingState:
    """The meeting fields clients display, used to detect changes."""

    status: str
    summary_status: str
    index_status: str
    revision: int
    failure_reason: str | None

    def payload(self) -> dict[str, object]:
        """JSON form sent in ``status`` events."""
        return {
            "status": self.status,
            "summary_status": self.summary_status,
            "index_status": self.index_status,
            "transcript_revision": self.revision,
            "failure_reason": self.failure_reason,
        }


async def read_state(meeting_id: uuid.UUID) -> MeetingState | None:
    """Current state of the meeting, or None when it no longer exists."""
    async with async_session_factory() as db:
        row = await db.execute(
            select(
                MeetingModel.status,
                MeetingModel.summary_status,
                MeetingModel.index_status,
                MeetingModel.transcript_revision,
                MeetingModel.failure_reason,
                MeetingModel.is_deleted,
            ).where(MeetingModel.id == meeting_id)
        )
        found = row.one_or_none()
    if found is None or found.is_deleted:
        return None
    return MeetingState(found[0], found[1], found[2], found[3], found[4])


async def final_batch(meeting_id: uuid.UUID, after_order: int) -> list[dict[str, object]]:
    """Up to ``BATCH_SIZE`` official segments after ``after_order``; redacted text is already masked."""
    async with async_session_factory() as db:
        rows = (
            await db.scalars(
                select(TranscriptSegmentModel)
                .where(
                    TranscriptSegmentModel.meeting_id == meeting_id,
                    TranscriptSegmentModel.sequence_order > after_order,
                )
                .order_by(TranscriptSegmentModel.sequence_order)
                .limit(BATCH_SIZE)
            )
        ).all()
    return [
        TranscriptSegmentResponse.model_validate(row).model_dump(
            mode="json",
            include={
                "id",
                "speaker_label",
                "speaker_id",
                "start_time",
                "end_time",
                "content",
                "sequence_order",
                "redacted",
            },
        )
        for row in rows
    ]


async def draft_batch(meeting_id: uuid.UUID, after_order: int) -> list[dict[str, object]]:
    """Up to ``BATCH_SIZE`` draft segments after ``after_order``."""
    async with async_session_factory() as db:
        rows = await DraftSegmentService(db).list_after(meeting_id, after_order, BATCH_SIZE)
    return [
        {
            "id": str(row.id), "sequence_order": row.sequence_order, "start_time": row.start_time,
            "end_time": row.end_time, "content": row.content, "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


async def has_final_segments(meeting_id: uuid.UUID) -> bool:
    """Whether the official transcript exists."""
    async with async_session_factory() as db:
        return await DraftSegmentService(db).final_exists(meeting_id)


async def collect_frames(
    meeting_id: uuid.UUID, state: MeetingState | None, position: StreamPosition
) -> tuple[list[str], MeetingState | None, StreamPosition]:
    """Read the meeting and build the frames the client is missing.

    Args:
        meeting_id: Meeting to read.
        state: State the client was last told about (None before the first read).
        position: Segments the client already has.

    Returns:
        ``(frames, new_state, new_position)``. ``new_state`` is None when the meeting is gone.
    """
    current = await read_state(meeting_id)
    if current is None:
        return [format_event("gone", {})], None, position
    frames: list[str] = []
    if state is None or state != current:
        frames.append(format_event("status", current.payload()))
        if state is None or state.summary_status != current.summary_status:
            frames.append(format_event("summary.status", {"summary_status": current.summary_status}))
        if state is None or state.index_status != current.index_status:
            frames.append(format_event("index.status", {"index_status": current.index_status}))
    if await has_final_segments(meeting_id):
        if position.kind != "final" or position.revision != current.revision:
            if position.kind == "final" or position.order > 0:
                frames.append(format_event("transcript.replaced", {"revision": current.revision}))
            position = StreamPosition("final", current.revision, 0, position.room)
        while batch := await final_batch(meeting_id, position.order):
            position = StreamPosition(
                "final", current.revision, int(batch[-1]["sequence_order"]), position.room
            )
            payload = {"kind": "final", "revision": current.revision, "items": batch}
            frames.append(format_event("segment", payload, position.event_id()))
            if len(batch) < BATCH_SIZE:
                break
    else:
        if position.kind != "draft":
            position = StreamPosition("draft", 0, 0, position.room)
        while batch := await draft_batch(meeting_id, position.order):
            position = StreamPosition("draft", 0, int(batch[-1]["sequence_order"]), position.room)
            payload = {"kind": "draft", "revision": 0, "items": batch}
            frames.append(format_event("segment", payload, position.event_id()))
            if len(batch) < BATCH_SIZE:
                break
    return frames, current, position


async def collect_room_frames(
    meeting_id: uuid.UUID, position: StreamPosition
) -> tuple[list[str], StreamPosition]:
    """Frames for room events after the client's room cursor, at most ``ROOM_BATCH`` per call.

    Args:
        meeting_id: Meeting whose room is followed.
        position: What the client already has.

    Returns:
        ``(frames, new_position)``.
    """
    async with async_session_factory() as db:
        events = await RoomEvents(db).since(meeting_id, position.room, ROOM_BATCH)
    frames: list[str] = []
    for row in events:
        position = StreamPosition(position.kind, position.revision, position.order, row.id)
        frames.append(
            format_event(
                "room",
                {
                    "id": row.id,
                    "kind": row.kind,
                    "actor_id": str(row.actor_id) if row.actor_id else None,
                    "payload": (
                        {"id": row.payload.get("id")} if row.kind == "chat.message" else row.payload
                    ),
                    "created_at": row.created_at.isoformat(),
                },
                position.event_id(),
            )
        )
    return frames, position


async def read_progress(meeting_id: uuid.UUID, state: MeetingState) -> ProcessingProgress | None:
    """Estimated processing progress of the meeting, or None when it is not being processed."""
    subject = ProgressSubject(meeting_id, state.status, state.summary_status, state.index_status)
    async with async_session_factory() as db:
        found = await load_progress(db, [subject])
    return found.get(meeting_id)


def progress_frame(progress: ProcessingProgress) -> str:
    """The ``progress`` event for an estimate."""
    return format_event("progress", {"percent": progress.percent, "stage": progress.stage})


async def touch_presence(meeting_id: uuid.UUID, user_id: uuid.UUID) -> None:
    """Record that a participant's browser is following the room (one UPDATE)."""
    async with async_session_factory() as db:
        await db.execute(
            update(MeetingParticipantModel)
            .where(
                MeetingParticipantModel.meeting_id == meeting_id,
                MeetingParticipantModel.user_id == user_id,
            )
            .values(last_seen_at=utc_now())
        )
        await db.commit()


async def stream_meeting_events(
    meeting_id: uuid.UUID,
    last_event_id: str | None = None,
    poll_seconds: float | None = None,
    presence_user_id: uuid.UUID | None = None,
    actor: Actor | None = None,
) -> AsyncIterator[str]:
    """Yield SSE frames for a meeting until the client disconnects or the meeting is deleted.

    Args:
        meeting_id: Meeting to follow; the caller has already checked VIEW access.
        last_event_id: ``Last-Event-ID`` sent by a reconnecting client.
        poll_seconds: Longest wait between reads when no wake-up arrives.
        presence_user_id: Participant whose ``last_seen_at`` is refreshed every 15 s while connected.

    Yields:
        SSE frames.
    """
    interval = poll_seconds or settings.events_poll_seconds
    state: MeetingState | None = None
    last_progress: ProcessingProgress | None = None
    position = StreamPosition.parse(last_event_id)
    next_presence = 0.0
    async with MeetingWakeups(meeting_id) as wakeups:
        while True:
            if actor is not None:
                async with async_session_factory() as db:
                    try:
                        await MeetingAccessPolicy(db).require(actor, meeting_id, Permission.VIEW)
                    except (NotFoundError, PermissionDeniedError):
                        yield format_event("gone", {})
                        return
            frames, state, position = await collect_frames(meeting_id, state, position)
            for frame in frames:
                yield frame
            if state is None:
                return
            room_frames, position = await collect_room_frames(meeting_id, position)
            for frame in room_frames:
                yield frame
            if presence_user_id is not None and time.monotonic() >= next_presence:
                await touch_presence(meeting_id, presence_user_id)
                next_presence = time.monotonic() + PRESENCE_SECONDS
            progress = await read_progress(meeting_id, state)
            if progress is not None and progress != last_progress:
                yield progress_frame(progress)
            last_progress = progress
            await wakeups.wait(interval if progress is None else min(interval, PROGRESS_TICK_SECONDS))
