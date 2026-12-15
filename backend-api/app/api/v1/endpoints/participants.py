import uuid
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Query, status
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import (
    CurrentUser,
    DbSession,
    LifecycleServiceDep,
    MeetingForManage,
    MeetingForView,
    ParticipantServiceDep,
)
from app.core.clock import utc_now
from app.core.errors import NotFoundError
from app.domain.enums import ParticipantRole
from app.models.meeting import MeetingModel
from app.models.user import UserModel
from app.schemas.room import (
    InviteParticipantsRequest,
    JoinPreviewResponse,
    JoinRequest,
    JoinResponse,
    ParticipantResponse,
    ParticipantUpdateRequest,
)
from app.services.join_codes import normalize_join_code
from app.services.participant_service import ONLINE_WINDOW_SECONDS

router = APIRouter(prefix="/meetings", tags=["Participants"])


class MembershipResponse(BaseModel):
    """The caller's own standing in a meeting, readable even while waiting in the lobby."""

    meeting_id: uuid.UUID
    status: Literal["invited", "requested", "joined", "left", "declined", "none"]
    role: str | None = None


def describe(rows: list) -> list[ParticipantResponse]:
    """Map participant rows to responses, computing who is online."""
    online_after = utc_now() - timedelta(seconds=ONLINE_WINDOW_SECONDS)
    items = []
    for row in rows:
        item = ParticipantResponse.model_validate(row)
        item.online = row.last_seen_at is not None and row.last_seen_at >= online_after
        items.append(item)
    return items


@router.post("/join", response_model=JoinResponse)
async def join_meeting(
    payload: JoinRequest, user: CurrentUser, service: ParticipantServiceDep, db: DbSession
) -> JoinResponse:
    """Enter a meeting with its join code; outsiders may wait in the lobby for the host."""
    meeting, outcome = await service.join_by_code(user, payload.code)
    await db.commit()
    return JoinResponse(meeting_id=meeting.id, status=outcome, title=meeting.title)  # type: ignore[arg-type]


@router.get("/join-preview", response_model=JoinPreviewResponse)
async def preview_join(
    db: DbSession,
    user: CurrentUser,
    service: ParticipantServiceDep,
    code: str = Query(min_length=4, max_length=32),
) -> JoinPreviewResponse:
    """Show the title and host behind a code so the user can agree to be recorded first."""
    await service.count_attempt(user.id)
    meeting = await db.scalar(
        select(MeetingModel).where(
            MeetingModel.join_code == normalize_join_code(code),
            MeetingModel.is_deleted.is_(False),
            MeetingModel.cancelled_at.is_(None),
        )
    )
    if meeting is None:
        raise NotFoundError("No meeting matches this code.", code="JOIN_CODE_INVALID")
    host = await db.get(UserModel, meeting.host_id) if meeting.host_id else None
    return JoinPreviewResponse(
        meeting_id=meeting.id,
        title=meeting.title,
        host_name=host.full_name if host else "",
        phase=meeting.phase.value,
        lobby_enabled=meeting.lobby_enabled,
    )


@router.get("/{meeting_id}/membership", response_model=MembershipResponse)
async def my_membership(
    meeting_id: uuid.UUID, user: CurrentUser, service: ParticipantServiceDep
) -> MembershipResponse:
    """The caller's own participation state, used by the lobby screen to poll for admission."""
    row = await service.for_user(meeting_id, user.id)
    if row is None:
        return MembershipResponse(meeting_id=meeting_id, status="none")
    return MembershipResponse(meeting_id=meeting_id, status=row.status, role=row.role)  # type: ignore[arg-type]


@router.get("/{meeting_id}/participants", response_model=list[ParticipantResponse])
async def list_participants(
    meeting: MeetingForView, service: ParticipantServiceDep
) -> list[ParticipantResponse]:
    """People of a meeting with their attendance state."""
    return describe(await service.list_for(meeting.id))


@router.post(
    "/{meeting_id}/participants",
    response_model=list[ParticipantResponse],
    status_code=status.HTTP_201_CREATED,
)
async def invite_participants(
    payload: InviteParticipantsRequest,
    meeting: MeetingForManage,
    user: CurrentUser,
    service: ParticipantServiceDep,
    lifecycle: LifecycleServiceDep,
    db: DbSession,
) -> list[ParticipantResponse]:
    """Invite people by email and send the scheduled or live room link."""
    emails = [str(e) for e in payload.emails]
    created = await service.invite(meeting, user, emails, ParticipantRole(payload.role))
    if created and meeting.phase in {"scheduled", "live"}:
        await lifecycle.ensure_join_code(meeting)
        await lifecycle.notify_invitees(meeting, user, created)
    response = describe(created)
    await db.commit()
    return response


@router.patch("/{meeting_id}/participants/{participant_id}", response_model=ParticipantResponse)
async def update_participant(
    participant_id: uuid.UUID,
    payload: ParticipantUpdateRequest,
    meeting: MeetingForManage,
    service: ParticipantServiceDep,
    db: DbSession,
) -> ParticipantResponse:
    """Change a participant's role (host only)."""
    row = await service.set_role(meeting, participant_id, ParticipantRole(payload.role))
    response = describe([row])[0]
    await db.commit()
    return response


@router.delete("/{meeting_id}/participants/{participant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_participant(
    participant_id: uuid.UUID, meeting: MeetingForManage, service: ParticipantServiceDep
) -> None:
    """Remove a participant (host only)."""
    await service.remove(meeting, participant_id)


@router.post("/{meeting_id}/participants/{participant_id}:admit", response_model=ParticipantResponse)
async def admit_participant(
    participant_id: uuid.UUID,
    meeting: MeetingForManage,
    user: CurrentUser,
    service: ParticipantServiceDep,
    db: DbSession,
) -> ParticipantResponse:
    """Let a person waiting in the lobby in (host only)."""
    response = describe([await service.admit(meeting, participant_id, user)])[0]
    await db.commit()
    return response


@router.post("/{meeting_id}/participants/{participant_id}:deny", response_model=ParticipantResponse)
async def deny_participant(
    participant_id: uuid.UUID,
    meeting: MeetingForManage,
    user: CurrentUser,
    service: ParticipantServiceDep,
    db: DbSession,
) -> ParticipantResponse:
    """Refuse a person waiting in the lobby (host only)."""
    response = describe([await service.deny(meeting, participant_id, user)])[0]
    await db.commit()
    return response


@router.post("/{meeting_id}/consent", response_model=ParticipantResponse)
async def record_consent(
    meeting: MeetingForView,
    user: CurrentUser,
    service: ParticipantServiceDep,
    db: DbSession,
) -> ParticipantResponse:
    """Record that the caller agreed to be recorded and enter the room."""
    response = describe([await service.record_consent(meeting, user)])[0]
    await db.commit()
    return response
