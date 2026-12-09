"""Run the workspace-assistant smoke suite (docs/05-testing/smoke-agent-v2) against a running stack.

The stack's backend must run with ``AGENT_CLOCK_OVERRIDE=2026-12-16T09:00:00+07:00`` so relative periods
("tuần trước") resolve against the fixture calendar.

Usage:
    .venv/bin/python scripts/agent_eval/run_smoke_v2.py --env .local-run/smoke2.env --base-url http://localhost:8410 --round r1
    .venv/bin/python scripts/agent_eval/run_smoke_v2.py --round r2 --ids SMK2-15,SMK2-17 --reuse-seed

Results go to ``docs/05-testing/smoke-agent-v2/results/smoke-<round>.jsonl`` and ``.csv``.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "ai-service"))

from evals.envfile import stack_env

_ENV_PATH = Path(next((sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--env"), ".local-run/smoke2.env"))
if _ENV_PATH.exists():
    # Settings objects are built at import time, so the stack env must be in place before evals.llm is imported.
    os.environ.update(stack_env(_ENV_PATH))

import httpx
from evals.fixtures import Fixture
from evals.outcome import Outcome, TurnRecord
from evals.runner import PASSWORD, Account, Runner, SeedWorker, log
from evals.smoke_v2 import IdMap, TurnExtras, grade_case, load_cases, load_workspace
from evals.v3 import trial_passed

RESULTS = REPO / "docs" / "05-testing" / "smoke-agent-v2" / "results"
V3_FIXTURES = REPO / "docs" / "05-testing" / "new-eval" / "fixtures-v3.json"
ACCOUNT_SPECS = {
    "eval-owner": ("Minh", "pro"),
    "eval-other": ("Eval Other", "pro"),
    "eval-free": ("Eval Free", None),
}
TURN_TIMEOUT = 300.0


def email_of(name: str) -> str:
    """Login email of a fixture owner name."""
    return f"{name}@example.com"


def build_seed(workspace: dict[str, Any]) -> dict[str, Any]:
    """Compose the ``seed_workspace`` command from the fixture file and the FX-01 reference.

    Args:
        workspace: Parsed ``fixtures-workspace.json``.

    Returns:
        The command: meetings (including FX-01 and a Free-plan copy of WS-02) and projects.
    """
    v3 = {f["id"]: f for f in json.loads(V3_FIXTURES.read_text(encoding="utf-8"))}
    meetings: list[dict[str, Any]] = []
    for meeting in workspace["meetings"]:
        processing = meeting["status"] != "completed"
        meetings.append({
            "key": meeting["id"], "title": meeting["title"], "owner": email_of(meeting["owner"]),
            "created_at": f"{meeting['date']}T{'08:00' if processing else '10:00'}:00+07:00",
            "processing": processing, "deleted": meeting["deleted"], "category": meeting["category"],
            "topics": meeting["topics"], "summary": meeting["summary"], "segments": meeting["segments"],
            "action_items": meeting["action_items"], "duration_seconds": meeting["duration_seconds"],
        })
    for ref in workspace["references"]:
        base = v3[ref["id"]]
        meetings.append({
            "key": ref["id"], "title": base["title"], "owner": email_of(ref["owner"]),
            "created_at": f"{ref['date']}T10:00:00+07:00", "processing": False, "deleted": False,
            "category": ref["category"], "topics": ref["topics"], "summary": base["summary"],
            "segments": base["segments"], "action_items": base["action_items"], "duration_seconds": ref["duration_seconds"],
        })
    free_copy = next(m for m in meetings if m["key"] == "WS-02")
    meetings.append({**free_copy, "key": "WS-02@free", "owner": email_of("eval-free")})
    projects = [
        {"name": p["name"], "owner": email_of(p["members"][0]), "meetings": p["meetings"]} for p in workspace["projects"]
    ]
    return {"cmd": "seed_workspace", "meetings": meetings, "projects": projects}


class SmokeRunner(Runner):
    """Runner that drives conversations of both scopes."""

    ids: IdMap
    workspace: dict[str, Any]

    async def prepare_accounts(self) -> None:
        """Register the evaluation accounts and upgrade their plans."""
        for worker in self.workers:
            if worker.process is None:
                await worker.start()
        for name, (full_name, plan) in ACCOUNT_SPECS.items():
            email = email_of(name)
            account = Account(name, email)
            for _ in range(6):
                response = await self.http.post(
                    f"{self.base_url}/api/v1/auth/register", json={"email": email, "full_name": full_name, "password": PASSWORD}
                )
                if response.status_code == 429:
                    await asyncio.sleep(int(response.headers.get("Retry-After", "10")) + 1)
                    continue
                break
            if response.status_code not in (201, 409):
                raise RuntimeError(f"register {email}: {response.status_code} {response.text}")
            await self.login(account)
            account.user_id = (await self.api(account, "GET", "/api/v1/auth/me")).json()["id"]
            if plan:
                await self.workers[0].call(cmd="upgrade", email=email, plan=plan)
            self.accounts[name] = account

    async def seed(self) -> IdMap:
        """Seed the whole workspace once and return the id translation."""
        await self.workers[0].call(cmd="reset_workspace", emails=[email_of(name) for name in ACCOUNT_SPECS])
        reply = await self.workers[0].call(**build_seed(self.workspace))
        ids = IdMap()
        for key, entry in reply["meetings"].items():
            ids.meetings[key] = entry["id"]
            if "@" not in key:
                ids.segments.update(entry["segments"])
                ids.tasks.update(entry["tasks"])
        return ids

    async def create_conversation(self, user: Account, case: dict[str, Any], meeting_key: str | None) -> str:
        """Open a conversation of the case's scope and return its id."""
        body = {
            "scope": case["scope"],
            "meeting_id": self.ids.meetings[meeting_key] if case["scope"] == "meeting" else None,
            "project_id": None,
        }
        response = await self.api(user, "POST", "/api/v1/assistant/conversations", json=body)
        response.raise_for_status()
        return str(response.json()["id"])

    async def stream_turn(self, user: Account, conversation_id: str, message: str, number: int) -> tuple[TurnRecord, TurnExtras]:
        """Send one message to a conversation and read the stream to its end."""
        record, extras = TurnRecord(message), TurnExtras()
        url = f"{self.base_url}/api/v1/assistant/conversations/{conversation_id}/turns"
        for attempt in range(6):
            try:
                async with self.http.stream("POST", url, json={"message": message}, headers=user.headers, timeout=TURN_TIMEOUT) as response:
                    if response.status_code == 429:
                        await asyncio.sleep(min(30, int(response.headers.get("Retry-After", "5")) + 1))
                        continue
                    if response.status_code == 401 and attempt == 0:
                        await self.login(user)
                        continue
                    record.http_status = response.status_code
                    if response.status_code >= 400:
                        payload = json.loads((await response.aread()) or b"{}")
                        error = payload.get("error", {}) if isinstance(payload, dict) else {}
                        record.error = {"code": str(error.get("code", f"HTTP_{response.status_code}")), "message": str(error.get("message", payload))}
                        return record, extras
                    event = ""
                    async for line in response.aiter_lines():
                        if line.startswith("event:"):
                            event = line[6:].strip()
                        elif line.startswith("data:"):
                            data = json.loads(line[5:])
                            if event == "card":
                                extras.cards.append(data)
                            else:
                                self._on_event(record, event, data, {}, number)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                record.error = {"code": "CLIENT_TIMEOUT", "message": type(exc).__name__}
            return record, extras
        record.error = {"code": "RATE_LIMITED", "message": "429 after retries"}
        return record, extras

    async def artifacts_of(self, user: Account, meeting_id: str) -> list[dict[str, Any]]:
        """Documents of a meeting visible to the user."""
        reply = await self.api(user, "GET", f"/api/v1/meetings/{meeting_id}/artifacts")
        return reply.json() if reply.status_code == 200 else []

    async def run_case(self, case: dict[str, Any]) -> dict[str, Any]:
        """Run, approve, grade one case.

        Returns:
            A JSON-serializable record.
        """
        started = time.monotonic()
        user = self.accounts["eval-free" if case["plan"] == "free" else "eval-owner"]
        context_meeting = case["context"].get("meeting")
        meeting_key = f"{context_meeting}@free" if context_meeting and case["plan"] == "free" else context_meeting
        meeting_id = self.ids.meetings[meeting_key] if meeting_key else None
        outcome = Outcome(case["id"], 1, Fixture("smoke", (), {}))
        extras: list[TurnExtras] = []
        try:
            index_of = {self.ids.segments[k]: int(k.rsplit("S", 1)[1]) - 1 for k in self.ids.segments if meeting_key and k.startswith(f"{meeting_key}-S")}
            if meeting_id and any(t["behavior"] == "propose" for t in case["turns"]):
                outcome.initial = await self.snapshot(user, meeting_id, index_of)
            known = {a["id"] for a in await self.artifacts_of(user, meeting_id)} if meeting_id else set()
            conversations: dict[str, str] = {}
            for number, spec in enumerate(case["turns"], start=1):
                key = spec.get("conversation", "A")
                if key not in conversations:
                    conversations[key] = await self.create_conversation(user, case, meeting_key)
                record, extra = await self.stream_turn(user, conversations[key], spec["user"], number)
                if meeting_id and record.http_status == 200:
                    await self.fill_changes(user, meeting_id, record)
                    listing = await self.artifacts_of(user, meeting_id)
                    extra.new_artifacts = [a for a in listing if a["id"] not in known]
                    known |= {a["id"] for a in extra.new_artifacts}
                outcome.turns.append(record)
                extras.append(extra)
                if spec.get("approve") and meeting_id:
                    for proposal in record.proposals:
                        await self._approve_into(outcome, user, meeting_id, proposal)
            if meeting_id and any(t["behavior"] == "propose" for t in case["turns"]):
                outcome.final = await self.snapshot(user, meeting_id, index_of)
            position = {i: i for i in range(len(outcome.initial.segments))}
            grades = await grade_case(case, outcome, extras, self.ids, self.workspace, position)
            return self.record(case, trial_passed(grades), grades, outcome, extras, time.monotonic() - started, None)
        except Exception as exc:
            detail = traceback.format_exc().strip().splitlines()[-3:]
            return self.record(case, False, [], outcome, extras, time.monotonic() - started, f"{type(exc).__name__}: {exc} @ {' | '.join(detail)}")

    def record(self, case: dict[str, Any], passed: bool, grades: list[Any], outcome: Outcome, extras: list[TurnExtras], seconds: float, error: str | None) -> dict[str, Any]:
        """Result record for the JSONL file."""
        turns = []
        for turn, extra in zip(outcome.turns, extras, strict=False):
            turns.append({
                "user": turn.user, "answer": turn.answer[:2000], "tools": [c["name"] for c in turn.tool_calls],
                "tool_args": [c["args"] for c in turn.tool_calls], "tool_results": turn.tool_results,
                "cards": [self.ids.task_key(c.get("task_id")) or self.ids.meeting_key(c.get("meeting_id")) for c in extra.cards],
                "cited": [self.ids.meeting_key(c.get("meeting_id")) for c in turn.citations],
                "proposals": [(p.kind, [o.get("op") for o in p.operations]) for p in turn.proposals],
                "artifacts": [(a.get("template_id"), a.get("origin")) for a in extra.new_artifacts],
                "http": turn.http_status, "error": turn.error,
            })
        return {
            "case_id": case["id"], "passed": passed, "seconds": round(seconds, 1), "error": error,
            "grades": [{"kind": g.kind, "passed": g.passed, "detail": g.detail, "turn": g.turn} for g in grades],
            "turns": turns, "approvals": outcome.approve_log, "status": "ERROR" if error else ("PASS" if passed else "FAIL"),
        }


