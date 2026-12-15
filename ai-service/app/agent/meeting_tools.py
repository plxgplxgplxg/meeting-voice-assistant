"""Meeting-centric tools that create previews before applying any changes."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from pydantic import BaseModel

from app.agent.backend_client import BackendToolError
from app.agent.tools import tool_error, turn_context


async def _propose(config: RunnableConfig, kind: str, data: dict[str, Any]) -> str:
    context = turn_context(config)
    try:
        action = await context.backend.propose(
            context.meeting_id,
            {"kind": kind, "base_revision": context.base_revision, "data": data},
        )
    except BackendToolError as error:
        return tool_error(error)
    context.proposals.append({"action_id": action["id"], "kind": kind, "explanation": "Cần bạn xác nhận."})
    return f"Đã tạo đề xuất {action['id']} để người dùng xác nhận."


class TaskDraft(BaseModel):
    """Task fields used by the proposal tool."""

    description: str
    assignee_user_id: UUID
    due_date: datetime | None = None
    source_segment_order: int | None = None


class AgendaDraft(BaseModel):
    """Agenda line to add to a proposed agenda."""

    title: str
    state: Literal["next", "now", "done"] = "next"


@tool
async def propose_tasks(items: list[TaskDraft], config: RunnableConfig) -> str:
    """Preview tasks with known assignee UUIDs from room state. Ask if the assignee is ambiguous."""
    return await _propose(config, "task_create", {"tasks": [item.model_dump(mode="json") for item in items]})


@tool
async def propose_agenda(items: list[AgendaDraft], config: RunnableConfig) -> str:
    """Preview a complete replacement agenda using next, now or done for each state."""
    return await _propose(config, "agenda_set", {"agenda": [item.model_dump() for item in items]})


@tool
async def propose_send_tasks(item_ids: list[str], config: RunnableConfig, gcal: bool = False) -> str:
    """Prepare selected items for the review dialog. This does not send notifications."""
    return await _propose(
        config, "task_send", {"item_ids": item_ids, "channels": {"email": True, "gcal": gcal}}
    )


@tool
async def propose_follow_up_email(config: RunnableConfig, recipient_ids: list[str] | None = None) -> str:
    """Preview a follow-up email to meeting participants. Sending requires approval."""
    return await _propose(config, "email_follow_up", {"recipient_ids": recipient_ids or []})


@tool
async def propose_follow_up_meeting(config: RunnableConfig, when_hint: str | None = None) -> str:
    """Preview a follow-up meeting. Supply an ISO timestamp with offset if the user specifies one."""
    return await _propose(config, "meeting_create", {"when_hint": when_hint})


@tool
async def propose_tags(tags: list[str], config: RunnableConfig) -> str:
    """Preview a new set of tags for the meeting."""
    return await _propose(config, "tags_set", {"tags": tags})


@tool
async def propose_remind(item_ids: list[str], config: RunnableConfig) -> str:
    """Draft reminders for pending tasks the caller assigned. Ask for confirmation in the UI."""
    context = turn_context(config)
    resolved_ids = []
    for reference in item_ids:
        card = context.cards.get(reference.strip("[]"))
        if card and card.get("type") == "task":
            reference = str(card.get("task_id") or reference)
        try:
            resolved_ids.append(str(UUID(reference)))
        except ValueError:
            return "Cần mã việc từ list_action_items, ví dụ UUID hoặc nhãn [T1] của lượt này."
    try:
        action = await context.backend.workspace_reminder(resolved_ids)
    except BackendToolError as error:
        return tool_error(error)
    context.proposals.append(
        {"action_id": action["id"], "kind": "email_remind", "explanation": "Cần bạn xác nhận."}
    )
    return "Đã tạo nháp nhắc việc. Email chỉ được gửi sau khi người dùng xác nhận."
