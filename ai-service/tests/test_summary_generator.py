import json

import pytest

from app.core.errors import ProviderError, ProviderNotConfiguredError
from app.rag.generator import MeetingSummaryGenerator, split_transcript


class ScriptedLLM:
    """LLM stub answering from a queue; the last answer repeats when the queue runs out."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.calls: list[dict] = []

    async def generate_chat_completion(
        self, messages, temperature: float = 0.2, response_format=None
    ) -> str:
        self.calls.append({"messages": messages, "response_format": response_format})
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


def summary(text: str = "Tóm tắt", points: list[str] | None = None, actions: list[dict] | None = None) -> str:
    return json.dumps(
        {"executive_summary": text, "key_points": points or [], "action_items": actions or []},
        ensure_ascii=False,
    )


@pytest.mark.asyncio
async def test_summary_without_api_key_raises_instead_of_returning_a_canned_summary() -> None:
    """With no LLM key the generator fails explicitly; no placeholder summary is produced."""
    generator = MeetingSummaryGenerator(provider="gemini")
    generator.llm_client.api_key = ""
    with pytest.raises(ProviderNotConfiguredError):
        await generator.generate_summary("Nội dung cuộc họp...")


@pytest.mark.asyncio
async def test_summary_parses_fenced_json() -> None:
    payload = json.dumps({"executive_summary": "Tóm tắt", "key_points": ["a"], "action_items": []})
    generator = MeetingSummaryGenerator(llm_client=ScriptedLLM(f"```json\n{payload}\n```"))
    result = await generator.generate_summary("text")
    assert result["executive_summary"] == "Tóm tắt"
    assert result["key_points"] == ["a"]


@pytest.mark.asyncio
async def test_summary_with_invalid_json_raises_provider_error() -> None:
    generator = MeetingSummaryGenerator(llm_client=ScriptedLLM("not json at all"))
    with pytest.raises(ProviderError):
        await generator.generate_summary("text")


@pytest.mark.asyncio
async def test_summary_requests_json_mode() -> None:
    llm = ScriptedLLM(summary())

    await MeetingSummaryGenerator(llm_client=llm).generate_summary("text")

    assert llm.calls[0]["response_format"] == {"type": "json_object"}


@pytest.mark.asyncio
async def test_unknown_keys_are_ignored_and_missing_optional_fields_default() -> None:
    llm = ScriptedLLM(json.dumps({"executive_summary": "Tóm tắt", "mood": "tốt"}))

    result = await MeetingSummaryGenerator(llm_client=llm).generate_summary("text")

    assert result == {
        "executive_summary": "Tóm tắt", "key_points": [], "action_items": [], "topics": [], "category": "other",
    }


@pytest.mark.asyncio
async def test_action_items_are_validated_and_keep_a_null_assignee() -> None:
    actions = [{"description": "Gửi lịch", "assignee": None}, {"description": "Viết báo cáo", "assignee": "Linh"}]
    llm = ScriptedLLM(summary(actions=actions))

    result = await MeetingSummaryGenerator(llm_client=llm).generate_summary("text")

    assert result["action_items"] == [
        {"description": "Gửi lịch", "assignee": None, "status": "pending"},
        {"description": "Viết báo cáo", "assignee": "Linh", "status": "pending"},
    ]


@pytest.mark.asyncio
async def test_a_payload_missing_the_summary_is_corrected_once() -> None:
    llm = ScriptedLLM(json.dumps({"key_points": ["a"]}), summary("Đã sửa"))

    result = await MeetingSummaryGenerator(llm_client=llm).generate_summary("text")

    assert result["executive_summary"] == "Đã sửa"
    assert len(llm.calls) == 2
    correction = llm.calls[1]["messages"][-1]["content"]
    assert correction.startswith("Phản hồi trước không hợp lệ") and "executive_summary" in correction
    assert llm.calls[1]["messages"][-2]["role"] == "assistant"


@pytest.mark.asyncio
async def test_a_payload_that_stays_invalid_fails_after_the_single_retry() -> None:
    llm = ScriptedLLM(json.dumps({"executive_summary": ""}))

    with pytest.raises(ProviderError):
        await MeetingSummaryGenerator(llm_client=llm).generate_summary("text")

    assert len(llm.calls) == 2


@pytest.mark.parametrize(
    ("transcript", "max_chars", "expected"),
    [
        ("a\nb\nc", 100, ["a\nb\nc"]),
        ("aaaa\nbbbb\ncccc", 9, ["aaaa\nbbbb", "cccc"]),
        ("x" * 25, 10, ["x" * 10, "x" * 10, "x" * 5]),
        ("", 10, []),
    ],
)
def test_split_transcript_prefers_line_boundaries(transcript: str, max_chars: int, expected: list[str]) -> None:
    assert split_transcript(transcript, max_chars) == expected


@pytest.mark.asyncio
async def test_a_long_transcript_is_summarized_in_parts_and_merged() -> None:
    llm = ScriptedLLM(
        summary("Phần 1", ["ý 1"], [{"description": "việc 1"}]),
        summary("Phần 2", ["ý 2"], [{"description": "việc 2"}]),
        summary("Tổng hợp", ["ý 1", "ý 2"], [{"description": "việc 1"}, {"description": "việc 2"}]),
    )
    transcript = "\n".join(f"Speaker {i % 2}: " + "nội dung " * 30 for i in range(8))
    generator = MeetingSummaryGenerator(llm_client=llm, max_input_chars=len(transcript) // 2 + 50)

    result = await generator.generate_summary(transcript)

    assert len(llm.calls) == 3
    merge_prompt = llm.calls[-1]["messages"]
    assert "Phần 1" in merge_prompt[-1]["content"] and "Phần 2" in merge_prompt[-1]["content"]
    assert result["executive_summary"] == "Tổng hợp"
    assert [item["description"] for item in result["action_items"]] == ["việc 1", "việc 2"]


@pytest.mark.asyncio
async def test_a_short_transcript_uses_a_single_call() -> None:
    llm = ScriptedLLM(summary())

    await MeetingSummaryGenerator(llm_client=llm, max_input_chars=10_000).generate_summary("ngắn")

    assert len(llm.calls) == 1
