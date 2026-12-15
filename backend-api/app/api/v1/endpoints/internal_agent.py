import uuid

from fastapi import APIRouter, Query, status
from pydantic import BaseModel

from app.api.deps import (
    AccessPolicy,
    AgentActionServiceDep,
    AgentToolServiceDep,
    ArtifactServiceDep,
    DbSession,
    QuotaServiceDep,
)
from app.api.internal_deps import ScopedAgent
from app.core.errors import PermissionDeniedError
from app.domain.enums import Permission
from app.schemas.agent import (
    AgentActionResponse,
    AgentSegment,
    AgentSummaryResponse,
    ArtifactCreateRequest,
    ArtifactResponse,
    FindRequest,
    OverviewResponse,
    ProposalRequest,
    SearchHit,
    SearchRequest,
)
from app.services.assistant.live_context import find_mentions, live_window, room_state, search_live
from app.services.assistant.turn_recovery import mark_tool_write

router = APIRouter(prefix="/internal/agent/v1", tags=["Agent tools (internal)"])


@router.get("/meetings/{meeting_id}/overview", response_model=OverviewResponse)
async def get_meeting_overview(ctx: ScopedAgent, tools: AgentToolServiceDep) -> OverviewResponse:
    """Title, state, revision and per-speaker talk time."""
    return await tools.overview(ctx.actor, ctx.meeting_id)


@router.post("/meetings/{meeting_id}/search", response_model=list[SearchHit])
async def search_transcript(
    payload: SearchRequest,
    ctx: ScopedAgent,
    tools: AgentToolServiceDep,
    db: DbSession,
    policy: AccessPolicy,
) -> list[SearchHit]:
    """Hybrid retrieval over the indexed transcript."""
    if ctx.scope == "live_meeting":
        await policy.require(ctx.actor, ctx.meeting_id, Permission.VIEW)
        segments = await live_window(db, ctx.meeting_id, limit=1000)
        return search_live(segments, payload.query, payload.k)
    return await tools.search(ctx.actor, ctx.meeting_id, payload.query, payload.k)


