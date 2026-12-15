from typing import Annotated

from fastapi import APIRouter, Header
from fastapi.responses import StreamingResponse

from app.api.deps import ActorDep, CurrentUser, DbSession, MeetingForView
from app.core.config import settings
from app.core.database import release_connection
from app.schemas.live import DraftSegmentResponse
from app.services.draft_service import DraftSegmentService
from app.services.meeting_event_stream import stream_meeting_events
from app.services.meeting_progress_stream import stream_user_progress
from app.services.sse import with_keepalive

router = APIRouter(tags=["Meeting events"])

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"}


@router.get("/meetings/{meeting_id}/events")
async def meeting_events(
    meeting: MeetingForView,
    db: DbSession,
    actor: ActorDep,
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
) -> StreamingResponse:
    """Follow a meeting as Server-Sent Events (FR-PROC-08..10).

    Events: ``status``, ``summary.status``, ``index.status``, ``progress`` (estimated percent while the
    meeting is processed), ``segment`` (a batch of up to 50 ``draft`` or ``final`` segments),
    ``room`` (appended room events: participants, turns, chat, cards), ``transcript.replaced`` and
    ``gone``. A client that connects in the middle receives everything that exists first, then
    follows changes. Send the token in the ``Authorization`` header (or ``X-Meeting-Share``),
    never in the URL.
    """
    await release_connection(db)
    return StreamingResponse(
        with_keepalive(
            stream_meeting_events(meeting.id, last_event_id, presence_user_id=actor.user_id, actor=actor),
            settings.sse_keepalive_seconds,
        ),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


@router.get("/meeting-progress/events")
async def meeting_progress_events(user: CurrentUser, db: DbSession) -> StreamingResponse:
    """Follow the processing progress of every meeting the caller can see (for the meeting list).

    Events: ``progress`` (``meeting_id``, ``status``, ``summary_status``, ``index_status`` and the
    ``progress`` estimate, sent when they change) and ``settled`` (``meeting_id``, sent once a
    meeting stops being processed, after which the client reloads it). Nothing is sent while no
    meeting is being processed.
    """
    await release_connection(db)
    return StreamingResponse(
        with_keepalive(stream_user_progress(user.id), settings.sse_keepalive_seconds),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


@router.get("/meetings/{meeting_id}/draft-transcript", response_model=list[DraftSegmentResponse])
async def draft_transcript(meeting: MeetingForView, db: DbSession) -> list[DraftSegmentResponse]:
    """The draft transcript recognised so far (no speaker labels); empty once the official one exists."""
    rows = await DraftSegmentService(db).list_after(meeting.id)
    return [DraftSegmentResponse.model_validate(row) for row in rows]
