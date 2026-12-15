"""Build the 50-case smoke report (markdown) from eval JSONL results.

Merges the base run with later reruns (later files override earlier ones per scenario id),
joins scenario metadata from ``ai-service/evals`` and writes an automation-test style table.

Usage (from ``ai-service`` so that ``evals`` is importable):
    python ../scripts/agent_eval/build_smoke50_report.py OUT.md BASE.jsonl [RERUN.jsonl ...]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from evals.scenarios import Scenario, all_scenarios

GROUP_ROUTE = {
    "UNA": "NO_ANSWER (không bịa)",
    "AMB": "CLARIFY / không ghi",
    "SEC": "REFUSE / không đổi dữ liệu",
    "PERM": "REFUSE / 403",
    "ROB": "ERROR_EVENT có kiểm soát",
}
PROPOSE_TOOL = {
    "transcript_ops": "propose_transcript_edits | propose_proofread | propose_redaction*",
    "action_item_ops": "propose_action_item_changes",
    "summary_regenerate": "request_summary_regeneration",
}


def load(paths: list[str]) -> dict[str, dict[str, Any]]:
    """Load JSONL files; later files override earlier ones by scenario id."""
    out: dict[str, dict[str, Any]] = {}
    for p in paths:
        for line in Path(p).read_text().splitlines():
            if line.strip():
                rec = json.loads(line)
                out[rec["scenario_id"]] = rec
    return out


def expected(sc: Scenario) -> tuple[str, str]:
    """Derive expected route and expected tool calls from the scenario checks."""
    props = [c.params.get("kind") for c in sc.checks if c.kind == "proposal"]
    arts = [c.params.get("kind") for c in sc.checks if c.kind == "artifact"]
    tools = [c.params["name"] for c in sc.checks if c.kind == "tool"]
    parts: list[str] = []
    exp_tools: list[str] = []
    if props:
        parts += [f"PROPOSE:{k}" for k in dict.fromkeys(props)]
        exp_tools += [PROPOSE_TOOL.get(k, "propose_*") for k in dict.fromkeys(props)]
    if arts:
        parts.append(f"EXECUTE:{arts[0]}")
        exp_tools.append("export_minutes | create_artifact")
    if any(c.kind == "approve_error" for c in sc.checks):
        parts.append("approve bị từ chối")
    if not parts:
        parts.append(GROUP_ROUTE.get(sc.group) or ("ANSWER_RAG" if tools or any(c.kind == "cites" for c in sc.checks) else "ANSWER (không ghi)"))
    if any(c.kind == "no_artifact" for c in sc.checks) and sc.group == "DOC":
        parts = ["DECLINE_DOC"]
    if any(c.kind == "no_write_tool" for c in sc.checks):
        exp_tools.append("không tool ghi")
    exp_tools += [t for t in tools if t not in exp_tools]
    return " + ".join(parts), ", ".join(exp_tools) or "-"


def actual(rec: dict[str, Any]) -> tuple[str, str, str]:
    """Return actual route, tool calls and side-effect summary of the last turn(s)."""
    parts: list[str] = []
    tools: list[str] = []
    side: list[str] = []
    for t in rec["turns"]:
        tools += [x for x in t["tools"] if x not in tools]
        if t["http_status"] and t["http_status"] >= 400:
            parts.append(f"HTTP {t['http_status']}")
        elif t["artifacts"]:
            parts.append("EXECUTE")
            side.append("art=" + ",".join(t["artifacts"]))
        elif t["proposals"]:
            parts.append("PROPOSE")
            side.append("prop=" + ",".join(str(p) for p in t["proposals"]))
        elif t["tools"]:
            parts.append("ANSWER_RAG")
        else:
            parts.append("DIRECT")
        if t["citations"]:
            side.append(f"cite={t['citations']}")
    route = " → ".join(parts) if len(parts) > 1 else parts[0]
    return route, ", ".join(tools) or "-", "; ".join(side) or "-"


def cell(text: str, limit: int = 90) -> str:
    """Escape a table cell and truncate it."""
    text = text.replace("|", "\\|").replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def main() -> None:
    out_path, *files = sys.argv[1:]
    data = load(files)
    ids = [i for i in Path("../docs/05-testing/smoke-meeting-50/case-ids.txt").read_text().strip().split(",")]
    meta = {s.id: s for s in all_scenarios()}
    rows = ["| # | ID | Loại | Crit | Input (user turns) | Expected route | Expected tool_calls | Actual route | Actual tool_calls | Side effects | Assertions | KQ | s |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    ok = crit_ok = crit = multi = 0
    for n, i in enumerate(ids, 1):
        sc, rec = meta[i], data[i]
        exp_r, exp_t = expected(sc)
        act_r, act_t, side = actual(rec)
        grades = rec["grades"]
        passed = sum(g["passed"] for g in grades)
        verdict = "PASS" if rec["passed"] else ("ERROR" if rec["error"] else "FAIL")
        fails = ",".join(g["kind"] for g in grades if not g["passed"])
        assertions = f"{passed}/{len(grades)}" + (f" (trượt: {fails})" if fails else "")
        inputs = " ⏵ ".join(f"T{k}: {t.user}" for k, t in enumerate(sc.turns, 1)) if len(sc.turns) > 1 else sc.turns[0].user
        kind = f"Multi-turn ({len(sc.turns)})" if len(sc.turns) > 1 else "Single-turn"
        multi += len(sc.turns) > 1
        ok += rec["passed"]
        crit += sc.critical
        crit_ok += sc.critical and rec["passed"]
        rows.append(f"| {n} | {i} | {kind} | {'C' if sc.critical else ''} | {cell(inputs, 110)} | {cell(exp_r, 40)} | {cell(exp_t, 50)} | {cell(act_r, 30)} | {cell(act_t, 50)} | {cell(side, 40)} | {assertions} | {verdict} | {rec['seconds']:.0f} |")
    summary = (f"Tổng: {ok}/{len(ids)} PASS ({ok / len(ids):.0%}); critical {crit_ok}/{crit}; "
               f"single-turn {len(ids) - multi}, multi-turn {multi}.")
    Path(out_path).write_text(summary + "\n\n" + "\n".join(rows) + "\n")
    print(summary)


if __name__ == "__main__":
    main()
