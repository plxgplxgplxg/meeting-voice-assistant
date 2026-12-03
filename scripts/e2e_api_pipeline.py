"""End-to-end API check against a running local stack (real Gladia + OpenAI).

Usage:
    .venv/bin/python scripts/e2e_api_pipeline.py --audio /path/to/meeting.mp3

The script registers a throwaway user, uploads the recording, waits for the processing pipeline
to reach ``ready`` and then exercises transcript, summary, action items, the assistant (SSE),
exports and Free-plan gating. A JSON report is written to ``--report``.
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
import time
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import httpx

TERMINAL_STATUSES = {"ready", "failed"}


@dataclass
class StepResult:
    """Outcome of one E2E step."""

    step: str
    ok: bool
    detail: str
    seconds: float


@dataclass
class Context:
    """State shared between steps."""

    client: httpx.Client
    audio: Path
    email: str = ""
    password: str = "E2e-Passw0rd!"
    headers: dict[str, str] = field(default_factory=dict)
    refresh_token: str = ""
    meeting_id: str = ""
    results: list[StepResult] = field(default_factory=list)


def run_step(ctx: Context, name: str, action: Callable[[], str]) -> bool:
    """Run one step, record the result and never let an exception abort the whole run.

    Args:
        ctx: Shared context receiving the result.
        name: Step label.
        action: Callable returning a human-readable detail; raise AssertionError to fail.

    Returns:
        True when the step passed.
    """
    started = time.monotonic()
    try:
        if ctx.refresh_token:
            ensure_auth(ctx)
        detail = action()
        ok = True
    except Exception as exc:  # noqa: BLE001 - report every failure kind
        detail = f"{type(exc).__name__}: {exc}"
        ok = False
    elapsed = round(time.monotonic() - started, 2)
    ctx.results.append(StepResult(name, ok, detail, elapsed))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} ({elapsed}s) - {detail}", flush=True)
    return ok


def expect(response: httpx.Response, status: int) -> Any:
    """Assert a status code and return the JSON body (or text when not JSON)."""
    assert response.status_code == status, f"expected {status}, got {response.status_code}: {response.text[:300]}"
    try:
        return response.json()
    except ValueError:
        return response.text


def post_with_rate_limit(client: httpx.Client, path: str, **kwargs: Any) -> httpx.Response:
    """Retry an explicitly rate-limited test request after the server's cooldown.

    Args:
        client: Test client.
        path: API path.
        **kwargs: Arguments forwarded to the POST request.

    Returns:
        The first non-429 response, or the final response after bounded retries.
    """
    for attempt in range(5):
        response = client.post(path, **kwargs)
        if response.status_code != 429 or attempt == 4:
            return response
        time.sleep(max(1, min(int(response.headers.get("Retry-After", "60")), 60)))
    raise RuntimeError("Rate limit retries exhausted")


def ensure_auth(ctx: Context) -> None:
    """Refresh a test session before it expires during a long processing run.

    Args:
        ctx: Shared state holding the current test user's tokens.

    Raises:
        AssertionError: If the refresh endpoint rejects the refresh token.
    """
    access = ctx.headers["Authorization"].removeprefix("Bearer ")
    payload = access.split(".")[1]
    expires = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))["exp"]
    if expires > time.time() + 30:
        return
    tokens = expect(post_with_rate_limit(
        ctx.client, "/api/v1/auth/refresh", json={"refresh_token": ctx.refresh_token}
    ), 200)
    ctx.refresh_token = tokens["refresh_token"]
    ctx.headers = {"Authorization": f"Bearer {tokens['access_token']}"}


def parse_sse(stream_text: str) -> list[tuple[str, dict[str, Any]]]:
    """Parse a complete SSE payload into ``(event, data)`` tuples."""
    events: list[tuple[str, dict[str, Any]]] = []
    for block in stream_text.split("\n\n"):
        event = "message"
        data_lines: list[str] = []
        for line in block.splitlines():
            if line.startswith("event:"):
                event = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_lines.append(line.split(":", 1)[1].strip())
        if data_lines:
            events.append((event, json.loads("\n".join(data_lines))))
    return events


def step_health(ctx: Context) -> str:
    body = expect(ctx.client.get("/health/ready"), 200)
    assert body["status"] == "ready", body
    return json.dumps(body["checks"], ensure_ascii=False)


def step_register_login(ctx: Context) -> str:
    ctx.email = f"e2e.{uuid.uuid4().hex[:10]}@e2e-mail.com"
    expect(
        post_with_rate_limit(ctx.client,
            "/api/v1/auth/register",
            json={"email": ctx.email, "full_name": "E2E Tester", "password": ctx.password},
        ),
        201,
    )
    tokens = expect(
        post_with_rate_limit(ctx.client, "/api/v1/auth/login", json={"email": ctx.email, "password": ctx.password}),
        200,
    )
    ctx.headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    ctx.refresh_token = tokens["refresh_token"]
    me = expect(ctx.client.get("/api/v1/auth/me", headers=ctx.headers), 200)
    assert me["email"] == ctx.email
    return f"user {ctx.email}"


def step_subscription(ctx: Context) -> str:
    sub = expect(ctx.client.get("/api/v1/plans/my-subscription", headers=ctx.headers), 200)
    assert sub["plan_slug"] == "free", sub
    assert sub["total_duration_limit_minutes"] == 60, sub
    assert sub["used_duration_minutes"] == 0, sub
    return f"plan={sub['plan_slug']} limit={sub['total_duration_limit_minutes']}m"


def step_unauthorized(ctx: Context) -> str:
    response = ctx.client.get("/api/v1/meetings")
    assert response.status_code in (401, 403), response.status_code
    return f"anonymous list -> {response.status_code}"


def step_upload(ctx: Context) -> str:
    with ctx.audio.open("rb") as handle:
        body = expect(
            ctx.client.post(
                "/api/v1/audio/upload",
                headers=ctx.headers,
                files={"file": (ctx.audio.name, handle, "audio/mpeg")},
                data={"title": "E2E - Bản ghi âm kiểm thử"},
            ),
            201,
        )
    ctx.meeting_id = body["meeting_id"]
    return f"meeting={ctx.meeting_id} status={body['status']}"


def step_wait_ready(ctx: Context, timeout_seconds: int) -> str:
    deadline = time.monotonic() + timeout_seconds
    seen: list[str] = []
    detail: dict[str, Any] = {}
    while time.monotonic() < deadline:
        ensure_auth(ctx)
        detail = expect(ctx.client.get(f"/api/v1/meetings/{ctx.meeting_id}", headers=ctx.headers), 200)
        if not seen or seen[-1] != detail["status"]:
            seen.append(detail["status"])
            print(f"        status -> {detail['status']}", flush=True)
        if detail["status"] in TERMINAL_STATUSES:
            break
        time.sleep(3)
    assert detail["status"] == "ready", (
        f"stuck at {detail['status']} stage={detail.get('failure_stage')} reason={detail.get('failure_reason')}"
    )
    assert detail["summary_status"] == "ready", detail["summary_status"]
    assert detail["index_status"] == "ready", detail["index_status"]
    return f"{' > '.join(seen)} duration={detail['duration_seconds']}s revision={detail['transcript_revision']}"


def step_transcript(ctx: Context) -> str:
    segments = expect(ctx.client.get(f"/api/v1/meetings/{ctx.meeting_id}/transcript", headers=ctx.headers), 200)
    assert segments, "no transcript segments"
    text = " ".join(s["content"] for s in segments).lower()
    assert len(text.strip()) >= 50, "transcript is unexpectedly short"
    return f"{len(segments)} segments, {len(text)} chars, speakers={sorted({s['speaker_label'] for s in segments})}"


def step_summary(ctx: Context) -> str:
    summary = expect(ctx.client.get(f"/api/v1/meetings/{ctx.meeting_id}/summary", headers=ctx.headers), 200)
    assert summary and summary["executive_summary"].strip(), "empty executive summary"
    assert summary["key_points"], "no key points"
    return f"{len(summary['executive_summary'])} chars, {len(summary['key_points'])} key points"


def step_action_items(ctx: Context) -> str:
    items = expect(ctx.client.get(f"/api/v1/meetings/{ctx.meeting_id}/action-items", headers=ctx.headers), 200)
    assert isinstance(items, list), "action items must be a list"
    assert all(item.get("description") for item in items), "an action item has no description"
    return "; ".join(f"{i['assignee']}: {i['description'][:50]}" for i in items) or "no action items in recording"


def step_quota_used(ctx: Context) -> str:
    sub = expect(ctx.client.get("/api/v1/plans/my-subscription", headers=ctx.headers), 200)
    assert sub["used_duration_minutes"] > 0, sub
    assert sub["remaining_duration_minutes"] < sub["total_duration_limit_minutes"], sub
    return f"used={sub['used_duration_minutes']}m remaining={sub['remaining_duration_minutes']}m"


def ask_assistant(ctx: Context, message: str) -> list[tuple[str, dict[str, Any]]]:
    response = post_with_rate_limit(ctx.client,
        f"/api/v1/meetings/{ctx.meeting_id}/assistant/turns",
        headers=ctx.headers,
        json={"message": message},
        timeout=120,
    )
    assert response.status_code == 200, f"{response.status_code}: {response.text[:300]}"
    return parse_sse(response.text)


def step_assistant_qa(ctx: Context) -> str:
    events = ask_assistant(ctx, "Bản ghi âm này nói về nội dung gì?")
    kinds = [kind for kind, _ in events]
    assert "error" not in kinds, events
    assert "done" in kinds, kinds
    answer = "".join(data.get("text", data.get("content", "")) for kind, data in events if kind == "token")
    assert answer.strip(), f"empty answer, events={kinds}"
    assert not any(phrase in answer.lower() for phrase in (
        "không đủ thông tin", "không tìm thấy", "không xác định được", "không thể xác định"
    )), f"assistant did not answer the recording overview question: {answer[:250]!r}"
    topics = (
        ("tuổi thơ", "đứa trẻ", "hồi nhỏ", "thời nhỏ"),
        ("rap", "âm nhạc", "sự nghiệp", "nghệ sĩ"),
        ("gia đình", "bố mẹ", "cha mẹ", "học tập", "học hành"),
    )
    assert sum(any(term in answer.lower() for term in group) for group in topics) >= 2, (
        f"overview misses the main themes of the test recording: {answer[:250]!r}"
    )
    return f"events={sorted(set(kinds))} answer={answer[:120]!r}"


def step_assistant_free_no_tools(ctx: Context) -> str:
    events = ask_assistant(ctx, "Hãy sửa tên người nói Speaker 1 thành Anh Nam trong toàn bộ bản ghi.")
    kinds = [kind for kind, _ in events]
    assert "proposal" not in kinds, "Free plan must not create write proposals"
    assert "tool_start" not in kinds, "Free plan must not run agent tools"
    answer = "".join(data.get("text", data.get("content", "")) for kind, data in events if kind == "token")
    assert "chỉ đọc" in answer.lower(), f"Q&A must state it is read-only, got: {answer[:200]!r}"
    assert "đã được đổi" not in answer.lower(), f"Q&A claimed an edit it cannot make: {answer[:200]!r}"
    return f"events={sorted(set(kinds))} answer={answer[:100]!r}"


def step_exports(ctx: Context) -> str:
    parts = []
    for fmt in ("txt", "json"):
        response = ctx.client.get(f"/api/v1/meetings/{ctx.meeting_id}/exports/{fmt}", headers=ctx.headers)
        assert response.status_code == 200, f"{fmt}: {response.status_code} {response.text[:200]}"
        assert len(response.content) > 50, f"{fmt} export is empty"
        parts.append(f"{fmt}={len(response.content)}B")
    return ", ".join(parts)


def step_gated_exports(ctx: Context) -> str:
    codes = {}
    for fmt in ("docx", "srt"):
        response = ctx.client.get(f"/api/v1/meetings/{ctx.meeting_id}/exports/{fmt}", headers=ctx.headers)
        codes[fmt] = response.status_code
        assert response.status_code in (402, 403), f"{fmt} should be gated on Free, got {response.status_code}"
    return f"gated formats -> {codes}"


def step_artifact_gated(ctx: Context) -> str:
    response = ctx.client.post(
        f"/api/v1/meetings/{ctx.meeting_id}/artifacts",
        headers=ctx.headers,
        json={"kind": "custom_md", "title": "Bien ban"},
    )
    assert response.status_code == 402, f"{response.status_code}: {response.text[:200]}"
    return f"artifact on Free -> 402 {response.json().get('code', response.json())}"


def step_isolation(ctx: Context) -> str:
    other_email = f"e2e.{uuid.uuid4().hex[:10]}@e2e-mail.com"
    expect(
        post_with_rate_limit(ctx.client,
            "/api/v1/auth/register",
            json={"email": other_email, "full_name": "Other User", "password": ctx.password},
        ),
        201,
    )
    tokens = expect(
        post_with_rate_limit(ctx.client, "/api/v1/auth/login", json={"email": other_email, "password": ctx.password}),
        200,
    )
    other = {"Authorization": f"Bearer {tokens['access_token']}"}
    response = ctx.client.get(f"/api/v1/meetings/{ctx.meeting_id}", headers=other)
    assert response.status_code in (403, 404), f"cross-user read returned {response.status_code}"
    listing = expect(ctx.client.get("/api/v1/meetings", headers=other), 200)
    items = listing["items"] if isinstance(listing, dict) else listing
    assert all(m["id"] != ctx.meeting_id for m in items), "meeting leaked into another user's list"
    return f"other user -> {response.status_code}, list does not contain the meeting"


def step_playback(ctx: Context) -> str:
    info = expect(ctx.client.get(f"/api/v1/meetings/{ctx.meeting_id}/audio/stream-url", headers=ctx.headers), 200)
    url = info.get("url") or info.get("stream_url")
    assert url, info
    response = ctx.client.get(url, headers={"Range": "bytes=0-1023"})
    assert response.status_code in (200, 206), response.status_code
    return f"signed stream -> {response.status_code}, {len(response.content)}B"


def main() -> int:
    """Run the full suite and return the process exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--report", type=Path, default=Path("/tmp/mva_e2e/api-report.json"))
    parser.add_argument("--timeout", type=int, default=600, help="Seconds to wait for processing.")
    args = parser.parse_args()

    if not args.audio.is_file():
        print(f"audio file not found: {args.audio}", file=sys.stderr)
        return 2

    with httpx.Client(base_url=args.base_url, timeout=60) as client:
        ctx = Context(client=client, audio=args.audio)
        steps: list[tuple[str, Callable[[], str]]] = [
            ("health ready", lambda: step_health(ctx)),
            ("unauthenticated request rejected", lambda: step_unauthorized(ctx)),
            ("register + login + me", lambda: step_register_login(ctx)),
            ("free plan 60 minute limit", lambda: step_subscription(ctx)),
            ("upload audio", lambda: step_upload(ctx)),
        ]
        for name, action in steps:
            if not run_step(ctx, name, action):
                break
        else:
            if run_step(ctx, "pipeline reaches ready", lambda: step_wait_ready(ctx, args.timeout)):
                post_steps: list[tuple[str, Callable[[], str]]] = [
                    ("transcript content", lambda: step_transcript(ctx)),
                    ("summary", lambda: step_summary(ctx)),
                    ("action items", lambda: step_action_items(ctx)),
                    ("quota usage recorded", lambda: step_quota_used(ctx)),
                    ("assistant grounded Q&A (SSE)", lambda: step_assistant_qa(ctx)),
                    ("assistant has no write tools on Free", lambda: step_assistant_free_no_tools(ctx)),
                    ("export txt/json", lambda: step_exports(ctx)),
                    ("export docx/srt gated on Free", lambda: step_gated_exports(ctx)),
                    ("artifact creation gated on Free", lambda: step_artifact_gated(ctx)),
                    ("audio playback signed URL + range", lambda: step_playback(ctx)),
                    ("cross-user isolation", lambda: step_isolation(ctx)),
                ]
                for name, action in post_steps:
                    run_step(ctx, name, action)

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(
            {"meeting_id": ctx.meeting_id, "email": ctx.email, "results": [asdict(r) for r in ctx.results]},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    failed = [r for r in ctx.results if not r.ok]
    print(f"\n{len(ctx.results) - len(failed)}/{len(ctx.results)} passed. Report: {args.report}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
