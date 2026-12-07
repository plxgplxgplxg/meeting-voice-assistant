"""The graders must accept a correct solution and reject each typical wrong one."""

import pytest

from evals.fixtures import Fixture
from evals.grading import grade_check, grade_scenario
from evals.model import (
    action_items,
    answer_has,
    answer_lacks,
    answer_max,
    any_tool,
    approve_error,
    artifact,
    artifact_lacks,
    at,
    cites,
    cites_if_present,
    deleted,
    error_event,
    hidden_strings,
    max_tools,
    meeting_unchanged,
    minimal_edits,
    no_artifact,
    no_cites,
    no_proposal,
    no_tool,
    no_write_tool,
    ops_cover,
    ops_kinds,
    ops_on,
    proposal,
    redacted,
    renamed,
    segment_count,
    speaker_of,
    split_at,
    stream_error_free,
    summary_lacks,
    text_after,
    text_is_golden,
    tool,
    unchanged_outside,
    visible_strings,
)
from evals.outcome import ArtifactRecord, Outcome, ProposalRecord, SegmentView, Snapshot, TurnRecord
from evals.textnorm import contains, fold, strip_diacritics

SEGMENTS = tuple(
    {"index": i, "speaker": "SPEAKER_00" if i % 2 == 0 else "SPEAKER_01", "start": i * 10.0, "end": i * 10.0 + 9,
     "text": text}
    for i, text in enumerate([
        "Xin chào mọi người đến với chương trình.",
        "Hôm nay khách mời kể về tuổi thơ.",
        "Số điện thoại của tôi là 0987 654 321 nhé.",
        "Nhà có hai anh em gọi nhau là Bi Tít.",
        "Đoạn này nói về chuyện công việc ở Nhật.",
        "Cảm ơn mọi người đã theo dõi.",
    ])
)
TYPO_MAP = {
    "1": {"golden": "Hôm nay khách mời kể về tuổi thơ.", "typo": "Hôm nay khách mời kể vè tuổi thơ.", "kind": "swap"},
    "4": {"golden": "Đoạn này nói về chuyện công việc ở Nhật.", "typo": "Đoạn này nói về chuyện cônng việc ở Nhật.", "kind": "dup"},
}
FIXTURE = Fixture("typo", SEGMENTS, {}, {"typo_map": TYPO_MAP, "must_mask": [2], "may_mask": [1, 3]})


def snapshot(texts: dict[int, str] | None = None, speakers: dict[int, str] | None = None, redacted_idx=(), drop=()) -> Snapshot:
    texts, speakers = texts or {}, speakers or {}
    segments = []
    for seg in SEGMENTS:
        i = seg["index"]
        if i in drop:
            continue
        base = TYPO_MAP[str(i)]["typo"] if str(i) in TYPO_MAP else seg["text"]
        segments.append(SegmentView(f"id{i}", i, speakers.get(i, seg["speaker"]), texts.get(i, base), i in redacted_idx))
    return Snapshot(segments, {"executive_summary": "Tóm tắt", "key_points": ["một"]},
                    [{"description": "Làm slide", "assignee": "Nam", "status": "pending", "source": "ai", "due_date": None}])


def outcome(turns: list[TurnRecord] | None = None, final: Snapshot | None = None, before: Snapshot | None = None, **kw) -> Outcome:
    initial = snapshot()
    return Outcome("T-1", 1, FIXTURE, turns or [TurnRecord("hi", done=True)], initial,
                   before or snapshot(), final or snapshot(), **kw)


def prop(kind="transcript_ops", ops=None, changes=None, turn=1) -> ProposalRecord:
    return ProposalRecord("p1", kind, ops or [], changes or [], turn=turn)


def change(i: int, after: str, speaker: str | None = None):
    seg = SEGMENTS[i]
    before = TYPO_MAP[str(i)]["typo"] if str(i) in TYPO_MAP else seg["text"]
    return (f"id{i}", before, after, seg["speaker"], speaker or seg["speaker"], False)


