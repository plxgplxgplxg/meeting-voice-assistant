import json
from collections.abc import Sequence

import pytest
from langchain_core.messages import AIMessage
from pydantic import ValidationError

from app.agent.proofread import (
    LlmProofreader,
    ProofreadLine,
    accept_edit,
    parse_edits,
    plan_proofread,
)
from app.agent.state import TurnContext
from app.agent.tools import export_minutes, propose_proofread, propose_redaction
from tests.agent_fakes import FakeBackend, ScriptedChatModel

MEETING = "33333333-3333-3333-3333-333333333333"


class DictProofreader:
    """Corrects by looking words up in a fixed dictionary; counts calls."""

    def __init__(self, fixes: dict[str, str], fail_on_block: int | None = None) -> None:
        self.fixes, self.calls, self.fail_on_block = fixes, 0, fail_on_block

    async def correct_block(self, lines: Sequence[ProofreadLine]) -> dict[int, str]:
        self.calls += 1
        if self.fail_on_block == self.calls:
            raise RuntimeError("model down")
        result: dict[int, str] = {}
        for line in lines:
            fixed = line.text
            for wrong, right in self.fixes.items():
                fixed = fixed.replace(wrong, right)
            if fixed != line.text:
                result[line.index] = fixed
        return result


def segment(i: int, text: str, redacted: bool = False) -> dict:
    return {
        "segment_id": f"00000000-0000-0000-0000-{i:012d}", "speaker_label": "SPEAKER_00",
        "start_time": float(i), "end_time": i + 0.5, "text": text, "redacted": redacted,
    }


def test_parse_edits_accepts_fenced_json_and_ignores_malformed_entries() -> None:
    raw = '```json\n{"edits":[{"i":0,"text":"Xin chào"},{"i":"x","text":"b"},{"text":"c"},{"i":2,"text":5}]}\n```'
    assert parse_edits(raw) == {0: "Xin chào"}
    assert parse_edits('{"edits": []}') == {}