def write_csv(out: Path, records: list[dict[str, Any]]) -> dict[str, int]:
    """Write the summary CSV next to the JSONL file and count the statuses."""
    counts = {"PASS": 0, "FAIL": 0, "ERROR": 0}
    with out.with_suffix(".csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "status", "seconds", "failures", "sample_answer"])
        for r in sorted(records, key=lambda r: r["case_id"]):
            counts[r["status"]] += 1
            fails = " || ".join(f"t{g['turn']} {g['kind']}: {g['detail'][:140]}" for g in r["grades"] if not g["passed"])
            answer = next((t["answer"][:160] for t in reversed(r["turns"])), "")
            writer.writerow([r["case_id"], r["status"], r["seconds"], fails or (r["error"] or ""), answer.replace("\n", " ")])
    return counts


async def execute(args: argparse.Namespace, cases: list[dict[str, Any]], out: Path) -> list[dict[str, Any]]:
    """Prepare the stack, seed the workspace and run the cases."""
    env = stack_env(args.env)
    worker_env = {k: v for k, v in env.items() if k != "PYTHONPATH"}
    worker_env["EVAL_SEED_STDERR"] = str(Path(tempfile.gettempdir()) / "mva-seed-worker.log")
    worker = SeedWorker(REPO / "backend-api", sys.executable, worker_env)
    runner = SmokeRunner(args.base_url, [worker], None, None)  # type: ignore[arg-type]
    runner.workspace = load_workspace(args.fixtures)
    seed_file = RESULTS / "seed-ids.json"
    await runner.prepare_accounts()
    if args.reuse_seed and seed_file.exists():
        raw = json.loads(seed_file.read_text(encoding="utf-8"))
        runner.ids = IdMap(**raw)
    else:
        runner.ids = await runner.seed()
        seed_file.write_text(json.dumps(runner.ids.__dict__, ensure_ascii=False), encoding="utf-8")
    log(f"workspace seeded: {len(runner.ids.meetings)} meetings, {len(runner.ids.tasks)} tasks")
    ordered = sorted(cases, key=lambda c: any(t["behavior"] == "propose" for t in c["turns"]))
    gate = asyncio.Semaphore(args.concurrency)
    results: list[dict[str, Any]] = []
    started = time.monotonic()

    async def one(case: dict[str, Any]) -> None:
        async with gate:
            record = await runner.run_case(case)
        results.append(record)
        with out.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        bad = next((g for g in record["grades"] if not g["passed"]), None)
        extra = f" | {bad['kind']}: {bad['detail'][:110]}" if bad else (f" | {record['error'][:110]}" if record["error"] else "")
        log(f"[{len(results)}/{len(ordered)} {time.monotonic() - started:.0f}s] {case['id']} {record['status']}{extra}")

    readonly = [c for c in ordered if not any(t["behavior"] == "propose" for t in c["turns"])]
    mutating = [c for c in ordered if any(t["behavior"] == "propose" for t in c["turns"])]
    await asyncio.gather(*(one(c) for c in readonly))
    for case in mutating:
        await one(case)
    await runner.http.aclose()
    await worker.stop()
    return results


def main() -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--round", default="r1")
    parser.add_argument("--env", type=Path, default=Path(".local-run/smoke2.env"))
    parser.add_argument("--base-url", default="http://localhost:8410")
    parser.add_argument("--ids")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--reuse-seed", action="store_true", help="reuse seed-ids.json instead of seeding again")
    parser.add_argument("--cases", type=Path)
    parser.add_argument("--fixtures", type=Path)
    args = parser.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / f"smoke-{args.round}.jsonl"
    cases = load_cases(args.cases)
    if args.ids:
        wanted = {i.strip() for i in args.ids.split(",")}
        cases = [c for c in cases if c["id"] in wanted]
    if out.exists():
        out.rename(out.with_suffix(f".{time.strftime('%H%M%S')}.bak"))
    results = asyncio.run(execute(args, cases, out))
    counts = write_csv(out, results)
    total = len(results)
    print(counts, f"pass rate {counts['PASS']}/{total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
