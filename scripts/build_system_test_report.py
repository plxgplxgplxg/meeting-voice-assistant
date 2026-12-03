"""Build the system test workbook of a round from the result files written by the individual suites.

Usage:
    .venv/bin/python scripts/build_system_test_report.py --round r1 [--eval-current r2]

Inputs live in ``docs/05-testing/reports``: ``unit-tests-<round>.json``, ``e2e-live-<round>.json``,
``ui-flows-<round>.json`` and ``agent-eval-<round>.jsonl``. A missing file produces a sheet that says
the suite was not run, so a report never hides a gap.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

REPO = Path(__file__).resolve().parents[1]
REPORTS = REPO / "docs" / "05-testing" / "reports"
BENCH_FILES = ("bench_vietnote_int8.json", "bench_vietnote_fp32.json", "bench_hynt.json")
HEADER_FILL = PatternFill("solid", fgColor="1F3864")
FILLS = {
    "PASSED": PatternFill("solid", fgColor="C6EFCE"),
    "FAILED": PatternFill("solid", fgColor="FFC7CE"),
    "BLOCKED": PatternFill("solid", fgColor="FFEB9C"),
    "NOT RUN": PatternFill("solid", fgColor="D9D9D9"),
}
CELL_LIMIT = 1500


def clean(value: Any) -> Any:
    """Make a value safe for an Excel cell."""
    return ILLEGAL_CHARACTERS_RE.sub("", value)[:CELL_LIMIT] if isinstance(value, str) else value


def write_table(sheet: Worksheet, headers: list[str], rows: list[list[Any]], widths: list[int], start_row: int = 1) -> None:
    """Write a header and rows with the shared styling; status cells are coloured."""
    for column, header in enumerate(headers, start=1):
        cell = sheet.cell(row=start_row, column=column, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for offset, row in enumerate(rows, start=1):
        for column, value in enumerate(row, start=1):
            cell = sheet.cell(row=start_row + offset, column=column, value=clean(value))
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if isinstance(value, str) and value in FILLS:
                cell.fill = FILLS[value]
    for column, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(column)].width = width
    sheet.freeze_panes = sheet.cell(row=start_row + 1, column=1)


def load_json(path: Path) -> Any | None:
    """Read a JSON file, or None when it does not exist."""
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def read_eval(path: Path) -> dict[str, dict[str, Any]]:
    """Latest record per ``(case, trial)`` grouped by scenario group."""
    if not path.exists():
        return {}
    latest: dict[tuple[str, int], dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            latest[(record["case_id"], record["trial"])] = record
    groups: dict[str, dict[str, Any]] = defaultdict(lambda: {"trials": 0, "passed": 0, "harness": 0})
    for record in latest.values():
        group = record["scenario_id"].split("-")[0]
        groups[group]["trials"] += 1
        groups[group]["passed"] += bool(record["passed"])
        groups[group]["harness"] += bool(record.get("error"))
    return dict(groups)


def overview_rows(round_name: str, unit: Any, e2e: Any, flows: Any, evals: dict[str, dict[str, Any]]) -> list[list[Any]]:
    """One row per suite with its headline numbers."""
    rows: list[list[Any]] = []
    for suite in (unit or {}).get("suites", []):
        rows.append([f"Unit test: {suite['name']}", suite["total"], suite["passed"], suite["failed"], suite.get("skipped", 0), suite.get("note", "")])
    if e2e:
        steps = e2e["steps"]
        failed = sum(not s["ok"] for s in steps)
        rows.append(["E2E ghi âm trực tiếp (file MP3 530 s)", len(steps), len(steps) - failed, failed, 0, f"tốc độ {e2e['speed']}x, ngắt kết nối {e2e['disconnect_seconds']} s"])
    else:
        rows.append(["E2E ghi âm trực tiếp (file MP3 530 s)", 0, 0, 0, 0, "Chưa chạy"])
    if flows:
        results = flows["results"]
        failed = sum(r["status"] == "FAILED" for r in results)
        skipped = sum(r["status"] in {"BLOCKED", "NOT RUN"} for r in results)
        rows.append(["Luồng UI trên trình duyệt (Playwright)", len(results), len(results) - failed - skipped, failed, skipped, "mic giả phát lại file MP3"])
    else:
        rows.append(["Luồng UI trên trình duyệt (Playwright)", 0, 0, 0, 0, "Chưa chạy"])
    trials = sum(g["trials"] for g in evals.values())
    passed = sum(g["passed"] for g in evals.values())
    rows.append(["Đánh giá agent (200 kịch bản, lượt thử)", trials, passed, trials - passed, 0, "chi tiết ở file agent-eval-" + round_name + "-*.xlsx"] if trials else ["Đánh giá agent", 0, 0, 0, 0, "Chưa chạy"])
    return rows


def eval_rows(before: dict[str, dict[str, Any]], after: dict[str, dict[str, Any]]) -> list[list[Any]]:
    """Per-group pass rates of two rounds."""
    rows = []
    for group in sorted(set(before) | set(after)):
        b, a = before.get(group), after.get(group)
        rate_b = b["passed"] / b["trials"] if b else None
        rate_a = a["passed"] / a["trials"] if a else None
        delta = (rate_a - rate_b) if rate_a is not None and rate_b is not None else None
        rows.append([group, b["trials"] if b else 0, rate_b, a["trials"] if a else 0, rate_a, delta])
    return rows


def build(round_name: str, compare: str | None, findings: list[list[str]], limits: list[str]) -> Path:
    """Create the workbook and return its path."""
    unit = load_json(REPORTS / f"unit-tests-{round_name}.json")
    e2e = load_json(REPORTS / f"e2e-live-{round_name}.json")
    flows = load_json(REPORTS / f"ui-flows-{round_name}.json")
    evals = read_eval(REPORTS / f"agent-eval-{round_name}.jsonl")
    later = read_eval(REPORTS / f"agent-eval-{compare}.jsonl") if compare else {}
    workbook = Workbook()

    sheet = workbook.active
    sheet.title = "Tổng quan"
    sheet["A1"] = f"Báo cáo kiểm thử hệ thống vòng {round_name}"
    sheet["A1"].font = Font(bold=True, size=14)
    sheet["A2"] = f"Tạo lúc {datetime.now():%Y-%m-%d %H:%M}; dữ liệu thử: file MP3 530 s (Have A Sip 117), nhà cung cấp thật (Gladia, OpenAI), ASR trực tiếp chạy trong máy (sherpa-onnx)."
    write_table(sheet, ["Bộ kiểm thử", "Tổng", "Đạt", "Lỗi", "Bỏ qua/chặn", "Ghi chú"], overview_rows(round_name, unit, e2e, flows, evals), [48, 10, 10, 10, 14, 70], start_row=4)

    sheet = workbook.create_sheet("E2E ghi âm")
    if e2e:
        rows = [["PASSED" if s["ok"] else "FAILED", s["step"], s["seconds"], s["detail"]] for s in e2e["steps"]]
        write_table(sheet, ["Kết quả", "Bước", "Giây", "Chi tiết"], rows, [12, 55, 10, 110])
        metrics = e2e.get("metrics") or {}
        for offset, (key, value) in enumerate(metrics.items(), start=len(rows) + 3):
            sheet.cell(row=offset, column=2, value=key)
            sheet.cell(row=offset, column=4, value=clean(json.dumps(value, ensure_ascii=False)))
    else:
        sheet["A1"] = "Chưa chạy."

    sheet = workbook.create_sheet("Luồng UI")
    if flows:
        rows = [[r["id"], r["status"], r["seconds"], r["actual"], r.get("evidence", "")] for r in flows["results"]]
        write_table(sheet, ["Mã ca", "Kết quả", "Giây", "Thực tế", "Bằng chứng"], rows, [14, 12, 10, 90, 60])
    else:
        sheet["A1"] = "Chưa chạy."

    sheet = workbook.create_sheet("Benchmark ASR")
    rows = []
    for name in BENCH_FILES:
        bench = load_json(REPORTS / "asr-bench" / name)
        if bench:
            rows.append([bench["label"], bench["audio_seconds"], bench["rtf"], bench["wer"], bench["chunk_proc_p95_ms"], bench["chunk_proc_max_ms"], bench["sentences"]])
    write_table(sheet, ["Mô hình", "Giây âm thanh", "RTF", "WER", "p95 mỗi khối 100 ms (ms)", "max (ms)", "Số câu"], rows, [24, 16, 10, 10, 26, 12, 10])

    sheet = workbook.create_sheet("Agent theo nhóm")
    write_table(sheet, ["Nhóm", f"Lượt {round_name}", f"Đạt {round_name}", f"Lượt {compare or '-'}", f"Đạt {compare or '-'}", "Chênh"], eval_rows(evals, later), [10, 14, 14, 14, 14, 12])
    for row in sheet.iter_rows(min_row=2):
        for cell in row[2:6:2] + row[5:6]:
            if cell.value is not None:
                cell.number_format = "0.0%"

    sheet = workbook.create_sheet("Phát hiện và sửa")
    write_table(sheet, ["Mã", "Nguồn", "Mô tả", "Mức", "Cách xử lý", "Trạng thái"], findings, [8, 22, 70, 10, 70, 18])

    sheet = workbook.create_sheet("Hạn chế")
    for row, text in enumerate(limits, start=1):
        sheet.cell(row=row, column=1, value=clean(text)).alignment = Alignment(wrap_text=True, vertical="top")
    sheet.column_dimensions["A"].width = 150

    path = REPORTS / f"bao-cao-kiem-thu-he-thong-{round_name}-{datetime.now():%Y-%m-%d}.xlsx"
    workbook.save(path)
    return path


def main(argv: list[str]) -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--round", required=True)
    parser.add_argument("--eval-current", help="round to compare the agent evaluation against")
    parser.add_argument("--notes", type=Path, default=REPO / "scripts" / "system_test_notes.json")
    args = parser.parse_args(argv)
    notes = json.loads(args.notes.read_text(encoding="utf-8"))
    path = build(args.round, args.eval_current, notes["findings"], notes["limits"])
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