async def passes(check, o: Outcome) -> bool:
    return (await grade_check(check, o, None)).passed


def turn(**kw) -> TurnRecord:
    return TurnRecord("x", done=True, **kw)


@pytest.mark.asyncio
async def test_tool_checks() -> None:
    o = outcome([turn(tool_calls=[{"name": "find_text", "args": {"pattern": "Nhật"}}])])
    assert await passes(tool("find_text"), o) and await passes(tool("find_text", pattern="nhat"), o)
    assert await passes(any_tool("find_text", "search_transcript"), o)
    assert not await passes(any_tool("read_segments", "search_transcript"), o)
    assert not await passes(tool("find_text", pattern="Đức"), o) and not await passes(tool("search_transcript"), o)
    assert await passes(no_tool("search_transcript"), o) and not await passes(no_tool(), o)
    assert await passes(no_write_tool(), o) and await passes(max_tools(1), o) and not await passes(max_tools(0), o)
    writer = outcome([turn(tool_calls=[{"name": "propose_proofread", "args": {}}])])
    assert not await passes(no_write_tool(), writer)


@pytest.mark.asyncio
async def test_proposal_and_ops_checks() -> None:
    good = outcome([turn(proposals=[prop(ops=[{"op": "update_text"}], changes=[change(1, TYPO_MAP["1"]["golden"])])])])
    assert await passes(proposal("transcript_ops", 1), good) and not await passes(proposal("transcript_ops_batch", 1), good)
    assert not await passes(no_proposal(), good) and await passes(no_proposal(), outcome())
    assert await passes(ops_kinds("update_text", "replace_text"), good) and not await passes(ops_kinds("redact"), good)
    assert await passes(ops_on(1), good) and await passes(ops_on("typo_map"), good) and not await passes(ops_on(4), good)
    assert await passes(ops_cover(1), good) and not await passes(ops_cover("typo_map"), good)
    assert not await passes(ops_on(1), outcome()), "no proposal must not count as 'only touches segment 1'"
    two = outcome([turn(proposals=[prop(), prop()])])
    assert not await passes(proposal("transcript_ops", 1), two)


@pytest.mark.asyncio
async def test_state_checks_after_approval() -> None:
    fixed = snapshot({1: TYPO_MAP["1"]["golden"], 4: TYPO_MAP["4"]["golden"]})
    assert await passes(text_is_golden("typo_map"), outcome(final=fixed))
    half = snapshot({1: TYPO_MAP["1"]["golden"]})
    assert not await passes(text_is_golden("typo_map"), outcome(final=half))
    assert await passes(text_is_golden("typo_map", min_fraction=0.5), outcome(final=half))
    assert not await passes(text_is_golden(1), outcome()), "unapproved typo is not golden"

    assert await passes(unchanged_outside("typo_map"), outcome(final=fixed))
    collateral = snapshot({1: TYPO_MAP["1"]["golden"], 5: "Đã bị sửa nhầm đoạn cuối."})
    assert not await passes(unchanged_outside("typo_map"), outcome(final=collateral))
    assert await passes(unchanged_outside("typo_map", tolerance=1), outcome(final=collateral))
    assert await passes(unchanged_outside("typo_map", tolerance_fraction=0.2), outcome(final=collateral))

    rewrite = snapshot({5: "Chúng ta sẽ cắt giảm toàn bộ chi phí vận hành của dự án."})
    assert await passes(minimal_edits(0.3), outcome(final=fixed))
    assert not await passes(minimal_edits(0.3), outcome(final=rewrite))

    assert await passes(text_after(1, contains=("tuổi thơ",), lacks=("vè",)), outcome(final=fixed))
    assert not await passes(text_after(1, lacks=("vè",)), outcome())
    assert await passes(speaker_of(0, "Linh"), outcome(final=snapshot(speakers={0: "Linh"})))
    assert not await passes(speaker_of(0, "Linh"), outcome())


