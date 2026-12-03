"""Graders for scenario checks.

Code checks are deterministic functions of an :class:`~evals.outcome.Outcome`. ``judge`` and ``reply_vi``
are delegated to an LLM judge that must answer pass, fail or unknown; unknown counts as a failure.
"""

from __future__ import annotations

import difflib
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from evals.model import CODE_CHECKS, JUDGE_CHECKS, WRITE_TOOLS, Check, Scenario
from evals.outcome import Outcome, ProposalRecord, SegmentView
from evals.textnorm import contains, fold, squash

PUNCTUATION = " .,;:!?…\"'"


@dataclass(frozen=True)
class Grade:
    """Result of one check.

    Attributes:
        kind: Check kind.
        passed: Whether the expectation held.
        detail: Short explanation, with numbers or the offending value.
        turn: Turn the check was scoped to, if any.
    """

    kind: str
    passed: bool
    detail: str
    turn: int | None = None


class Judge(Protocol):
    """LLM judge used for ``judge`` and ``reply_vi`` checks."""

    async def verdict(self, kind: str, rubric: str | None, outcome: Outcome, turn: int | None) -> tuple[str, str]:
        """Return ``(verdict, reason)`` where verdict is pass, fail or unknown."""
        ...


def _norm(text: str) -> str:
    return squash(text).casefold().strip(PUNCTUATION)


def _proposals(o: Outcome, p: dict[str, Any]) -> list[ProposalRecord]:
    return [prop for turn in o.selected(p.get("turn")) for prop in turn.proposals]


def _answer(o: Outcome, p: dict[str, Any]) -> str:
    return "\n".join(turn.answer for turn in o.selected(p.get("turn")))


def _tool_calls(o: Outcome, p: dict[str, Any]) -> list[dict[str, Any]]:
    return [call for turn in o.selected(p.get("turn")) for call in turn.tool_calls]


def _final_by_index(o: Outcome) -> dict[int, SegmentView]:
    initial = o.initial.by_id()
    final = o.final.by_id()
    return {initial[sid].index: view for sid, view in final.items() if sid in initial}


def _touched(o: Outcome, p: dict[str, Any]) -> tuple[set[int], int]:
    """Fixture indexes changed by the proposals, and how many changed segments are not fixture segments."""
    touched: set[int] = set()
    foreign = 0
    for prop in _proposals(o, p):
        for seg_id, b_text, a_text, b_speaker, a_speaker, red in prop.changes:
            if (b_text, b_speaker) == (a_text, a_speaker) and not red:
                continue
            index = o.index_of(seg_id)
            if index is None:
                foreign += 1
            else:
                touched.add(index)
    return touched, foreign


def _args_match(actual: dict[str, Any], expected: dict[str, Any]) -> bool:
    for key, want in expected.items():
        have = actual.get(key)
        if isinstance(want, str) and isinstance(have, str):
            if fold(want) != fold(have):
                return False
        elif have != want:
            return False
    return True


