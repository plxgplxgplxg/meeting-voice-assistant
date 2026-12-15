import uuid
from dataclasses import replace
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select

from app.api.deps import (
    AccessPolicy,
    AssistantServiceDep,
    ChatServiceDep,
    ConversationServiceDep,
    CurrentUser,
    DbSession,
)
from app.api.rate_limit import limit_assistant
from app.api.v1.endpoints.assistant import SSE_HEADERS
from app.core.errors import PermissionDeniedError
from app.domain.actor import Actor
from app.domain.enums import Permission
from app.models.agent import AgentActionModel, AgentConversationModel, AgentMessageModel
from app.schemas.agent import (
    AgentActionResponse,
    ConversationCreateRequest,
    ConversationMeetingRef,
    ConversationRenameRequest,
    ConversationResponse,
    TurnRequest,
)
from app.schemas.chat import ChatMessageResponse
from app.services.assistant.conversation_service import ConversationSummary
from app.services.assistant.project_scope import (
    get_visible_project,
    meeting_set_stamp,
    project_scope_stamp,
    require_project,
)
from app.services.assistant.recipes import resolve_recipe

router = APIRouter(tags=["Assistant conversations"])


def _response(summary: ConversationSummary) -> ConversationResponse:
    conversation = summary.conversation
    return ConversationResponse(
        id=conversation.id,
        scope=conversation.scope,
        title=conversation.title if conversation.project_id is None or summary.project_name else None,
        meeting=(
            ConversationMeetingRef(id=conversation.meeting_id, title=summary.meeting_title or "")
            if conversation.meeting_id
            else None
        ),
        project_id=conversation.project_id,
        project_name=summary.project_name,
        message_count=summary.message_count,
        created_at=conversation.created_at,
        last_message_at=summary.last_message_at,
    )


async def _empty_summary(
    conversation: AgentConversationModel, policy: AccessPolicy, user: CurrentUser, db: DbSession
) -> ConversationSummary:
    title = None
    if conversation.meeting_id:
        meeting = await policy.require(Actor(user_id=user.id), conversation.meeting_id, Permission.VIEW)
        title = meeting.title
    project = (
        await get_visible_project(db, user.id, conversation.project_id) if conversation.project_id else None
    )
    return ConversationSummary(
        conversation, title, conversation.created_at, 0, project.name if project else None
    )


@router.get("", response_model=list[ConversationResponse])
async def list_conversations(
    user: CurrentUser,
    service: ConversationServiceDep,
    scope: Annotated[Literal["meeting", "workspace", "live_meeting", "meeting_set"] | None, Query()] = None,
    meeting_id: Annotated[uuid.UUID | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ConversationResponse]:
    """List the caller's conversations that hold messages, most recently active first."""
    summaries = await service.list(user.id, scope, meeting_id, q, limit, offset)
    return [_response(item) for item in summaries]


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: ConversationCreateRequest,
    user: CurrentUser,
    service: ConversationServiceDep,
    policy: AccessPolicy,
    db: DbSession,
) -> ConversationResponse:
    """Open a new empty conversation (New chat) on a meeting or across the workspace."""
    if payload.meeting_id:
        await policy.require(Actor(user_id=user.id), payload.meeting_id, Permission.VIEW)
    if payload.meeting_ids:
        await meeting_set_stamp(db, policy, user.id, [str(mid) for mid in payload.meeting_ids])
    conversation = await service.create(
        user.id,
        payload.scope,
        payload.meeting_id,
        payload.project_id,
        payload.meeting_ids,
    )
    response = _response(await _empty_summary(conversation, policy, user, db))
    await db.commit()
    return response


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def read_conversation(
    conversation_id: uuid.UUID,
    user: CurrentUser,
    service: ConversationServiceDep,
    policy: AccessPolicy,
    db: DbSession,
) -> ConversationResponse:
    """Load the conversation's scope and current project name for the assistant panel."""
    conversation = await service.get_owned(conversation_id, user.id)
    summary = await _empty_summary(conversation, policy, user, db)
    latest, count = (
        await db.execute(
            select(func.max(AgentMessageModel.created_at), func.count(AgentMessageModel.id)).where(
                AgentMessageModel.conversation_id == conversation.id
            )
        )
    ).one()
    return _response(
        replace(summary, message_count=count, last_message_at=latest or conversation.created_at)
    )


@router.get("/{conversation_id}/proposals", response_model=list[AgentActionResponse])
async def list_conversation_proposals(
    conversation_id: uuid.UUID, user: CurrentUser, service: ConversationServiceDep, db: DbSession
) -> list[AgentActionResponse]:
    """List the signed-in owner's pending reminder proposals on this thread."""
    await service.get_owned(conversation_id, user.id)
    proposals = await db.scalars(
        select(AgentActionModel)
        .where(
            AgentActionModel.conversation_id == conversation_id,
            AgentActionModel.user_id == user.id,
            AgentActionModel.meeting_id.is_(None),
            AgentActionModel.status == "proposed",
        )
        .order_by(AgentActionModel.created_at.desc())
        .limit(30)
    )
    return [AgentActionResponse.model_validate(action) for action in proposals]