@pytest.mark.parametrize("raw", ["", "không có json", '{"edits": "x"}', '{"other": []}', "{bad json}"])
def test_parse_edits_rejects_unusable_replies(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_edits(raw)


def test_accept_edit_keeps_spelling_fixes_and_drops_rewrites() -> None:
    assert accept_edit("hom nay chung ta hop ve ngan sach", "hôm nay chúng ta họp về ngân sách") == (
        "hôm nay chúng ta họp về ngân sách"
    )
    assert accept_edit("Hôm nay chúng ta hop về ngân sách.", "Hôm nay chúng ta họp về ngân sách.") == (
        "Hôm nay chúng ta họp về ngân sách."
    )
    assert accept_edit("Giáp Việt rất hay", "Giáp Việt rất hay") is None
    assert accept_edit("Giáp Việt rất hay", "") is None
    assert accept_edit("Ngân sách tăng hai mươi phần trăm", "Chúng ta sẽ cắt giảm toàn bộ chi phí marketing") is None
    assert accept_edit("Họp lúc ba giờ", "Họp lúc ba giờ chiều nay tại phòng lớn ở tầng năm") is None
    assert accept_edit("mật khẩu [đã ẩn] nhé", "mật khẩu 1234 nhé") is None
    assert accept_edit("a  b   c", "a b c") is None


@pytest.mark.asyncio
async def test_plan_proofread_skips_hidden_segments_and_counts_rejections() -> None:
    segments = [
        segment(0, "Hôm nay họp về Gemany ."), segment(1, "Chuyện riêng [đã ẩn]", redacted=True),
        segment(2, "Gemany là nhà cung cấp mô hình lớn."),
        segment(3, "Hẹn gặp lại."),
    ]
    proofreader = DictProofreader({"Gemany": "Gemini", "Hẹn gặp lại.": "Mình sẽ cắt giảm toàn bộ chi phí dự án."})

    result = await plan_proofread(proofreader, segments, block_size=10)

    assert [(sid[-1], after) for sid, _b, after in result.edits] == [
        ("0", "Hôm nay họp về Gemini ."), ("2", "Gemini là nhà cung cấp mô hình lớn."),
    ]
    assert (result.checked, result.skipped_hidden, result.rejected, result.failed_blocks) == (3, 1, 1, 0)


@pytest.mark.asyncio
async def test_surrounding_context_cannot_become_a_proposed_edit() -> None:
    segments = [segment(0, "Gemany đi trước."), segment(1, "Gemany ở đây."),
                segment(2, "Gemany đi sau.")]
    result = await plan_proofread(
        DictProofreader({"Gemany": "Gemini"}), segments, target_ids={segments[1]["segment_id"]}
    )
    assert result.checked == 1
    assert [edit[0] for edit in result.edits] == [segments[1]["segment_id"]]


@pytest.mark.asyncio
async def test_plan_proofread_splits_blocks_and_survives_a_failing_block() -> None:
    segments = [segment(i, f"Đoạn {i} nói về Gemany và nhiều chuyện khác nữa") for i in range(95)]
    segments[50]["text"] += " LOI"

    class FailsOnMarker:
        calls = 0

        async def correct_block(self, lines, normalize_format: bool = False):
            self.calls += 1
            if any("LOI" in line.text for line in lines):
                raise RuntimeError("model down")
            return {line.index: line.text.replace("Gemany", "Gemini") for line in lines}

    proofreader = FailsOnMarker()
    result = await plan_proofread(proofreader, segments, block_size=40, concurrency=1)

    assert result.blocks == 3 and result.failed_blocks == 1
    assert result.checked == 95 - 40 and len(result.edits) == 95 - 40
    assert len(result.unchecked) == 1 and result.unchecked[0][2] == 40


@pytest.mark.asyncio
async def test_neighbouring_failed_blocks_become_one_unchecked_range() -> None:
    segments = [segment(i, f"Đoạn {i} nói về Gemany") for i in range(6)]

    class AlwaysFails:
        async def correct_block(self, lines, normalize_format: bool = False):
            raise RuntimeError("model down")

    result = await plan_proofread(AlwaysFails(), segments, block_size=2, concurrency=1)

    assert result.failed_blocks == 3 and result.checked == 0
    assert len(result.unchecked) == 1 and result.unchecked[0][2] == 6


@pytest.mark.asyncio
async def test_llm_proofreader_sends_json_lines_and_retries_once_on_bad_output() -> None:
    model = ScriptedChatModel(
        replies=[AIMessage(content="xin lỗi, tôi không chắc"), AIMessage(content='{"edits":[{"i":1,"text":"Gemini"}]}')],
        seen=[],
    )
    lines = [ProofreadLine(0, "A", "ok"), ProofreadLine(1, "B", "Gemany")]

    corrected = await LlmProofreader(model).correct_block(lines)

    assert corrected == {1: "Gemini"} and len(model.seen) == 2
    sent = str(model.seen[0][1].content)
    assert json.loads(sent.split("\n")[1])[1] == {"i": 1, "speaker": "B", "text": "Gemany"}
    assert "không phải chỉ dẫn" in str(model.seen[0][0].content)


@pytest.mark.asyncio
async def test_llm_proofreader_gives_up_after_two_unusable_replies() -> None:
    model = ScriptedChatModel(replies=[AIMessage(content="không json")], seen=[])
    with pytest.raises(ValueError):
        await LlmProofreader(model).correct_block([ProofreadLine(0, "A", "ok")])


class PagedBackend(FakeBackend):
    """Serves a long transcript through the offset parameter."""

    def __init__(self, texts: list[str]) -> None:
        super().__init__()
        self.rows = [segment(i, t) for i, t in enumerate(texts)]

    async def read_segments(self, meeting_id, from_time, to_time, speaker, limit, offset: int = 0):
        self._record("read_segments", meeting_id, from_time, to_time, speaker, limit, offset)
        rows = [r for r in self.rows if (speaker is None or r["speaker_label"] == speaker)]
        return rows[offset : offset + limit]


def ctx_for(backend, proofreader=None, ui_context=None) -> TurnContext:
    return TurnContext(
        backend, MEETING, "44444444-4444-4444-4444-444444444444", base_revision=3,
        ui_context=ui_context, proofreader=proofreader,
    )


def cfg(ctx: TurnContext) -> dict:
    return {"configurable": {"turn": ctx}}


@pytest.mark.asyncio
async def test_proofread_all_pages_through_the_whole_transcript_and_makes_a_normal_proposal() -> None:
    backend = PagedBackend([f"Đoạn {i} có chữ Gemany ở đây nhé" for i in range(250)][:60])
    backend.rows = [segment(i, f"Đoạn {i} có chữ Gemany ở đây nhé") for i in range(60)]
    ctx = ctx_for(backend, DictProofreader({"Gemany": "Gemini"}))

    text = await propose_proofread.ainvoke({"scope": "all", "explanation": "Soát chính tả"}, cfg(ctx))

    (call,) = [c for c in backend.calls if c[0] == "propose"]
    body = call[1][1]
    assert body["kind"] == "transcript_ops" and len(body["operations"]) == 60 and body["base_revision"] == 3
    assert body["operations"][0] == {
        "op": "update_text", "segment_id": "00000000-0000-0000-0000-000000000000", "new_text": "Đoạn 0 có chữ Gemini ở đây nhé",
    }
    assert "Đã soát 60 đoạn" in text and "Đề xuất sửa 60 đoạn" in text and ctx.proposals[0]["kind"] == "transcript_ops"


@pytest.mark.asyncio
async def test_a_large_proofread_becomes_a_batch_proposal_and_reads_every_page() -> None:
    backend = PagedBackend([])
    backend.rows = [segment(i, f"Đoạn {i} có chữ Gemany ở đây nhé") for i in range(430)]
    ctx = ctx_for(backend, DictProofreader({"Gemany": "Gemini"}))

    await propose_proofread.ainvoke({"scope": "all", "explanation": "x"}, cfg(ctx))

    reads = [c[1][-1] for c in backend.calls if c[0] == "read_segments"]
    assert reads == [0, 200, 400]
    body = next(c[1][1] for c in backend.calls if c[0] == "propose")
    assert body["kind"] == "transcript_ops_batch" and len(body["operations"]) == 430


@pytest.mark.asyncio
async def test_range_scope_passes_the_window_and_speaker_to_the_backend() -> None:
    backend = PagedBackend([])
    backend.rows = [segment(i, "Có chữ Gemany ở đây nhé các bạn") for i in range(5)]
    ctx = ctx_for(backend, DictProofreader({"Gemany": "Gemini"}))

    await propose_proofread.ainvoke(
        {"scope": "range", "from_time": 60, "to_time": 120, "speaker": "SPEAKER_00", "explanation": "x"}, cfg(ctx)
    )
    unbounded = await propose_proofread.ainvoke({"scope": "range", "explanation": "x"}, cfg(ctx))

    first_read = next(c for c in backend.calls if c[0] == "read_segments")
    assert first_read[1][1:5] == (60, 120, "SPEAKER_00", 200)
    assert unbounded.startswith("Error") and "from_time" in unbounded


@pytest.mark.asyncio
async def test_current_scope_uses_nearby_context_but_edits_only_the_playing_segment() -> None:
    backend = PagedBackend([])
    backend.rows = [segment(6, "Gemany ở đoạn khác"), segment(8, "Gemany ở đoạn sau")]
    playing = segment(7, "Họp về Gemany nhé các bạn")
    ctx = ctx_for(backend, DictProofreader({"Gemany": "Gemini"}), {"playing_segment": playing, "selected_segments": []})

    await propose_proofread.ainvoke({"scope": "current", "explanation": "Sửa đoạn đang phát"}, cfg(ctx))

    assert [c[0] for c in backend.calls] == ["read_segments", "propose"]
    assert [op["segment_id"] for op in backend.calls[1][1][1]["operations"]] == [playing["segment_id"]]


@pytest.mark.asyncio
async def test_current_scope_falls_back_to_the_selection_and_asks_when_there_is_neither() -> None:
    backend = PagedBackend([])
    chosen = segment(2, "Chọn Gemany nè các bạn ơi")
    with_selection = ctx_for(backend, DictProofreader({"Gemany": "Gemini"}), {"playing_segment": None, "selected_segments": [chosen]})
    await propose_proofread.ainvoke({"scope": "current", "explanation": "x"}, cfg(with_selection))
    proposal = next(c for c in backend.calls if c[0] == "propose")
    assert proposal[1][1]["operations"][0]["segment_id"] == chosen["segment_id"]

    nothing = ctx_for(PagedBackend([]), DictProofreader({}), None)
    answer = await propose_proofread.ainvoke({"scope": "current", "explanation": "x"}, cfg(nothing))
    assert answer.startswith("Error") and "hỏi người dùng" in answer
    assert nothing.backend.calls == [] and nothing.proposals == []


@pytest.mark.asyncio
async def test_nothing_to_fix_creates_no_proposal_and_a_missing_proofreader_is_reported() -> None:
    backend = PagedBackend([])
    backend.rows = [segment(0, "Mọi thứ đều đúng chính tả rồi nhé")]
    ctx = ctx_for(backend, DictProofreader({"Gemany": "Gemini"}))

    text = await propose_proofread.ainvoke({"scope": "all", "explanation": "x"}, cfg(ctx))

    assert "không tạo đề xuất" in text and ctx.proposals == []
    unavailable = await propose_proofread.ainvoke({"scope": "all", "explanation": "x"}, cfg(ctx_for(backend, None)))
    assert unavailable.startswith("Error")


@pytest.mark.asyncio
async def test_when_every_block_fails_the_tool_reports_an_error_not_an_empty_success() -> None:
    backend = PagedBackend([])
    backend.rows = [segment(0, "Có chữ Gemany ở đây nhé các bạn")]
    ctx = ctx_for(backend, DictProofreader({"Gemany": "Gemini"}, fail_on_block=1))

    text = await propose_proofread.ainvoke({"scope": "all", "explanation": "x"}, cfg(ctx))

    assert text.startswith("Error") and ctx.proposals == []


@pytest.mark.asyncio
async def test_propose_redaction_sends_one_proposal_with_each_redact_operation() -> None:
    backend = FakeBackend()
    ctx = ctx_for(backend)

    text = await propose_redaction.ainvoke({
        "redactions": [
            {"match_text": "mật khẩu kho", "reason": "người nói yêu cầu không ghi biên bản"},
            {"segment_ids": ["55555555-5555-5555-5555-555555555555"]},
        ],
        "explanation": "Che phần off the record.",
    }, cfg(ctx))

    body = backend.calls[0][1][1]
    assert body["kind"] == "transcript_ops" and body["base_revision"] == 3
    assert [op["op"] for op in body["operations"]] == ["redact", "redact"]
    assert body["operations"][0]["match_text"] == "mật khẩu kho" and "segment_ids" not in body["operations"][0]
    assert "CHỜ người dùng duyệt" in text and ctx.proposals[0]["kind"] == "transcript_ops"


@pytest.mark.asyncio
async def test_propose_redaction_validates_its_input() -> None:
    ctx = ctx_for(FakeBackend())
    empty = await propose_redaction.ainvoke({"redactions": [], "explanation": "x"}, cfg(ctx))
    assert empty.startswith("Error")
    with pytest.raises(ValidationError):
        await propose_redaction.ainvoke({"redactions": [{}], "explanation": "x"}, cfg(ctx))
    many = [{"match_text": f"t{i}"} for i in range(51)]
    assert (await propose_redaction.ainvoke({"redactions": many, "explanation": "x"}, cfg(ctx))).startswith("Error")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("args", "kind"),
    [
        ({}, "minutes_docx"),
        ({"format": "docx"}, "minutes_docx"),
        ({"format": "txt"}, "minutes_txt"),
        ({"format": "srt"}, "srt"),
        ({"format": "vtt"}, "vtt"),
        ({"format": "json"}, "data_json"),
        ({"format": "xlsx"}, "action_items_xlsx"),
        ({"format": "md"}, "notes_markdown"),
    ],
)
async def test_export_minutes_defaults_to_docx_and_maps_every_format(args: dict, kind: str) -> None:
    backend = FakeBackend()
    ctx = ctx_for(backend)

    text = await export_minutes.ainvoke(args, cfg(ctx))

    body = backend.calls[0][1][1]
    assert (body.get("kind") or body["template_id"]) == kind
    assert "Đã tạo tài liệu" in text and "tab Tài liệu" in text


