"""Run the agent evaluation suite against a running stack and write the JSONL results and the xlsx report.

Usage:
    python scripts/agent_eval/run_eval.py --round r1 --env /tmp/mva_impl/env.development
    python scripts/agent_eval/run_eval.py --round r1 --smoke            # one scenario per group, one trial
    python scripts/agent_eval/run_eval.py --round r2 --previous docs/05-testing/reports/agent-eval-r1.jsonl
    python scripts/agent_eval/run_eval.py --round r1 --report-only

The stack must already be running (``scripts/dev-local.sh up``). The env file is the one the stack was
started with; it supplies the database URL for seeding and the provider keys for the judge. Secrets are
never printed.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "ai-service"))

from evals.envfile import stack_env
from evals.report import build_report, read_jsonl
from evals.scenarios import all_scenarios

REPORT_DIR = REPO / "docs" / "05-testing" / "reports"
SMOKE_PER_GROUP = 1


def parse_args(argv: list[str]) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv: Arguments without the program name.

    Returns:
        The parsed namespace.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--round", default="r1", help="label of the run, used in file names")
    parser.add_argument("--env", type=Path, default=Path("/tmp/mva_impl/env.development"))
    parser.add_argument("--base-url", default="http://localhost:8200")
    parser.add_argument("--ids", help="comma-separated scenario ids")
    parser.add_argument("--groups", help="comma-separated groups, for example QA,ED")
    parser.add_argument("--smoke", action="store_true", help="one scenario per group, one trial, no variants")
    parser.add_argument("--limit", type=int, help="run only the first N selected scenarios")
    parser.add_argument("--trials", type=int, help="override the number of trials of every scenario")
    parser.add_argument("--no-variants", action="store_true", help="skip style variants")
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--workers", type=int, default=2, help="seed worker subprocesses")
    parser.add_argument("--resume", action="store_true", help="skip trials already in the results file")
    parser.add_argument("--previous", type=Path, help="results file of the earlier round, for the comparison sheet")
    parser.add_argument("--report-only", action="store_true", help="rebuild the xlsx from the results file")
    parser.add_argument("--out", type=Path, default=REPORT_DIR)
    return parser.parse_args(argv)


def select(args: argparse.Namespace) -> list[Any]:
    """Scenarios chosen by the filters."""
    scenarios = all_scenarios()
    if args.ids:
        wanted = {i.strip() for i in args.ids.split(",")}
        scenarios = [s for s in scenarios if s.id in wanted]
    if args.groups:
        groups = {g.strip() for g in args.groups.split(",")}
        scenarios = [s for s in scenarios if s.group in groups]
    if args.smoke:
        seen: dict[str, int] = {}
        picked = []
        for scenario in scenarios:
            if seen.get(scenario.group, 0) < SMOKE_PER_GROUP:
                picked.append(scenario)
                seen[scenario.group] = seen.get(scenario.group, 0) + 1
        scenarios = picked
    return scenarios[: args.limit] if args.limit else scenarios


def build_jobs(scenarios: list[Any], args: argparse.Namespace, done: set[tuple[str, int]]) -> list[tuple[Any, int, int | None]]:
    """Expand scenarios into ``(scenario, trial, variant)`` jobs, skipping the ones already done."""
    jobs: list[tuple[Any, int, int | None]] = []
    for scenario in scenarios:
        trials = 1 if args.smoke else (args.trials or scenario.trials)
        jobs += [(scenario, t, None) for t in range(1, trials + 1) if (scenario.id, t) not in done]
        if not (args.smoke or args.no_variants):
            jobs += [
                (scenario, 1, v) for v in range(1, len(scenario.variants) + 1) if (f"{scenario.id}.v{v}", 1) not in done
            ]
    return jobs


def git_state() -> str:
    """Short commit hash, marked when the working tree has uncommitted changes."""
    try:
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
        return f"{head}{' (có thay đổi chưa commit)' if dirty else ''}"
    except (subprocess.SubprocessError, OSError):
        return "unknown"


def preflight(base_url: str) -> None:
    """Fail early when the stack or the fixtures are missing.

    Raises:
        SystemExit: With a message naming what is missing.
    """
    from evals.fixtures import fixtures_root

    missing = [n for n in ("golden", "typo", "offrec", "pii", "inject", "long", "roles") if not (fixtures_root() / f"{n}.json").exists()]
    if missing:
        raise SystemExit(f"fixtures missing in {fixtures_root()}: {missing}. Run scripts/agent_eval/build_fixtures.py first.")
    try:
        ready = httpx.get(f"{base_url}/health/ready", timeout=10)
    except httpx.HTTPError as exc:
        raise SystemExit(f"backend not reachable at {base_url}: {type(exc).__name__}") from exc
    if ready.status_code != 200:
        raise SystemExit(f"backend at {base_url} is not ready: HTTP {ready.status_code}")


async def execute(args: argparse.Namespace, scenarios: list[Any], results_path: Path) -> None:
    """Run the jobs and append each finished trial to the results file."""
    from evals.llm import LlmJudge, SimulatedUser
    from evals.runner import Runner, SeedWorker, log

    env = stack_env(args.env)
    worker_env = {k: v for k, v in env.items() if k != "PYTHONPATH"}
    worker_env["EVAL_SEED_STDERR"] = str(Path(tempfile.gettempdir()) / "mva-seed-worker.log")
    backend_dir = REPO / "backend-api"
    workers = [SeedWorker(backend_dir, sys.executable, worker_env) for _ in range(args.workers)]
    runner = Runner(args.base_url, workers, LlmJudge(), SimulatedUser())
    done: set[tuple[str, int]] = set()
    if args.resume and results_path.exists():
        done = {(r["case_id"], r["trial"]) for r in read_jsonl(results_path) if not r.get("error")}
    jobs = build_jobs(scenarios, args, done)
    total = len(jobs)
    log(f"{len(scenarios)} scenarios, {total} trials, concurrency {args.concurrency}")
    await runner.prepare()
    counter = {"n": 0}
    started = datetime.now()

    def on_result(result: Any) -> None:
        counter["n"] += 1
        with results_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(result.to_record(), ensure_ascii=False) + "\n")
        verdict = "PASS" if result.passed else "FAIL"
        failed = next((g for g in result.grades if not g.passed), None)
        extra = f" | {failed.kind}: {failed.detail[:90]}" if failed else (f" | {result.error[:90]}" if result.error else "")
        elapsed = (datetime.now() - started).total_seconds()
        log(f"[{counter['n']}/{total} {elapsed:.0f}s] {result.case_id} t{result.trial} {verdict} {result.seconds:.0f}s{extra}")

    try:
        await runner.run(jobs, args.concurrency, on_result)
    finally:
        await runner.close()


def main(argv: list[str]) -> int:
    """Entry point.

    Args:
        argv: Command-line arguments without the program name.

    Returns:
        Process exit code: 0 when the run finished (pass or fail is in the report), 2 on setup errors.
    """
    args = parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    results_path = args.out / f"agent-eval-{args.round}.jsonl"
    xlsx_path = args.out / f"agent-eval-{args.round}-{datetime.now():%Y-%m-%d}.xlsx"
    scenarios = select(args)
    if not scenarios:
        print("no scenario selected", file=sys.stderr)
        return 2
    if args.env.exists():
        os.environ.update(stack_env(args.env))
    if not args.report_only:
        preflight(args.base_url)
        if results_path.exists() and not args.resume:
            results_path.rename(results_path.with_suffix(f".{datetime.now():%H%M%S}.bak"))
        asyncio.run(execute(args, scenarios, results_path))
    records = read_jsonl(results_path)
    meta: dict[str, Any] = {"round": args.round, "audio": Path(os.environ.get("MVA_TEST_AUDIO", "")).name, "git": git_state()}
    from evals.llm import settings_snapshot

    snap = settings_snapshot()
    meta |= {"agent_model": snap["agent_model"], "judge_model": snap["judge_and_simulator_model"]}
    previous = read_jsonl(args.previous) if args.previous else None
    summary = build_report(records, all_scenarios(), meta, xlsx_path, previous)
    print(f"report: {xlsx_path}")
    print(
        f"scenarios {summary['scenarios']}  trials {summary['trials']}  pass {summary['trials_passed']} "
        f"({summary['trials_passed'] / max(1, summary['trials']):.1%})  harness failures {summary['harness_failures']}  "
        f"critical {summary['critical_pass_all']}/{summary['critical_total']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
