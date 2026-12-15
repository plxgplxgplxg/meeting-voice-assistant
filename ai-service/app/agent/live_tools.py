"""Read-only tools for the live room profile."""

import json

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from app.agent.backend_client import BackendToolError
from app.agent.tools import cited_segment_lines, tool_error, turn_context, wrap_transcript


@tool
async def get_live_window(
    config: RunnableConfig,
    since: float | None = None,
    until: float | None = None,
    turn_id: str | None = None,
    last_minutes: int | None = None,
) -> str:
    """Read the room transcript, filtered by audio seconds, turn ID, or trailing minutes."""
    ctx = turn_context(config)
    params = {
        key: value
        for key, value in {
            "since": since,
            "until": until,
            "turn_id": turn_id,
            "last_minutes": last_minutes,
        }.items()
        if value is not None
    }
    try:
        segments = await ctx.backend.live_window(ctx.meeting_id, params)
    except BackendToolError as exc:
        return tool_error(exc)
    return wrap_transcript(ctx.base_revision, cited_segment_lines(ctx, segments))


@tool
async def get_room_state(config: RunnableConfig) -> str:
    """Read turn ownership, agenda, participants, recent chat and the caller's missed_since offset."""
    ctx = turn_context(config)
    try:
        state = await ctx.backend.room_state(ctx.meeting_id)
    except BackendToolError as exc:
        return tool_error(exc)
    return wrap_transcript(None, [json.dumps(state, ensure_ascii=False)])


@tool
async def find_mentions(config: RunnableConfig, user_id: str | None = None) -> str:
    """Find transcript lines mentioning a joined participant. Omit user_id for the caller."""
    ctx = turn_context(config)
    try:
        segments = await ctx.backend.mentions(ctx.meeting_id, user_id)
    except BackendToolError as exc:
        return tool_error(exc)
    return wrap_transcript(ctx.base_revision, cited_segment_lines(ctx, segments))