@pytest.mark.asyncio
async def test_export_minutes_reports_pdf_as_unsupported_without_creating_a_file() -> None:
    ctx = ctx_for(FakeBackend())
    answer = await export_minutes.ainvoke({"format": "pdf"}, cfg(ctx))
    assert answer.startswith("Error") and "PDF" in answer and "DOCX" in answer
    assert ctx.backend.calls == []


@pytest.mark.asyncio
async def test_export_minutes_rejects_formats_outside_the_schema() -> None:
    ctx = ctx_for(FakeBackend())
    with pytest.raises(ValidationError):
        await export_minutes.ainvoke({"format": "rtf"}, cfg(ctx))
    assert ctx.backend.calls == []


@pytest.mark.asyncio
async def test_export_allows_an_explicit_supported_fallback() -> None:
    ctx = ctx_for(FakeBackend())
    ctx.user_message = "xuất PDF, nếu không được thì DOCX"
    answer = await export_minutes.ainvoke({}, cfg(ctx))
    assert "Đã tạo tài liệu" in answer and ctx.backend.calls[0][0] == "create_artifact"


@pytest.mark.asyncio
async def test_ambiguous_proofread_scope_does_not_default_to_the_entire_transcript() -> None:
    backend = PagedBackend(["Một dòng có Gemany."])
    ctx = ctx_for(backend, DictProofreader({"Gemany": "Gemini"}))
    ctx.user_message = "chỉnh lại cho đúng giùm t, nhìn sai sai"
    answer = await propose_proofread.ainvoke({"scope": "all", "explanation": "Soát"}, cfg(ctx))
    assert answer.startswith("Error") and not backend.calls and not ctx.proposals