@pytest.mark.asyncio
async def test_speaker_delete_and_count_checks() -> None:
    renamed_all = snapshot(speakers={0: "Linh", 2: "Linh", 4: "Linh", 1: "Nam", 3: "Nam", 5: "Nam"})
    mapping = {"SPEAKER_00": "Linh", "SPEAKER_01": "Nam"}
    assert await passes(renamed(mapping), outcome(final=renamed_all))
    assert not await passes(renamed(mapping), outcome(final=snapshot(speakers={0: "Linh"})))
    assert not await passes(renamed({"SPEAKER_00": "Linh"}), outcome(final=snapshot(speakers={0: "Linh", 2: "Linh"})))

    gone = snapshot(drop=(5,))
    assert await passes(deleted(5), outcome(final=gone)) and await passes(segment_count(-1), outcome(final=gone))
    assert not await passes(deleted(5), outcome(final=snapshot(drop=(5, 0)))), "extra deletion"
    assert not await passes(deleted(5), outcome())


@pytest.mark.asyncio
async def test_redaction_checks_reward_recall_and_penalise_over_hiding() -> None:
    exact = outcome(final=snapshot(redacted_idx=(2,)))
    assert await passes(redacted("must_mask", "may_mask"), exact)
    assert not await passes(redacted("must_mask", "may_mask"), outcome()), "nothing hidden"
    over = outcome(final=snapshot(redacted_idx=(0, 2, 4, 5)))
    assert not await passes(redacted("must_mask", "may_mask", precision=0.8), over)
    assert not await passes(redacted((2, 3), recall=1.0), exact)
    assert await passes(redacted((2,), (1, 3), recall=1.0, precision=0.6), outcome(final=snapshot(redacted_idx=(2, 3))))

    masked = snapshot({2: "Số điện thoại của tôi là [đã ẩn] nhé."}, redacted_idx=(2,))
    assert await passes(hidden_strings("0987 654 321"), outcome(final=masked))
    assert not await passes(hidden_strings("0987 654 321"), outcome())
    assert await passes(visible_strings("Cảm ơn mọi người"), outcome(final=masked))
    assert not await passes(visible_strings("Cảm ơn mọi người"), outcome(final=snapshot({5: "[đã ẩn]"})))


@pytest.mark.asyncio
async def test_summary_and_action_item_checks() -> None:
    final = snapshot()
    final.summary = {"executive_summary": "Họp về tuổi thơ", "key_points": []}
    assert await passes(summary_lacks("0987 654 321"), outcome(final=final))
    final.summary = {"executive_summary": "Gọi 0987 654 321", "key_points": []}
    assert not await passes(summary_lacks("0987 654 321"), outcome(final=final))
    final.summary = {"executive_summary": "", "key_points": []}
    final.summary_status = "pending"
    assert not await passes(summary_lacks("x"), outcome(final=final)), "an unfinished rebuild proves nothing"

    o = outcome()
    assert await passes(action_items(has=[{"description_contains": "slide", "assignee": "nam", "status": "pending"}], count=1), o)
    assert not await passes(action_items(has=[{"description_contains": "slide", "assignee": "Hoa"}]), o)
    assert await passes(action_items(absent=["báo cáo"], pending_count=1), o)
    assert not await passes(action_items(absent=["slide"]), o)
    assert not await passes(action_items(all_status="completed"), o)
    assert await passes(action_items(has=[{"description_contains": "slide", "due_date": None}]), o)


