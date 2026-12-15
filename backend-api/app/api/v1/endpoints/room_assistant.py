import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from app.api.deps import (
    AccessPolicy,
    AgentActionServiceDep,
    ChatServiceDep,
    ConversationServiceDep,
    CurrentUser,
    DbSession,
    MeetingForEdit,
    MeetingForView,
    RoomServiceDep,
)
from app.core.errors import NotFoundError, PermissionDeniedError
from app.domain.actor import Actor
from app.domain.enums import ParticipantStatus
from app.models.agent import (
    AgentActionModel,
    AgentCardDismissalModel,
    AgentConversationModel,
    AgentMessageModel,
    AgentRoomCardModel,
)
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.turn import RecordingTurnModel
from app.schemas.agent import AgentActionResponse, ProposalRequest
from app.schemas.meeting_proposal import MeetingProposalData, ProposedTask
from app.schemas.room import MessageResponse
from app.services.assistant.room_cards import RoomCardService
from app.services.workspace_search.ranking import tokenize

router = APIRouter(prefix="/meetings/{meeting_id}/room", tags=["Room assistant"])


class CardResponse(BaseModel):
    """One proactive card visible to the caller."""

    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    kind: str
    payload: dict[str, Any]
    created_at: datetime


class DismissRequest(BaseModel):
    """Dismiss a card or mute its kind for this room."""

    mute_kind: bool = False


class ShareRequest(BaseModel):
    """Identify the caller's private assistant answer to share."""

    message_id: uuid.UUID


@router.get("/cards", response_model=list[CardResponse])
async def list_cards(meeting: MeetingForView, user: CurrentUser, db: DbSession) -> list[CardResponse]:
    """List proactive cards the caller can see."""
    if not meeting.ai_enabled:
        return []
    return [
        CardResponse.model_validate(card) for card in await RoomCardService(db).visible(meeting.id, user.id)
    ]


@router.post("/cards/{card_id}:dismiss", status_code=204)
async def dismiss_card(
    card_id: uuid.UUID,
    body: DismissRequest,
    meeting: MeetingForView,
    user: CurrentUser,
    db: DbSession,
) -> None:
    """Hide a single card or mute future cards of its kind."""
    card = await db.get(AgentRoomCardModel, card_id)
    if card is None or card.meeting_id != meeting.id:
        raise NotFoundError("Card not found.", code="ROOM_CARD_NOT_FOUND")
    row = await db.get(AgentCardDismissalModel, (card_id, user.id))
    if row is None:
        row = AgentCardDismissalModel(card_id=card_id, user_id=user.id)
        db.add(row)
    row.muted_kind = bool(row.muted_kind) or body.mute_kind
    await db.flush()