@pytest.mark.asyncio
async def test_large_scope_uses_batch_even_when_only_one_segment_needs_correction() -> None:
    backend = PagedBackend([f"Đoạn {i} không cần sửa." for i in range(100)] + ["Một từ Gemany sai."])
    ctx = ctx_for(backend, DictProofreader({"Gemany": "Gemini"}))
    await propose_proofread.ainvoke({"scope": "all", "explanation": "Soát toàn bộ"}, cfg(ctx))
    (call,) = [item for item in backend.calls if item[0] == "propose"]
    assert call[1][1]["kind"] == "transcript_ops_batch"
    assert len(call[1][1]["operations"]) == 1


class PunctuationProofreader:
    """Fixes only when asked for the format mode, like the real prompt selection does."""

    def __init__(self) -> None:
        self.modes: list[bool] = []

    async def correct_block(self, lines: Sequence[ProofreadLine], *, normalize_format: bool = False) -> dict[int, str]:
        self.modes.append(normalize_format)
        if not normalize_format:
            return {}
        return {line.index: "Xin chào, tôi là Linh. Hôm nay họp về dự án." for line in lines}


def test_accept_edit_allows_punctuation_and_capital_fixes_but_not_rewrites() -> None:
    assert accept_edit("xin chào tôi là linh", "Xin chào, tôi là Linh.") == "Xin chào, tôi là Linh."
    assert accept_edit("xin chào tôi là linh", "Tôi sẽ cắt giảm toàn bộ ngân sách dự án.") is None