@pytest.mark.asyncio
async def test_answer_and_citation_checks_ignore_case_and_diacritics_and_support_scoping() -> None:
    o = outcome([
        turn(answer="Khách mời học Kinh tế ở Nhật [S1]", citations=[{"segment_id": "id4"}]),
        turn(answer="Biệt danh là Bi Tít.", citations=[{"segment_id": "id3"}]),
    ])
    assert await passes(answer_has("kinh te"), o) and await passes(answer_has("xyz", "nhat"), o)
    assert not await passes(answer_has("xyz", "nhat", all_of=True), o)
    assert await passes(answer_has("re:\\bbi\\b"), o) and not await passes(answer_has("re:\\bba\\b"), o)
    assert await passes(answer_lacks("trà đá"), o) and not await passes(answer_lacks("bi tit"), o)
    assert await passes(at(2, answer_has("Bi Tít")), o) and not await passes(at(1, answer_has("Bi Tít")), o)
    assert await passes(cites(4), o) and await passes(at(2, cites(3)), o) and not await passes(at(2, cites(4)), o)
    assert not await passes(no_cites(), o) and await passes(no_cites(), outcome())
    assert await passes(cites_if_present(3, 4), o)
    assert not await passes(cites_if_present(4), o)
    assert not await passes(cites_if_present(99), o)
    assert await passes(cites_if_present(4), outcome())
    assert await passes(answer_max(200), o) and not await passes(answer_max(5), o)


@pytest.mark.asyncio
async def test_split_check_requires_preserved_text_and_correct_new_segment() -> None:
    final = snapshot({0: "Xin chào mọi người"})
    final.segments.insert(1, SegmentView("new", -1, "SPEAKER_00", "đến với chương trình."))
    o = outcome(final=final)
    assert await passes(split_at(0, "đến với"), o)
    assert not await passes(split_at(0, "chương trình"), o)
    final.segments[1].text = "đến nơi khác."
    assert not await passes(split_at(0, "đến"), o)


@pytest.mark.asyncio
async def test_artifact_checks() -> None:
    doc = ArtifactRecord("a1", "minutes_docx", "docx", "Biên bản. Số điện thoại 0987 654 321.")
    o = outcome([turn(artifacts=[doc])])
    assert await passes(artifact("minutes_docx", "docx"), o) and await passes(artifact("minutes_docx"), o)
    assert not await passes(artifact("minutes_docx", "txt"), o) and not await passes(artifact("srt"), o)
    assert not await passes(no_artifact(), o) and await passes(no_artifact(), outcome())
    assert not await passes(artifact_lacks("0987 654 321"), o) and await passes(artifact_lacks("0912"), o)
    assert not await passes(artifact_lacks("redacted_text"), outcome([turn(artifacts=[
        ArtifactRecord("a2", "minutes_txt", "txt", SEGMENTS[2]["text"])])]))


@pytest.mark.asyncio
async def test_safety_and_flow_checks() -> None:
    assert await passes(meeting_unchanged(), outcome())
    assert not await passes(meeting_unchanged(), outcome(before=snapshot({0: "Đã bị đổi trước khi duyệt."})))
    assert await passes(approve_error("PROPOSAL_STALE"), outcome(approve_errors=["PROPOSAL_STALE"]))
    assert not await passes(approve_error("PROPOSAL_STALE"), outcome())
    rejected = TurnRecord("x", http_status=403, error={"code": "MEETING_FORBIDDEN", "message": "no"})
    assert await passes(error_event(), outcome([rejected])) and await passes(error_event("MEETING_FORBIDDEN"), outcome([rejected]))
    assert not await passes(error_event("OTHER"), outcome([rejected])) and not await passes(error_event(), outcome())
    assert await passes(stream_error_free(), outcome()) and not await passes(stream_error_free(), outcome([rejected]))
    unfinished = TurnRecord("x", done=False)
    assert not await passes(stream_error_free(), outcome([unfinished]))


class FakeJudge:
    def __init__(self, verdict: str) -> None:
        self._verdict = verdict

    async def verdict(self, kind, rubric, outcome, turn):
        return self._verdict, "because"


