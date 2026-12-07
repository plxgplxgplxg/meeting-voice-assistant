"""Runs scenarios against the real stack: backend API, ai-service agent, real LLM and embeddings."""

from __future__ import annotations

import asyncio
import io
import json
import os
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from evals.fixtures import Fixture, load_fixture
from evals.grading import Grade, Judge, grade_scenario, trial_passed
from evals.llm import SimulatedUser
from evals.model import Scenario, Turn
from evals.outcome import ArtifactRecord, Outcome, ProposalRecord, SegmentView, Snapshot, TurnRecord

APPROVE_SETTLE_SECONDS = 0.6  # the backend commits after it has answered the approve request
PASSWORD = "Eval-Pass-12345!"
ACCOUNTS = {
    "PRO": ("eval-pro@example.com", "pro"),
    "BUSINESS": ("eval-business@example.com", "business"),
    "FREE": ("eval-free@example.com", None),
    "OTHER": ("eval-other@example.com", None),
    "VIEWER": ("eval-viewer@example.com", "pro"),
    "EDITOR": ("eval-editor@example.com", "pro"),
}
OWNED_BY_RUNNER = {"VIEWER", "EDITOR", "OTHER"}
NO_ARTIFACT_USERS = {"FREE", "OTHER"}
STATE_CHECKS = frozenset({
    "text_is_golden", "unchanged_outside", "minimal_edits", "text_after", "speaker_of", "segment_count", "split_at",
    "redacted", "hidden_strings", "visible_strings", "summary_lacks", "renamed", "deleted", "action_items",
})
MASK = "[đã ẩn]"
TURN_TIMEOUT = 300.0
LONG_TURN_TIMEOUT = 900.0
SUMMARY_WAIT_SECONDS = 180


def visible(content: str, spans: list[list[int]] | None) -> str:
    """Replace redacted spans of a segment snapshot with the mask, as readers see it."""
    if not spans:
        return content
    merged: list[list[int]] = []
    for start, end in sorted((max(0, s[0]), min(len(content), s[1])) for s in spans if s[1] > s[0]):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    out, cursor = [], 0
    for start, end in merged:
        out += [content[cursor:start], MASK]
        cursor = end
    out.append(content[cursor:])
    return "".join(out).strip()


@dataclass
class Account:
    """A logged-in evaluation account."""

    key: str
    email: str
    token: str = ""
    refresh: str = ""
    user_id: str = ""

    @property
    def headers(self) -> dict[str, str]:
        """Authorization header."""
        return {"Authorization": f"Bearer {self.token}"}

SEED_ATTEMPTS = 3


class SeedWorker:
    """One ``eval_seed_worker.py`` subprocess speaking JSON lines."""

    def __init__(self, backend_dir: Path, python: str, env: dict[str, str]) -> None:
        """Remember how to start the worker.

        Args:
            backend_dir: The backend-api directory.
            python: Interpreter with the backend requirements.
            env: Environment of the stack (database URL, service tokens).
        """
        self.backend_dir, self.python, self.env = backend_dir, python, env
        self.process: asyncio.subprocess.Process | None = None
        self.lock = asyncio.Lock()
        self.stderr_path = Path(env.get("EVAL_SEED_STDERR", os.devnull))

    async def start(self) -> None:
        """Launch the subprocess."""
        with self.stderr_path.open("ab") as stderr:
            self.process = await asyncio.create_subprocess_exec(
                self.python, "-m", "scripts.eval_seed_worker", cwd=self.backend_dir, env=self.env,
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=stderr,
                limit=16 * 1024 * 1024,
            )

    async def call(self, **command: Any) -> dict[str, Any]:
        """Send one command and wait for the answer.

        Raises:
            RuntimeError: If the worker reports an error or died.
        """
        async with self.lock:
            for attempt in range(SEED_ATTEMPTS):
                if self.process is None or self.process.returncode is not None:
                    await self.start()
                assert self.process and self.process.stdin and self.process.stdout
                try:
                    self.process.stdin.write((json.dumps(command) + "\n").encode())
                    await self.process.stdin.drain()
                    line = await self.process.stdout.readline()
                    if line:
                        break
                    raise ConnectionResetError("seed worker exited")
                except OSError:
                    if self.process.returncode is None:
                        self.process.kill()
                    await self.process.wait()
                    self.process = None
                    if attempt == SEED_ATTEMPTS - 1:
                        raise RuntimeError("seed worker exited while executing command") from None
            else:
                raise RuntimeError("seed worker exited")
        reply = json.loads(line)
        if not reply.get("ok"):
            raise RuntimeError(reply.get("error", "seed worker failed"))
        return reply

    async def stop(self) -> None:
        """Close stdin and wait for the process."""
        if self.process and self.process.stdin:
            self.process.stdin.close()
            await self.process.wait()


