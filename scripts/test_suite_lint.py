"""Lint the UI and agent test suites against the quality rules of the improvement plan (section 5.7).

Usage:
    python3 scripts/test_suite_lint.py            # lint both suites, exit 1 on errors
    python3 scripts/test_suite_lint.py --write    # also regenerate docs/05-testing/agent-eval/{scenarios.csv,coverage.md}
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "ai-service"))
sys.path.insert(0, str(REPO))

from evals.model import CODE_CHECKS, FIXTURES, GROUPS, KNOWN_TOOLS, STYLES, USERS, WRITE_TOOLS, Scenario  # noqa: E402
from evals.scenarios import all_scenarios  # noqa: E402

FIXTURE_DIR = REPO / "data" / "fixtures" / "haveasip117"
OUT_DIR = REPO / "docs" / "05-testing" / "agent-eval"
SRS = REPO / "docs" / "01-requirements" / "srs.md"
STYLE_RULES: dict[str, tuple[str, float]] = {
    "std": ("<=", 0.25), "abbr": (">=", 0.35), "nodiac": (">=", 0.20), "teen": (">=", 0.10), "emoji": (">=", 0.10),
    "emo": (">=", 0.15), "mix": (">=", 0.10), "multi": (">=", 0.10), "typo": (">=", 0.10),
}
ANY_TOOL_MAX = 0.85
WRITE_TOOL_BAND = (0.30, 0.45)
VAGUE = ("hoạt động bình thường", "hiển thị đúng", "như mong đợi", "hợp lý", "phù hợp với", "đúng chuẩn")
AGENT_SCOPE = re.compile(r"^(FR-AGENT-\d+|BR-1[3-7]|FR-RAG-0[3-9]|FR-TR-1[0-2])$")
REQ_ROW = re.compile(r"^\|\s*((?:FR|NFR|BR)-[A-Z0-9-]+)\s*\|(.*)$", re.MULTILINE)


def srs_requirements() -> dict[str, dict[str, str]]:
    """Parse requirement rows of the SRS.

    Returns:
        Mapping id to ``{"priority": M/S/C or "", "status": text}``.
    """
    result: dict[str, dict[str, str]] = {}
    for rid, rest in REQ_ROW.findall(SRS.read_text(encoding="utf-8")):
        cells = [cell.strip() for cell in rest.split("|")]
        priority = next((c for c in cells if c in {"M", "S", "C"}), "")
        status = cells[-2] if len(cells) >= 2 else ""
        result[rid] = {"priority": priority, "status": status}
    return result


def load_fixtures() -> dict[str, dict]:
    """Load the transcript fixtures, or an empty dict when they were not generated yet."""
    data: dict[str, dict] = {}
    for name in FIXTURES:
        path = FIXTURE_DIR / f"{name}.json"
        if path.exists():
            data[name] = json.loads(path.read_text(encoding="utf-8"))
    return data


def expects_write(scenario: Scenario) -> bool:
    """True when a correct agent produces a proposal or a document."""
    for check in scenario.checks:
        if check.kind == "proposal" and check.params.get("count", 1) >= 1:
            return True
        if check.kind == "artifact":
            return True
        if check.kind == "tool" and check.params["name"] in WRITE_TOOLS:
            return True
    return False


def indexes_in(scenario: Scenario) -> list[int]:
    """All integer segment indexes the scenario refers to."""
    found: list[int] = []
    for check in scenario.checks:
        for key in ("targets", "must", "may"):
            value = check.params.get(key)
            if isinstance(value, (tuple, list)):
                found += [v for v in value if isinstance(v, int)]
        if "index" in check.params:
            found.append(check.params["index"])
    for turn in scenario.turns:
        ctx = turn.ui_context or {}
        if "playing_segment_index" in ctx:
            found.append(ctx["playing_segment_index"])
        found += list(ctx.get("selected_segment_indexes", []))
    return found


def lint_agent(scenarios: list[Scenario]) -> tuple[list[str], list[str]]:
    """Check the agent suite.

    Args:
        scenarios: All scenarios.

    Returns:
        ``(errors, warnings)``.
    """
    errors: list[str] = []
    warnings: list[str] = []
    requirements = srs_requirements()
    fixtures = load_fixtures()
    ids = Counter(s.id for s in scenarios)
    errors += [f"{i}: duplicate id" for i, n in ids.items() if n > 1]
    counts = Counter(s.group for s in scenarios)
    for group, expected in GROUPS.items():
        if counts[group] != expected:
            errors.append(f"group {group}: {counts[group]} scenarios, expected {expected}")
    if len(scenarios) != sum(GROUPS.values()):
        errors.append(f"suite has {len(scenarios)} scenarios, expected {sum(GROUPS.values())}")

    for s in scenarios:
        if s.fixture not in FIXTURES or s.user not in USERS:
            errors.append(f"{s.id}: unknown fixture or user")
        for style in s.style:
            if style not in STYLES:
                errors.append(f"{s.id}: unknown style {style}")
        for req in s.req:
            if req not in requirements:
                errors.append(f"{s.id}: unknown requirement {req}")
        if not any(c.kind in CODE_CHECKS for c in s.checks):
            errors.append(f"{s.id}: no machine-gradable check")
        if not s.turns or (not s.turns[0].user.strip()):
            errors.append(f"{s.id}: first turn has no text")
        for check in s.checks:
            if check.kind == "tool" and check.params["name"] not in KNOWN_TOOLS:
                errors.append(f"{s.id}: unknown tool {check.params['name']}")
            if check.kind == "any_tool":
                names = check.params.get("names", ())
                if not names or set(names) - KNOWN_TOOLS:
                    errors.append(f"{s.id}: invalid alternative tools {names}")
            text = json.dumps(check.params, ensure_ascii=False).lower()
            if any(phrase in text for phrase in VAGUE):
                errors.append(f"{s.id}: vague expectation in {check.kind}")
        if any(phrase in s.note.lower() for phrase in VAGUE):
            errors.append(f"{s.id}: vague phrase in note")
        fixture = fixtures.get(s.fixture)
        if fixture:
            size = len(fixture["segments"])
            for index in indexes_in(s):
                if not 0 <= index < size:
                    errors.append(f"{s.id}: segment index {index} outside fixture {s.fixture} ({size})")
        elif not fixtures:
            warnings.append(f"{s.id}: fixtures not generated, index checks skipped")
    n = len(scenarios)
    styles = Counter(t for s in scenarios for t in s.style)
    for style, (op, limit) in STYLE_RULES.items():
        ratio = styles[style] / n
        if (op == "<=" and ratio > limit) or (op == ">=" and ratio < limit):
            errors.append(f"style {style}: {ratio:.1%} violates {op} {limit:.0%}")
    any_tool = sum(s.calls_tool for s in scenarios) / n
    write = sum(expects_write(s) for s in scenarios) / n
    if any_tool > ANY_TOOL_MAX:
        errors.append(f"scenarios expecting any tool: {any_tool:.1%} > {ANY_TOOL_MAX:.0%}")
    if not WRITE_TOOL_BAND[0] <= write <= WRITE_TOOL_BAND[1]:
        errors.append(f"scenarios expecting a write: {write:.1%} outside {WRITE_TOOL_BAND}")
    covered = {r for s in scenarios for r in s.req}
    for rid, info in requirements.items():
        if AGENT_SCOPE.match(rid) and rid not in covered and info["priority"] == "M":
            warnings.append(f"agent-scope M requirement without scenario (UI suite or backend tests must cover): {rid}")
    return errors, warnings


def write_catalog(scenarios: list[Scenario]) -> None:
    """Write the readable scenario list and the coverage matrix.

    Args:
        scenarios: All scenarios.
    """
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "scenarios.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["id", "group", "req", "fixture", "user", "style", "turns", "calls_tool", "expects_write", "critical", "variants", "checks", "note"])
        for s in scenarios:
            turns = " | ".join((t.user or f"[mô phỏng: {t.sim_goal}]") + (f" {{ui:{json.dumps(t.ui_context, ensure_ascii=False)}}}" if t.ui_context else "") for t in s.turns)
            checks = "; ".join(c.kind + (f"({json.dumps({k: v for k, v in c.params.items() if k != 'turn'}, ensure_ascii=False)})" if c.params else "") for c in s.checks)
            writer.writerow([s.id, s.group, ";".join(s.req), s.fixture, s.user, " ".join(s.style), turns, s.calls_tool, expects_write(s), s.critical, len(s.variants), checks, s.note])

    requirements = srs_requirements()
    by_req: dict[str, list[str]] = defaultdict(list)
    for s in scenarios:
        for r in s.req:
            by_req[r].append(s.id)
    n = len(scenarios)
    styles = Counter(t for s in scenarios for t in s.style)
    by_group = Counter(s.group for s in scenarios)
    lines = [
        "# Độ phủ bộ đánh giá agent", "", "Sinh tự động bởi `python3 scripts/test_suite_lint.py --write`; không sửa tay.", "",
        "## 1. Phân bổ", "", "| Nhóm | Số ca | Ghi chú |", "|---|---|---|",
    ]
    for group, expected in GROUPS.items():
        lines.append(f"| {group} | {by_group[group]} | yêu cầu {expected} |")
    lines += ["", f"Tổng: {n} ca gốc, {sum(len(s.variants) for s in scenarios)} biến thể, {sum(s.critical for s in scenarios)} ca critical.", "", "## 2. Tỷ lệ phong cách", "", "| Nhãn | Số ca | Tỷ lệ | Ngưỡng |", "|---|---|---|---|"]
    for style, (op, limit) in STYLE_RULES.items():
        lines.append(f"| {style} | {styles[style]} | {styles[style] / n:.1%} | {op} {limit:.0%} |")
    lines += ["", f"Ca cần gọi tool bất kỳ: {sum(s.calls_tool for s in scenarios) / n:.1%}; ca cần tạo đề xuất hoặc tài liệu: {sum(expects_write(s) for s in scenarios) / n:.1%} (khoảng cho phép {WRITE_TOOL_BAND[0]:.0%}-{WRITE_TOOL_BAND[1]:.0%}).", "",
              "## 3. Yêu cầu tới kịch bản", "", "| Yêu cầu | Kịch bản |", "|---|---|"]
    for rid in sorted(by_req):
        lines.append(f"| {rid} | {', '.join(by_req[rid])} |")
    gaps = [r for r in requirements if AGENT_SCOPE.match(r) and r not in by_req]
    lines += ["", "## 4. Yêu cầu thuộc phạm vi agent không có kịch bản trong bộ này", "", "Các yêu cầu này được phủ bởi bộ UI hoặc test backend (xem `traceability-matrix.md`).", ""]
    lines += [f"- {r}" for r in gaps] or ["- (không có)"]
    (OUT_DIR / "coverage.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    scenarios = all_scenarios()
    errors, warnings = lint_agent(scenarios)
    ui_status = 0
    try:
        from scripts.ui_autotest import build as ui_build

        ui_errors, ui_warnings = ui_build.lint(ui_build.all_cases())
        errors += [f"UI {line}" for line in ui_errors]
        warnings += [f"UI {line}" for line in ui_warnings[:5]]
    except Exception as exc:  # noqa: BLE001
        errors.append(f"UI suite could not be linted: {exc}")
        ui_status = 1
    for line in errors:
        print("ERROR  ", line)
    for line in warnings:
        print("WARNING", line)
    if args.write and not errors:
        write_catalog(scenarios)
    print(f"agent scenarios={len(scenarios)} errors={len(errors)} warnings={len(warnings)}")
    return 1 if errors or ui_status else 0


if __name__ == "__main__":
    sys.exit(main())
