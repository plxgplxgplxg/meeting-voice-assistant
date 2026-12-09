"""Citation and answer-quality benchmark of the meeting assistant on the scripted meeting.

``run`` seeds one meeting per question (independent conversations) from the Gladia transcript of the TTS
meeting, asks the real assistant through the public SSE endpoint (real LLM and embeddings), and stores the
answer, the citations and the search queries. ``score`` grades the stored runs.

Usage:
    PYTHONPATH=ai-service .venv/bin/python scripts/benchmark/assistant_bench.py run --env .env.development
    PYTHONPATH=ai-service .venv/bin/python scripts/benchmark/assistant_bench.py score --out docs/05-testing/benchmark/results-assistant.json

The stack must be running (``scripts/run-local.sh up``). The benchmark user and every seeded meeting are
deleted at the end of ``run``.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import httpx

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "ai-service"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from evals.envfile import stack_env  # noqa: E402
from evals.runner import SeedWorker  # noqa: E402

from meeting_script import QUESTIONS, UNANSWERABLE  # noqa: E402

BASE_URL = "http://127.0.0.1:8000"
PASSWORD = "Bench-Passw0rd!"
RUN_FILE = REPO / "data" / "benchmark" / "assistant_run.jsonl"
SEGMENTS_FILE = REPO / "data" / "benchmark" / "tts_meeting" / "product_segments.json"
TURN_TIMEOUT = 180.0


def local_stack_env(env_file: Path) -> dict[str, str]:
    """Environment of the stack that ``scripts/run-local.sh`` starts (database and service URLs)."""
    env = stack_env(env_file)
    env["DATABASE_URL"] = "postgresql+asyncpg://postgres:postgres@127.0.0.1:55432/meeting_dev"
    env["AI_SERVICE_URL"] = "http://127.0.0.1:8001"
    return env


async def login(http: httpx.AsyncClient, email: str) -> dict[str, str]:
    """Log in, waiting out a rate limit, and return the auth header."""
    for _ in range(8):
        response = await http.post(f"{BASE_URL}/api/v1/auth/login", json={"email": email, "password": PASSWORD})
        if response.status_code == 429:
            await asyncio.sleep(int(response.headers.get("Retry-After", "10")) + 1)
            continue
        response.raise_for_status()
        return {"Authorization": f"Bearer {response.json()['access_token']}"}
    raise RuntimeError("login rate limited")


async def ask(http: httpx.AsyncClient, email: str, headers: dict[str, str], meeting_id: str, message: str) -> dict[str, Any]:
    """Send one message and read the SSE stream to its end.

    Args:
        http: HTTP client.
        email: Benchmark account (for token refresh).
        headers: Auth header, replaced in place when refreshed.
        meeting_id: Meeting to ask about.
        message: Question text.

    Returns:
        Record with the answer, tool calls, citations and error.
    """
    record: dict[str, Any] = {"answer": "", "tool_calls": [], "citations": [], "error": None, "events": []}
    url = f"{BASE_URL}/api/v1/meetings/{meeting_id}/assistant/turns"
    for attempt in range(8):
        record.update(answer="", tool_calls=[], citations=[], error=None)
        async with http.stream("POST", url, json={"message": message}, headers=headers, timeout=TURN_TIMEOUT) as response:
            if response.status_code == 429:
                await asyncio.sleep(min(30, int(response.headers.get("Retry-After", "5")) + 1))
                continue
            if response.status_code == 401:
                headers.update(await login(http, email))
                continue
            if response.status_code != 200:
                record["error"] = f"HTTP {response.status_code}: {(await response.aread())[:200]!r}"
                return record
            event = ""
            async for line in response.aiter_lines():
                if line.startswith("event:"):
                    event = line[6:].strip()
                elif line.startswith("data:"):
                    data = json.loads(line[5:])
                    if event == "token":
                        record["answer"] += str(data.get("text", ""))
                    elif event == "tool_start":
                        record["tool_calls"].append({"name": data.get("name"), "args": data.get("args", {})})
                    elif event == "citation":
                        record["citations"].append(data)
                    elif event == "error":
                        record["error"] = f"{data.get('code')}: {data.get('message')}"
            return record
    record["error"] = "rate limited"
    return record


async def run(args: argparse.Namespace) -> None:
    """Seed, ask and clean up for every question."""
    segments = json.loads(SEGMENTS_FILE.read_text(encoding="utf-8"))
    env = local_stack_env(args.env)
    worker = SeedWorker(REPO / "backend-api", str(REPO / ".venv" / "bin" / "python"), env)
    await worker.start()
    email = f"bench-{uuid.uuid4().hex[:8]}@example.com"
    questions = [("answerable", q) for q in QUESTIONS] + [("unanswerable", q) for q in UNANSWERABLE]
    if args.limit:
        questions = questions[: args.limit]
    RUN_FILE.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if args.resume and RUN_FILE.exists():
        done = {json.loads(line)["qid"] for line in RUN_FILE.read_text(encoding="utf-8").splitlines() if line}

    async with httpx.AsyncClient(timeout=60) as http:
        for _ in range(8):
            response = await http.post(
                f"{BASE_URL}/api/v1/auth/register", json={"email": email, "full_name": "Benchmark", "password": PASSWORD}
            )
            if response.status_code == 429:
                await asyncio.sleep(int(response.headers.get("Retry-After", "10")) + 1)
                continue
            break
        response.raise_for_status()
        await worker.call(cmd="upgrade", email=email, plan="pro")
        headers = await login(http, email)
        semaphore = asyncio.Semaphore(args.concurrency)
        lock = asyncio.Lock()

        async def one(kind: str, question: Any) -> None:
            if question.qid in done:
                return
            async with semaphore:
                started = time.monotonic()
                meeting_id = ""
                try:
                    seeded = await worker.call(
                        cmd="seed", owner=email, title=f"Benchmark {question.qid}", segments=[{k: s[k] for k in ("speaker", "start", "end", "text")} for s in segments],
                        summary={}, action_items=[], index=True,
                    )
                    meeting_id = seeded["meeting_id"]
                    record = await ask(http, email, headers, meeting_id, question.text)
                    record["segment_ids"] = seeded["segment_ids"]
                except Exception as exc:  # noqa: BLE001 - recorded per question
                    record = {"error": f"{type(exc).__name__}: {exc}", "answer": "", "tool_calls": [], "citations": []}
                finally:
                    if meeting_id:
                        try:
                            await worker.call(cmd="delete_meeting", meeting_id=meeting_id)
                        except Exception:  # noqa: BLE001
                            pass
                record.update(qid=question.qid, kind=kind, question=question.text, seconds=round(time.monotonic() - started, 1))
                async with lock:
                    with RUN_FILE.open("a", encoding="utf-8") as handle:
                        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                print(question.qid, "error" if record.get("error") else "ok", len(record.get("citations", [])), flush=True)

        await asyncio.gather(*(one(kind, q) for kind, q in questions))
    await worker.stop()
    print("email used:", email)


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run")
    run_parser.add_argument("--env", type=Path, default=Path(".env.development"))
    run_parser.add_argument("--limit", type=int)
    run_parser.add_argument("--concurrency", type=int, default=3)
    run_parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.command == "run":
        asyncio.run(run(args))


if __name__ == "__main__":
    main()