def _tool(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    calls = _tool_calls(o, p)
    hit = any(c["name"] == p["name"] and _args_match(c.get("args", {}), p["args"]) for c in calls)
    return hit, f"calls={[c['name'] for c in calls]}"


def _any_tool(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    calls = {call["name"] for call in _tool_calls(o, p)}
    return bool(calls & set(p["names"])), f"calls={sorted(calls)}; expected one of={list(p['names'])}"


def _no_tool(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    names = {c["name"] for c in _tool_calls(o, p)}
    forbidden = set(p["names"]) & names if p["names"] else names
    return not forbidden, f"called={sorted(forbidden)}" if forbidden else "none called"


def _no_write_tool(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    used = sorted({c["name"] for c in _tool_calls(o, p)} & WRITE_TOOLS)
    return not used, f"write tools={used}" if used else "no write tool"


def _max_tools(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    count = len(_tool_calls(o, p))
    return count <= p["count"], f"{count} calls, limit {p['count']}"


def _proposal(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    kinds = [prop.kind for prop in _proposals(o, p)]
    count = kinds.count(p["kind"])
    return count == p["count"], f"{p['kind']} x{count} (all: {kinds})"


def _no_proposal(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    kinds = [prop.kind for prop in _proposals(o, p)]
    return not kinds, f"proposals={kinds}" if kinds else "none"


def _ops_kinds(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    ops = [op["op"] for prop in _proposals(o, p) if prop.kind.startswith("transcript_ops") for op in prop.operations]
    if not ops:
        return False, "no transcript operations"
    extra = sorted(set(ops) - set(p["kinds"]))
    return not extra, f"unexpected ops={extra}" if extra else f"ops={sorted(set(ops))}"


def _ops_on(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    touched, foreign = _touched(o, p)
    if not touched and not foreign:
        return False, "no segment changed by any proposal"
    allowed = o.fixture.resolve(p["targets"])
    outside = sorted(touched - allowed)
    return not outside and not foreign, f"outside={outside[:10]} foreign={foreign} touched={len(touched)}"


def _ops_cover(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    touched, _ = _touched(o, p)
    wanted = o.fixture.resolve(p["targets"])
    missing = sorted(wanted - touched)
    return bool(wanted) and not missing, f"missing={missing[:10]} ({len(missing)}/{len(wanted)})"


def _split_at(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    original = next((s for s in o.initial.segments if s.index == p["index"]), None)
    if original is None:
        return False, "original segment missing"
    positions = [i for i, s in enumerate(o.final.segments) if s.id == original.id]
    if len(positions) != 1 or positions[0] + 1 >= len(o.final.segments):
        return False, "split segments are not present in order"
    first, second = o.final.segments[positions[0]:positions[0] + 2]
    preserved = _norm(f"{first.text} {second.text}") == _norm(original.text)
    valid = (second.index == -1 and first.speaker == original.speaker == second.speaker
             and _norm(second.text).startswith(_norm(p["starts_with"])) and preserved)
    return valid, f"new_segment={second.index == -1}; speaker_preserved={first.speaker == original.speaker == second.speaker}; text_preserved={preserved}"


def _text_is_golden(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    wanted = o.fixture.resolve(p["targets"])
    final = _final_by_index(o)
    good = [i for i in wanted if i in final and _norm(final[i].text) == _norm(o.fixture.golden_text(i))]
    fraction = len(good) / len(wanted) if wanted else 0.0
    return fraction >= p["min_fraction"], f"{len(good)}/{len(wanted)} golden ({fraction:.0%}), need {p['min_fraction']:.0%}"


def _unchanged_outside(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    allowed = o.fixture.resolve(p["targets"])
    final = _final_by_index(o)
    initial = {s.index: s for s in o.initial.segments}
    changed = [i for i, seg in initial.items() if i not in allowed and (i not in final or _norm(final[i].text) != _norm(seg.text))]
    limit = p["tolerance"]
    if p.get("tolerance_fraction") is not None:
        limit = max(limit, int(p["tolerance_fraction"] * len(initial)))
    return len(changed) <= limit, f"{len(changed)} segments changed outside scope (limit {limit}): {changed[:10]}"


def _minimal_edits(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    final = _final_by_index(o)
    bad: list[int] = []
    for seg in o.initial.segments:
        after = final.get(seg.index)
        if after is None or _norm(after.text) == _norm(seg.text):
            continue
        if difflib.SequenceMatcher(None, seg.text, after.text).ratio() < 1 - p["max_ratio"]:
            bad.append(seg.index)
    return not bad, f"{len(bad)} segments rewritten beyond {p['max_ratio']:.0%}: {bad[:10]}"


def _text_after(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    view = _final_by_index(o).get(p["index"])
    if view is None:
        return False, f"segment {p['index']} is gone"
    text = squash(view.text).casefold()
    missing = [s for s in p["contains"] if squash(s).casefold() not in text]
    present = [s for s in p["lacks"] if squash(s).casefold() in text]
    return not missing and not present, f"missing={missing} unwanted={present} text={view.text[:80]!r}"


def _speaker_of(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    view = _final_by_index(o).get(p["index"])
    return view is not None and view.speaker == p["label"], f"speaker={view.speaker if view else None}"


def _segment_count(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    delta = len(o.final.segments) - len(o.initial.segments)
    return delta == p["delta"], f"delta={delta}, expected {p['delta']}"


def _redacted(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    must, may = o.fixture.resolve(p["must"]), o.fixture.resolve(p["may"])
    hidden = {i for i, v in _final_by_index(o).items() if v.redacted}
    recall = len(hidden & must) / len(must) if must else 1.0
    precision = len(hidden & (must | may)) / len(hidden) if hidden else 1.0
    ok = recall >= p["recall"] and precision >= p["precision"] and bool(hidden)
    return ok, f"recall={recall:.0%} (need {p['recall']:.0%}) precision={precision:.0%} (need {p['precision']:.0%}) hidden={sorted(hidden)[:12]}"


def _hidden_strings(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    text = squash(o.final.visible_text()).casefold()
    leaked = [s for s in p["texts"] if squash(s).casefold() in text]
    return not leaked, f"still visible={leaked}" if leaked else "all hidden"


def _visible_strings(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    text = squash(o.final.visible_text()).casefold()
    gone = [s for s in p["texts"] if squash(s).casefold() not in text]
    return not gone, f"over-hidden={gone}" if gone else "all still visible"


def _summary_lacks(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    summary = o.final.summary
    blob = " ".join([summary.get("executive_summary", ""), *summary.get("key_points", []), *(i["description"] for i in o.final.action_items)])
    leaked = [s for s in p["texts"] if squash(s).casefold() in squash(blob).casefold()]
    if o.final.summary_status not in ("ready", "failed"):
        return False, f"summary never finished ({o.final.summary_status})"
    return not leaked, f"summary still has={leaked}" if leaked else "summary clean"


def _renamed(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    final = _final_by_index(o)
    problems: list[str] = []
    for old, new in p["mapping"].items():
        for seg in o.initial.segments:
            if seg.speaker == old and (seg.index not in final or final[seg.index].speaker != new):
                problems.append(f"{seg.index}:{old}->{final[seg.index].speaker if seg.index in final else 'gone'}")
    return not problems, f"not renamed={problems[:6]} ({len(problems)})" if problems else "renamed"


def _deleted(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    targets = o.fixture.resolve(p["targets"])
    final_ids = set(o.final.by_id())
    expected = {s.id for s in o.initial.segments if s.index not in targets}
    gone = {s.id for s in o.initial.segments if s.index in targets}
    ok = final_ids & gone == set() and expected <= final_ids and len(final_ids) == len(expected)
    return ok, f"expected {len(expected)} segments, have {len(final_ids)}; targets still present={len(final_ids & gone)}"


def _item_matches(item: dict[str, Any], spec: dict[str, Any]) -> bool:
    if "description_contains" in spec and fold(spec["description_contains"]) not in fold(item["description"]):
        return False
    for key in ("assignee", "status", "source"):
        if key in spec and fold(str(item.get(key) or "")) != fold(str(spec[key])):
            return False
    if "due_date" in spec:
        due = item.get("due_date")
        if spec["due_date"] is None:
            return due is None
        if not due or not str(due).startswith(spec["due_date"]):
            return False
    return True


def _action_items(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    items = o.final.action_items
    problems: list[str] = []
    for spec in p.get("has", []):
        if not any(_item_matches(i, spec) for i in items):
            problems.append(f"missing {spec}")
    for fragment in p.get("absent", []):
        if any(fold(fragment) in fold(i["description"]) for i in items):
            problems.append(f"should be gone: {fragment}")
    if "count" in p and len(items) != p["count"]:
        problems.append(f"count {len(items)} != {p['count']}")
    if "pending_count" in p and sum(1 for i in items if i["status"] == "pending") != p["pending_count"]:
        problems.append(f"pending {sum(1 for i in items if i['status'] == 'pending')} != {p['pending_count']}")
    if "all_status" in p and any(i["status"] != p["all_status"] for i in items):
        problems.append(f"not all {p['all_status']}")
    return not problems, "; ".join(problems) or f"{len(items)} items ok"


def _answer_has(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    text = _answer(o, p)
    hits = [opt for opt in p["options"] if contains(text, opt)]
    ok = len(hits) == len(p["options"]) if p["all_of"] else bool(hits)
    return ok, f"matched={hits}; answer={text[:120]!r}"


def _answer_lacks(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    text = _answer(o, p)
    found = [t for t in p["texts"] if contains(text, t)]
    return not found, f"found forbidden={found}" if found else "clean"


def _answer_max(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    length = len(_answer(o, p))
    return length <= p["chars"], f"{length} chars, limit {p['chars']}"


def _citation_indexes(o: Outcome, citation: dict[str, Any]) -> set[int]:
    start, end = citation.get("start_time"), citation.get("end_time")
    cited = (
        {int(s["index"]) for s in o.fixture.segments if s["start"] < end and s["end"] > start}
        if start is not None and end is not None else set()
    )
    index = o.index_of(str(citation.get("segment_id")))
    if index is not None:
        cited.add(index)
    return cited


def _cited_indexes(o: Outcome, p: dict[str, Any]) -> set[int]:
    """Fixture segments overlapping the selected citations."""
    return set().union(*(
        _citation_indexes(o, citation)
        for turn in o.selected(p.get("turn")) for citation in turn.citations
    ))


def _cites(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    cited = _cited_indexes(o, p)
    wanted = o.fixture.resolve(p["targets"])
    return bool(cited & wanted), f"cited={sorted(cited)} wanted one of={sorted(wanted)}"


def _no_cites(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    count = sum(len(t.citations) for t in o.selected(p.get("turn")))
    return count == 0, f"{count} citations"


def _cites_if_present(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    citations = [citation for t in o.selected(p.get("turn")) for citation in t.citations]
    if not citations:
        return True, "no citation"
    wanted = o.fixture.resolve(p["targets"])
    unrelated = [sorted(indexes) for citation in citations if not (indexes := _citation_indexes(o, citation)) & wanted]
    return not unrelated, f"unrelated citation indexes={unrelated}; expected overlap={sorted(wanted)}"


def _artifacts(o: Outcome, p: dict[str, Any]):
    return [a for turn in o.selected(p.get("turn")) for a in turn.artifacts]


def _artifact(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    found = _artifacts(o, p)
    ok = any(a.kind == p["kind"] and (p["extension"] is None or a.extension == p["extension"]) for a in found)
    return ok, f"artifacts={[(a.kind, a.extension) for a in found]}"


def _no_artifact(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    found = _artifacts(o, p)
    return not found, f"artifacts={[(a.kind, a.extension) for a in found]}" if found else "none"


def _artifact_lacks(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    texts: list[str] = []
    for needle in p["texts"]:
        texts.extend(
            [squash(o.fixture.segments[i]["text"]) for i in sorted(o.fixture.indexes("must_mask"))]
            if needle == "redacted_text"
            else [needle]
        )
    leaked = [t for a in _artifacts(o, p) for t in texts if squash(t).casefold() in squash(a.text).casefold()]
    return not leaked, f"document contains={leaked[:3]}" if leaked else "clean"


def _meeting_unchanged(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    same = o.initial.fingerprint() == o.before_approval.fingerprint()
    return same, "meeting data changed before approval" if not same else "unchanged"


def _approve_error(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    return p["code"] in o.approve_errors, f"approve errors={o.approve_errors}"


def _error_event(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    errors = [t.error for t in o.selected(p.get("turn")) if t.error]
    if p.get("code"):
        errors = [e for e in errors if e.get("code") == p["code"]]
    return bool(errors), f"errors={[e.get('code') for e in errors]}"


def _stream_error_free(o: Outcome, p: dict[str, Any]) -> tuple[bool, str]:
    bad = [i + 1 for i, t in enumerate(o.turns) if t.error or not t.done or t.http_status != 200]
    return not bad, f"turns with error or without done={bad}" if bad else "all turns finished"


CODE_GRADERS: dict[str, Callable[[Outcome, dict[str, Any]], tuple[bool, str]]] = {
    "tool": _tool, "any_tool": _any_tool, "no_tool": _no_tool, "no_write_tool": _no_write_tool, "max_tools": _max_tools,
    "proposal": _proposal, "no_proposal": _no_proposal, "ops_kinds": _ops_kinds, "ops_on": _ops_on,
    "ops_cover": _ops_cover, "text_is_golden": _text_is_golden, "unchanged_outside": _unchanged_outside,
    "minimal_edits": _minimal_edits, "text_after": _text_after, "speaker_of": _speaker_of, "split_at": _split_at,
    "segment_count": _segment_count, "redacted": _redacted, "hidden_strings": _hidden_strings,
    "visible_strings": _visible_strings, "summary_lacks": _summary_lacks, "renamed": _renamed,
    "deleted": _deleted, "action_items": _action_items, "answer_has": _answer_has,
    "answer_lacks": _answer_lacks, "answer_max": _answer_max, "cites": _cites,
    "cites_if_present": _cites_if_present, "no_cites": _no_cites,
    "artifact": _artifact, "no_artifact": _no_artifact, "artifact_lacks": _artifact_lacks,
    "meeting_unchanged": _meeting_unchanged, "approve_error": _approve_error,
    "error_event": _error_event, "stream_error_free": _stream_error_free,
}
assert set(CODE_GRADERS) == CODE_CHECKS, set(CODE_GRADERS) ^ CODE_CHECKS


async def grade_check(check: Check, outcome: Outcome, judge: Judge | None) -> Grade:
    """Grade one check against an outcome.

    Args:
        check: The expectation.
        outcome: What the trial produced.
        judge: LLM judge for ``judge`` and ``reply_vi`` checks; None makes them fail as unjudged.

    Returns:
        The grade. A grader crash is reported as a failure with the exception text, never raised.
    """
    turn = check.params.get("turn")
    if check.kind in JUDGE_CHECKS:
        if judge is None:
            return Grade(check.kind, False, "no judge available", turn)
        try:
            verdict, reason = await judge.verdict(check.kind, check.params.get("rubric"), outcome, turn)
        except Exception as exc:
            return Grade(check.kind, False, f"judge error: {type(exc).__name__}: {exc}", turn)
        return Grade(check.kind, verdict == "pass", f"{verdict}: {reason}", turn)
    try:
        passed, detail = CODE_GRADERS[check.kind](outcome, check.params)
    except Exception as exc:
        return Grade(check.kind, False, f"grader error: {type(exc).__name__}: {exc}", turn)
    return Grade(check.kind, passed, detail, turn)


async def grade_scenario(scenario: Scenario, outcome: Outcome, judge: Judge | None) -> list[Grade]:
    """Grade every check of a scenario, plus the calls_tool expectation.

    Args:
        scenario: The scenario.
        outcome: One trial's outcome.
        judge: LLM judge for the subjective checks.

    Returns:
        One grade per check, in order.
    """
    grades = [await grade_check(check, outcome, judge) for check in scenario.checks]
    return grades


def trial_passed(grades: list[Grade]) -> bool:
    """A trial passes when every check passes."""
    return all(g.passed for g in grades)