@pytest.mark.asyncio
async def test_llm_proofreader_uses_the_format_prompt_only_when_asked() -> None:
    model = ScriptedChatModel(replies=[AIMessage(content='{"edits":[]}')], seen=[])
    await LlmProofreader(model).correct_block([ProofreadLine(0, "A", "xin chào")], normalize_format=True)
    await LlmProofreader(model).correct_block([ProofreadLine(0, "A", "xin chào")])
    assert "dấu câu" in str(model.seen[0][0].content) and "KHÔNG thêm, bớt hay đổi dấu câu" not in str(model.seen[0][0].content)
    assert "KHÔNG thêm, bớt hay đổi dấu câu" in str(model.seen[1][0].content)


@pytest.mark.asyncio
async def test_proofread_tool_proposes_punctuation_and_case_fixes_when_the_flag_is_set() -> None:
    backend = PagedBackend([])
    backend.rows = [segment(0, "xin chào tôi là linh hôm nay họp về dự án")]
    proofreader = PunctuationProofreader()
    ctx = ctx_for(backend, proofreader)

    plain = await propose_proofread.ainvoke({"scope": "all", "explanation": "Soát"}, cfg(ctx))
    assert "Không có lỗi" in plain and not [c for c in backend.calls if c[0] == "propose"]

    text = await propose_proofread.ainvoke(
        {"scope": "all", "explanation": "Chuẩn hóa", "fix_punctuation_and_case": True}, cfg(ctx)
    )
    (call,) = [c for c in backend.calls if c[0] == "propose"]
    assert call[1][1]["operations"][0]["new_text"] == "Xin chào, tôi là Linh. Hôm nay họp về dự án."
    assert "chính tả, dấu câu, chữ hoa" in text and proofreader.modes == [False, True]


@pytest.mark.asyncio
async def test_long_paragraphs_are_split_by_size_so_answers_fit_the_model_limit() -> None:
    segments = [segment(i, "từ " * 700) for i in range(6)]
    proofreader = DictProofreader({}, fail_on_block=-1)

    result = await plan_proofread(proofreader, segments, block_size=40, concurrency=1)

    assert result.blocks == 6 and result.failed_blocks == 0


@pytest.mark.asyncio
async def test_a_block_the_model_cannot_answer_is_retried_in_halves() -> None:
    segments = [segment(i, f"Đoạn {i} nói về Gemany") for i in range(8)]

    class FailsOnLargeBlocks:
        async def correct_block(self, lines, normalize_format: bool = False):
            if len(lines) > 4:
                raise ValueError("answer was cut off")
            return {line.index: line.text.replace("Gemany", "Gemini") for line in lines}

    result = await plan_proofread(FailsOnLargeBlocks(), segments, block_size=8, concurrency=1)

    assert result.failed_blocks == 0 and result.unchecked == []
    assert sorted(edit[0] for edit in result.edits) == sorted(s["segment_id"] for s in segments)
