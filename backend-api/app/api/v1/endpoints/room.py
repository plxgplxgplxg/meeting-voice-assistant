import contextlib
import uuid

from fastapi import APIRouter, BackgroundTasks, Query, Request, status

from app.api.deps import (
    AccessPolicy,
    ActorDep,
    CurrentUser,
    DbSession,
    MeetingForEdit,
    MeetingForView,
    ParticipantServiceDep,
    RoomEventsDep,
    RoomServiceDep,
    TurnServiceDep,
)
from app.api.v1.endpoints.participants import describe as describe_participants
from app.core.clock import utc_now
from app.core.errors import PermissionDeniedError
from app.domain.enums import Permission
from app.models.meeting import MeetingModel
from app.models.room import MeetingMessageModel
from app.schemas.room import (
    AgendaItemResponse,
    AgendaUpdate,
    HighlightCreate,
    HighlightResponse,
    MessageCreate,
    MessageResponse,
    NoteResponse,
    NoteUpdate,
    RoomSnapshot,
    TurnOpenRequest,
    TurnPassRequest,
    TurnRequestResponse,
    TurnResponse,
)

router = APIRouter(prefix="/meetings/{meeting_id}", tags=["Meeting room"])

CLOSE_TURN_PASSED = 4410


async def close_recorder_socket(request: Request, meeting_id: uuid.UUID, user_id: uuid.UUID | None) -> None:
    """Close the recording socket of the user who just lost the turn, with code 4410.

    Args:
        request: Current request, giving access to the process-wide socket registry.
        meeting_id: Meeting whose recording changed hands.
        user_id: Previous recorder; sockets of other users are left alone.
    """
    registry = getattr(request.app.state, "live_connections", {})
    websocket = registry.get(meeting_id)
    if websocket is None or user_id is None:
        return
    if getattr(websocket.state, "user_id", None) != user_id:
        return
    with contextlib.suppress(Exception):
        await websocket.close(code=CLOSE_TURN_PASSED)


async def author_names(service: RoomServiceDep, user_ids: set[uuid.UUID]) -> dict[uuid.UUID, str]:
    """Display names for chat authors."""
    from sqlalchemy import select

    from app.models.user import UserModel

    if not user_ids:
        return {}
    rows = await service.session.execute(
        select(UserModel.id, UserModel.full_name).where(UserModel.id.in_(user_ids))
    )
    return {uid: name for uid, name in rows}


async def describe_messages(
    service: RoomServiceDep, meeting: MeetingModel, messages: list[MeetingMessageModel]
) -> list[MessageResponse]:
    """Map chat rows to responses with author names."""
    ids = {m.author_id for m in messages if m.author_id} | {m.asked_by for m in messages if m.asked_by}
    names = await author_names(service, {i for i in ids if i})
    quotes = await service.current_quotes(meeting, messages)
    return [
        MessageResponse.model_validate(m).model_copy(
            update={
                "author_name": names.get(m.author_id) if m.author_id else None,
                "asked_by_name": names.get(m.asked_by) if m.asked_by else None,
                "quote_text": quotes.get(m.quote_segment_order)
                if m.quote_segment_order is not None
                else None,
            }
        )
        for m in messages
    ]


@router.get("/room", response_model=RoomSnapshot)
async def room_snapshot(
    meeting: MeetingForView,
    participants: ParticipantServiceDep,
    turns: TurnServiceDep,
    room: RoomServiceDep,
    events: RoomEventsDep,
) -> RoomSnapshot:
    """Everything needed to render the room; open the event stream with ``last_event_id`` afterwards."""
    open_turn = await turns.current(meeting.id)
    return RoomSnapshot(
        meeting_id=meeting.id,
        phase=meeting.phase.value,
        ai_enabled=meeting.ai_enabled,
        participants=describe_participants(await participants.list_for(meeting.id)),
        open_turn=TurnResponse.model_validate(open_turn) if open_turn else None,
        turns=[TurnResponse.model_validate(t) for t in await turns.list_turns(meeting.id)],
        pending_requests=[
            TurnRequestResponse.model_validate(r) for r in await turns.pending_requests(meeting.id)
        ],
        agenda=[AgendaItemResponse.model_validate(a) for a in await room.list_agenda(meeting.id)],
        highlights=[HighlightResponse.model_validate(h) for h in await room.list_highlights(meeting.id)],
        last_event_id=await events.latest_id(meeting.id),
        server_time=utc_now(),
    )


@router.get("/turns", response_model=list[TurnResponse])
async def list_turns(meeting: MeetingForView, turns: TurnServiceDep) -> list[TurnResponse]:
    """Recording turns of a meeting in order."""
    return [TurnResponse.model_validate(t) for t in await turns.list_turns(meeting.id)]


@router.post("/turns", response_model=TurnResponse, status_code=status.HTTP_201_CREATED)
async def open_turn(
    payload: TurnOpenRequest,
    meeting: MeetingForEdit,
    user: CurrentUser,
    turns: TurnServiceDep,
    db: DbSession,
) -> TurnResponse:
    """Start recording a part of the meeting; fails with TURN_ALREADY_OPEN if someone else records."""
    result = TurnResponse.model_validate(await turns.open_turn(meeting, user.id, payload.label))
    await db.commit()
    return result


@router.post("/turns:request", response_model=TurnRequestResponse, status_code=status.HTTP_201_CREATED)
async def request_turn(
    meeting: MeetingForEdit,
    user: CurrentUser,
    turns: TurnServiceDep,
    db: DbSession,
) -> TurnRequestResponse:
    """Ask for the next recording turn."""
    result = TurnRequestResponse.model_validate(await turns.request_turn(meeting, user.id))
    await db.commit()
    return result