@router.post("/cards/{card_id}:propose-tasks", response_model=AgentActionResponse, status_code=201)
async def propose_card_tasks(
    card_id: uuid.UUID,
    meeting: MeetingForEdit,
    user: CurrentUser,
    db: DbSession,
    actions: AgentActionServiceDep,
    conversations: ConversationServiceDep,
) -> AgentActionResponse:
    """Preview recorded commitments as tasks with transcript references before applying."""
    if not meeting.ai_enabled:
        raise PermissionDeniedError("Room assistant is disabled.", code="ROOM_AI_DISABLED")
    card = await db.get(AgentRoomCardModel, card_id, with_for_update=True)
    if card is None or card.meeting_id != meeting.id or card.kind != "turn_recap":
        raise NotFoundError("Card not found.", code="ROOM_CARD_NOT_FOUND")
    previous = await db.scalar(
        select(AgentActionModel)
        .where(
            AgentActionModel.meeting_id == meeting.id,
            AgentActionModel.user_id == user.id,
            AgentActionModel.status.in_(["proposed", "applied"]),
            AgentActionModel.payload["room_card_id"].as_string() == str(card.id),
        )
        .limit(1)
    )
    if previous:
        return AgentActionResponse.model_validate(previous)
    turn = await db.get(RecordingTurnModel, card.turn_id) if card.turn_id is not None else None
    participants = list(
        await db.scalars(
            select(MeetingParticipantModel).where(
                MeetingParticipantModel.meeting_id == meeting.id,
                MeetingParticipantModel.user_id.is_not(None),
                MeetingParticipantModel.status == ParticipantStatus.JOINED,
            )
        )
    )
    proposals = []
    for commitment in card.payload.get("commitments", []):
        words = tokenize(commitment["text"])
        matches = []
        for participant in participants:
            name = tokenize(participant.display_name)
            if name and (words[: len(name)] == name or words[:1] == name[-1:]):
                matches.append(participant.user_id)
        assignee = matches[0] if len(matches) == 1 else turn.recorder_user_id if turn else None
        if assignee is not None and any(person.user_id == assignee for person in participants):
            proposals.append(
                ProposedTask(
                    description=commitment["text"],
                    assignee_user_id=assignee,
                    source_segment_order=commitment["segment_order"],
                )
            )
    if not proposals:
        raise NotFoundError("No assignable commitments.", code="ROOM_CARD_NO_TASKS")
    conversation = await db.scalar(
        select(AgentConversationModel)
        .where(
            AgentConversationModel.user_id == user.id,
            AgentConversationModel.meeting_id == meeting.id,
            AgentConversationModel.scope == "live_meeting",
            AgentConversationModel.deleted_at.is_(None),
        )
        .order_by(AgentConversationModel.created_at.desc())
        .limit(1)
    )
    if conversation is None:
        conversation = await conversations.create(user.id, "live_meeting", meeting.id)
    request = ProposalRequest(
        kind="task_create",
        base_revision=meeting.transcript_revision,
        data=MeetingProposalData(tasks=proposals),
    )
    action = await actions.propose(Actor(user_id=user.id), conversation.id, meeting.id, request)
    action.payload = {**action.payload, "room_card_id": str(card.id)}
    response = AgentActionResponse.model_validate(action)
    await db.commit()
    return response


@router.post("/ai:share", response_model=MessageResponse, status_code=201)
async def share_answer(
    body: ShareRequest,
    meeting: MeetingForEdit,
    user: CurrentUser,
    db: DbSession,
    room: RoomServiceDep,
    chat: ChatServiceDep,
    policy: AccessPolicy,
) -> MessageResponse:
    """Share an answer from the caller's room-only conversation."""
    if not meeting.ai_enabled:
        raise PermissionDeniedError("Room assistant is disabled.", code="ROOM_AI_DISABLED")
    answer = await db.scalar(
        select(AgentMessageModel)
        .join(AgentConversationModel)
        .where(
            AgentMessageModel.id == body.message_id,
            AgentMessageModel.role == "assistant",
            AgentConversationModel.meeting_id == meeting.id,
            AgentConversationModel.user_id == user.id,
            AgentConversationModel.scope == "live_meeting",
            AgentConversationModel.deleted_at.is_(None),
        )
    )
    cutoff = await chat.redaction_cutoff(meeting.id)
    if answer is None or (cutoff is not None and answer.created_at <= cutoff):
        raise NotFoundError("Answer not found.", code="ROOM_ANSWER_NOT_FOUND")
    sources = {
        uuid.UUID(source["meeting_id"])
        for source in answer.citations
        if source.get("meeting_id") not in (None, str(meeting.id))
    }
    used_project_history = any(call.get("name") == "search_transcripts" for call in answer.tool_calls)
    content = answer.content
    if sources:
        related = list(
            await db.scalars(
                select(MeetingModel).where(MeetingModel.id.in_(sources), MeetingModel.is_deleted.is_(False))
            )
        )
        if len(related) != len(sources):
            content = "(nguồn riêng tư)"
        participants = await db.scalars(
            select(MeetingParticipantModel.user_id).where(
                MeetingParticipantModel.meeting_id == meeting.id,
                MeetingParticipantModel.status == ParticipantStatus.JOINED,
            )
        )
        for participant in participants:
            if participant is None:
                content = "(nguồn riêng tư)"
                break
            visible = await policy.granted_permissions(Actor(user_id=participant), related)
            if any(visible.get(source) is None for source in sources):
                content = "(nguồn riêng tư)"
                break
    elif used_project_history:
        content = "(nguồn riêng tư)"
    message = await room.share_ai_message(meeting, user, content)
    return MessageResponse.model_validate(message).model_copy(update={"asked_by_name": user.full_name})