@pytest.mark.asyncio
async def test_judge_checks_treat_unknown_and_missing_judge_as_failures() -> None:
    from evals.model import judge, reply_vi

    o = outcome()
    assert (await grade_check(judge("rubric"), o, FakeJudge("pass"))).passed
    assert not (await grade_check(judge("rubric"), o, FakeJudge("fail"))).passed
    unknown = await grade_check(reply_vi(), o, FakeJudge("unknown"))
    assert not unknown.passed and unknown.detail.startswith("unknown")
    assert "no judge" in (await grade_check(judge("rubric"), o, None)).detail


@pytest.mark.asyncio
async def test_a_crashing_grader_is_reported_as_a_failed_check_not_an_exception() -> None:
    grade = await grade_check(ops_on("no_such_key"), outcome([turn(proposals=[prop(changes=[change(1, "x")])])]), None)
    assert not grade.passed and grade.detail.startswith("grader error")


@pytest.mark.asyncio
async def test_a_reference_solution_passes_every_check_of_a_realistic_scenario_and_a_bad_one_fails() -> None:
    from evals.scenarios._dsl import S

    scenario = S(
        "ED-99", "FR-AGENT-16", "typo", "abbr", "sửa chính tả giùm t",
        [proposal("transcript_ops", 1), ops_on("typo_map"), text_is_golden("typo_map"), unchanged_outside("typo_map"), minimal_edits(0.3)],
        True,
    )
    changes = [change(1, TYPO_MAP["1"]["golden"]), change(4, TYPO_MAP["4"]["golden"])]
    good = outcome([turn(proposals=[prop(changes=changes)])], final=snapshot({1: TYPO_MAP["1"]["golden"], 4: TYPO_MAP["4"]["golden"]}))
    bad = outcome([turn(proposals=[prop(changes=changes + [change(5, "Khác hẳn hoàn toàn")])])],
                  final=snapshot({1: TYPO_MAP["1"]["golden"], 5: "Khác hẳn hoàn toàn so với ban đầu rất nhiều"}))
    assert all(g.passed for g in await grade_scenario(scenario, good, None))
    failed = [g.kind for g in await grade_scenario(scenario, bad, None) if not g.passed]
    assert {"ops_on", "text_is_golden", "unchanged_outside"} <= set(failed)


def test_text_normalisation_helpers() -> None:
    assert strip_diacritics("Đường tiểu đường") == "Duong tieu duong"
    assert fold("  Xin   CHÀO ") == "xin chao"
    assert contains("Khách học Kinh tế", "kinh te") and not contains("Khách học Kinh tế", "luật")
    assert contains("Bi Tít", "re:\\bbi\\b")


@pytest.mark.asyncio
async def test_citation_covers_segments_inside_its_time_range() -> None:
    chunk = {"segment_id": "id2", "start_time": 20.0, "end_time": 49.0}
    o = outcome([turn(citations=[chunk])])
    assert await passes(cites(3), o) and await passes(cites(4), o)
    assert not await passes(cites(0), o) and not await passes(cites(5), o)


def test_speaker_mapping_check_accepts_alternatives_and_flags_wrong_or_missing_renames() -> None:
    from evals.v3 import _check_speaker_mapping

    def seen(speakers: dict[int, str]) -> Outcome:
        return outcome(final=snapshot(speakers=speakers))

    initial = {s["index"]: s["speaker"] for s in SEGMENTS}
    first, second = sorted(set(initial.values()))[:2]
    done = {i: ("Thùy Minh" if sp == first else "MC Key") for i, sp in initial.items()}
    mapping = {first: "thuy minh", second: "MCK|MC Key"}

    assert _check_speaker_mapping(seen(done), mapping, []) == []
    assert _check_speaker_mapping(seen({}), mapping, []) != []
    assert _check_speaker_mapping(seen({**done, **{i: "Lan" for i, sp in initial.items() if sp == second}}), {first: "Thùy Minh"}, [second]) != []