@router.delete("/turns:request", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_turn_request(meeting: MeetingForEdit, user: CurrentUser, turns: TurnServiceDep) -> None:
    """Withdraw the caller's request for the next turn."""
    await turns.cancel_request(meeting, user.id)


@router.post("/turns:pass", response_model=TurnResponse)
async def pass_turn(
    payload: TurnPassRequest,
    request: Request,
    meeting: MeetingForEdit,
    user: CurrentUser,
    actor: ActorDep,
    policy: AccessPolicy,
    turns: TurnServiceDep,
    background: BackgroundTasks,
    db: DbSession,
) -> TurnResponse:
    """Hand the recording to another participant (the recorder or the host)."""
    is_host = await policy.granted_permission(actor, meeting) == Permission.MANAGE
    turn, previous = await turns.pass_turn(meeting, user.id, is_host, payload.to_user_id, payload.label)
    await db.commit()
    background.add_task(close_recorder_socket, request, meeting.id, previous)
    return TurnResponse.model_validate(turn)


@router.post("/turns:stop", response_model=TurnResponse)
async def stop_turn(
    request: Request,
    meeting: MeetingForEdit,
    user: CurrentUser,
    actor: ActorDep,
    policy: AccessPolicy,
    turns: TurnServiceDep,
    background: BackgroundTasks,
    db: DbSession,
) -> TurnResponse:
    """Stop the open turn (the recorder, or the host)."""
    is_host = await policy.granted_permission(actor, meeting) == Permission.MANAGE
    turn, previous = await turns.stop_turn(meeting, user.id, is_host)
    await db.commit()
    background.add_task(close_recorder_socket, request, meeting.id, previous)
    return TurnResponse.model_validate(turn)


@router.post("/turns:revoke", response_model=TurnResponse)
async def revoke_turn(
    request: Request,
    meeting: MeetingForEdit,
    user: CurrentUser,
    actor: ActorDep,
    policy: AccessPolicy,
    turns: TurnServiceDep,
    background: BackgroundTasks,
    db: DbSession,
) -> TurnResponse:
    """Take the recording away from whoever holds it (host only)."""
    if await policy.granted_permission(actor, meeting) != Permission.MANAGE:
        raise PermissionDeniedError("Only the host can revoke a turn.", code="NOT_HOST")
    turn, previous = await turns.stop_turn(meeting, user.id, True)
    await db.commit()
    background.add_task(close_recorder_socket, request, meeting.id, previous)
    return TurnResponse.model_validate(turn)


@router.get("/messages", response_model=list[MessageResponse])
async def list_messages(
    meeting: MeetingForView,
    room: RoomServiceDep,
    before_id: uuid.UUID | None = None,
    limit: int = Query(default=50, ge=1, le=100),
) -> list[MessageResponse]:
    """Chat messages, oldest first within the page."""
    return await describe_messages(room, meeting, await room.list_messages(meeting.id, before_id, limit))


@router.post("/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def post_message(
    payload: MessageCreate, meeting: MeetingForEdit, user: CurrentUser, room: RoomServiceDep
) -> MessageResponse:
    """Send a chat message, optionally quoting a transcript line."""
    message = await room.post_message(meeting, user, payload.body, payload.quote_segment_order)
    return (await describe_messages(room, meeting, [message]))[0]


@router.delete("/messages/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_message(
    message_id: uuid.UUID,
    meeting: MeetingForView,
    user: CurrentUser,
    actor: ActorDep,
    policy: AccessPolicy,
    room: RoomServiceDep,
) -> None:
    """Delete a chat message (its author, or the host)."""
    is_host = await policy.granted_permission(actor, meeting) == Permission.MANAGE
    await room.delete_message(meeting, message_id, user, is_host)


@router.get("/notes", response_model=NoteResponse)
async def get_notes(meeting: MeetingForView, room: RoomServiceDep) -> NoteResponse:
    """The shared note (empty with version 0 before the first edit)."""
    note = await room.get_note(meeting.id)
    if note is None:
        return NoteResponse(content="", version=0)
    return NoteResponse(
        content=note.content, version=note.version, updated_by=note.updated_by, updated_at=note.updated_at
    )


@router.put("/notes", response_model=NoteResponse)
async def put_notes(
    payload: NoteUpdate, meeting: MeetingForEdit, user: CurrentUser, room: RoomServiceDep
) -> NoteResponse:
    """Save the shared note; a stale ``version`` fails with NOTE_VERSION_CONFLICT and the current note."""
    note = await room.put_note(meeting, user, payload.content, payload.version)
    return NoteResponse(
        content=note.content, version=note.version, updated_by=note.updated_by, updated_at=note.updated_at
    )


@router.get("/agenda", response_model=list[AgendaItemResponse])
async def get_agenda(meeting: MeetingForView, room: RoomServiceDep) -> list[AgendaItemResponse]:
    """Agenda lines in order."""
    return [AgendaItemResponse.model_validate(a) for a in await room.list_agenda(meeting.id)]


@router.put("/agenda", response_model=list[AgendaItemResponse])
async def put_agenda(
    payload: AgendaUpdate, meeting: MeetingForEdit, user: CurrentUser, room: RoomServiceDep
) -> list[AgendaItemResponse]:
    """Replace the agenda."""
    items = await room.replace_agenda(meeting, user, payload.items)
    return [AgendaItemResponse.model_validate(a) for a in items]


@router.post("/highlights", response_model=HighlightResponse, status_code=status.HTTP_201_CREATED)
async def create_highlight(
    payload: HighlightCreate, meeting: MeetingForEdit, user: CurrentUser, room: RoomServiceDep
) -> HighlightResponse:
    """Mark or comment on a transcript line."""
    highlight = await room.add_highlight(meeting, user, payload.segment_order, payload.kind, payload.body)
    return HighlightResponse.model_validate(highlight)
