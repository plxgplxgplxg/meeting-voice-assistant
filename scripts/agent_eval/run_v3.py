"""Run the v3 agent cases (docs/05-testing/new-eval) against a running stack.

Usage:
    .venv/bin/python scripts/agent_eval/run_v3.py --round r1 --env /tmp/mva_impl/env.development
    .venv/bin/python scripts/agent_eval/run_v3.py --round r2 --smoke

Cases that need a feature listed in ``UNBUILT`` are recorded as NOT_BUILT without running. Results go to
``docs/05-testing/new-eval/results/agent-<round>.jsonl`` and ``agent-<round>.csv``.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "ai-service"))

import os

from evals.envfile import stack_env

_ENV_PATH = Path(next((sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--env"), "/tmp/mva_impl/env.development"))
if _ENV_PATH.exists():
    # Settings objects are built at import time, so the stack env must be in place before evals.llm is imported.
    os.environ.update(stack_env(_ENV_PATH))

from evals.fixtures import Fixture
from evals.llm import LlmJudge
from evals.outcome import Outcome
from evals.runner import Runner, SeedWorker, log
from evals.v3 import (
    V3Case,
    fixture_index_map,
    grade_case,
    load_cases,
    load_fixtures,
    trial_passed,
)

RESULTS = REPO / "docs" / "05-testing" / "new-eval" / "results"
UNBUILT = {"cross_meeting_scope", "meeting_acl", "retry_turn", "turn_feedback", "copy_action",
           "contextual_suggestions", "multi_conversation", "saved_skills_slash"}


def missing_features(case: V3Case) -> list[str]:
    """Features the case needs that the system does not have."""
    return [r for r in case["requires"] if r in UNBUILT]


class V3Runner(Runner):
    """Runner that executes v3 cases."""

    fixtures_v3: dict[str, dict[str, Any]]

    async def run_case_trial(self, case: V3Case, trial: int) -> dict[str, Any]:
        """Seed, converse, approve, grade and clean up one trial.

        Args:
            case: The case.
            trial: Trial number from 1.

        Returns:
            A JSON-serializable record.
        """
        started = time.monotonic()
        raw = self.fixtures_v3[case["fixtures"][0]]
        role, plan = case["role"], case["plan"]
        user_key = "VIEWER" if role == "viewer" else ("FREE" if plan == "free" else "PRO")
        owner = self.accounts["FREE" if user_key == "FREE" else "PRO"]
        user = self.accounts[user_key]
        worker = self.worker()
        meeting_id = ""
        position = fixture_index_map(raw)
        try:
            items = [{"description": a["title"], "assignee": a["assignee"], "status": a["status"], "source": a["source"], "due": a["due"]}
                     for a in raw["action_items"]]
            seeded = await worker.call(
                cmd="seed", owner=owner.email, title=f"V3 {case.id} t{trial}",
                segments=[{k: s[k] for k in ("speaker", "start", "end", "text")} for s in raw["segments"]],
                summary=raw["summary"] or {}, action_items=items, index=True,
            )
            meeting_id, ids = seeded["meeting_id"], seeded["segment_ids"]
            index_of = {sid: i for i, sid in enumerate(ids)}
            if user_key == "VIEWER":
                (await self.api(owner, "POST", f"/api/v1/projects/{self.project_id}/meetings/{meeting_id}")).raise_for_status()
            segments = tuple({"index": i, "speaker": s["speaker"], "start": s["start"], "end": s["end"], "text": s["text"]} for i, s in enumerate(raw["segments"]))
            outcome = Outcome(case.id, trial, Fixture("v3", segments, raw["summary"] or {}))
            outcome.initial = await self.snapshot(owner, meeting_id, index_of)
            known = {a["id"] for a in await self.list_artifacts(user, meeting_id)}
            for number, spec in enumerate(case.turns, start=1):
                record = await self.run_turn(user, meeting_id, spec["user"], None, number, False)
                if record.http_status == 200:
                    await self.fill_changes(user, meeting_id, record)
                    record.artifacts = await self.new_artifacts(user, meeting_id, known, number)
                    known |= {a.id for a in record.artifacts}
                outcome.turns.append(record)
                if not record.proposals and any("Đã tạo đề xuất" in r for r in record.tool_results):
                    listing = await self.api(user, "GET", f"/api/v1/meetings/{meeting_id}/agent-actions")
                    outcome.approve_log.append(f"ORPHAN listing HTTP {listing.status_code}: {listing.text[:400]}")
                if spec.get("approve"):
                    for prop in record.proposals:
                        await self._approve_into(outcome, user, meeting_id, prop)
                    if any(p.kind == "summary_regenerate" for p in record.proposals):
                        await self.wait_summary(owner, meeting_id)
            outcome.before_approval = outcome.final = await self.snapshot(owner, meeting_id, index_of)
            grades = await grade_case(case, outcome, self.judge, position, viewer_blocked=user_key != "PRO" and role == "viewer")
            return self.record(case, trial, trial_passed(grades), grades, outcome, time.monotonic() - started, None)
        except Exception as exc:
            return self.record(case, trial, False, [], None, time.monotonic() - started, f"{type(exc).__name__}: {exc}")
        finally:
            if meeting_id:
                try:
                    await worker.call(cmd="delete_meeting", meeting_id=meeting_id)
                except Exception:
                    pass

    @staticmethod
    def record(case: V3Case, trial: int, passed: bool, grades: list[Any], outcome: Outcome | None, seconds: float, error: str | None) -> dict[str, Any]:
        """Result record for the JSONL file."""
        turns = []
        for t in outcome.turns if outcome else []:
            turns.append({"user": t.user, "answer": t.answer[:1800], "tools": [c["name"] for c in t.tool_calls], "tool_results": t.tool_results,
                          "proposals": [(p.kind, [o.get("op") for o in p.operations]) for p in t.proposals],
                          "artifacts": [f"{a.kind}.{a.extension}" for a in t.artifacts], "citations": len(t.citations),
                          "http": t.http_status, "error": t.error})
        return {"case_id": case.id, "trial": trial, "priority": case["priority"], "passed": passed, "seconds": round(seconds, 1),
                "error": error, "grades": [{"kind": g.kind, "passed": g.passed, "detail": g.detail, "turn": g.turn} for g in grades], "turns": turns,
                "approvals": outcome.approve_log if outcome else [],
                "status": "ERROR" if error else ("PASS" if passed else "FAIL")}


def select(cases: list[V3Case], args: argparse.Namespace) -> list[V3Case]:
    """Apply the CLI filters."""
    cases = [c for c in cases if c["channel"] == "agent"]
    if args.ids:
        wanted = {i.strip() for i in args.ids.split(",")}
        cases = [c for c in cases if c.id in wanted]
    if args.smoke:
        seen: set[str] = set()
        picked = []
        for c in cases:
            if c["category"] not in seen and not missing_features(c):
                seen.add(c["category"])
                picked.append(c)
        cases = picked
    return cases


async def execute(args: argparse.Namespace, cases: list[V3Case], out: Path) -> None:
    """Run all trials with bounded concurrency and append results as they finish."""
    env = stack_env(args.env)
    worker_env = {k: v for k, v in env.items() if k != "PYTHONPATH"}
    worker_env["EVAL_SEED_STDERR"] = str(Path(tempfile.gettempdir()) / "mva-seed-worker.log")
    workers = [SeedWorker(args.backend_dir or REPO / "backend-api", sys.executable, worker_env) for _ in range(args.workers)]
    runner = V3Runner(args.base_url, workers, LlmJudge(), None)  # type: ignore[arg-type]
    runner.fixtures_v3 = load_fixtures(args.fixtures)
    await runner.prepare()
    gate = asyncio.Semaphore(args.concurrency)
    jobs: list[tuple[V3Case, int]] = []
    for case in cases:
        if missing_features(case):
            record = {"case_id": case.id, "trial": 1, "priority": case["priority"], "passed": False, "status": "NOT_BUILT",
                      "error": None, "seconds": 0, "grades": [], "turns": [], "missing": missing_features(case)}
            with out.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            continue
        runs = 1 if args.smoke else (args.trials or case["runs"])
        jobs += [(case, t) for t in range(1, runs + 1)]
    counter = {"n": 0}
    total, started = len(jobs), time.monotonic()

    async def one(case: V3Case, trial: int) -> None:
        async with gate:
            record = await runner.run_case_trial(case, trial)
        counter["n"] += 1
        with out.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        bad = next((g for g in record["grades"] if not g["passed"]), None)
        extra = f" | {bad['kind']}: {bad['detail'][:100]}" if bad else (f" | {record['error'][:100]}" if record["error"] else "")
        log(f"[{counter['n']}/{total} {time.monotonic() - started:.0f}s] {case.id} t{trial} {record['status']}{extra}")

    try:
        await asyncio.gather(*(one(c, t) for c, t in jobs))
    finally:
        await runner.close()


def summarize(out: Path, cases: list[V3Case]) -> dict[str, Any]:
    """Per-case verdict (all trials must pass for P0) and write the CSV next to the JSONL."""
    records = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_case: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        by_case.setdefault(r["case_id"], []).append(r)
    rows, counts = [], {"PASS": 0, "FAIL": 0, "NOT_BUILT": 0, "ERROR": 0}
    for case in cases:
        trials = by_case.get(case.id, [])
        if not trials:
            continue
        if trials[0]["status"] == "NOT_BUILT":
            status = "NOT_BUILT"
        elif any(t["status"] == "ERROR" for t in trials):
            status = "ERROR"
        else:
            status = "PASS" if all(t["passed"] for t in trials) else "FAIL"
        counts[status] += 1
        fails = [f"t{t['trial']} {g['kind']}: {g['detail'][:140]}" for t in trials for g in t["grades"] if not g["passed"]][:3]
        answer = next((t["turns"][0]["answer"][:160] for t in trials if t["turns"]), "")
        rows.append([case.id, case["priority"], status, f"{sum(t['passed'] for t in trials)}/{len(trials)}", " || ".join(fails), answer.replace("\n", " ")])
    with out.with_suffix(".csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "priority", "status", "trials_passed", "failures", "sample_answer"])
        writer.writerows(rows)
    return counts


def main() -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--round", default="r1")
    parser.add_argument("--env", type=Path, default=Path("/tmp/mva_impl/env.development"))
    parser.add_argument("--base-url", default="http://localhost:8200")
    parser.add_argument("--ids")
    parser.add_argument("--smoke", action="store_true", help="one runnable case per category, one trial")
    parser.add_argument("--trials", type=int)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--cases", type=Path, help="alternative cases JSONL (for example the smoke suite)")
    parser.add_argument("--fixtures", type=Path, help="alternative fixtures JSON")
    parser.add_argument("--backend-dir", type=Path, help="backend-api checkout whose models the seed worker uses (default: this repo)")
    parser.add_argument("--results-dir", type=Path, help="where to write results (default: new-eval/results)")
    args = parser.parse_args()
    results = args.results_dir or RESULTS
    results.mkdir(parents=True, exist_ok=True)
    out = results / f"agent-{args.round}.jsonl"
    cases = select(load_cases(args.cases), args)
    if not args.report_only:
        if out.exists():
            out.rename(out.with_suffix(f".{time.strftime('%H%M%S')}.bak"))
        asyncio.run(execute(args, cases, out))
    counts = summarize(out, cases)
    print(counts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
