import uuid

from fastapi import APIRouter

from app.api.deps import WorkspaceRetrievalServiceDep
from app.api.internal_deps import AgentCtx
from app.core.errors import PermissionDeniedError
from app.schemas.workspace_agent import (
    ActionItemQuery,
    ActionItemsResponse,
    MeetingFilter,
    MeetingSearchRequest,
    MeetingSearchResponse,
    MeetingStatsResponse,
    TrashSearchRequest,
    TrashSearchResponse,
    TranscriptSearchRequest,
    TranscriptSearchResponse,
    WorkspaceSummaryResponse,
)

router = APIRouter(prefix="/internal/agent/v1/workspace", tags=["Agent workspace tools (internal)"])


@router.post("/meetings/search", response_model=MeetingSearchResponse)
async def search_meetings(
    payload: MeetingSearchRequest, ctx: AgentCtx, service: WorkspaceRetrievalServiceDep
) -> MeetingSearchResponse:
    """Rank the user's meetings by topic, or list the most recent ones."""
    return await service.search_meetings(ctx.actor, payload)


@router.post("/transcripts/search", response_model=TranscriptSearchResponse)
async def search_transcripts(
    payload: TranscriptSearchRequest, ctx: AgentCtx, service: WorkspaceRetrievalServiceDep
) -> TranscriptSearchResponse:
    """Find transcript passages across meetings, opening only the most relevant ones."""
    return await service.search_transcripts(ctx.actor, payload)


@router.post("/action-items/search", response_model=ActionItemsResponse)
async def list_action_items(
    payload: ActionItemQuery, ctx: AgentCtx, service: WorkspaceRetrievalServiceDep
) -> ActionItemsResponse:
    """Action items across meetings, filtered by period, assignee, status or overdue."""
    return await service.list_action_items(ctx.actor, payload)


@router.post("/stats", response_model=MeetingStatsResponse)
async def meeting_stats(
    payload: MeetingFilter, ctx: AgentCtx, service: WorkspaceRetrievalServiceDep
) -> MeetingStatsResponse:
    """Meeting count and total duration, overall and per category."""
    return await service.stats(ctx.actor, payload)


@router.get("/meetings/{meeting_id}/summary", response_model=WorkspaceSummaryResponse)
async def get_meeting_summary(
    meeting_id: uuid.UUID, ctx: AgentCtx, service: WorkspaceRetrievalServiceDep
) -> WorkspaceSummaryResponse:
    """Summary and action items of one meeting the user can view."""
    return await service.get_summary(ctx.actor, meeting_id)


@router.post("/trash/search", response_model=TrashSearchResponse)
async def search_trash(
    payload: TrashSearchRequest, ctx: AgentCtx, service: WorkspaceRetrievalServiceDep
) -> TrashSearchResponse:
    """Search the delegated user's recoverable trash from a workspace conversation."""
    if ctx.meeting_id is not None:
        raise PermissionDeniedError("Trash is available only in workspace conversations.", code="AGENT_SCOPE_MISMATCH")
    return await service.search_trash(ctx.actor, payload)