@router.get("/meetings/{meeting_id}/segments", response_model=list[AgentSegment])
async def read_segments(
    ctx: ScopedAgent,
    tools: AgentToolServiceDep,
    db: DbSession,
    policy: AccessPolicy,
    from_time: float | None = Query(default=None, ge=0),
    to_time: float | None = Query(default=None, ge=0),
    speaker: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[AgentSegment]:
    """Segments in a time window and/or of one speaker; ``offset`` pages through long transcripts."""
    if ctx.scope == "live_meeting":
        await policy.require(ctx.actor, ctx.meeting_id, Permission.VIEW)
        return await live_window(
            db, ctx.meeting_id, since=from_time, until=to_time, limit=limit, offset=offset
        )
    return await tools.read_segments(ctx.actor, ctx.meeting_id, from_time, to_time, speaker, limit, offset)


@router.get("/meetings/{meeting_id}/live-window", response_model=list[AgentSegment])
async def get_live_window(
    ctx: ScopedAgent,
    db: DbSession,
    policy: AccessPolicy,
    since: float | None = Query(default=None, ge=0),
    until: float | None = Query(default=None, ge=0),
    turn_id: uuid.UUID | None = None,
    last_minutes: int | None = Query(default=None, ge=1, le=120),
) -> list[AgentSegment]:
    """Read a slice of the current room transcript."""
    if ctx.scope != "live_meeting":
        raise PermissionDeniedError(
            "Live transcript requires the room assistant.", code="AGENT_SCOPE_MISMATCH"
        )
    await policy.require(ctx.actor, ctx.meeting_id, Permission.VIEW)
    return await live_window(
        db, ctx.meeting_id, since=since, until=until, turn_id=turn_id, last_minutes=last_minutes
    )


class MentionRequest(BaseModel):
    """Participant to look for in the transcript. Defaults to the caller."""

    user_id: uuid.UUID | None = None


@router.get("/meetings/{meeting_id}/room-state")
async def get_room_state(ctx: ScopedAgent, db: DbSession, policy: AccessPolicy) -> dict[str, object]:
    """Read the conversation room's authorized agenda, participant and turn context."""
    if ctx.scope != "live_meeting":
        raise PermissionDeniedError(
            "Room context requires the room assistant.", code="AGENT_SCOPE_MISMATCH"
        )
    await policy.require(ctx.actor, ctx.meeting_id, Permission.VIEW)
    return await room_state(db, ctx.meeting_id, ctx.user.id)


@router.post("/meetings/{meeting_id}/mentions", response_model=list[AgentSegment])
async def get_mentions(
    payload: MentionRequest, ctx: ScopedAgent, db: DbSession, policy: AccessPolicy
) -> list[AgentSegment]:
    """Search this room's transcript for a joined participant's name."""
    if ctx.scope != "live_meeting":
        raise PermissionDeniedError(
            "Room context requires the room assistant.", code="AGENT_SCOPE_MISMATCH"
        )
    await policy.require(ctx.actor, ctx.meeting_id, Permission.VIEW)
    return await find_mentions(db, ctx.meeting_id, payload.user_id or ctx.user.id)


@router.post("/meetings/{meeting_id}/find", response_model=list[AgentSegment])
async def find_text(
    payload: FindRequest, ctx: ScopedAgent, tools: AgentToolServiceDep
) -> list[AgentSegment]:
    """Segments containing a literal text, with their ids."""
    return await tools.find_text(ctx.actor, ctx.meeting_id, payload.pattern, payload.case_sensitive)


@router.get("/meetings/{meeting_id}/summary", response_model=AgentSummaryResponse)
async def get_summary(ctx: ScopedAgent, tools: AgentToolServiceDep) -> AgentSummaryResponse:
    """Summary, key points and action items."""
    return await tools.get_summary(ctx.actor, ctx.meeting_id)


@router.post(
    "/meetings/{meeting_id}/proposals",
    response_model=AgentActionResponse,
    status_code=status.HTTP_201_CREATED,
)
@router.post(
    "/meetings/{meeting_id}/agent-actions",
    response_model=AgentActionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def propose_action(
    payload: ProposalRequest, ctx: ScopedAgent, actions: AgentActionServiceDep, db: DbSession
) -> AgentActionResponse:
    """Store a proposed change (transcript edit, action items, summary regeneration).

    Nothing is written to the meeting: the user must approve the proposal first.
    """
    if ctx.scope == "live_meeting" and payload.kind not in {"task_create", "agenda_set"}:
        raise PermissionDeniedError("This action is unavailable in the room.", code="AGENT_SCOPE_MISMATCH")
    if ctx.turn_id and ctx.attempt:
        await mark_tool_write(db, ctx.conversation_id, ctx.turn_id, ctx.attempt)
    action = await actions.propose(ctx.actor, ctx.conversation_id, ctx.meeting_id, payload)
    if ctx.turn_id:
        action.payload = {**action.payload, "request_turn_id": str(ctx.turn_id)}
        await db.flush()
    return AgentActionResponse.model_validate(action)


@router.post(
    "/meetings/{meeting_id}/artifacts",
    response_model=ArtifactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_artifact(
    payload: ArtifactCreateRequest,
    ctx: ScopedAgent,
    artifacts: ArtifactServiceDep,
    policy: AccessPolicy,
    quota: QuotaServiceDep,
    db: DbSession,
) -> ArtifactResponse:
    """Generate a document (minutes, email draft, subtitles). Non-destructive, so no approval."""
    meeting = await policy.require(ctx.actor, ctx.meeting_id, Permission.VIEW)
    await quota.assert_agent_allowed(ctx.user.id)
    if ctx.scope == "live_meeting":
        raise PermissionDeniedError("This action is unavailable in the room.", code="AGENT_SCOPE_MISMATCH")
    if ctx.turn_id and ctx.attempt:
        await mark_tool_write(db, ctx.conversation_id, ctx.turn_id, ctx.attempt)
    artifact = await artifacts.create_from_request(meeting, ctx.user.id, payload)
    return ArtifactResponse.model_validate(artifact)