@router.patch("/{conversation_id}", response_model=ConversationResponse)
async def rename_conversation(
    conversation_id: uuid.UUID,
    payload: ConversationRenameRequest,
    user: CurrentUser,
    service: ConversationServiceDep,
    policy: AccessPolicy,
    db: DbSession,
) -> ConversationResponse:
    """Rename one of the caller's conversations."""
    conversation = await service.rename(await service.get_owned(conversation_id, user.id), payload.title)
    return _response(await _empty_summary(conversation, policy, user, db))


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: uuid.UUID, user: CurrentUser, service: ConversationServiceDep
) -> Response:
    """Hide one of the caller's conversations."""
    await service.soft_delete(await service.get_owned(conversation_id, user.id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{conversation_id}/messages", response_model=list[ChatMessageResponse])
async def list_conversation_messages(
    conversation_id: uuid.UUID,
    user: CurrentUser,
    service: ConversationServiceDep,
    chat: ChatServiceDep,
    policy: AccessPolicy,
    db: DbSession,
) -> list[ChatMessageResponse]:
    """Messages of one conversation; text written before a redaction of the meeting is hidden."""
    conversation = await service.get_owned(conversation_id, user.id)
    if conversation.meeting_id:
        await policy.require(Actor(user_id=user.id), conversation.meeting_id, Permission.VIEW)
    stamp = None
    if conversation.scope == "meeting_set":
        stamp = await meeting_set_stamp(db, policy, user.id, conversation.meeting_ids or [])
    if conversation.project_id:
        await require_project(db, user.id, conversation.project_id)
        stamp = await project_scope_stamp(db, policy, user.id, conversation.project_id)
    cutoff = await chat.redaction_cutoff(conversation.meeting_id) if conversation.meeting_id else None
    visible: list[ChatMessageResponse] = []
    for message in await chat.list_conversation_messages(conversation.id):
        response = ChatMessageResponse.model_validate(message)
        if stamp is not None and message.role != "user" and message.project_scope_stamp != stamp:
            response = response.model_copy(
                update={
                    "content": "[Phạm vi bản ghi đã thay đổi. Hãy hỏi lại để xem kết quả hiện tại.]",
                    "citations": [],
                    "tool_calls": [],
                    "blocks": [],
                    "grounded": None,
                }
            )
        elif cutoff is not None and message.created_at <= cutoff:
            response = response.model_copy(
                update={
                    "content": "[Nội dung trước khi che đã được ẩn]",
                    "citations": [],
                    "tool_calls": [],
                    "blocks": [],
                    "grounded": None,
                }
            )
        visible.append(response)
    return visible


@router.post("/{conversation_id}/turns", dependencies=[Depends(limit_assistant)])
async def start_conversation_turn(
    conversation_id: uuid.UUID,
    payload: TurnRequest,
    user: CurrentUser,
    conversations: ConversationServiceDep,
    assistant: AssistantServiceDep,
    policy: AccessPolicy,
    db: DbSession,
) -> StreamingResponse:
    """Send a message to a conversation and stream the answer as Server-Sent Events.

    Meeting threads behave like the per-meeting endpoint. Workspace threads search every
    meeting the caller can see and never modify anything; events add ``card`` frames.
    """
    conversation = await conversations.get_owned(conversation_id, user.id)
    recipe = resolve_recipe(payload.recipe_id, conversation.scope)
    if conversation.scope in ("workspace", "meeting_set"):
        stamp = None
        if conversation.scope == "meeting_set":
            stamp = await meeting_set_stamp(db, policy, user.id, conversation.meeting_ids or [])
        if conversation.project_id:
            await require_project(db, user.id, conversation.project_id)
            stamp = await project_scope_stamp(db, policy, user.id, conversation.project_id)
        prepared = await assistant.prepare_workspace_turn(
            user, conversation, payload.message, payload.turn_id, project_stamp=stamp, recipe=recipe
        )
        return StreamingResponse(
            assistant.run_turn(prepared, None, user), media_type="text/event-stream", headers=SSE_HEADERS
        )
    assert conversation.meeting_id is not None
    meeting = await policy.require(Actor(user_id=user.id), conversation.meeting_id, Permission.VIEW)
    if conversation.scope == "live_meeting":
        if not meeting.ai_enabled:
            raise PermissionDeniedError("Room assistant is disabled.", code="ROOM_AI_DISABLED")
        prepared = await assistant.prepare_live_turn(
            user, meeting, conversation, payload.message, payload.turn_id, recipe
        )
    else:
        prepared = await assistant.prepare_turn(
            user, meeting, payload.message, payload.ui_context, conversation.id, payload.turn_id
        )
        prepared = replace(prepared, recipe=recipe)
    return StreamingResponse(
        assistant.run_turn(prepared, meeting, user), media_type="text/event-stream", headers=SSE_HEADERS
    )