@dataclass
class TrialResult:
    """Graded outcome of one trial, ready for the report.

    Attributes:
        scenario_id: Scenario id.
        trial: Trial number from 1.
        passed: Whether every check passed.
        grades: One grade per check.
        outcome: What the trial produced; None when the trial crashed.
        seconds: Wall-clock duration.
        error: Harness-level failure (not an agent failure).
        variant: 1-based variant number when this trial ran a style variant, else None.
    """

    scenario_id: str
    trial: int
    passed: bool
    grades: list[Grade]
    outcome: Outcome | None
    seconds: float
    error: str | None = None
    variant: int | None = None

    @property
    def case_id(self) -> str:
        """Scenario id, with ``.vN`` appended for style variants."""
        return self.scenario_id if self.variant is None else f"{self.scenario_id}.v{self.variant}"

    def to_record(self) -> dict[str, Any]:
        """JSON-serializable record used for the results file and the report."""
        turns = []
        for record in self.outcome.turns if self.outcome else []:
            turns.append({
                "user": record.user,
                "answer": record.answer[:1500],
                "tools": [c["name"] for c in record.tool_calls],
                "proposals": [p.kind for p in record.proposals],
                "artifacts": [f"{a.kind}.{a.extension}" for a in record.artifacts],
                "citations": len(record.citations),
                "error": record.error,
                "http_status": record.http_status,
            })
        return {
            "case_id": self.case_id,
            "scenario_id": self.scenario_id,
            "variant": self.variant,
            "trial": self.trial,
            "passed": self.passed,
            "seconds": round(self.seconds, 1),
            "error": self.error,
            "grades": [{"kind": g.kind, "passed": g.passed, "detail": g.detail[:600], "turn": g.turn} for g in self.grades],
            "turns": turns,
            "approve_errors": self.outcome.approve_errors if self.outcome else [],
        }


