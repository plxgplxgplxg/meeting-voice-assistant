"""Assemble, lint and document the UI autotest suite.

Usage (from the repository root):
    python3 -m scripts.ui_autotest.build            # write CSV and coverage.md, print lint findings
    python3 -m scripts.ui_autotest.build --check    # lint only, exit 1 when there are errors

Outputs go to ``docs/05-testing/ui-autotest``: ``ui-autotest-cases.csv`` is the payload for the LLM runner,
``coverage.md`` is the requirement to case traceability and the statistics.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from . import (
    cases_api,
    cases_assistant,
    cases_auth,
    cases_dashboard,
    cases_live,
    cases_workspace,
)
from .dsl import Case

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "docs" / "05-testing" / "ui-autotest"
CSV_PATH = OUT_DIR / "ui-autotest-cases.csv"
RUN_DIR = OUT_DIR / "run"
RUN_HEADER = ["id", "title", "steps", "expect", "env", "note"]
COVERAGE_PATH = OUT_DIR / "coverage.md"
HEADER = ["id", "grp", "req", "title", "pre", "steps", "expect", "pri", "tech", "env", "note"]

USERS = {"FREE", "PRO", "VIEW", "PEDIT", "OTHER", "LOWQ"}
MEETINGS = {"M_VIEW", "M_EDIT", "M_AGENT", "M_SHARE", "M_PROJ", "M_FREE", "M_FAIL", "M_DRAFT", "M_REAL"}
SHARES = {"SH_V", "SH_E", "SH_REVOKED", "SH_WRONG_MEETING", "SH_BAD"}
FILES = {"A_VI", "A_SHORT", "A_NOAUDIO", "A_FAKE", "A_TXT"}
PRI = {"H", "M", "L"}
TECH = {"EP", "BVA", "DT", "ST", "SC", "EG", "SEC"}
ENVS = {"any", "real", "mock", "mic", "heavy", "ops", "prod"}

UI_VERB = re.compile(r'(?<![\w~])(click|see|no|wait|gone|fill|val|on|off|n|up)\s+"([^"]+)"')
FILL_VALUE = re.compile(r'fill\s+"[^"]+"(?:@\d+)?=([^;]*)')
SPECIAL_TARGETS = {"textarea"}
COMPUTED_LABELS = {
    "0.75x", "1x", "1.25x", "1.5x", "2x", "99.000", "299.000",
    "Xuất TXT, JSON", "Xuất Word (.docx), TXT, SRT, VTT, JSON", "20 câu hỏi cho trợ lý / tháng",
    "Đang xử lý: UAT banner", "UAT Pro", "0/0 phút", "EEEEEEEEEE", "UAT tài liệu A", "UAT tài liệu dự án",
}
JSON_VALUE = re.compile(r'"(?:title|full_name|name)":"([^"]+)"')

OUT_REASONS: dict[str, str] = {
    "FR-AUTH-09": "Planned: cần nhà cung cấp email; chưa triển khai",
    "FR-AUTH-10": "Planned: cần nhà cung cấp email; chưa triển khai",
    "FR-AUTH-11": "Planned: chưa triển khai",
    "FR-USER-03": "Planned: chưa triển khai",
    "FR-USER-04": "Planned: chưa triển khai",
    "FR-PROJ-06": "Planned: chưa triển khai",
    "FR-MTG-04": "Planned: chưa triển khai",
    "FR-AUD-08": "Planned: tải lên theo phần chưa triển khai",
    "FR-AI-09": "Planned: chọn ngôn ngữ và từ khóa chưa triển khai",
    "FR-AI-10": "AI Service nội bộ (WebSocket live ASR); test ai-service và E2E live (scripts/e2e_live_recording.py)",
    "FR-AI-11": "job nội bộ draft_transcribe; test backend và E2E",
    "FR-PROC-07": "Planned: hủy xử lý chưa triển khai",
    "FR-TR-12": "Planned: xóa vĩnh viễn bản gốc vùng che chưa triển khai",
    "FR-REV-05": "Planned: hoàn tác change set cũ chưa triển khai",
    "FR-SUM-08": "Planned: người phụ trách và hạn chót của action item chưa triển khai",
    "FR-SUM-09": "che rồi tóm tắt lại: kiểm ở test backend test_redaction và bộ agent eval RED",
    "FR-EXP-04": "Planned: mẫu biên bản Word đầy đủ chưa triển khai",
    "FR-PLAN-09": "Planned: lịch sử giao dịch chưa triển khai",
    "FR-PLAN-10": "Planned: thông báo sắp hết hạn gói chưa triển khai",
    "FR-PLAN-11": "Planned: xử lý hết hạn gói chưa triển khai",
    "FR-OPS-05": "Planned: metric ASR chưa xuất",
    "FR-AGENT-22": "Planned: cuộc trò chuyện mới chưa triển khai",
    "FR-UI-AST-22": "Planned: cuộc trò chuyện mới chưa triển khai",
    "FR-UI-AST-23": "Planned: nút thích/không thích chưa triển khai",
    "FR-UI-LGN-06": "Planned: quên mật khẩu chưa triển khai",
    "FR-UI-LGN-07": "Planned: quên mật khẩu chưa triển khai",
    "FR-UI-UPL-08": "Planned: tiến độ và hủy tải lên chưa triển khai",
    "FR-UI-UPL-09": "Planned: không để meeting nháp mồ côi chưa triển khai",
    "FR-UI-UPL-10": "Planned: chọn ngôn ngữ khi tải lên chưa triển khai",
    "FR-UI-PRJ-08": "Planned: đổi tên, xóa dự án trên giao diện chưa triển khai",
    "FR-UI-PRJ-09": "Planned: quản lý thành viên dự án chưa triển khai",
    "FR-UI-PRJ-10": "Planned: quản lý thành viên dự án chưa triển khai",
    "FR-UI-PRJ-11": "Planned: rời dự án chưa triển khai",
    "FR-UI-DSH-09": "Planned: đổi tên, xóa meeting trong danh sách chưa triển khai",
    "FR-UI-PRF-09": "Planned: tải dữ liệu cá nhân chưa triển khai",
    "FR-UI-PRF-10": "Planned: xóa tài khoản chưa triển khai",
    "FR-UI-PRF-11": "Planned: đăng xuất mọi thiết bị chưa triển khai",
    "FR-UI-MTG-08": "Planned: đổi tên, xóa meeting tại trang chưa triển khai",
    "FR-UI-TRS-13": "Planned: nút Ẩn nội dung trong transcript chưa triển khai (che qua trợ lý và API)",
    "FR-UI-TRS-14": "Planned: nút Ẩn đoạn này chưa triển khai",
    "FR-UI-TRS-15": "Planned: giao diện vùng đã che và nút khôi phục chưa triển khai",
    "FR-UI-TRS-16": "Planned: tìm và thay thế chưa triển khai",
    "FR-UI-TRS-17": "Planned: tách, gộp đoạn trên giao diện chưa triển khai",
    "FR-UI-TRS-18": "Planned: phím tắt khi soạn chưa triển khai",
    "FR-UI-SHR-11": "Planned: danh sách và thu hồi link chưa triển khai",
    "FR-UI-SUM-11": "banner tóm tắt cũ đã có sẵn (SUM); che làm tóm tắt cũ kiểm ở RED-02",
    "NFR-SEC-14": "WebSocket live: kiểm ở test backend test_live_api và scripts/e2e_live_recording.py",
    "FR-AI-01": "luồng nội bộ worker và AI Service, không có giao diện; test backend",
    "FR-AI-02": "luồng nội bộ worker và AI Service; test backend",
    "FR-AI-08": "embedding nội bộ; test ai-service",
    "FR-AUD-05": "cần tệp lớn hơn MAX_UPLOAD_MB (500 MB); chạy tay hoặc test backend",
    "FR-PROC-03": "outbox cần dừng Redis; test backend",
    "FR-PROC-04": "retry và backoff cần mô phỏng lỗi tạm thời; test backend",
    "FR-RAG-02": "truy hồi hybrid nội bộ; test backend và đo ở NFR-AIQ-03",
    "FR-RAG-05": "chỉ mục pgvector nội bộ; test backend",
    "FR-RAG-09": "Planned (EV-12)",
    "FR-AGENT-06": "công cụ nội bộ bị Nginx chặn; test backend",
    "FR-AGENT-11": "Planned (EV-03)",
    "FR-AGENT-12": "Defect (EV-04), cần agent với nhiều lượt; đo ở bộ AEV",
    "FR-OPS-03": "kiểm tra tĩnh OpenAPI; test backend test_openapi_contract",
    "FR-OPS-04": "route cũ ẩn sau cờ deprecated; test backend",
    "FR-UI-PRF-08": "Planned: chưa có UI sửa avatar",
    "FR-UI-SUM-10": "Planned: chưa có UI sửa người phụ trách, thêm, xóa việc cần làm",
}
OUT_PREFIX: dict[str, str] = {
    "NFR-PERF": "đo tải bằng k6/Locust, không phải kiểm thử giao diện",
    "NFR-SEC-01": "quét secret trong git (gitleaks)",
    "NFR-SEC-02": "kiểm tra cổng của docker compose",
    "NFR-SEC-04": "cần HTTPS và micro thật trên domain staging",
    "NFR-SEC-05": "Planned: cookie HttpOnly",
    "NFR-SEC-07": "chỉ ai-service, test backend",
    "NFR-SEC-10": "pip-audit và pnpm audit trong CI",
    "NFR-SEC-11": "kiểm tra Dockerfile",
    "NFR-SEC-13": "chỉ đo được trên mô hình thật, xem AST-21",
    "NFR-REL": "kiểm tra hạ tầng và vận hành",
    "NFR-MNT": "kiểm tra mã nguồn và CI",
    "NFR-CMP-02": "kiểm tra phiên bản runtime",
    "NFR-CMP-03": "kiểm tra cấu hình",
    "NFR-PRT": "kiểm tra triển khai tham chiếu",
    "NFR-AIQ": "đánh giá chất lượng AI trên bộ dữ liệu chuẩn, xem evaluation-metrics.md",
    "NFR-OBS": "log và metric, kiểm bằng test backend",
}


def all_cases() -> list[Case]:
    """Collect every case in file order."""
    return (
        cases_auth.CASES
        + cases_dashboard.CASES
        + cases_live.CASES
        + cases_workspace.CASES
        + cases_assistant.CASES
        + cases_api.CASES
    )


def derive_pre(case: Case) -> set[str]:
    """Fixture codes a case actually uses, found by scanning its steps and assertions."""
    text = f"{case.steps} {case.expect}"
    used: set[str] = set()
    used |= set(re.findall(r"\$U\.([A-Z]+)\.", text))
    used |= {f"M_{key}" for key in re.findall(r"\$M\.M_([A-Z]+)\.", text)}
    used |= set(re.findall(r"\$SH\.(SH_[A-Z_]+)", text))
    used |= set(re.findall(r"\$F\.(A_[A-Z]+)", text))
    used |= {name for name in re.findall(r"(?:^|[;\s])as ([A-Za-z]+)(?:#\d)?", text) if name in USERS}
    used |= {name for name in re.findall(r"api(?:up)?@([A-Za-z]+)", text) if name in USERS}
    if "$PROJ" in text:
        used.add("PROJ")
    if "$NEW" in text:
        used.add("NEW")
    return {code for code in used if code in USERS | MEETINGS | SHARES | FILES | {"PROJ", "NEW"}}


def normalise_pre(case: Case) -> str:
    """Union of the declared and derived fixtures, sorted for stable output."""
    declared = {code.strip() for code in case.pre.split(",") if code.strip()}
    return ",".join(sorted(declared | derive_pre(case)))


def load_corpus() -> str:
    """Concatenate UI and server strings the labels are checked against."""
    chunks: list[str] = []
    for root, patterns in (
        (REPO / "frontend" / "src", ("*.ts", "*.tsx")),
        (REPO / "ai-service" / "app", ("*.py",)),
        (REPO / "backend-api" / "app", ("*.py",)),
    ):
        for pattern in patterns:
            for path in root.rglob(pattern):
                chunks.append(path.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(chunks)


def requirement_ids() -> set[str]:
    """Requirement and use case ids defined in the SRS and the use case document."""
    pattern = re.compile(r"\b(?:N?FR|NFR)-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d+\b|\bBR-\d+\b|\bUC-\d+[a-c]?\b|\bUC-S\d+\b")
    ids: set[str] = set()
    for name in ("srs.md", "use-cases.md"):
        ids |= set(pattern.findall((REPO / "docs" / "01-requirements" / name).read_text(encoding="utf-8")))
    return ids


def lint(cases: list[Case]) -> tuple[list[str], list[str]]:
    """Check structure, references and UI labels.

    Args:
        cases: Cases to check.

    Returns:
        ``(errors, warnings)``; errors make ``--check`` fail.
    """
    errors: list[str] = []
    warnings: list[str] = []
    corpus = load_corpus()
    known_ids = requirement_ids()
    seen: set[str] = set()
    for case in cases:
        if case.id in seen:
            errors.append(f"{case.id}: duplicate id")
        seen.add(case.id)
        if case.pri not in PRI or case.tech not in TECH or case.env not in ENVS:
            errors.append(f"{case.id}: bad pri/tech/env {case.pri}/{case.tech}/{case.env}")
        if not (case.req and case.steps and case.expect and case.title):
            errors.append(f"{case.id}: empty required field")
        for requirement in filter(None, case.req.split(";")):
            if requirement not in known_ids:
                errors.append(f"{case.id}: unknown requirement {requirement}")
        both = f"{case.steps} {case.expect}"
        typed = {value.strip().strip('"') for value in FILL_VALUE.findall(both)}
        typed |= set(JSON_VALUE.findall(both))
        for verb, label in UI_VERB.findall(f"{case.steps} {case.expect}"):
            if "$" in label or "{" in label or label in SPECIAL_TARGETS or label in COMPUTED_LABELS:
                continue
            if label in typed or label.startswith("/") or label in corpus:
                continue
            warnings.append(f'{case.id}: label not found in source: {verb} "{label}"')
        declared = {code.strip() for code in case.pre.split(",") if code.strip()}
        for code in declared:
            if code not in USERS | MEETINGS | SHARES | FILES | {"PROJ", "NEW"}:
                errors.append(f"{case.id}: unknown fixture code {code}")
        if re.search(r"\bsee\s+\$", case.expect):
            warnings.append(f"{case.id}: unquoted variable after see")
    return errors, warnings


def write_csv(cases: list[Case]) -> None:
    """Write the LLM payload."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(HEADER)
        for case in cases:
            writer.writerow(
                [case.id, case.grp, case.req, case.title, normalise_pre(case), case.steps, case.expect,
                 case.pri, case.tech, case.env, case.note]
            )


