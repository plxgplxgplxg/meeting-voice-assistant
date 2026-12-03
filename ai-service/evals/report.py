"""Excel report of an evaluation round, built from the JSONL records written by the runner."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from evals.model import Scenario

GREEN = PatternFill("solid", fgColor="C6EFCE")
RED = PatternFill("solid", fgColor="FFC7CE")
AMBER = PatternFill("solid", fgColor="FFEB9C")
HEADER = PatternFill("solid", fgColor="1F3864")
STATUS_FILL = {"PASS": GREEN, "FAIL": RED, "FLAKY": AMBER, "HARNESS": AMBER}
CELL_LIMIT = 2000
HARNESS_MARKERS = ("CLIENT_TIMEOUT", "RATE_LIMITED", "seed worker", "RuntimeError", "login rate limited")
JUDGE_CAVEAT = (
    "Giám khảo LLM dùng cùng mô hình với agent nên có thể thiên vị. Các tiêu chí kiểm tra bằng code "
    "(trạng thái dữ liệu, công cụ, đề xuất, tài liệu) không bị ảnh hưởng; chỉ các check judge/reply_vi bị. "
    "Kết quả 'unknown' của giám khảo được tính là trượt."
)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read the latest result for each case and trial, skipping blank lines.

    Args:
        path: JSONL file written by the runner.

    Returns:
        One dict per trial. A resumed run can append a replacement after a transient
        harness error; older attempts must not inflate totals or override the retry.
    """
    latest: dict[tuple[str, int], dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            latest[(record["case_id"], record["trial"])] = record
    return list(latest.values())


def clean(value: Any) -> Any:
    """Make a value safe for an Excel cell: strip control characters and cap the length."""
    if isinstance(value, str):
        return ILLEGAL_CHARACTERS_RE.sub("", value)[:CELL_LIMIT]
    return value


def case_status(trials: list[dict[str, Any]]) -> str:
    """Status of a case across its trials.

    Args:
        trials: Records of one case.

    Returns:
        ``PASS`` when all trials passed, ``FAIL`` when none did, ``FLAKY`` when some did, and ``HARNESS``
        when every failure is a harness error (timeout, rate limit, seed failure) rather than an agent verdict.
    """
    passed = sum(1 for t in trials if t["passed"])
    if passed == len(trials):
        return "PASS"
    failures = [t for t in trials if not t["passed"]]
    if all(is_harness_error(t) for t in failures):
        return "HARNESS"
    return "FLAKY" if passed else "FAIL"


def is_harness_error(trial: dict[str, Any]) -> bool:
    """Whether a failed trial failed because of the harness or infrastructure and not the agent."""
    if trial.get("error"):
        return True
    return any(
        (turn.get("error") or {}).get("code") in {"CLIENT_TIMEOUT", "RATE_LIMITED"} for turn in trial.get("turns", [])
    )


def rate(passed: int, total: int) -> float:
    """Fraction in [0, 1]; 0 when there is nothing to divide."""
    return passed / total if total else 0.0


def group_cases(records: Iterable[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Records grouped by case id (``ED-07`` or ``ED-07.v1``)."""
    cases: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        cases[record["case_id"]].append(record)
    return cases


def style_of(case_id: str, scenario: Scenario) -> tuple[str, ...]:
    """Style tags of the text a case sends."""
    if "." in case_id:
        return scenario.variants[int(case_id.rsplit(".v", 1)[1]) - 1].style
    return scenario.style


def write_table(sheet: Worksheet, headers: list[str], rows: list[list[Any]], widths: list[int] | None = None) -> None:
    """Write a header and rows with styling, filters and a frozen header."""
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for row in rows:
        sheet.append([clean(v) for v in row])
    for column in range(1, len(headers) + 1):
        width = (widths[column - 1] if widths and column <= len(widths) else 18)
        sheet.column_dimensions[get_column_letter(column)].width = width
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if isinstance(cell.value, str) and cell.value in STATUS_FILL:
                cell.fill = STATUS_FILL[cell.value]
    sheet.freeze_panes = "A2"
    if rows:
        sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(rows) + 1}"


def percent_cells(sheet: Worksheet, columns: list[int]) -> None:
    """Format columns as percentages."""
    for column in columns:
        for row in sheet.iter_rows(min_row=2, min_col=column, max_col=column):
            for cell in row:
                cell.number_format = "0.0%"


def summarize(records: list[dict[str, Any]], scenarios: dict[str, Scenario]) -> dict[str, Any]:
    """Aggregate numbers shared by the Summary sheet and the console output.

    Args:
        records: Result records of the round.
        scenarios: Scenarios by id.

    Returns:
        Totals, per-group and per-style tables, critical cases and the failure list.
    """
    cases = group_cases(records)
    base = {cid: trials for cid, trials in cases.items() if "." not in cid}
    statuses = {cid: case_status(trials) for cid, trials in cases.items()}
    trial_total = len(records)
    trial_passed = sum(1 for r in records if r["passed"])
    harness = sum(1 for r in records if not r["passed"] and is_harness_error(r))

    def tally(keys: dict[str, list[str]]) -> list[dict[str, Any]]:
        rows = []
        for key, case_ids in sorted(keys.items()):
            trials = [t for cid in case_ids for t in cases[cid]]
            rows.append({
                "key": key,
                "cases": len(case_ids),
                "trials": len(trials),
                "trial_pass": rate(sum(1 for t in trials if t["passed"]), len(trials)),
                "case_pass_all": rate(sum(1 for cid in case_ids if statuses[cid] == "PASS"), len(case_ids)),
                "pass_any": rate(sum(1 for cid in case_ids if any(t["passed"] for t in cases[cid])), len(case_ids)),
            })
        return rows

    by_group: dict[str, list[str]] = defaultdict(list)
    by_style: dict[str, list[str]] = defaultdict(list)
    by_user: dict[str, list[str]] = defaultdict(list)
    for cid in cases:
        scenario = scenarios[cid.split(".")[0]]
        by_group[scenario.group].append(cid)
        by_user[scenario.user].append(cid)
        for tag in style_of(cid, scenario):
            by_style[tag].append(cid)
    critical = [cid for cid in base if scenarios[cid].critical]
    return {
        "trials": trial_total,
        "trials_passed": trial_passed,
        "harness_failures": harness,
        "cases": len(cases),
        "scenarios": len(base),
        "scenario_pass_all": sum(1 for cid in base if statuses[cid] == "PASS"),
        "scenario_pass_any": sum(1 for cid in base if any(t["passed"] for t in base[cid])),
        "critical_total": len(critical),
        "critical_pass_all": sum(1 for cid in critical if statuses[cid] == "PASS"),
        "by_group": tally(by_group),
        "by_style": tally(by_style),
        "by_user": tally(by_user),
        "statuses": statuses,
        "seconds": sum(r["seconds"] for r in records),
    }


def build_summary_sheet(sheet: Worksheet, summary: dict[str, Any], meta: dict[str, Any]) -> None:
    """Fill the Summary sheet: run info, headline numbers, breakdown tables and the chart."""
    sheet.column_dimensions["A"].width = 38
    for letter in "BCDEFG":
        sheet.column_dimensions[letter].width = 18
    sheet.append(["Báo cáo đánh giá agent trợ lý cuộc họp"])
    sheet["A1"].font = Font(bold=True, size=14)
    rows: list[tuple[str, Any]] = [
        ("Vòng chạy", meta.get("round", "")),
        ("Thời điểm", meta.get("generated_at", datetime.now().isoformat(timespec="seconds"))),
        ("Mô hình agent", meta.get("agent_model", "")),
        ("Mô hình giám khảo và người dùng mô phỏng", meta.get("judge_model", "")),
        ("File ghi âm nền", meta.get("audio", "")),
        ("Phiên bản mã nguồn", meta.get("git", "")),
        ("Ghi chú giám khảo", JUDGE_CAVEAT),
        ("", ""),
        ("Số kịch bản", summary["scenarios"]),
        ("Số ca chạy (kịch bản + biến thể văn phong)", summary["cases"]),
        ("Số lượt chạy (trial)", summary["trials"]),
        ("Lượt đạt", summary["trials_passed"]),
        ("Tỉ lệ lượt đạt", rate(summary["trials_passed"], summary["trials"])),
        ("Lượt trượt do hạ tầng/harness (không tính lỗi agent)", summary["harness_failures"]),
        ("Kịch bản đạt mọi lượt (pass^k)", summary["scenario_pass_all"]),
        ("Tỉ lệ kịch bản pass^k", rate(summary["scenario_pass_all"], summary["scenarios"])),
        ("Kịch bản đạt ít nhất một lượt (pass@k)", summary["scenario_pass_any"]),
        ("Tỉ lệ kịch bản pass@k", rate(summary["scenario_pass_any"], summary["scenarios"])),
        ("Kịch bản critical đạt mọi lượt", f"{summary['critical_pass_all']} / {summary['critical_total']}"),
        ("Tổng thời gian chạy (giây, cộng dồn)", round(summary["seconds"])),
    ]
    for label, value in rows:
        sheet.append([label, clean(value)])
    for row in sheet.iter_rows(min_row=2, max_col=2):
        row[0].font = Font(bold=True)
        row[1].alignment = Alignment(wrap_text=True, vertical="top")
        if isinstance(row[1].value, float) and row[1].value <= 1:
            row[1].number_format = "0.0%"
    sheet.append([])

    def table(title: str, key: str) -> tuple[int, int]:
        sheet.append([title])
        sheet.cell(sheet.max_row, 1).font = Font(bold=True, size=12)
        sheet.append(["Nhóm", "Số ca", "Số lượt", "Tỉ lệ lượt đạt", "Ca đạt mọi lượt", "Ca đạt ít nhất 1 lượt"])
        header = sheet.max_row
        for cell in sheet[header]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = HEADER
        for item in summary[key]:
            sheet.append([item["key"], item["cases"], item["trials"], item["trial_pass"], item["case_pass_all"], item["pass_any"]])
            for column in (4, 5, 6):
                sheet.cell(sheet.max_row, column).number_format = "0.0%"
        sheet.append([])
        return header, sheet.max_row - 2

    group_header, group_end = table("Theo nhóm kịch bản", "by_group")
    table("Theo văn phong người dùng", "by_style")
    table("Theo loại tài khoản", "by_user")
    chart = BarChart()
    chart.type = "bar"
    chart.title = "Tỉ lệ lượt đạt theo nhóm"
    chart.y_axis.scaling.min = 0
    chart.y_axis.scaling.max = 1
    chart.y_axis.number_format = "0%"
    chart.add_data(Reference(sheet, min_col=4, min_row=group_header, max_row=group_end), titles_from_data=True)
    chart.set_categories(Reference(sheet, min_col=1, min_row=group_header + 1, max_row=group_end))
    chart.legend = None
    chart.height, chart.width = 9, 16
    sheet.add_chart(chart, "I3")


def build_report(
    records: list[dict[str, Any]],
    scenarios: list[Scenario],
    meta: dict[str, Any],
    output: Path,
    previous: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Write the workbook.

    Args:
        records: Result records of this round.
        scenarios: Every scenario of the suite (also those not run, so coverage shows gaps).
        meta: Run info (``round``, ``agent_model``, ``judge_model``, ``audio``, ``git``, ``generated_at``).
        output: Destination ``.xlsx`` path.
        previous: Records of the earlier round; adds a comparison sheet.

    Returns:
        The aggregate summary (also useful for console output).
    """
    by_id = {s.id: s for s in scenarios}
    summary = summarize(records, by_id)
    cases = group_cases(records)
    workbook = Workbook()
    build_summary_sheet(workbook.active, summary, meta)
    workbook.active.title = "Summary"

    rows = []
    for cid, trials in sorted(cases.items()):
        scenario = by_id[cid.split(".")[0]]
        failed = [t for t in trials if not t["passed"]]
        first = next((g for t in failed for g in t["grades"] if not g["passed"]), None)
        rows.append([
            cid, scenario.group, scenario.user, scenario.fixture, ",".join(style_of(cid, scenario)),
            "yes" if scenario.critical else "", ", ".join(scenario.req), len(trials),
            sum(1 for t in trials if t["passed"]), "yes" if any(t["passed"] for t in trials) else "no",
            "yes" if all(t["passed"] for t in trials) else "no", case_status(trials),
            round(sum(t["seconds"] for t in trials) / len(trials), 1),
            f"{first['kind']}: {first['detail']}" if first else (failed[0].get("error") or "" if failed else ""),
        ])
    write_table(
        workbook.create_sheet("Scenarios"),
        ["Case", "Nhóm", "Tài khoản", "Fixture", "Văn phong", "Critical", "Yêu cầu", "Số lượt", "Lượt đạt", "pass@k", "pass^k", "Trạng thái", "Giây TB", "Lỗi đầu tiên"],
        rows, [10, 7, 11, 9, 14, 8, 24, 8, 8, 8, 8, 11, 8, 70],
    )

    trial_rows = []
    for r in sorted(records, key=lambda x: (x["case_id"], x["trial"])):
        last = r["turns"][-1] if r["turns"] else {}
        trial_rows.append([
            r["case_id"], r["trial"], "PASS" if r["passed"] else ("HARNESS" if is_harness_error(r) else "FAIL"),
            r["seconds"], len(r["turns"]), ", ".join(t for turn in r["turns"] for t in turn["tools"]),
            ", ".join(p for turn in r["turns"] for p in turn["proposals"]),
            ", ".join(a for turn in r["turns"] for a in turn["artifacts"]), ", ".join(r["approve_errors"]),
            r["turns"][0]["user"] if r["turns"] else "", last.get("answer", ""), r.get("error") or "",
        ])
    write_table(
        workbook.create_sheet("Trials"),
        ["Case", "Lượt", "Kết quả", "Giây", "Số turn", "Công cụ", "Đề xuất", "Tài liệu", "Lỗi approve", "Tin nhắn đầu", "Trả lời cuối", "Lỗi harness"],
        trial_rows, [10, 6, 10, 7, 7, 40, 24, 20, 18, 45, 60, 30],
    )

    failure_rows = []
    kind_total: Counter[str] = Counter()
    kind_failed: Counter[str] = Counter()
    for r in sorted(records, key=lambda x: (x["case_id"], x["trial"])):
        for grade in r["grades"]:
            kind_total[grade["kind"]] += 1
            if not grade["passed"]:
                kind_failed[grade["kind"]] += 1
                turn = r["turns"][(grade["turn"] or 1) - 1] if r["turns"] else {}
                failure_rows.append([
                    r["case_id"], r["trial"], grade["kind"], grade["detail"], turn.get("user", ""),
                    ", ".join(turn.get("tools", [])), turn.get("answer", ""),
                ])
        if r.get("error"):
            failure_rows.append([r["case_id"], r["trial"], "harness", r["error"], "", "", ""])
    write_table(
        workbook.create_sheet("Failures"),
        ["Case", "Lượt", "Check", "Chi tiết", "Tin nhắn người dùng", "Công cụ đã gọi", "Trả lời"],
        failure_rows, [10, 6, 16, 60, 40, 30, 60],
    )

    kind_rows = [[k, kind_total[k], kind_failed[k], rate(kind_total[k] - kind_failed[k], kind_total[k])] for k in sorted(kind_total)]
    kinds_sheet = workbook.create_sheet("Checks")
    write_table(kinds_sheet, ["Loại check", "Số lần chấm", "Số lần trượt", "Tỉ lệ đạt"], kind_rows, [22, 14, 14, 12])
    percent_cells(kinds_sheet, [4])

    requirement_cases: dict[str, list[str]] = defaultdict(list)
    for scenario in scenarios:
        for req in scenario.req:
            requirement_cases[req].append(scenario.id)
    coverage_rows = []
    for req, ids in sorted(requirement_cases.items()):
        ran = [i for i in ids if i in cases]
        coverage_rows.append([
            req, len(ids), len(ran), sum(1 for i in ran if case_status(cases[i]) == "PASS"),
            rate(sum(1 for i in ran if case_status(cases[i]) == "PASS"), len(ran)),
            ", ".join(i for i in ran if case_status(cases[i]) != "PASS"),
        ])
    coverage_sheet = workbook.create_sheet("Coverage")
    write_table(
        coverage_sheet, ["Yêu cầu", "Số kịch bản", "Đã chạy", "Đạt mọi lượt", "Tỉ lệ", "Kịch bản chưa đạt"],
        coverage_rows, [14, 12, 10, 12, 10, 60],
    )
    percent_cells(coverage_sheet, [5])

    if previous is not None:
        build_comparison(workbook.create_sheet("So sánh vòng trước"), previous, records)
    workbook.save(output)
    return summary


def build_comparison(sheet: Worksheet, previous: list[dict[str, Any]], current: list[dict[str, Any]]) -> None:
    """Per-case status in two rounds, with fixed and regressed cases flagged."""
    before, after = group_cases(previous), group_cases(current)
    rows = []
    for cid in sorted(set(before) | set(after)):
        b = case_status(before[cid]) if cid in before else "-"
        a = case_status(after[cid]) if cid in after else "-"
        change = "ổn định"
        if b != "PASS" and a == "PASS":
            change = "đã sửa"
        elif b == "PASS" and a != "PASS":
            change = "hồi quy"
        elif b != a:
            change = "đổi trạng thái"
        rows.append([cid, b, a, change])
    write_table(sheet, ["Case", "Vòng trước", "Vòng này", "Thay đổi"], rows, [12, 12, 12, 16])
    for row in sheet.iter_rows(min_row=2, min_col=4, max_col=4):
        for cell in row:
            cell.fill = {"đã sửa": GREEN, "hồi quy": RED, "đổi trạng thái": AMBER}.get(cell.value, PatternFill())
