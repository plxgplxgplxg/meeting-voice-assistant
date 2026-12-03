from langchain_core.messages import HumanMessage, ToolMessage

from app.agent.fake import FakeAgentChatModel


def test_mock_deadline_answer_uses_a_retrieved_citation() -> None:
    model = FakeAgentChatModel()
    question = HumanMessage(content="Hạn chót nộp báo cáo là khi nào?")
    search = model.invoke([question])
    assert search.tool_calls[0]["name"] == "search_transcript"
    result = ToolMessage(
        content="[S2] SPEAKER_01: Hạn chót là thứ Sáu tuần sau, gửi bản nháp trước.",
        name="search_transcript",
        tool_call_id=search.tool_calls[0]["id"],
    )
    answer = model.invoke([question, search, result])
    assert answer.content == "Hạn chót là thứ Sáu tuần sau. [S2]"


def test_mock_deadline_answer_does_not_invent_a_source() -> None:
    model = FakeAgentChatModel()
    result = ToolMessage(content="Không tìm thấy đoạn nào phù hợp.", name="search_transcript", tool_call_id="test")
    answer = model.invoke([HumanMessage(content="Hạn chót?"), result])
    assert answer.content == "Tôi không tìm thấy thông tin này trong bản phiên âm."