def write_run_files(cases: list[Case]) -> None:
    """Write the lean per-group files the runner loads one at a time.

    Columns the runner does not need (requirements, priority, technique, fixtures) are dropped so a
    group costs a few thousand tokens instead of the whole suite.
    """
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    for stale in RUN_DIR.glob("*.csv"):
        stale.unlink()
    groups: dict[str, list[Case]] = defaultdict(list)
    for case in cases:
        groups[case.grp].append(case)
    for group, items in groups.items():
        with (RUN_DIR / f"{group}.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(RUN_HEADER)
            for case in items:
                writer.writerow([case.id, case.title, case.steps, case.expect, case.env, case.note])


def out_reason(requirement: str) -> str | None:
    """Reason a requirement is intentionally not covered by this suite, if any."""
    if requirement in OUT_REASONS:
        return OUT_REASONS[requirement]
    for prefix, reason in OUT_PREFIX.items():
        if requirement.startswith(prefix):
            return reason
    return None


def write_coverage(cases: list[Case]) -> tuple[int, int, int]:
    """Write the traceability and statistics document.

    Args:
        cases: All cases.

    Returns:
        ``(requirements, covered, out_of_scope)`` counts.
    """
    srs = (REPO / "docs" / "01-requirements" / "srs.md").read_text(encoding="utf-8")
    pattern = re.compile(r"\b(?:FR|NFR)-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d+\b")
    requirements = sorted(set(pattern.findall(srs)), key=lambda value: (value.startswith("NFR"), value))
    by_req: dict[str, list[str]] = defaultdict(list)
    for case in cases:
        for requirement in filter(None, case.req.split(";")):
            by_req[requirement].append(case.id)

    covered = [r for r in requirements if by_req.get(r)]
    out = [r for r in requirements if not by_req.get(r) and out_reason(r)]
    missing = [r for r in requirements if not by_req.get(r) and not out_reason(r)]

    lines = [
        "# Độ phủ bộ autotest UI",
        "",
        "Sinh tự động bởi `python3 -m scripts.ui_autotest.build`; không sửa tay.",
        "",
        "## 1. Tóm tắt",
        "",
        f"- Yêu cầu trong SRS: {len(requirements)} (FR, FR-UI, NFR).",
        f"- Có ít nhất một test case: {len(covered)}.",
        f"- Ngoài phạm vi bộ UI, có lý do: {len(out)} (mục 4).",
        f"- Chưa phủ và chưa có lý do: {len(missing)}" + (f" ({', '.join(missing)})." if missing else "."),
        f"- Tổng số test case: {len(cases)}.",
        "",
        "| Nhóm | Số ca | Ưu tiên H | Ưu tiên M | Ưu tiên L |",
        "|---|---|---|---|---|",
    ]
    groups: dict[str, list[Case]] = defaultdict(list)
    for case in cases:
        groups[case.grp].append(case)
    for group, items in groups.items():
        pri = Counter(item.pri for item in items)
        lines.append(f"| {group} | {len(items)} | {pri['H']} | {pri['M']} | {pri['L']} |")
    env = Counter(case.env for case in cases)
    tech = Counter(case.tech for case in cases)
    known = [case.id for case in cases if "KD:" in case.note]
    lines += [
        "",
        f"Môi trường: {', '.join(f'{k}={v}' for k, v in sorted(env.items()))}.",
        f"Kỹ thuật thiết kế: {', '.join(f'{k}={v}' for k, v in sorted(tech.items()))}.",
        f"Ca gắn khiếm khuyết đã biết (`KD:`), kỳ vọng thất bại tới khi sửa: {len(known)} ({', '.join(known)}).",
        "",
        "## 2. Yêu cầu tới test case",
        "",
        "| Yêu cầu | Test case |",
        "|---|---|",
    ]
    for requirement in covered:
        lines.append(f"| {requirement} | {', '.join(by_req[requirement])} |")
    lines += ["", "## 3. Test case tới yêu cầu", "", "| Test case | Yêu cầu |", "|---|---|"]
    for case in cases:
        lines.append(f"| {case.id} | {case.req.replace(';', ', ')} |")
    lines += ["", "## 4. Yêu cầu ngoài phạm vi bộ UI", "", "| Yêu cầu | Lý do |", "|---|---|"]
    for requirement in out:
        lines.append(f"| {requirement} | {out_reason(requirement)} |")
    COVERAGE_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(requirements), len(covered), len(out)


def token_report() -> str:
    """Approximate token size of the files sent to the runner."""
    try:
        import tiktoken

        encoder = tiktoken.get_encoding("cl100k_base")
        count = lambda text: len(encoder.encode(text))
        unit = "tokens (cl100k_base)"
    except ImportError:
        count = lambda text: len(text) // 3
        unit = "tokens (estimate chars/3)"
    parts = []
    run_files = sorted(RUN_DIR.glob("*.csv"))
    if run_files:
        sizes = [count(path.read_text(encoding="utf-8")) for path in run_files]
        parts.append(f"run/*.csv: total {sum(sizes)} {unit}, largest group {max(sizes)}")
    for path in (CSV_PATH, OUT_DIR / "ui-autotest-runbook.md"):
        if path.exists():
            text = path.read_text(encoding="utf-8")
            parts.append(f"{path.name}: {count(text)} {unit}, {len(text.encode('utf-8'))} bytes")
    return "; ".join(parts)


def main() -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="lint only")
    args = parser.parse_args()

    cases = all_cases()
    errors, warnings = lint(cases)
    for line in errors:
        print(f"ERROR   {line}")
    for line in warnings:
        print(f"WARNING {line}")
    if args.check:
        return 1 if errors else 0
    if errors:
        return 1
    write_csv(cases)
    write_run_files(cases)
    total, covered, out = write_coverage(cases)
    print(f"cases={len(cases)} requirements={total} covered={covered} out_of_scope={out} warnings={len(warnings)}")
    print(token_report())
    return 0


if __name__ == "__main__":
    sys.exit(main())
