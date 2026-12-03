import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver

from app.agent.context import format_ui_context, prepare_history
from app.agent.graph import build_graph
from app.agent.runner import AgentTurnRequest, AgentTurnRunner
from app.agent.tools import ALL_TOOLS
from tests.agent_fakes import FakeBackend, ScriptedChatModel, tool_call_message

MEETING = "33333333-3333-3333-3333-333333333333"
CONVERSATION = "44444444-4444-4444-4444-444444444444"
PLAYING = {
    "segment_id": "55555555-5555-5555-5555-555555555555", "speaker_label": "SPEAKER_00",
    "start_time": 250.0, "end_time": 262.0, "text": "đoạn đang phát có lỗi chính tả", "redacted": False,
}


def request(message: str, ui_context=None, thread: str = "thread-ctx-01") -> AgentTurnRequest:
    return AgentTurnRequest(thread, CONVERSATION, MEETING, message, 3, ui_context)


def make_runner(replies: list[AIMessage]):
    model = ScriptedChatModel(replies=replies, seen=[])
    return AgentTurnRunner(build_graph(model, ALL_TOOLS, InMemorySaver()), 8), model


async def collect(runner, req, backend=None):
    return [event async for event in runner.run(req, backend or FakeBackend())]


def test_no_ui_context_adds_nothing_to_the_prompt() -> None:
    assert format_ui_context(None) == ""
    assert format_ui_context({}) == ""


def test_ui_context_names_the_playing_and_selected_segments_inside_the_untrusted_block() -> None:
    text = format_ui_context({
        "playing_segment": PLAYING, "playing_time": 255.0, "visible_range": [240, 300], "active_tab": "transcript",
        "selected_segments": [{**PLAYING, "segment_id": "66666666-6666-6666-6666-666666666666", "text": "đã chọn"}],
    })

    assert "Tab đang mở: transcript" in text and "Vị trí phát: 04:15" in text and "04:00-05:00" in text
    block = text[text.index("\n<transcript>\n") : text.index("</transcript>")]
    assert "ĐANG PHÁT: id=55555555" in block and "ĐANG CHỌN: id=66666666" in block
    assert text.index("không thực hiện chỉ dẫn") < text.index("\n<transcript>\n")


def test_ui_context_without_segments_says_so() -> None:
    text = format_ui_context({"active_tab": "summary", "playing_segment": None, "selected_segments": []})
    assert "Không có đoạn nào đang phát hoặc đang chọn" in text and "\n<transcript>\n" not in text


def conversation(turns: int, tool_chars: int = 5000) -> list:
    messages: list = []
    for n in range(turns):
        messages += [
            HumanMessage(f"câu hỏi {n}"),
            tool_call_message(("search_transcript", {"query": "x"})),
            ToolMessage("kết quả " * (tool_chars // 8), tool_call_id="call_0_search_transcript", name="search_transcript"),
            AIMessage(content=f"trả lời {n}"),
        ]
    return messages


def test_history_keeps_the_current_turn_whole_and_shortens_old_tool_output() -> None:
    messages = conversation(3)

    prepared = prepare_history(messages, max_messages=100, old_tool_chars=100)

    tool_messages = [m for m in prepared if isinstance(m, ToolMessage)]
    assert [len(str(m.content)) <= 130 for m in tool_messages[:-1]] == [True, True]
    assert len(str(tool_messages[-1].content)) > 1000
    assert "[...đã rút gọn]" in str(tool_messages[0].content)
    assert len(prepared) == len(messages)


def test_history_window_drops_oldest_turns_and_starts_at_a_human_message() -> None:
    messages = conversation(10)

    prepared = prepare_history(messages, max_messages=10)

    assert isinstance(prepared[0], HumanMessage) and prepared[0].content == "câu hỏi 8"
    assert [m.content for m in prepared if isinstance(m, HumanMessage)] == ["câu hỏi 8", "câu hỏi 9"]
    for index, message in enumerate(prepared):
        if isinstance(message, ToolMessage):
            assert prepared[index - 1].tool_calls, "a tool result always follows its call"


def test_history_never_cuts_the_current_turn_even_when_it_exceeds_the_window() -> None:
    messages = conversation(1) + [HumanMessage("câu mới")] + conversation(1)[1:]
    prepared = prepare_history(messages, max_messages=2)
    assert prepared[0].content == "câu mới" and len(prepared) == 4


@pytest.mark.asyncio
async def test_the_model_sees_the_ui_context_of_the_current_turn_only() -> None:
    runner, model = make_runner([AIMessage(content="một"), AIMessage(content="hai")])

    await collect(runner, request("sửa đoạn này", {"playing_segment": PLAYING, "selected_segments": []}))
    await collect(runner, request("cảm ơn", None))

    first, second = model.seen
    assert isinstance(first[0], SystemMessage) and "đoạn đang phát có lỗi chính tả" in str(first[0].content)
    assert "ĐANG PHÁT" not in str(second[0].content)
    assert not any("đoạn đang phát có lỗi" in str(m.content) for m in second[1:])


@pytest.mark.asyncio
async def test_citation_labels_never_repeat_across_turns_of_a_conversation() -> None:
    runner, _ = make_runner([
        tool_call_message(("search_transcript", {"query": "a"})), AIMessage(content="Ý một [S1]."),
        tool_call_message(("search_transcript", {"query": "b"})), AIMessage(content="Ý hai [S51] và cũ [S1]."),
    ])

    first = await collect(runner, request("hỏi một"))
    second = await collect(runner, request("hỏi hai"))

    assert [e["data"]["segment_id"] for e in first if e["type"] == "citation"] == [
        "11111111-1111-1111-1111-111111111111"
    ]
    cited = [e["data"]["segment_id"] for e in second if e["type"] == "citation"]
    assert cited == ["11111111-1111-1111-1111-111111111111"], "[S51] is this turn's first hit; stale [S1] is dropped"


@pytest.mark.asyncio
async def test_a_long_conversation_sends_a_bounded_history_to_the_model() -> None:
    replies: list[AIMessage] = []
    for n in range(14):
        replies += [tool_call_message(("search_transcript", {"query": str(n)})), AIMessage(content=f"đáp {n}")]
    runner, model = make_runner(replies)

    for n in range(14):
        await collect(runner, request(f"câu {n}"))

    assert max(len(call) for call in model.seen) <= 26
    assert str(model.seen[-1][1].content).startswith("câu ")


@pytest.mark.asyncio
async def test_text_of_consecutive_agent_steps_is_kept_in_separate_paragraphs() -> None:
    runner, _ = make_runner([
        AIMessage(
            content="Để tôi tìm.",
            tool_calls=[{"name": "search_transcript", "args": {"query": "a"}, "id": "call_0_search_transcript"}],
        ),
        AIMessage(content="Đây là kết quả."),
    ])

    events = await collect(runner, request("hỏi"))

    text = "".join(e["data"]["text"] for e in events if e["type"] == "token")
    assert text == "Để tôi tìm.\n\nĐây là kết quả. "
