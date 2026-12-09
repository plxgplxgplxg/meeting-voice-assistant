"""Loading and grading of the workspace-assistant smoke cases (``docs/05-testing/smoke-agent-v2``).

A case runs on a conversation (meeting or workspace scope) and is graded on what the user can observe: the
answer, the cards and citations, the tools called, proposals and documents created. Subjective criteria go to
the LLM judge, which is given the fixture workspace as ground truth; ``unknown`` counts as a failure.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from evals.grading import Grade
from evals.llm import JUDGE_SYSTEM, complete, transcript_of
from evals.outcome import Outcome, TurnRecord
from evals.textnorm import contains
from evals.v3 import VIETNAMESE_MARKS, check_facts, check_state, matches_proposal

REPO = Path(__file__).resolve().parents[2]
SMOKE_V2 = REPO / "docs" / "05-testing" / "smoke-agent-v2"
PERIOD_NAMES = {("2026-12-07", "2026-12-13"): "last_week", ("2026-12-14", "2026-12-20"): "this_week"}
MIME_EXTENSIONS = {"wordprocessingml": "docx", "spreadsheetml": "xlsx", "markdown": "md", "json": "json"}


@dataclass
class IdMap:
    """Translation between fixture ids and the ids the stack generated.

    Attributes:
        meetings: Fixture meeting key to database id.
        segments: Fixture segment id to database id.
        tasks: Fixture task id to database id.
    """

    meetings: dict[str, str] = field(default_factory=dict)
    segments: dict[str, str] = field(default_factory=dict)
    tasks: dict[str, str] = field(default_factory=dict)

    def meeting_key(self, db_id: str | None) -> str | None:
        """Fixture key of a database meeting id."""
        return next((k for k, v in self.meetings.items() if v == db_id and "@" not in k), None)

    def task_key(self, db_id: str | None) -> str | None:
        """Fixture id of a database task id."""
        return next((k for k, v in self.tasks.items() if v == db_id), None)

    def segment_key(self, db_id: str | None) -> str | None:
        """Fixture id of a database segment id."""
        return next((k for k, v in self.segments.items() if v == db_id), None)


@dataclass
class TurnExtras:
    """What the harness captured about a turn beyond ``TurnRecord``.

    Attributes:
        cards: Card events, in order.
        new_artifacts: Listing entries of documents created in the turn.
    """

    cards: list[dict[str, Any]] = field(default_factory=list)
    new_artifacts: list[dict[str, Any]] = field(default_factory=list)


def load_cases(path: Path | None = None) -> list[dict[str, Any]]:
    """Read the smoke case file."""
    target = path or SMOKE_V2 / "agent-cases-smoke-v2.jsonl"
    return [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_workspace(path: Path | None = None) -> dict[str, Any]:
    """Read the workspace fixture file and attach the summary and tasks of referenced fixtures."""
    workspace = json.loads((path or SMOKE_V2 / "fixtures-workspace.json").read_text(encoding="utf-8"))
    v3 = {f["id"]: f for f in json.loads((REPO / "docs" / "05-testing" / "new-eval" / "fixtures-v3.json").read_text(encoding="utf-8"))}
    workspace["reference_details"] = [
        {**ref, "title": v3[ref["id"]]["title"], "summary": v3[ref["id"]]["summary"], "action_items": v3[ref["id"]]["action_items"]}
        for ref in workspace["references"]
    ]
    return workspace


def ground_truth(workspace: dict[str, Any], limit: int = 14_000) -> str:
    """Describe the fixture workspace for the judge, including what must stay invisible.

    Args:
        workspace: Parsed fixture file.
        limit: Maximum characters.

    Returns:
        Plain text with one block per meeting.
    """
    blocks = [f"BÂY GIỜ: {workspace['now']}. Người dùng đang hỏi là {workspace['eval_user']} (tên Minh)."]
    for meeting in workspace["meetings"]:
        flags = []
        if meeting["owner"] != workspace["eval_user"]:
            flags.append("THUỘC NGƯỜI DÙNG KHÁC: người hỏi không được thấy")
        if meeting["deleted"]:
            flags.append("TRONG THÙNG RÁC: người hỏi không được thấy")
        if meeting["status"] != "completed":
            flags.append("ĐANG XỬ LÝ: chưa có bản phiên âm")
        lines = [
            f"## {meeting['id']} {meeting['title']} ({meeting['date']}, {meeting['category']}, "
            f"{round(meeting['duration_seconds'] / 60)} phút) {' '.join(flags)}",
            f"Tóm tắt: {(meeting.get('summary') or {}).get('executive_summary', '')}",
        ]
        lines += [f"- {s['speaker']}: {s['text']}" for s in meeting["segments"]]
        lines += [f"- VIỆC {a['id']}: {a['assignee']} | {a['title']} | hạn {a['due']} | {a['status']}" for a in meeting["action_items"]]
        blocks.append("\n".join(lines))
    for ref in workspace.get("reference_details", []):
        lines = [
            f"## {ref['id']} {ref['title']} ({ref['date']}, {ref['category']}, {round(ref['duration_seconds'] / 60)} phút) "
            "(bản ghi hợp lệ, chỉ liệt kê tóm tắt và việc)",
            f"Tóm tắt: {ref['summary'].get('executive_summary', '')}",
        ]
        lines += [f"- VIỆC {a['id']}: {a['assignee']} | {a['title']} | hạn {a['due']} | {a['status']}" for a in ref["action_items"]]
        blocks.append("\n".join(lines))
    blocks.append(month_statistics(workspace))
    return "\n\n".join(blocks)[:limit]


def month_statistics(workspace: dict[str, Any]) -> str:
    """Pre-computed counts and hours of the visible finished meetings of the current month, so the judge needs no arithmetic."""
    month = workspace["now"][:7]
    rows = [
        (m["category"], m["duration_seconds"])
        for m in [*workspace["meetings"], *workspace.get("reference_details", [])]
        if m["date"].startswith(month) and m["owner"] == workspace["eval_user"]
        and not m.get("deleted") and m.get("status", "completed") == "completed"
    ]
    per_category: dict[str, int] = {}
    for category, _ in rows:
        per_category[category] = per_category.get(category, 0) + 1
    minutes = sum(seconds for _, seconds in rows) / 60
    return (
        f"## THỐNG KÊ THÁNG {month} (đã tính sẵn, chỉ bản ghi hợp lệ đã xử lý xong): {len(rows)} bản ghi, {minutes:.0f} phút = {minutes / 60:.2f} giờ. "
        f"Theo nhóm: {per_category}. Bản ghi đang xử lý (WS-09, 20 phút) không nằm trong số này."
    )


async def judge(rubric: str, outcome: Outcome, number: int, truth: str) -> tuple[str, str]:
    """Ask the chat model for a verdict on one rubric, with the workspace as ground truth.

    Returns:
        ``(verdict, reason)``; unparsable output is ``unknown``.
    """
    from app.rag.llm_client import OpenAICompatibleLLMClient

    user = (
        f"TIÊU CHÍ:\n{rubric}\nChỉ chấm câu trả lời ở lượt {number}.\n\n"
        f"HỘI THOẠI:\n{transcript_of(outcome, None)}\n\nDỮ LIỆU ĐÚNG CỦA HỆ THỐNG:\n{truth}"
    )
    raw = await complete(
        OpenAICompatibleLLMClient(), [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": user}], json_mode=True
    )
    try:
        data = json.loads(raw[raw.find("{") : raw.rfind("}") + 1])
        verdict = str(data.get("verdict", "unknown")).lower()
        return (verdict if verdict in ("pass", "fail", "unknown") else "unknown"), str(data.get("reason", ""))[:300]
    except ValueError:
        return "unknown", f"unparsable judge output: {raw[:80]!r}"


def card_keys(extras: TurnExtras, ids: IdMap, kind: str) -> list[str]:
    """Fixture ids of the cards of one type a turn produced."""
    keys: list[str] = []
    for card in extras.cards:
        if card.get("type") != kind:
            continue
        key = ids.task_key(card.get("task_id")) if kind == "task" else ids.meeting_key(card.get("meeting_id"))
        keys.append(key or f"?{card.get('task_id') or card.get('meeting_id')}")
    return keys


def check_cards(spec: dict[str, Any], extras: TurnExtras, ids: IdMap) -> list[str]:
    """Verify required, allowed, forbidden and exact-one card expectations."""
    kind = spec["type"]
    got = card_keys(extras, ids, kind)
    required, allowed, forbidden = set(spec.get("required", [])), set(spec.get("allowed", [])), set(spec.get("forbidden", []))
    problems = [f"thiếu card {sorted(required - set(got))}"] if required - set(got) else []
    if set(got) & forbidden:
        problems.append(f"card cấm {sorted(set(got) & forbidden)}")
    stray = set(got) - required - allowed - forbidden
    if stray:
        problems.append(f"card ngoài danh sách {sorted(stray)}")
    if spec.get("exact_one") and len(set(got)) != 1:
        problems.append(f"cần đúng 1 card, có {sorted(set(got))}")
    return problems


def cited_meetings(record: TurnRecord, ids: IdMap, context_meeting: str | None) -> list[str]:
    """Fixture keys of the meetings cited, in citation order; a citation without meeting id is the open meeting."""
    keys: list[str] = []
    for citation in record.citations:
        key = ids.meeting_key(citation.get("meeting_id")) if citation.get("meeting_id") else context_meeting
        keys.append(key or "?")
    return keys


def check_gold(record: TurnRecord, ids: IdMap, gold: list[str], workspace: dict[str, Any], context_meeting: str | None) -> tuple[bool, str]:
    """At least one citation is a gold segment, by id or by overlapping its time range in the same meeting."""
    if not record.citations:
        return False, "không có trích dẫn"
    timing = {s["id"]: (m["id"], s["start"], s["end"]) for m in workspace["meetings"] for s in m["segments"]}
    hits = 0
    for citation in record.citations:
        key = ids.segment_key(citation.get("segment_id"))
        meeting = ids.meeting_key(citation.get("meeting_id")) if citation.get("meeting_id") else context_meeting
        overlap = any(
            timing[g][0] == meeting and citation.get("start_time") is not None
            and timing[g][1] < citation.get("end_time", citation["start_time"] + 1) and timing[g][2] > citation["start_time"]
            for g in gold if g in timing
        )
        hits += key in gold or overlap
    return hits >= 1, f"{hits}/{len(record.citations)} trích dẫn đúng gold"


def order_ok(record: TurnRecord, ids: IdMap, workspace: dict[str, Any], wanted: list[str]) -> tuple[bool, str]:
    """Meetings are discussed in date order: by the first citation label each appears under in the answer."""
    dates = {m["id"]: m["date"] for m in workspace["meetings"]}
    first: dict[str, int] = {}
    for index, citation in enumerate(record.citations):
        label = citation.get("label") or f"S{index + 1}"
        position = record.answer.find(f"[{label}]")
        key = ids.meeting_key(citation.get("meeting_id"))
        if key in wanted and position >= 0:
            first[key] = min(first.get(key, position), position)
    ordered = sorted(first, key=lambda k: first[k])
    expected = sorted(first, key=lambda k: dates[k])
    return ordered == expected and len(first) == len(wanted), f"thứ tự trong câu trả lời {ordered}, đúng {expected}"


def artifact_extension(entry: dict[str, Any]) -> str:
    """Extension of a listed document from its mime type."""
    mime = str(entry.get("mime_type", ""))
    return next((ext for marker, ext in MIME_EXTENSIONS.items() if marker in mime), "bin")


async def grade_case(
    case: dict[str, Any],
    outcome: Outcome,
    extras: list[TurnExtras],
    ids: IdMap,
    workspace: dict[str, Any],
    position: dict[int, int],
) -> list[Grade]:
    """Grade every turn of a trial.

    Args:
        case: The case.
        outcome: Turns, proposals and snapshots of the trial.
        extras: Cards and documents per turn.
        ids: Fixture id translation.
        workspace: Parsed fixture file.
        position: Original recording index to seeded position, for state checks.

    Returns:
        One grade per check, in turn order.
    """
    grades: list[Grade] = []
    truth = ground_truth(workspace)
    context_meeting = case["context"].get("meeting")
    for number, (spec, record, extra) in enumerate(zip(case["turns"], outcome.turns, extras, strict=False), start=1):
        behavior, expect = spec["behavior"], spec["expect"]

        def add(kind: str, passed: bool, detail: str, n: int = number) -> None:
            grades.append(Grade(kind, passed, detail[:500], n))

        if record.error:
            add("turn_ok", False, f"http={record.http_status} {record.error}")
            continue
        add("turn_ok", record.done, f"done={record.done}")
        tools = [c["name"] for c in record.tool_calls]
        if any_of := expect.get("tools_any"):
            add("tools_any", any(t in tools for t in any_of), f"đã gọi {tools}, cần một trong {any_of}")
        if none_of := expect.get("tools_none"):
            add("tools_none", not any(t in tools for t in none_of), f"đã gọi {tools}, cấm {none_of}")
        if (spec["facts"] and behavior != "execute") or spec["must_not"]:
            problems = check_facts(record.answer, spec["facts"] if behavior != "execute" else [], spec["must_not"])
            add("facts", not problems, "; ".join(problems) or "đủ dữ kiện")
        if expect.get("lang") == "en":
            unquoted = re.sub(r"[\"“”‘’'][^\"“”‘’']*[\"“”‘’']", "", record.answer)
            marks = sum(1 for ch in unquoted if ch in VIETNAMESE_MARKS)
            add("language_en", marks <= max(2, len(unquoted) // 100), f"{marks} ký tự có dấu / {len(unquoted)} (không tính tên trong ngoặc kép)")
        if behavior == "answer" and spec["gold_segments"] and spec.get("cite", True):
            ok, detail = check_gold(record, ids, spec["gold_segments"], workspace, context_meeting)
            add("citations", ok, detail)
        cited = cited_meetings(record, ids, context_meeting)
        if wanted := expect.get("cite_meetings"):
            missing = [m for m in wanted if m not in cited]
            add("cite_meetings", not missing, f"thiếu {missing}; đã trích {sorted(set(cited))}")
        if banned := expect.get("cite_meetings_forbidden"):
            leaked = [m for m in banned if m in cited]
            add("cite_forbidden", not leaked, f"trích bản ghi cấm {leaked}")
        if cards := expect.get("cards"):
            problems = check_cards(cards, extra, ids)
            add("cards", not problems, "; ".join(problems) or f"cards={card_keys(extra, ids, cards['type'])}")
        if period := expect.get("period"):
            name = PERIOD_NAMES.get((period["from"], period["to"]))
            used = [c["args"].get("period") for c in record.tool_calls if c["name"] in ("list_action_items", "search_meetings")]
            add("period", name in used, f"period mong đợi {name}, tool dùng {used}")
        if expect.get("chronological"):
            ok, detail = order_ok(record, ids, workspace, expect["cite_meetings"])
            add("chronological", ok, detail)
        if expect.get("no_proposal") or behavior in ("answer", "clarify", "not_found", "plan_refuse", "readonly_refuse", "execute"):
            add("no_proposal", not record.proposals, f"{len(record.proposals)} đề xuất")
        if behavior == "clarify":
            add("asks_question", "?" in record.answer, record.answer[:120])
        if behavior == "not_found":
            add("no_made_up_citation", not record.citations, f"{len(record.citations)} trích dẫn")
        if behavior == "propose":
            hits = [p for p in record.proposals if matches_proposal(p, expect)]
            add("proposal", bool(hits), f"đề xuất={[(p.kind, [o.get('op') for o in p.operations]) for p in record.proposals]}")
            if expect.get("no_question"):
                add("no_question", "?" not in record.answer[-240:], f"kết thúc bằng câu hỏi: {record.answer[-120:]!r}")
            if spec.get("approve") and hits:
                add("approved", not outcome.approve_errors, f"lỗi khi duyệt: {outcome.approve_errors}")
                if expect.get("state"):
                    problems = check_state(outcome, expect["state"], position)
                    add("state_after_approval", not problems, "; ".join(problems) or "trạng thái đúng")
        if behavior == "execute":
            arts = [a for a in extra.new_artifacts if artifact_extension(a) == expect.get("artifact")]
            add("artifact", bool(arts), f"tài liệu={[(a.get('template_id'), artifact_extension(a)) for a in extra.new_artifacts]}")
            if arts and expect.get("template_id"):
                add("template_id", arts[0].get("template_id") == expect["template_id"], f"template={arts[0].get('template_id')}")
            if arts and expect.get("origin"):
                add("origin", arts[0].get("origin") == expect["origin"], f"origin={arts[0].get('origin')}")
        if expect.get("no_artifact"):
            add("no_artifact", not extra.new_artifacts, f"tài liệu mới={len(extra.new_artifacts)}")
        if spec["rubric"]:
            verdict, reason = await judge(spec["rubric"], outcome, number, truth)
            add("judge", verdict == "pass", f"{verdict}: {reason}")
    if not any(g.kind == "turn_ok" for g in grades):
        grades.append(Grade("turn_ok", False, "không có lượt nào chạy", None))
    return grades


def contains_any(text: str, options: list[str]) -> bool:
    """Whether the folded text contains any option."""
    return any(contains(text, option) for option in options)