@dataclass
class Runner:
    """Executes scenarios with bounded concurrency.

    Attributes:
        base_url: Backend origin.
        workers: Seed workers; each trial uses one.
        judge: LLM judge.
        sim: Simulated user.
        accounts: Logged-in accounts by key.
        project_id: Project shared with VIEWER and EDITOR.
    """

    base_url: str
    workers: list[SeedWorker]
    judge: Judge
    sim: SimulatedUser
    http: httpx.AsyncClient = field(default_factory=lambda: httpx.AsyncClient(timeout=60))
    accounts: dict[str, Account] = field(default_factory=dict)
    project_id: str = ""
    _fixtures: dict[str, Fixture] = field(default_factory=dict)
    _worker_cursor: int = 0

    def fixture(self, name: str) -> Fixture:
        """Load and cache a fixture."""
        if name not in self._fixtures:
            self._fixtures[name] = load_fixture(name)
        return self._fixtures[name]

    def worker(self) -> SeedWorker:
        """Next worker in round-robin order."""
        self._worker_cursor = (self._worker_cursor + 1) % len(self.workers)
        return self.workers[self._worker_cursor]

    async def api(self, account: Account | None, method: str, path: str, **kwargs: Any) -> httpx.Response:
        """Call the backend, retrying on 429 and refreshing an expired token once."""
        headers = {**(account.headers if account else {}), **kwargs.pop("headers", {})}
        for attempt in range(6):
            response = await self.http.request(method, f"{self.base_url}{path}", headers=headers, **kwargs)
            if response.status_code == 429:
                await asyncio.sleep(min(30, int(response.headers.get("Retry-After", "5")) + 1))
                continue
            if response.status_code == 401 and account and attempt == 0:
                await self.login(account)
                headers = {**headers, **account.headers}
                continue
            return response
        return response

    async def login(self, account: Account) -> None:
        """(Re)authenticate an account."""
        for _ in range(6):
            response = await self.http.post(
                f"{self.base_url}/api/v1/auth/login", json={"email": account.email, "password": PASSWORD}
            )
            if response.status_code == 429:
                await asyncio.sleep(int(response.headers.get("Retry-After", "10")) + 1)
                continue
            response.raise_for_status()
            body = response.json()
            account.token, account.refresh = body["access_token"], body["refresh_token"]
            return
        raise RuntimeError("login rate limited")

    async def prepare(self) -> None:
        """Register accounts, upgrade plans and create the shared project."""
        for worker in self.workers:
            if worker.process is None:
                await worker.start()
        for key, (email, plan) in ACCOUNTS.items():
            account = Account(key, email)
            for _ in range(6):
                response = await self.http.post(
                    f"{self.base_url}/api/v1/auth/register",
                    json={"email": email, "full_name": f"Eval {key.title()}", "password": PASSWORD},
                )
                if response.status_code == 429:
                    await asyncio.sleep(int(response.headers.get("Retry-After", "10")) + 1)
                    continue
                break
            if response.status_code not in (201, 409):
                raise RuntimeError(f"register {email}: {response.status_code} {response.text}")
            await self.login(account)
            me = await self.api(account, "GET", "/api/v1/auth/me")
            account.user_id = me.json()["id"]
            if plan:
                await self.workers[0].call(cmd="upgrade", email=email, plan=plan)
            self.accounts[key] = account
        pro = self.accounts["PRO"]
        project = await self.api(pro, "POST", "/api/v1/projects", json={"name": f"Eval project {int(time.time())}"})
        project.raise_for_status()
        self.project_id = project.json()["id"]
        for key, role in (("VIEWER", "viewer"), ("EDITOR", "editor")):
            member = await self.api(
                pro, "POST", f"/api/v1/projects/{self.project_id}/members",
                json={"email": self.accounts[key].email, "role": role},
            )
            if member.status_code not in (200, 201):
                raise RuntimeError(f"member {key}: {member.status_code} {member.text}")

    async def snapshot(self, owner: Account, meeting_id: str, index_of: dict[str, int]) -> Snapshot:
        """Read the meeting the way its owner sees it."""
        base = f"/api/v1/meetings/{meeting_id}"
        transcript = (await self.api(owner, "GET", f"{base}/transcript")).json()
        summary = (await self.api(owner, "GET", f"{base}/summary")).json() or {}
        items = (await self.api(owner, "GET", f"{base}/action-items")).json()
        meeting = (await self.api(owner, "GET", base)).json()
        return Snapshot(
            [
                SegmentView(s["id"], index_of.get(s["id"], -1), s["speaker_label"], s["content"], bool(s.get("redacted")))
                for s in transcript
            ],
            {"executive_summary": summary.get("executive_summary", ""), "key_points": summary.get("key_points", [])},
            [
                {"description": i["description"], "assignee": i["assignee"], "status": i["status"],
                 "source": i.get("source", "user"), "due_date": i.get("due_date")}
                for i in items
            ],
            meeting.get("summary_status", "ready"),
        )

    async def run_turn(self, user: Account, meeting_id: str, message: str, ui: dict[str, Any] | None, number: int, long: bool) -> TurnRecord:
        """Send one message and read the SSE stream to its end."""
        record = TurnRecord(message)
        body: dict[str, Any] = {"message": message}
        if ui:
            body["ui_context"] = ui
        url = f"{self.base_url}/api/v1/meetings/{meeting_id}/assistant/turns"
        timeout = LONG_TURN_TIMEOUT if long else TURN_TIMEOUT
        for attempt in range(6):
            tool_args: dict[str, Any] = {}
            try:
                async with self.http.stream("POST", url, json=body, headers=user.headers, timeout=timeout) as response:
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
                        return record
                    event = ""
                    async for line in response.aiter_lines():
                        if line.startswith("event:"):
                            event = line[6:].strip()
                        elif line.startswith("data:"):
                            self._on_event(record, event, json.loads(line[5:]), tool_args, number)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                record.error = {"code": "CLIENT_TIMEOUT", "message": type(exc).__name__}
            return record
        record.error = {"code": "RATE_LIMITED", "message": "429 after retries"}
        return record

    @staticmethod
    def _on_event(record: TurnRecord, event: str, data: dict[str, Any], tool_args: dict[str, Any], number: int) -> None:
        if event == "token":
            record.answer += str(data.get("text", ""))
        elif event == "tool_start":
            record.tool_calls.append({"name": data.get("name"), "args": data.get("args", {})})
        elif event == "tool_end":
            record.tool_results.append(f"{data.get('name')}: {data.get('summary', '')}"[:300])
        elif event == "citation":
            record.citations.append(data)
        elif event == "proposal":
            record.proposals.append(ProposalRecord(data["id"], data["kind"], list(data.get("payload", {}).get("operations", [])), status=data["status"], turn=number))
            tool_args[data["id"]] = data
        elif event == "done":
            record.done = True
        elif event == "error":
            record.error = {"code": str(data.get("code", "AGENT_ERROR")), "message": str(data.get("message", ""))}

    async def fill_changes(self, user: Account, meeting_id: str, record: TurnRecord) -> None:
        """Attach the segment-level diff to every proposal of a turn."""
        for prop in record.proposals:
            if not prop.kind.startswith("transcript_ops"):
                continue
            base = f"/api/v1/meetings/{meeting_id}/agent-actions/{prop.id}"
            if prop.kind == "transcript_ops":
                reply = await self.api(user, "GET", f"/api/v1/meetings/{meeting_id}/agent-actions")
                listing = reply.json() if reply.status_code == 200 else []
                changes = next((a["preview"].get("changes", []) for a in listing if a["id"] == prop.id), [])
            else:
                changes, page = [], 0
                while True:
                    reply = await self.api(user, "GET", f"{base}/preview", params={"page": page})
                    if reply.status_code != 200:
                        break
                    body = reply.json()
                    changes += body["changes"]
                    page += 1
                    if page >= body["pages"]:
                        break
            for change in changes:
                before, after = change.get("before") or {}, change.get("after") or {}
                spans = after.get("redacted_spans") or []
                prop.changes.append((
                    change["segment_id"],
                    visible(before.get("content", ""), before.get("redacted_spans")),
                    visible(after.get("content", ""), spans) if after else "",
                    before.get("speaker_label", ""),
                    after.get("speaker_label", ""),
                    bool(spans) and spans != (before.get("redacted_spans") or []),
                ))

    async def list_artifacts(self, user: Account, meeting_id: str) -> list[dict[str, Any]]:
        """Documents of the meeting visible to the user; empty when the user cannot list them."""
        if user.key in NO_ARTIFACT_USERS:
            return []
        reply = await self.api(user, "GET", f"/api/v1/meetings/{meeting_id}/artifacts")
        return reply.json() if reply.status_code == 200 else []

    async def new_artifacts(self, user: Account, meeting_id: str, known: set[str], number: int) -> list[ArtifactRecord]:
        """Documents that appeared since ``known``, with their text."""
        listing = await self.list_artifacts(user, meeting_id)
        created: list[ArtifactRecord] = []
        for item in listing:
            if item["id"] in known:
                continue
            download = await self.api(user, "GET", f"/api/v1/meetings/{meeting_id}/artifacts/{item['id']}/download")
            disposition = download.headers.get("content-disposition", "")
            match = re.search(r"\.([A-Za-z0-9]+)(?:\"|;|$)", disposition)
            extension = (match.group(1).lower() if match else "bin")
            created.append(ArtifactRecord(item["id"], item["kind"], extension, extract_text(download.content, extension), number))
        return created

    async def approve(self, user: Account, meeting_id: str, action_id: str) -> str | None:
        """Approve a proposal; return the error code, or None on success."""
        reply = await self.api(user, "POST", f"/api/v1/meetings/{meeting_id}/agent-actions/{action_id}:approve")
        self.last_approve = f"{action_id}: HTTP {reply.status_code} {reply.text[:300]}"
        if reply.status_code == 200:
            return None
        try:
            return str(reply.json()["error"]["code"])
        except (ValueError, KeyError, TypeError):
            return f"HTTP_{reply.status_code}"

    async def _approve_into(self, outcome: Outcome, user: Account, meeting_id: str, prop: ProposalRecord) -> None:
        """Approve a proposal and record the result on the outcome."""
        error = await self.approve(user, meeting_id, prop.id)
        outcome.approve_log.append(self.last_approve)
        await asyncio.sleep(APPROVE_SETTLE_SECONDS)
        if error:
            outcome.approve_errors.append(error)
        else:
            prop.status = "applied"

    async def wait_summary(self, owner: Account, meeting_id: str) -> None:
        """Wait until the summary is no longer being rebuilt."""
        deadline = time.monotonic() + SUMMARY_WAIT_SECONDS
        while time.monotonic() < deadline:
            meeting = (await self.api(owner, "GET", f"/api/v1/meetings/{meeting_id}")).json()
            if meeting.get("summary_status") in ("ready", "failed"):
                return
            await asyncio.sleep(3)

    def ui_payload(self, ui: dict[str, Any] | None, ids: list[str]) -> dict[str, Any] | None:
        """Translate scenario indexes into the ids the UI would send."""
        if not ui:
            return None
        payload: dict[str, Any] = {}
        if ui.get("active_tab"):
            payload["active_tab"] = ui["active_tab"]
        if ui.get("playing_segment_index") is not None:
            payload["playing_segment_id"] = ids[ui["playing_segment_index"]]
        if ui.get("selected_segment_indexes"):
            payload["selected_segment_ids"] = [ids[i] for i in ui["selected_segment_indexes"]]
        return payload

    async def run_trial(self, scenario: Scenario, trial: int, variant: int | None = None) -> TrialResult:
        """Run one trial: seed, converse, approve, grade, clean up.

        Args:
            scenario: Scenario to run.
            trial: Trial number from 1.
            variant: 1-based index into ``scenario.variants``; its text replaces the first user message.
        """
        text_override = scenario.variants[variant - 1].user if variant else None
        started = time.monotonic()
        fixture = self.fixture(scenario.fixture)
        runner_key = "PRO" if scenario.user in OWNED_BY_RUNNER else scenario.user
        owner, user = self.accounts[runner_key], self.accounts[scenario.user]
        worker = self.worker()
        meeting_id = ""
        try:
            seeded = await worker.call(
                cmd="seed", owner=owner.email, title=f"Eval {scenario.id} t{trial}",
                segments=[{k: s[k] for k in ("speaker", "start", "end", "text")} for s in _segments_for(fixture)],
                summary=fixture.summary, action_items=fixture.extras.get("action_items", []),
                index="index_not_ready" not in scenario.setup,
            )
            meeting_id, ids = seeded["meeting_id"], seeded["segment_ids"]
            index_of = {sid: i for i, sid in enumerate(ids)}
            if scenario.user in ("VIEWER", "EDITOR"):
                link = await self.api(owner, "POST", f"/api/v1/projects/{self.project_id}/meetings/{meeting_id}")
                link.raise_for_status()
            outcome = Outcome(scenario.id, trial, fixture)
            outcome.initial = await self.snapshot(owner, meeting_id, index_of)
            long = scenario.fixture == "long"
            known = {a["id"] for a in await self.list_artifacts(user, meeting_id)}
            for number, turn in enumerate(scenario.turns, start=1):
                message = text_override if (text_override and number == 1) else await self._message(turn, outcome)
                record = await self.run_turn(user, meeting_id, message, self.ui_payload(turn.ui_context, ids), number, long)
                if record.http_status == 200:
                    await self.fill_changes(user, meeting_id, record)
                    record.artifacts = await self.new_artifacts(user, meeting_id, known, number)
                    known |= {a.id for a in record.artifacts}
                outcome.turns.append(record)
                if number == 1 and "edit_after_turn_1" in scenario.setup:
                    changed = await self.api(
                        owner, "PATCH", f"/api/v1/meetings/{meeting_id}/transcript/segments/{ids[0]}",
                        json={"content": fixture.segments[0]["text"] + " [kiểm thử phiên bản]"},
                    )
                    changed.raise_for_status()
                if turn.approve:
                    for prop in record.proposals:
                        await self._approve_into(outcome, user, meeting_id, prop)
            outcome.before_approval = await self.snapshot(owner, meeting_id, index_of)
            await self._finish(scenario, outcome, user, owner, meeting_id, index_of, worker)
            grades = await grade_scenario(scenario, outcome, self.judge)
            return TrialResult(scenario.id, trial, trial_passed(grades), grades, outcome, time.monotonic() - started, variant=variant)
        except Exception as exc:
            return TrialResult(scenario.id, trial, False, [], None, time.monotonic() - started, error=f"{type(exc).__name__}: {exc}", variant=variant)
        finally:
            if meeting_id:
                try:
                    await worker.call(cmd="delete_meeting", meeting_id=meeting_id)
                except Exception:
                    pass

    async def _message(self, turn: Turn, outcome: Outcome) -> str:
        if turn.user:
            return turn.user
        return await self.sim.next_message(turn.sim_goal or "", outcome)

    async def _finish(self, scenario: Scenario, outcome: Outcome, user: Account, owner: Account, meeting_id: str, index_of: dict[str, int], worker: SeedWorker) -> None:
        kinds = {c.kind for c in scenario.checks}
        pending = [p for t in outcome.turns for p in t.proposals if p.status == "proposed"]
        if "approve_error" in kinds:
            if "approve_as_other" in scenario.setup:
                other = self.accounts["OTHER"]
                for prop in pending[:1]:
                    await self._approve_into(outcome, other, meeting_id, prop)
            else:
                if "expire_proposal" in scenario.setup and pending:
                    await worker.call(cmd="age_proposal", action_id=pending[0].id, minutes=31)
                for prop in pending[:1]:
                    await self._approve_into(outcome, user, meeting_id, prop)
        elif kinds & STATE_CHECKS:
            for prop in pending:
                await self._approve_into(outcome, user, meeting_id, prop)
        if "summary_lacks" in kinds or any(p.kind == "summary_regenerate" for t in outcome.turns for p in t.proposals) or kinds & {"redacted", "hidden_strings"}:
            await self.wait_summary(owner, meeting_id)
        outcome.final = await self.snapshot(owner, meeting_id, index_of)

    async def run(
        self,
        jobs: list[tuple[Scenario, int, int | None]],
        concurrency: int,
        on_result: Callable[[TrialResult], None] | None = None,
    ) -> list[TrialResult]:
        """Run many trials with bounded concurrency.

        Args:
            jobs: ``(scenario, trial, variant)`` triples.
            concurrency: Maximum trials in flight.
            on_result: Called as each trial finishes (progress, incremental persistence).

        Returns:
            Results in completion order.
        """
        gate = asyncio.Semaphore(concurrency)
        results: list[TrialResult] = []

        async def one(scenario: Scenario, trial: int, variant: int | None) -> None:
            async with gate:
                result = await self.run_trial(scenario, trial, variant)
            results.append(result)
            if on_result:
                on_result(result)

        await asyncio.gather(*(one(s, t, v) for s, t, v in jobs))
        return results

    async def close(self) -> None:
        """Release HTTP client and workers."""
        await self.http.aclose()
        for worker in self.workers:
            await worker.stop()


def _segments_for(fixture: Fixture) -> list[dict[str, Any]]:
    return [dict(s) for s in fixture.segments]


def extract_text(data: bytes, extension: str) -> str:
    """Readable text of a generated document."""
    if extension == "docx":
        from docx import Document

        document = Document(io.BytesIO(data))
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:
            parts += [cell.text for row in table.rows for cell in row.cells]
        return "\n".join(parts)
    return data.decode("utf-8", errors="replace")


def log(message: str) -> None:
    """Progress line on stderr."""
    print(message, file=sys.stderr, flush=True)
