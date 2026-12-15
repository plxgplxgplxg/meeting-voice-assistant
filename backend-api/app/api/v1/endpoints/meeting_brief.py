from typing import Any

from fastapi import APIRouter

from app.api.deps import (
    AccessPolicy,
    AIClient,
    CurrentUser,
    DbSession,
    MeetingForEdit,
    MeetingForView,
    RoomServiceDep,
)
from app.schemas.room import AgendaItemIn, AgendaItemResponse, AgendaUpdate
from app.services.assistant.brief import BriefService

router = APIRouter(prefix="/meetings/{meeting_id}", tags=["Meeting brief"])


@router.get("/brief")
async def read_brief(
    meeting: MeetingForView,
    user: CurrentUser,
    db: DbSession,
    policy: AccessPolicy,
    ai: AIClient,
) -> dict[str, Any]:
    """Get a brief based on earlier meetings that the requester can view."""
    return await BriefService(db, policy, ai).get(meeting, user)


@router.post("/brief:apply-agenda", response_model=list[AgendaItemResponse])
async def apply_brief_agenda(
    meeting: MeetingForEdit,
    user: CurrentUser,
    body: AgendaUpdate,
    room: RoomServiceDep,
) -> list[AgendaItemResponse]:
    """Append approved brief suggestions to the room agenda."""
    rows = await room.list_agenda(meeting.id)
    existing = [
        AgendaItemIn.model_validate(AgendaItemResponse.model_validate(row).model_dump()) for row in rows
    ]
    known = {item.title.casefold() for item in existing}
    for item in body.items:
        key = item.title.casefold()
        if key not in known and len(existing) < 100:
            existing.append(item.model_copy(update={"source": "brief"}))
            known.add(key)
    return [
        AgendaItemResponse.model_validate(row) for row in await room.replace_agenda(meeting, user, existing)
    ]
