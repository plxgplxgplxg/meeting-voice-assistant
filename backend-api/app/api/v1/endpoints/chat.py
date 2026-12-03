from fastapi import APIRouter, Depends

from app.api.deps import ActorDep, ChatServiceDep, MeetingForView
from app.api.rate_limit import limit_assistant
from app.schemas.chat import ChatMessageResponse, ChatQueryRequest

router = APIRouter(tags=["Chat"])
legacy_router = APIRouter(prefix="/chat", tags=["Chat (deprecated paths)"], deprecated=True)


@router.get("/meetings/{meeting_id}/chat/messages", response_model=list[ChatMessageResponse])
@legacy_router.get("/{meeting_id}/messages", response_model=list[ChatMessageResponse])
async def list_chat_messages(
    meeting: MeetingForView, actor: ActorDep, service: ChatServiceDep
) -> list[ChatMessageResponse]:
    """Retrieve the caller's chat history for a meeting in chronological order."""
    messages = await service.list_messages(meeting.id, actor.user_id)
    cutoff = await service.redaction_cutoff(meeting.id)
    visible = []
    for message in messages:
        response = ChatMessageResponse.model_validate(message)
        if cutoff is not None and message.created_at <= cutoff:
            response = response.model_copy(update={
                "content": "[Nội dung trước khi che đã được ẩn]", "citations": [],
                "tool_calls": [], "grounded": None,
            })
        visible.append(response)
    return visible


@router.post(
    "/meetings/{meeting_id}/chat", response_model=ChatMessageResponse, dependencies=[Depends(limit_assistant)]
)
@legacy_router.post(
    "/{meeting_id}", response_model=ChatMessageResponse, dependencies=[Depends(limit_assistant)]
)
async def ask_question(
    payload: ChatQueryRequest,
    meeting: MeetingForView,
    actor: ActorDep,
    service: ChatServiceDep,
) -> ChatMessageResponse:
    """Ask a question about a meeting and receive an answer with citations."""
    assistant_msg = await service.ask_question(meeting, actor.user_id, payload.query)
    return ChatMessageResponse.model_validate(assistant_msg)
