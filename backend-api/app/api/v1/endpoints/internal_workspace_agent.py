import uuid

from fastapi import APIRouter

from app.api.deps import WorkspaceRetrievalServiceDep
from app.api.internal_deps import WorkspaceAgent
from app.core.errors import PermissionDeniedError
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

router = APIRouter(prefix="/internal/agent/v1/workspace", tags=["Agent workspace tools (internal)"])


def _project_filter[Filter: MeetingFilter](payload: Filter, ctx: WorkspaceAgent) -> Filter:
    if ctx.project_id is None:
        return payload
    return payload.model_copy(update={"project_id": ctx.project_id})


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
    return await service.get_summary(ctx.actor, meeting_id, project_id=ctx.project_id)


@router.post("/trash/search", response_model=TrashSearchResponse)
async def search_trash(
    payload: TrashSearchRequest, ctx: WorkspaceAgent, service: WorkspaceRetrievalServiceDep
) -> TrashSearchResponse:
    """Search the delegated user's recoverable trash from a workspace conversation."""
    if ctx.project_id is not None:
        raise PermissionDeniedError("Trash is outside the selected project.", code="AGENT_SCOPE_MISMATCH")
    return await service.search_trash(ctx.actor, payload)
