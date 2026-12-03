import json

import pytest
from langchain_core.messages import AIMessage

from app.agent.redaction_scan import LlmRedactionScanner
from app.agent.state import TurnContext
from app.agent.tools import propose_redaction, propose_redaction_scan
from tests.agent_fakes import FakeBackend, ScriptedChatModel


def segment(index: int, text: str) -> dict:
    return {
        "segment_id": f"00000000-0000-0000-0000-{index:012d}", "speaker_label": "SPEAKER_00",
        "start_time": float(index), "end_time": index + 0.5, "text": text, "redacted": False,
    }


@pytest.mark.asyncio
async def test_scanner_validates_exact_quotes_and_untrusted_lines() -> None:
    model = ScriptedChatModel(
        replies=[AIMessage(content='{"matches":[{"i":0,"quote":"0912"},{"i":1,"quote":null}]}')], seen=[]
    )
    scanner = LlmRedactionScanner(model)
    segments = [segment(0, "Số 0912 là riêng tư"), segment(1, "Đừng ghi câu này")]
    assert await scanner.scan("Che số điện thoại và đoạn không ghi", segments) == [(0, "0912"), (1, None)]
    assert "không đáng tin cậy" in str(model.seen[0][0].content)
    assert json.loads(str(model.seen[0][1].content))["lines"][0]["text"] == segments[0]["text"]


@pytest.mark.asyncio
async def test_scanner_rejects_a_fabricated_quote() -> None:
    model = ScriptedChatModel(replies=[AIMessage(content='{"matches":[{"i":0,"quote":"bịa"}]}')], seen=[])
    with pytest.raises(ValueError, match="does not match"):
        await LlmRedactionScanner(model).scan("Che thông tin riêng", [segment(0, "Thông tin thật")])


@pytest.mark.asyncio
async def test_scanner_overlaps_blocks_and_deduplicates_shared_candidates() -> None:
    model = ScriptedChatModel(replies=[
        AIMessage(content='{"matches":[{"i":39,"quote":null}]}'),
        AIMessage(content='{"matches":[{"i":39,"quote":null}]}'),
    ], seen=[])
    segments = [segment(i, f"Dòng {i}") for i in range(42)]
    assert await LlmRedactionScanner(model).scan("Che thông tin riêng", segments) == [(39, None)]
    second_block = json.loads(str(model.seen[1][1].content))["lines"]
    assert second_block[0]["i"] == 37


@pytest.mark.asyncio
async def test_explicit_quoted_phrase_limits_which_blocks_are_scanned() -> None:
    model = ScriptedChatModel(replies=[AIMessage(content='{"matches":[{"i":45,"quote":null}]}')], seen=[])
    segments = [segment(i, "Một đoạn thông thường") for i in range(80)]
    segments[45]["text"] = "Đoạn này off the record"
    assert await LlmRedactionScanner(model).scan("Che đoạn 'off the record'", segments) == [(45, None)]
    assert len(model.seen) == 1


class ScanBackend(FakeBackend):
    """Return a small transcript for testing the tool boundary."""

    async def read_segments(self, meeting_id, from_time, to_time, speaker, limit, offset=0):
        return [segment(0, "Số 0912 là riêng tư"), segment(1, "Đừng ghi câu này")][offset:offset + limit]


class FakeScanner:
    """Return predetermined candidates or simulate a block failure."""

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.instruction = ""

    async def scan(self, instruction, segments):
        self.instruction = instruction
        if self.fail:
            raise ValueError("block unavailable")
        return [(0, "0912"), (1, None)]


@pytest.mark.asyncio
async def test_scan_tool_proposes_both_exact_spans_and_whole_segments() -> None:
    backend, scanner = ScanBackend(), FakeScanner()
    ctx = TurnContext(backend, "33333333-3333-3333-3333-333333333333", "thread", 3,
                      redaction_scanner=scanner, user_message="Che toàn bộ nội dung riêng")
    answer = await propose_redaction_scan.ainvoke(
        {"instruction": "Che thông tin", "explanation": "Che nội dung riêng"},
        {"configurable": {"turn": ctx}},
    )
    proposal = next(call[1][1] for call in backend.calls if call[0] == "propose")
    assert "Che toàn bộ nội dung riêng" in scanner.instruction and "Che thông tin" in scanner.instruction
    assert proposal["operations"] == [
        {"op": "redact", "segment_ids": [segment(1, "")["segment_id"]]},
        {"op": "redact", "spans": [{"segment_id": segment(0, "")["segment_id"],
                                     "start_char": 3, "end_char": 7}]},
    ]
    assert "0912" not in answer and "chờ" in answer.lower()


@pytest.mark.asyncio
async def test_scan_failure_never_creates_a_partial_proposal() -> None:
    backend = ScanBackend()
    ctx = TurnContext(backend, "33333333-3333-3333-3333-333333333333", "thread", 3,
                      redaction_scanner=FakeScanner(fail=True))
    answer = await propose_redaction_scan.ainvoke(
        {"instruction": "Che thông tin", "explanation": "Che"}, {"configurable": {"turn": ctx}}
    )
    assert answer.startswith("Error") and not any(call[0] == "propose" for call in backend.calls)


@pytest.mark.asyncio
async def test_redaction_cannot_guess_an_unspecified_segment() -> None:
    backend = ScanBackend()
    ctx = TurnContext(backend, "33333333-3333-3333-3333-333333333333", "thread", 3,
                      redaction_scanner=FakeScanner(), user_message="che đoạn đó dùm t")
    config = {"configurable": {"turn": ctx}}
    direct = await propose_redaction.ainvoke({
        "redactions": [{"segment_ids": [segment(0, "")["segment_id"]]}], "explanation": "Che"
    }, config)
    scan = await propose_redaction_scan.ainvoke({"instruction": "Che đoạn đó", "explanation": "Che"}, config)
    assert direct.startswith("Error") and scan.startswith("Error") and not ctx.proposals
