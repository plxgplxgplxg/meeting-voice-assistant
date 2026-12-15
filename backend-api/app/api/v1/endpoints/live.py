import asyncio
import contextlib
import uuid
from collections.abc import Callable
from typing import Annotated

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, WebSocket, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    CurrentUser,
    LiveSessionServiceDep,
    MeetingForEdit,
    SessionFactory,
    SessionFactoryDep,
    Storage,
    TurnServiceDep,
    authenticate_access_token,
    get_live_connector,
    get_live_encoder,
)
from app.clients.live_asr_client import LiveAsrConnector
from app.core.errors import DomainError, PermissionDeniedError
from app.domain.actor import Actor
from app.domain.enums import Permission
from app.models.live import LiveSessionModel
from app.schemas.live import LiveFinalizeResponse, LiveSessionResponse, LiveSessionStartRequest
from app.services.access_policy import MeetingAccessPolicy
from app.services.billing.quota_service import QuotaService
from app.services.live.ingest import LiveIngest, remaining_plan_seconds
from app.services.live.session_service import LiveSessionService, PcmEncoder
from app.services.live.turn_service import TurnService
from app.services.meeting_events import notify_meeting
from app.services.processing.jobs import JobService

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Live recording"])

AUTH_TIMEOUT_SECONDS = 10.0
CLOSE_POLICY = 1008
CLOSE_REPLACED = 4409
CLOSE_NOT_YOUR_TURN = 4403


def connection_registry(websocket: WebSocket) -> dict[uuid.UUID, WebSocket]:
    """Open recording sockets of this process by meeting id, created on first use."""
    state = websocket.app.state
    if not hasattr(state, "live_connections"):
        state.live_connections = {}
    return state.live_connections


def to_response(live: LiveSessionModel, title: str) -> LiveSessionResponse:
    """Map a live session row to its API representation."""
    return LiveSessionResponse(
        meeting_id=live.meeting_id,
        session_id=live.id,
        title=title,
        status=live.status,
        audio_seconds=live.audio_seconds,
        last_seq=live.last_seq,
        created_at=live.created_at,
        last_seen_at=live.last_seen_at,
    )


@router.post("/live/sessions", response_model=LiveSessionResponse, status_code=status.HTTP_201_CREATED)
async def start_live_session(
    payload: LiveSessionStartRequest, user: CurrentUser, service: LiveSessionServiceDep
) -> LiveSessionResponse:
    """Create a meeting in the ``recording`` state; connect to its WebSocket to stream audio."""
    meeting, live = await service.start(user, payload.title)
    return to_response(live, meeting.title)


@router.get("/live/sessions", response_model=list[LiveSessionResponse])
async def list_open_live_sessions(
    user: CurrentUser, service: LiveSessionServiceDep
) -> list[LiveSessionResponse]:
    """Recordings of the caller that can still be continued or finished (FR-REC-07)."""
    return [to_response(live, meeting.title) for live, meeting in await service.open_sessions(user)]


@router.get("/meetings/{meeting_id}/live-session", response_model=LiveSessionResponse)
async def read_recording_session(
    meeting: MeetingForEdit,
    user: CurrentUser,
    service: LiveSessionServiceDep,
    turns: TurnServiceDep,
) -> LiveSessionResponse:
    """Return the current recorder's session and last acknowledged frame."""
    live = await service.get(meeting.id)
    turn = await turns.current(meeting.id)
    holder = turn.recorder_user_id if turn else (live.user_id if meeting.join_code is None else None)
    if holder != user.id:
        raise PermissionDeniedError("It is not your turn to record.", code="NOT_YOUR_TURN")
    return to_response(live, meeting.title)


