import uuid

from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from app.api.deps import AgentActionServiceDep, DbSession, WorkspaceRetrievalServiceDep
from app.api.internal_deps import WorkspaceAgent
from app.core.errors import PermissionDeniedError
from app.models.agent import AgentConversationModel
from app.schemas.agent import AgentActionResponse
from app.schemas.workspace_agent import (
    ActionItemQuery,
    ActionItemsResponse,
    MeetingFilter,
    MeetingSearchRequest,
    MeetingSearchResponse,
    MeetingStatsResponse,
    TranscriptSearchRequest,
    TranscriptSearchResponse,
    TrashSearchRequest,
    TrashSearchResponse,
    WorkspaceSummaryResponse,
)
from app.services.assistant.turn_recovery import mark_tool_write

router = APIRouter(prefix="/internal/agent/v1/workspace", tags=["Agent workspace tools (internal)"])


def _project_filter[Filter: MeetingFilter](payload: Filter, ctx: WorkspaceAgent) -> Filter:
    updates = {"meeting_ids": list(ctx.meeting_ids)} if ctx.meeting_ids is not None else {}
    if ctx.project_id is not None:
        updates["project_id"] = ctx.project_id
    return payload.model_copy(update=updates)


@router.post("/meetings/search", response_model=MeetingSearchResponse)
async def search_meetings(
    payload: MeetingSearchRequest, ctx: WorkspaceAgent, service: WorkspaceRetrievalServiceDep
) -> MeetingSearchResponse:
    """Rank the user's meetings by topic, or list the most recent ones."""
    return await service.search_meetings(ctx.actor, _project_filter(payload, ctx))


@router.post("/transcripts/search", response_model=TranscriptSearchResponse)
async def search_transcripts(
    payload: TranscriptSearchRequest, ctx: WorkspaceAgent, service: WorkspaceRetrievalServiceDep
) -> TranscriptSearchResponse:
    """Find transcript passages across meetings, opening only the most relevant ones."""
    return await service.search_transcripts(ctx.actor, _project_filter(payload, ctx))


@router.post("/action-items/search", response_model=ActionItemsResponse)
async def list_action_items(
    payload: ActionItemQuery, ctx: WorkspaceAgent, service: WorkspaceRetrievalServiceDep
) -> ActionItemsResponse:
    """Action items across meetings, filtered by period, assignee, status or overdue."""
    return await service.list_action_items(ctx.actor, _project_filter(payload, ctx))


@router.post("/stats", response_model=MeetingStatsResponse)
async def meeting_stats(
    payload: MeetingFilter, ctx: WorkspaceAgent, service: WorkspaceRetrievalServiceDep
) -> MeetingStatsResponse:
    """Meeting count and total duration, overall and per category."""
    return await service.stats(ctx.actor, _project_filter(payload, ctx))


@router.get("/meetings/{meeting_id}/summary", response_model=WorkspaceSummaryResponse)
async def get_meeting_summary(
    meeting_id: uuid.UUID, ctx: WorkspaceAgent, service: WorkspaceRetrievalServiceDep
) -> WorkspaceSummaryResponse:
    """Summary and action items of one meeting the user can view."""
    if ctx.meeting_ids is not None and meeting_id not in ctx.meeting_ids:
        raise PermissionDeniedError(
            "This meeting is outside the selected set.", code="AGENT_SCOPE_MISMATCH"
        )
    return await service.get_summary(ctx.actor, meeting_id, project_id=ctx.project_id)


class ReminderRequest(BaseModel):
    """Tasks the caller wants to mention in reminder drafts."""

    item_ids: list[uuid.UUID] = Field(min_length=1, max_length=50)


@router.post("/reminders", response_model=AgentActionResponse, status_code=status.HTTP_201_CREATED)
async def propose_reminder(
    body: ReminderRequest, ctx: WorkspaceAgent, db: DbSession, actions: AgentActionServiceDep
) -> AgentActionResponse:
    """Create an approval request for reminders. Live room tools cannot create reminders."""
    if ctx.meeting_id is not None:
        raise PermissionDeniedError("Reminders need a workspace conversation.", code="AGENT_SCOPE_MISMATCH")
    if ctx.turn_id and ctx.attempt:
        await mark_tool_write(db, ctx.conversation_id, ctx.turn_id, ctx.attempt)
    conversation = await db.get(AgentConversationModel, ctx.conversation_id)
    assert conversation is not None
    return AgentActionResponse.model_validate(
        await actions.propose_reminder(ctx.user, conversation, body.item_ids)
    )


@router.post("/trash/search", response_model=TrashSearchResponse)
async def search_trash(
    payload: TrashSearchRequest, ctx: WorkspaceAgent, service: WorkspaceRetrievalServiceDep
) -> TrashSearchResponse:
    """Search the delegated user's recoverable trash from a workspace conversation."""
    if ctx.project_id is not None or ctx.meeting_ids is not None:
        raise PermissionDeniedError("Trash is outside the selected project.", code="AGENT_SCOPE_MISMATCH")
    return await service.search_trash(ctx.actor, payload)
