from datetime import UTC, datetime
from typing import Any

import pytest
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver

from app.agent.graph import build_graph
from app.agent.profiles import LIVE_PROFILE, MEETING_PROFILE, WORKSPACE_PROFILE
from app.agent.runner import AgentTurnRequest, AgentTurnRunner
from tests.agent_fakes import (
    MEETING_A,
    MEETING_B,
    SEGMENT_ID,
    FakeWorkspaceBackend,
    ScriptedChatModel,
    tool_call_message,
)

CONVERSATION = "44444444-4444-4444-4444-444444444444"
NOW = datetime(2026, 12, 16, 2, 0, tzinfo=UTC)


def make_runner(replies: list[AIMessage]) -> tuple[AgentTurnRunner, ScriptedChatModel]:
    model = ScriptedChatModel(replies=replies, seen=[])
    meeting_graph = build_graph(model, MEETING_PROFILE.tools, InMemorySaver(), MEETING_PROFILE.system_prompt)
    workspace_graph = build_graph(model, WORKSPACE_PROFILE.tools, InMemorySaver(), WORKSPACE_PROFILE.system_prompt)
    return AgentTurnRunner(meeting_graph, 8, workspace_graph=workspace_graph), model


def workspace_request(message: str, project_id: str | None = None) -> AgentTurnRequest:
    return AgentTurnRequest(
        "thread-ws-01", CONVERSATION, None, message, 0,
        scope="workspace", project_id=project_id, now=NOW, user_name="Minh",
    )


async def collect(runner: AgentTurnRunner, request: AgentTurnRequest, backend: Any) -> list[dict[str, Any]]:
    return [event async for event in runner.run(request, backend)]


