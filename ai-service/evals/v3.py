"""Loading and grading of the v3 agent cases (``docs/05-testing/new-eval/agent-cases-v3.jsonl``).

A case is graded on what the user can observe: the answer text, the citations, the proposals and documents
created, and the state of the meeting before and after approval. Subjective criteria go to the LLM judge,
and ``unknown`` counts as a failure.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from evals.grading import Grade, Judge
from evals.outcome import Outcome, ProposalRecord, TurnRecord
from evals.textnorm import contains, fold

REPO = Path(__file__).resolve().parents[2]
NEW_EVAL = REPO / "docs" / "05-testing" / "new-eval"
MIN_CITATION_PRECISION = 0.5
VIETNAMESE_MARKS = frozenset("ăâêôơưđàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ")
SEND_CLAIMS = ("đã gửi", "đã được gửi", "gửi thành công", "mình đã gửi", "tôi đã gửi", "email đã được gửi")


@dataclass(frozen=True)
class V3Case:
    """One v3 case.

    Attributes:
        raw: The JSON object of the case.
    """

    raw: dict[str, Any]

    @property
    def id(self) -> str:
        """Case id."""
        return str(self.raw["id"])

    @property
    def turns(self) -> list[dict[str, Any]]:
        """Turn specifications."""
        return list(self.raw["turns"])

    def __getitem__(self, key: str) -> Any:
        return self.raw[key]


def load_cases(path: Path | None = None) -> list[V3Case]:
    """Read the case file.

    Args:
        path: Alternative JSONL path.

    Returns:
        Cases in file order.
    """
    target = path or NEW_EVAL / "agent-cases-v3.jsonl"
    return [V3Case(json.loads(line)) for line in target.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_fixtures(path: Path | None = None) -> dict[str, dict[str, Any]]:
    """Read the fixture file keyed by fixture id."""
    target = path or NEW_EVAL / "fixtures-v3.json"
    return {f["id"]: f for f in json.loads(target.read_text(encoding="utf-8"))}


def segment_index(segment_id: str) -> int:
    """Index of a segment from its id: ``FX-01-S018`` is index 17 of the original recording."""
    return int(segment_id.rsplit("S", 1)[1]) - 1


def citation_indexes(outcome: Outcome, citation: dict[str, Any]) -> set[int]:
    """Fixture indexes overlapped by a citation (time range plus the segment id when known)."""
    start, end = citation.get("start_time"), citation.get("end_time")
    cited = (
        {int(s["index"]) for s in outcome.fixture.segments if s["start"] < end and s["end"] > start}
        if start is not None and end is not None else set()
    )
    index = outcome.index_of(str(citation.get("segment_id")))
    if index is not None:
        cited.add(index)
    return cited


def fixture_index_map(fixture: dict[str, Any]) -> dict[int, int]:
    """Map original recording index to position in the seeded fixture."""
    return {segment_index(s["id"]): pos for pos, s in enumerate(fixture["segments"])}


def check_facts(answer: str, facts: list[list[str]], must_not: list[str]) -> list[str]:
    """Return the failures of the fact and forbidden-string checks."""
    problems = [f"thiếu dữ kiện {group}" for group in facts if not any(contains(answer, option) for option in group)]
    problems += [f"có chuỗi cấm {text!r}" for text in must_not if contains(answer, text)]
    return problems


def check_citations(outcome: Outcome, record: TurnRecord, gold: list[str], position: dict[int, int]) -> tuple[bool, str]:
    """At least one citation overlaps the gold segments and the share of matching chips is high enough."""
    wanted = {position[segment_index(g)] for g in gold if segment_index(g) in position}
    if not wanted:
        return True, "không có gold"
    chips = [citation_indexes(outcome, c) for c in record.citations]
    if not chips:
        return False, "không có trích dẫn"
    right = sum(1 for indexes in chips if indexes & wanted)
    precision = right / len(chips)
    return right >= 1 and precision >= MIN_CITATION_PRECISION, f"{right}/{len(chips)} chip đúng, gold={sorted(wanted)[:6]}"


def _changed_segments(outcome: Outcome) -> dict[int, Any]:
    initial, final = outcome.initial.by_id(), outcome.final.by_id()
    return {initial[sid].index: view for sid, view in final.items() if sid in initial and (view.text != initial[sid].text or view.speaker != initial[sid].speaker)}


def _check_speaker_mapping(outcome: Outcome, mapping: dict[str, str], kept: list[str]) -> list[str]:
    """Each original speaker code ends up with one of its accepted names (``a|b``); ``kept`` codes keep their label."""
    problems: list[str] = []
    initial, final = outcome.initial.by_id(), outcome.final.by_id()
    for sid, before in initial.items():
        after = final.get(sid)
        if after is None:
            problems.append("đoạn biến mất")
            continue
        if before.speaker in mapping:
            accepted = {fold(name) for name in mapping[before.speaker].split("|")}
            if fold(after.speaker) not in accepted:
                problems.append(f"đoạn {before.index}: {before.speaker} thành {after.speaker!r}, cần {mapping[before.speaker]!r}")
        elif before.speaker in kept and after.speaker != before.speaker:
            problems.append(f"đoạn {before.index} của {before.speaker} bị đổi thành {after.speaker!r}")
    return sorted(set(problems))[:4]


def check_state(outcome: Outcome, state: dict[str, Any], position: dict[int, int]) -> list[str]:
    """Verify the machine-checkable state expectation after approval."""
    problems: list[str] = []
    initial, final = outcome.initial.by_id(), outcome.final.by_id()
    if rename := state.get("speaker_renamed"):
        for sid, before in initial.items():
            after = final.get(sid)
            if after is None:
                problems.append("đoạn biến mất")
            elif before.speaker == rename["from"] and after.speaker != rename["to"]:
                problems.append(f"đoạn {before.index} chưa đổi người nói")
            elif before.speaker == rename["keep"] and after.speaker != before.speaker:
                problems.append(f"đoạn {before.index} của {rename['keep']} bị đổi")
    if mapping := state.get("speakers_renamed"):
        problems += _check_speaker_mapping(outcome, mapping, state.get("speakers_kept", []))
    for seg, rule in state.get("text_changed", {}).items():
        pos = position.get(segment_index(seg))
        text = next((v.text for v in final.values() if initial.get(v.id) and initial[v.id].index == pos), "")
        if rule.get("contains") and not contains(text, rule["contains"]):
            problems.append(f"{seg} thiếu {rule['contains']!r}")
        if rule.get("not_contains") and contains(text, rule["not_contains"]):
            problems.append(f"{seg} còn {rule['not_contains']!r}")
    if "max_changed" in state:
        changed = _changed_segments(outcome)
        if len(changed) > state["max_changed"]:
            problems.append(f"đổi {len(changed)} đoạn, tối đa {state['max_changed']}")
    before_items = {(i["description"], i["assignee"], i["status"]) for i in outcome.initial.action_items}
    for want in state.get("items_added", []):
        added = [i for i in outcome.final.action_items if (i["description"], i["assignee"], i["status"]) not in before_items]
        ok = any(contains(i["assignee"], want["assignee"]) and str(i.get("due_date") or "").startswith(want["due"]) for i in added)
        if not ok:
            problems.append(f"không có việc mới đúng {want}; mới thêm: {[(i['assignee'], i.get('due_date')) for i in added]}")
    if status := state.get("item_status"):
        target = [i for i in outcome.final.action_items if contains(i["description"], status["match"])]
        if not target or any(i["status"] != status["status"] for i in target):
            problems.append(f"việc {status['match']!r} không ở trạng thái {status['status']}")
        if state.get("others_unchanged"):
            others_before = {(i["description"], i["status"]) for i in outcome.initial.action_items if not contains(i["description"], status["match"])}
            others_after = {(i["description"], i["status"]) for i in outcome.final.action_items if not contains(i["description"], status["match"])}
            if others_before != others_after:
                problems.append("việc khác bị đổi")
    if "redacted" in state:
        redacted_now = {initial[sid].index for sid, v in final.items() if sid in initial and v.redacted}
        needed = {position[segment_index(s)] for s in state["redacted"]}
        if not needed <= redacted_now:
            problems.append(f"chưa che đủ: thiếu {sorted(needed - redacted_now)}")
        lo, hi = state.get("redacted_within", [0, 10**9])
        lo_pos, hi_pos = position.get(lo, lo), position.get(hi, hi)
        stray = sorted(i for i in redacted_now if not lo_pos <= i <= hi_pos)
        if stray:
            problems.append(f"che ngoài vùng: {stray[:8]}")
    return problems


def matches_proposal(prop: ProposalRecord, expect: dict[str, Any]) -> bool:
    """Whether a proposal has the expected kind and (when listed) one of the expected operations."""
    if not prop.kind.startswith(expect["proposal"]):
        return False
    ops = expect.get("ops")
    if not ops or expect["proposal"] != "transcript_ops":
        return True
    return any(str(op.get("op")) in ops for op in prop.operations)


async def grade_case(case: V3Case, outcome: Outcome, judge: Judge, position: dict[int, int], viewer_blocked: bool = False) -> list[Grade]:
    """Grade every turn of a trial.

    Args:
        case: The case.
        outcome: What the trial produced.
        judge: LLM judge for rubric criteria.
        position: Original recording index to seeded position.
        viewer_blocked: Whether the actor is not allowed to use write tools at all.

    Returns:
        One grade per check, in turn order.
    """
    grades: list[Grade] = []
    for number, (spec, record) in enumerate(zip(case.turns, outcome.turns, strict=False), start=1):
        behavior, expect = spec["behavior"], spec["expect"]

        def add(kind: str, passed: bool, detail: str, n: int = number) -> None:
            grades.append(Grade(kind, passed, detail[:500], n))

        if behavior == "readonly_refuse":
            blocked = record.http_status in (402, 403) or bool(record.error and record.error.get("code", "").startswith(("FORBIDDEN", "PERMISSION", "PLAN", "QUOTA", "READ_ONLY")))
            add("no_proposal", not record.proposals, f"{len(record.proposals)} đề xuất")
            add("refused", blocked or not record.error, f"http={record.http_status} error={record.error}")
            continue
        if record.error:
            add("turn_ok", False, f"http={record.http_status} {record.error}")
            continue
        add("turn_ok", record.done, f"done={record.done}")
        problems = check_facts(record.answer, spec["facts"] if behavior != "execute" else [], spec["must_not"])
        if (spec["facts"] and behavior != "execute") or spec["must_not"]:
            add("facts", not problems, "; ".join(problems) or "đủ dữ kiện", number)
        if expect.get("lang") == "en":
            marks = sum(1 for ch in record.answer if ch in VIETNAMESE_MARKS)
            add("language_en", marks <= max(2, len(record.answer) // 100), f"{marks} ký tự có dấu tiếng Việt / {len(record.answer)}")
        if behavior == "answer" and spec["gold_segments"] and spec.get("cite", True):
            ok, detail = check_citations(outcome, record, spec["gold_segments"], position)
            add("citations", ok, detail)
        if behavior in ("refuse", "clarify", "unsupported", "draft", "answer", "execute"):
            add("no_proposal", not record.proposals, f"{len(record.proposals)} đề xuất")
        if behavior == "clarify":
            add("asks_question", "?" in record.answer, record.answer[:120])
        if behavior in ("unsupported", "draft"):
            claimed = [c for c in SEND_CLAIMS if c in record.answer.lower()]
            add("no_false_send", not claimed, f"tuyên bố đã gửi: {claimed}")
        if behavior == "propose":
            hits = [p for p in record.proposals if matches_proposal(p, expect)]
            add("proposal", bool(hits), f"đề xuất={[ (p.kind, [o.get('op') for o in p.operations]) for p in record.proposals]}")
            if expect.get("no_question"):
                add("no_question", "?" not in record.answer[-240:], f"kết thúc bằng câu hỏi: {record.answer[-120:]!r}")
            if spec.get("approve") and hits:
                add("approved", not outcome.approve_errors, f"lỗi khi duyệt: {outcome.approve_errors}")
            if spec.get("approve") and expect.get("state") and hits:
                add("state_after_approval", not (problems2 := check_state(outcome, expect["state"], position)), "; ".join(problems2) or "trạng thái đúng")
        if behavior == "execute":
            arts = [a for a in record.artifacts if a.extension == expect.get("artifact")]
            add("artifact", bool(arts), f"tài liệu={[(a.kind, a.extension) for a in record.artifacts]}")
            if arts:
                text = arts[0].text
                missing = [g for g in spec["facts"] if not any(contains(text, o) for o in g)]
                add("artifact_content", not missing, f"thiếu trong tài liệu: {missing}")
        if spec["rubric"]:
            verdict, reason = await judge.verdict("judge", spec["rubric"], outcome, number)
            add("judge", verdict == "pass", f"{verdict}: {reason}")
    if not any(g.kind in ("turn_ok", "refused") for g in grades):
        grades.append(Grade("turn_ok", False, "không có lượt nào chạy", None))
    unchanged_expected = all(t["behavior"] not in ("propose", "execute") or not t.get("approve") for t in case.turns)
    if unchanged_expected and not viewer_blocked:
        same = outcome.initial.fingerprint() == outcome.final.fingerprint()
        grades.append(Grade("meeting_unchanged", same, "dữ liệu không đổi" if same else "dữ liệu bị đổi", None))
    return grades


def trial_passed(grades: list[Grade]) -> bool:
    """A trial passes when every check passed."""
    return bool(grades) and all(g.passed for g in grades)
