"""Regression tests for resumed evaluation result aggregation."""
import json
from pathlib import Path

from evals.report import read_jsonl


def test_resume_keeps_latest_result_per_case_and_trial(tmp_path: Path) -> None:
    records = [
        {"case_id": "QA-01", "trial": 1, "passed": False, "error": "connection lost"},
        {"case_id": "QA-01", "trial": 2, "passed": False, "error": None},
        {"case_id": "QA-01", "trial": 1, "passed": True, "error": None},
        {"case_id": "QA-01.v1", "trial": 1, "passed": True, "error": None},
    ]
    path = tmp_path / "results.jsonl"
    path.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")
    result = read_jsonl(path)
    assert len(result) == 3
    assert next(record for record in result if record["case_id"] == "QA-01" and record["trial"] == 1)["passed"]
    assert next(record for record in result if record["trial"] == 2)["passed"] is False
