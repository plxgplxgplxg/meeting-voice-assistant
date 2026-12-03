import json

import pytest

from evals.fixtures import Fixture
from evals.llm import LlmJudge, judge_evidence
from evals.outcome import ArtifactRecord, Outcome, SegmentView, Snapshot, TurnRecord


class RecordingClient:
    """Record judge inputs and return a fixed verdict."""

    def __init__(self) -> None:
        self.messages = []

    async def generate_chat_completion(self, messages, **kwargs):
        self.messages = messages
        return json.dumps({"verdict": "pass", "reason": "Đủ bằng chứng"})


@pytest.mark.asyncio
async def test_judge_receives_source_documents_and_prior_turn_context() -> None:
    fixture = Fixture("golden", (), {}, {})
    outcome = Outcome("case", 1, fixture)
    outcome.initial = Snapshot(segments=[SegmentView("s", 0, "A", "Thông tin gốc")])
    outcome.final = Snapshot(segments=[SegmentView("s", 0, "A", "[đã ẩn]", True)])
    outcome.turns = [
        TurnRecord(user="Che đoạn này", answer="Đã đề xuất."),
        TurnRecord(user="Xuất tài liệu", answer="Đã xuất.",
                   artifacts=[ArtifactRecord("a", "minutes_txt", "txt", "Nội dung tài liệu")]),
    ]
    client = RecordingClient()
    result = await LlmJudge(client).verdict("judge", "Kiểm tra tài liệu", outcome, 2)
    assert result[0] == "pass"
    user = client.messages[-1]["content"]
    assert "Thông tin gốc" in user and "[đã ẩn]" in user and "Nội dung tài liệu" in user
    assert "Che đoạn này" in user and "Chỉ chấm câu trả lời ở lượt 2" in user
    assert "chưa được người duyệt" in judge_evidence(outcome)