@router.post("/meetings/{meeting_id}/live:finalize", response_model=LiveFinalizeResponse)
async def finalize_live_session(
    meeting: MeetingForEdit,
    service: LiveSessionServiceDep,
    storage: Storage,
    background: BackgroundTasks,
) -> LiveFinalizeResponse:
    """Finish a recording: join the stored audio and start official processing.

    A recording with no audio is discarded. Repeating the call returns the same result.
    """
    live = await service.get(meeting.id)
    parts = live.parts_count
    audio, discarded = await service.finalize(meeting)
    if audio is not None:
        background.add_task(service.delete_parts, meeting.id, parts)
        background.add_task(notify_meeting, meeting.id)
    return LiveFinalizeResponse(
        meeting_id=meeting.id,
        status=meeting.status,
        audio_file_id=audio.id if audio else None,
        discarded=discarded,
    )


async def authorize_socket(
    websocket: WebSocket,
    meeting_id: uuid.UUID,
    factory: SessionFactory,
    service_for: Callable[[AsyncSession], LiveSessionService],
) -> uuid.UUID | None:
    """Read the first message, authenticate it and attach to the session.

    Args:
        websocket: Accepted connection.
        meeting_id: Meeting in the URL.
        factory: Opens short database sessions.
        service_for: Builds the live service for a session.

    Returns:
        The user id when the client may record into the meeting; otherwise None, after the client
        received an ``error`` message and the socket was closed.
    """
    try:
        first = await asyncio.wait_for(websocket.receive_json(), timeout=AUTH_TIMEOUT_SECONDS)
        token = str(first.get("token", "")) if isinstance(first, dict) else ""
    except (TimeoutError, ValueError, RuntimeError):
        await websocket.close(code=CLOSE_POLICY)
        return None
    async with factory() as db:
        try:
            user = await authenticate_access_token(token, db, websocket.app.state.ephemeral_store)
            meeting = await MeetingAccessPolicy(db).require(
                Actor(user_id=user.id), meeting_id, Permission.EDIT
            )
            live_service = service_for(db)
            live = await live_service.get(meeting.id)
            current = await TurnService(db).current(meeting.id)
            holder = (
                current.recorder_user_id
                if current
                else (live.user_id if meeting.join_code is None else None)
            )
            if holder != user.id:
                raise PermissionDeniedError("It is not your turn to record.", code="NOT_YOUR_TURN")
            await live_service.attach(meeting)
            await db.commit()
            return user.id
        except DomainError as exc:
            await websocket.send_json({"type": "error", "code": exc.code, "message": exc.message})
            denied = isinstance(exc, PermissionDeniedError)
            await websocket.close(code=CLOSE_NOT_YOUR_TURN if denied else CLOSE_POLICY)
            return None


@router.websocket("/meetings/{meeting_id}/live")
async def live_socket(
    websocket: WebSocket,
    meeting_id: uuid.UUID,
    factory: SessionFactoryDep,
    storage: Storage,
    connector: Annotated[LiveAsrConnector, Depends(get_live_connector)],
    encoder: Annotated[PcmEncoder | None, Depends(get_live_encoder)],
) -> None:
    """Stream microphone audio into a recording and receive the draft transcript.

    The first message must be ``{"token": "<access token>"}``; see ``LiveIngest`` for the rest of
    the protocol. A newer connection to the same recording replaces the older one.
    """
    await websocket.accept()

    def service_for(db: AsyncSession) -> LiveSessionService:
        return LiveSessionService(db, storage, QuotaService(db), JobService(db), encoder)

    user_id = await authorize_socket(websocket, meeting_id, factory, service_for)
    if user_id is None:
        return
    websocket.state.user_id = user_id
    registry = connection_registry(websocket)
    previous = registry.get(meeting_id)
    registry[meeting_id] = websocket
    if previous is not None:
        with contextlib.suppress(Exception):
            await previous.close(code=CLOSE_REPLACED)

    ingest = LiveIngest(
        meeting_id,
        user_id,
        factory,
        service_for,
        remaining_plan_seconds,
        connector,
        still_owner=lambda: registry.get(meeting_id) is websocket,
    )
    try:
        await ingest.run(websocket)
    finally:
        if registry.get(meeting_id) is websocket:
            registry.pop(meeting_id, None)
        with contextlib.suppress(Exception):
            await websocket.close()
