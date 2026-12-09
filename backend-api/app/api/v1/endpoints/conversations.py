import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import StreamingResponse

from app.api.deps import (
    AccessPolicy,
    AssistantServiceDep,
    ChatServiceDep,
    ConversationServiceDep,
    CurrentUser,
)
from app.api.rate_limit import limit_assistant
from app.api.v1.endpoints.assistant import SSE_HEADERS
from app.domain.actor import Actor
from app.domain.enums import Permission
from app.models.agent import AgentConversationModel
from app.schemas.agent import (
    ConversationCreateRequest,
    ConversationMeetingRef,
    ConversationRenameRequest,
    ConversationResponse,
    TurnRequest,
)
from app.schemas.chat import ChatMessageResponse
from app.services.assistant.conversation_service import ConversationSummary

router = APIRouter(prefix="/assistant/conversations", tags=["Assistant conversations"])


def _response(summary: ConversationSummary) -> ConversationResponse:
    conversation = summary.conversation
    return ConversationResponse(
        id=conversation.id,
        scope=conversation.scope,
        title=conversation.title,
        meeting=(
            ConversationMeetingRef(id=conversation.meeting_id, title=summary.meeting_title or "")
            if conversation.meeting_id
            else None
        ),
        project_id=conversation.project_id,
        message_count=summary.message_count,
        created_at=conversation.created_at,
        last_message_at=summary.last_message_at,
    )


async def _empty_summary(
    conversation: AgentConversationModel, policy: AccessPolicy, user: CurrentUser
) -> ConversationSummary:
    title = None
    if conversation.meeting_id:
        meeting = await policy.require(Actor(user_id=user.id), conversation.meeting_id, Permission.VIEW)
        title = meeting.title
    return ConversationSummary(conversation, title, conversation.created_at, 0)


@router.get("", response_model=list[ConversationResponse])
async def list_conversations(
    user: CurrentUser,
    service: ConversationServiceDep,
    scope: Annotated[Literal["meeting", "workspace"] | None, Query()] = None,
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
) -> ConversationResponse:
    """Open a new empty conversation (New chat) on a meeting or across the workspace."""
    if payload.meeting_id:
        await policy.require(Actor(user_id=user.id), payload.meeting_id, Permission.VIEW)
    conversation = await service.create(user.id, payload.scope, payload.meeting_id, payload.project_id)
    return _response(await _empty_summary(conversation, policy, user))


@router.patch("/{conversation_id}", response_model=ConversationResponse)
async def rename_conversation(
    conversation_id: uuid.UUID,
    payload: ConversationRenameRequest,
    user: CurrentUser,
    service: ConversationServiceDep,
    policy: AccessPolicy,
) -> ConversationResponse:
    """Rename one of the caller's conversations."""
    conversation = await service.rename(await service.get_owned(conversation_id, user.id), payload.title)
    return _response(await _empty_summary(conversation, policy, user))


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
) -> list[ChatMessageResponse]:
    """Messages of one conversation; text written before a redaction of the meeting is hidden."""
    conversation = await service.get_owned(conversation_id, user.id)
    cutoff = await chat.redaction_cutoff(conversation.meeting_id) if conversation.meeting_id else None
    visible: list[ChatMessageResponse] = []
    for message in await chat.list_conversation_messages(conversation.id):
        response = ChatMessageResponse.model_validate(message)
        if cutoff is not None and message.created_at <= cutoff:
            response = response.model_copy(update={
                "content": "[Nội dung trước khi che đã được ẩn]", "citations": [], "tool_calls": [],
                "blocks": [], "grounded": None,
            })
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
) -> StreamingResponse:
    """Send a message to a conversation and stream the answer as Server-Sent Events.

    Meeting threads behave like the per-meeting endpoint. Workspace threads search every
    meeting the caller can see and never modify anything; events add ``card`` frames.
    """
    conversation = await conversations.get_owned(conversation_id, user.id)
    if conversation.scope == "workspace":
        prepared = await assistant.prepare_workspace_turn(user, conversation, payload.message)
        return StreamingResponse(
            assistant.run_turn(prepared, None, user), media_type="text/event-stream", headers=SSE_HEADERS
        )
    assert conversation.meeting_id is not None
    meeting = await policy.require(Actor(user_id=user.id), conversation.meeting_id, Permission.VIEW)
    prepared = await assistant.prepare_turn(user, meeting, payload.message, payload.ui_context, conversation.id)
    return StreamingResponse(
        assistant.run_turn(prepared, meeting, user), media_type="text/event-stream", headers=SSE_HEADERS
    )