def of_type(events: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    return [e["data"] for e in events if e["type"] == kind]


def test_workspace_profile_only_reads_or_proposes_reminders() -> None:
    names = {tool.name for tool in WORKSPACE_PROFILE.tools}
    assert names == {"search_meetings", "search_transcripts", "list_action_items", "aggregate_meetings",
                     "get_meeting_summary", "search_deleted_recordings", "propose_remind"}
    assert {name for name in names if name.startswith(("propose", "export", "create", "request"))} == {
        "propose_remind"
    }


def test_meeting_profile_keeps_write_tools_and_gains_read_only_library_tools() -> None:
    names = {tool.name for tool in MEETING_PROFILE.tools}
    assert {"propose_transcript_edits", "export_minutes", "search_meetings", "aggregate_meetings"} <= names


def test_live_profile_does_not_offer_transcript_edits() -> None:
    names = {tool.name for tool in LIVE_PROFILE.tools}
    assert {"get_live_window", "get_room_state", "find_mentions", "search_transcript"} <= names
    assert {name for name in names if name.startswith(("propose", "create", "export", "request"))} == {
        "propose_agenda", "propose_tasks"
    }


@pytest.mark.asyncio
async def test_only_cited_labels_become_cards_and_citations() -> None:
    backend = FakeWorkspaceBackend()
    runner, _ = make_runner([
        tool_call_message(("search_meetings", {"query": "ACME", "period": "last_week"})),
        AIMessage(content="Có một buổi liên quan là họp ACME ngày 14/12 [M1]."),
    ])

    events = await collect(runner, workspace_request("may buoi hop voi acme"), backend)

    cards = of_type(events, "card")
    assert [(c["type"], c["meeting_id"], c["label"]) for c in cards] == [("meeting", MEETING_A, "M1")]
    assert MEETING_B not in {c["meeting_id"] for c in cards}
    assert events[-1]["type"] == "done"
    name, args = backend.calls[0]
    assert name == "workspace_search_meetings" and args[0]["period"] == "last_week"


@pytest.mark.asyncio
async def test_task_cards_and_transcript_citations_carry_their_meeting() -> None:
    backend = FakeWorkspaceBackend()
    runner, _ = make_runner([
        tool_call_message(("list_action_items", {"period": "last_week", "status": "pending"}),
                          ("search_transcripts", {"query": "chốt giá"})),
        AIMessage(content="Soạn hợp đồng do Thảo phụ trách [T1]. Giá chốt 105 triệu [S1]."),
    ])

    events = await collect(runner, workspace_request("chot gia roi, viec gi"), backend)

    task = of_type(events, "card")[0]
    assert task["type"] == "task" and task["meeting_id"] == MEETING_A and task["task_id"] == "t1"
    citation = of_type(events, "citation")[0]
    assert citation["meeting_id"] == MEETING_A and citation["segment_id"] == SEGMENT_ID


@pytest.mark.asyncio
async def test_tool_results_are_untrusted_and_state_the_applied_range() -> None:
    backend = FakeWorkspaceBackend()
    runner, model = make_runner([
        tool_call_message(("search_meetings", {"category": "sales_customer"})),
        AIMessage(content="Không có."),
    ])

    await collect(runner, workspace_request("ban ghi khach hang"), backend)

    tool_output = str(model.seen[-1][-1].content)
    assert "<transcript>" in tool_output and "07/12/2026 đến 13/12/2026" in tool_output
    assert "(đang xử lý, chưa có tóm tắt)" in tool_output


@pytest.mark.asyncio
async def test_system_prompt_carries_pinned_date_user_and_scope_rules() -> None:
    runner, model = make_runner([AIMessage(content="Bạn muốn hỏi bản ghi nào?")])

    await collect(runner, workspace_request("cuộc họp này nói gì"), FakeWorkspaceBackend())

    system = str(model.seen[0][0].content)
    assert "2026-12-16" in system and "thứ Tư" in system
    assert "NGƯỜI DÙNG HIỆN TẠI: Minh" in system
    assert "CHỈ ĐỌC" in system


@pytest.mark.asyncio
async def test_project_scoped_conversation_filters_every_search_by_project() -> None:
    backend = FakeWorkspaceBackend()
    project = "55555555-5555-5555-5555-555555555555"
    runner, _ = make_runner([
        tool_call_message(("list_action_items", {}), ("aggregate_meetings", {})),
        AIMessage(content="Xong."),
    ])

    await collect(runner, workspace_request("viec cua du an", project_id=project), backend)

    bodies = [args[0] for _, args in backend.calls]
    assert all(body["project_id"] == project for body in bodies)


@pytest.mark.asyncio
async def test_workspace_turn_without_a_workspace_graph_fails_cleanly() -> None:
    model = ScriptedChatModel(replies=[AIMessage(content="x")], seen=[])
    runner = AgentTurnRunner(build_graph(model, MEETING_PROFILE.tools, InMemorySaver()), 8)

    events = await collect(runner, workspace_request("hi"), FakeWorkspaceBackend())

    assert events[0]["type"] == "error" and events[0]["data"]["code"] == "AGENT_SCOPE_UNAVAILABLE"


@pytest.mark.asyncio
async def test_deleted_recordings_emit_trash_card() -> None:
    class TrashBackend(FakeWorkspaceBackend):
        async def workspace_search_trash(self, body: dict[str, Any]) -> dict[str, Any]:
            return {"meetings": [{"meeting_id": MEETING_A, "title": "Họp đã xóa",
                    "meeting_date": "2026-12-01", "deleted_at": "2026-12-09T00:00:00Z",
                    "purge_at": "2027-01-08T00:00:00Z", "summary_snippet": "Bàn về dự án",
                    "category_label": "Dự án"}], "total_matched": 1, "period_start": None, "period_end": None}

    runner, _ = make_runner([
        tool_call_message(("search_deleted_recordings", {})),
        AIMessage(content="Bản ghi trong thùng rác: Họp đã xóa [M1]."),
    ])
    events = await collect(runner, workspace_request("Tôi đã xóa bản ghi nào?"), TrashBackend())
    card = of_type(events, "card")[0]
    assert card["is_deleted"] is True and card["meeting_id"] == MEETING_A
    assert card["deleted_at"] == "2026-12-09T00:00:00Z"
    assert "search_deleted_recordings" not in {tool.name for tool in MEETING_PROFILE.tools}
