"""End-to-end check of live recording, the draft transcript, SSE and official processing.

Streams a recording as the browser does (numbered 100 ms PCM frames over the WebSocket), drops the
connection in the middle for a while and resumes it, watches the meeting through Server-Sent
Events, finishes the recording and waits for the official transcript produced by the real
providers. Run it against a stack started with ``scripts/dev-local.sh up``.

Usage:
    .venv/bin/python scripts/e2e_live_recording.py --audio /path/to/meeting.mp3 \
        [--speed 4] [--disconnect-seconds 60] [--report docs/05-testing/reports/e2e-live-r1.json]

The audio file is only read; nothing from it is written to the repository. ``--speed 1`` sends in
real time, larger values send faster (the draft recogniser keeps up at several times real time).
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import re
import subprocess
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import httpx
from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed

SAMPLE_RATE = 16000
FRAME_SAMPLES = 1600
FRAME_BYTES = FRAME_SAMPLES * 2
FRAME_SECONDS = FRAME_SAMPLES / SAMPLE_RATE
PROCESSING_TIMEOUT_SECONDS = 1500
PASSWORD = "E2e-Passw0rd!"


@dataclass
class StepResult:
    """Outcome of one check."""

    step: str
    ok: bool
    detail: str
    seconds: float


@dataclass
class SseCapture:
    """Events read from one SSE connection, with the time each arrived."""

    events: list[tuple[float, str, dict[str, Any], str | None]] = field(default_factory=list)
    task: asyncio.Task[None] | None = None
    connected: asyncio.Event = field(default_factory=asyncio.Event)
    error: str | None = None

    def of_kind(self, name: str) -> list[dict[str, Any]]:
        """Payloads of every event with this name."""
        return [data for _, event, data, _ in self.events if event == name]

    def segments(self, kind: str) -> list[dict[str, Any]]:
        """Segment items of one kind (``draft`` or ``final``) in arrival order."""
        items: list[dict[str, Any]] = []
        for payload in self.of_kind("segment"):
            if payload.get("kind") == kind:
                items.extend(payload["items"])
        return items

    def statuses(self) -> list[str]:
        """Meeting statuses in the order they were announced, without repeats."""
        seen: list[str] = []
        for payload in self.of_kind("status"):
            if not seen or seen[-1] != payload["status"]:
                seen.append(payload["status"])
        return seen


@dataclass
class Socket:
    """One WebSocket connection to a recording and what it has received."""

    ws: ClientConnection
    next_seq: int = 1
    acked: int = 0
    audio_seconds: float = 0.0
    partials: int = 0
    finals: list[dict[str, Any]] = field(default_factory=list)
    flags: set[str] = field(default_factory=set)
    errors: list[dict[str, Any]] = field(default_factory=list)
    finished: asyncio.Event = field(default_factory=asyncio.Event)
    reader: asyncio.Task[None] | None = None


def decode_pcm(path: Path) -> bytes:
    """Decode an audio file to mono 16 kHz signed 16-bit little-endian PCM with ffmpeg."""
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"],
        capture_output=True,
        check=True,
    ).stdout


def words(text: str) -> list[str]:
    """Lower-case words of a text, without punctuation."""
    return re.findall(r"\w+", text.lower())


def word_error_rate(reference: list[str], hypothesis: list[str]) -> float:
    """Word error rate by Levenshtein distance between two word lists."""
    previous = list(range(len(hypothesis) + 1))
    for i, ref_word in enumerate(reference, start=1):
        current = [i] + [0] * len(hypothesis)
        for j, hyp_word in enumerate(hypothesis, start=1):
            current[j] = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (0 if ref_word == hyp_word else 1))
        previous = current
    return previous[-1] / max(len(reference), 1)


def expect(response: httpx.Response, status: int) -> Any:
    """Assert a status code and return the JSON body."""
    assert response.status_code == status, f"expected {status}, got {response.status_code}: {response.text[:300]}"
    return response.json() if response.content else None


class Run:
    """State and helpers shared by the steps."""

    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.base = args.base_url.rstrip("/")
        self.ws_base = self.base.replace("http", "ws", 1)
        self.client = httpx.AsyncClient(base_url=self.base, timeout=60)
        self.results: list[StepResult] = []
        self.headers: dict[str, str] = {}
        self.token = ""
        self.refresh_token = ""
        self.meeting_id = ""
        self.pcm = b""
        self.metrics: dict[str, Any] = {}

    async def step(self, name: str, action: Any) -> bool:
        """Run one step; a failure is recorded and the run continues with the next independent step."""
        started = time.monotonic()
        try:
            if self.refresh_token:
                await self.ensure_auth()
            detail = await action()
            ok = True
        except Exception as exc:  # noqa: BLE001 - every failure kind is a finding
            detail = f"{type(exc).__name__}: {exc}"
            ok = False
        elapsed = round(time.monotonic() - started, 2)
        self.results.append(StepResult(name, ok, str(detail), elapsed))
        print(f"[{'PASS' if ok else 'FAIL'}] {name} ({elapsed}s) - {detail}", flush=True)
        return ok

    async def register(self) -> str:
        """Create a throwaway user and keep its token."""
        email = f"live.{uuid.uuid4().hex[:10]}@e2e-mail.com"
        async def post_auth(path: str, payload: dict[str, str]) -> httpx.Response:
            for attempt in range(4):
                response = await self.client.post(path, json=payload)
                if response.status_code != 429 or attempt == 3:
                    return response
                await asyncio.sleep(max(1, min(int(response.headers.get("Retry-After", "60")), 60)))
            raise RuntimeError("Authentication retries exhausted")

        expect(await post_auth("/api/v1/auth/register", {"email": email, "full_name": "Live Tester", "password": PASSWORD}), 201)
        tokens = expect(await post_auth("/api/v1/auth/login", {"email": email, "password": PASSWORD}), 200)
        self.token = tokens["access_token"]
        self.refresh_token = tokens["refresh_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        return email

    async def ensure_auth(self) -> None:
        """Refresh the test user's access token before a long-running check expires it.

        Raises:
            AssertionError: If the refresh endpoint rejects the stored refresh token.
        """
        payload = self.token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        expires = json.loads(base64.urlsafe_b64decode(payload))["exp"]
        if expires > time.time() + 30:
            return
        tokens = expect(await self.client.post(
            "/api/v1/auth/refresh", json={"refresh_token": self.refresh_token}
        ), 200)
        self.token = tokens["access_token"]
        self.refresh_token = tokens["refresh_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    async def start_session(self, title: str) -> dict[str, Any]:
        """POST a live session and remember its meeting id."""
        session = expect(await self.client.post("/api/v1/live/sessions", headers=self.headers, json={"title": title}), 201)
        self.meeting_id = session["meeting_id"]
        return session

    async def meeting(self, meeting_id: str | None = None) -> dict[str, Any]:
        """The meeting as the API reports it."""
        await self.ensure_auth()
        return expect(await self.client.get(f"/api/v1/meetings/{meeting_id or self.meeting_id}", headers=self.headers), 200)

    async def open_socket(self, meeting_id: str | None = None, token: str | None = None) -> Socket:
        """Connect, authenticate and start reading server messages."""
        await self.ensure_auth()
        ws = await connect(f"{self.ws_base}/api/v1/meetings/{meeting_id or self.meeting_id}/live", max_size=2**20)
        await ws.send(json.dumps({"token": token if token is not None else self.token}))
        sock = Socket(ws)
        sock.reader = asyncio.create_task(self.read_socket(sock))
        return sock

    @staticmethod
    async def read_socket(sock: Socket) -> None:
        """Collect server messages until the connection closes."""
        try:
            async for raw in sock.ws:
                message = json.loads(raw)
                kind = message.get("type")
                if kind == "ready":
                    sock.next_seq = int(message["next_seq"])
                    sock.flags.add("ready")
                elif kind == "resync":
                    sock.next_seq = int(message["next_seq"])
                    sock.flags.add("resync")
                elif kind == "ack":
                    sock.acked = int(message["seq"])
                    sock.audio_seconds = float(message["audio_seconds"])
                elif kind == "partial":
                    sock.partials += 1
                elif kind == "final":
                    sock.finals.append(message)
                elif kind == "finished":
                    sock.audio_seconds = float(message.get("audio_seconds", sock.audio_seconds))
                    sock.finished.set()
                elif kind == "error":
                    sock.errors.append(message)
                elif kind != "ping":
                    sock.flags.add(kind)
        except ConnectionClosed:
            pass
        finally:
            sock.flags.add("closed")

    async def wait_flag(self, sock: Socket, flag: str, timeout: float = 15) -> None:
        """Wait until the socket has seen a message or closed."""
        deadline = time.monotonic() + timeout
        while flag not in sock.flags and "closed" not in sock.flags and not sock.errors:
            assert time.monotonic() < deadline, f"no '{flag}' within {timeout}s"
            await asyncio.sleep(0.05)

    async def send_frames(self, sock: Socket, upto_frame: int, pace: bool = True) -> int:
        """Send frames from ``sock.next_seq`` through ``upto_frame`` (1-based), resuming where the server asks."""
        sent = 0
        while sock.next_seq <= upto_frame:
            seq = sock.next_seq
            if seq > len(self.pcm) // FRAME_BYTES:
                break
            data = self.pcm[(seq - 1) * FRAME_BYTES : seq * FRAME_BYTES]
            await sock.ws.send(seq.to_bytes(4, "big") + data)
            sock.next_seq = seq + 1
            sent += 1
            if pace and sent % 10 == 0:
                await asyncio.sleep(10 * FRAME_SECONDS / self.args.speed)
        return sent

    def watch_events(self, last_event_id: str | None = None) -> SseCapture:
        """Open the SSE stream of the meeting in the background."""
        capture = SseCapture()
        headers = {**self.headers, "Accept": "text/event-stream"}
        if last_event_id:
            headers["Last-Event-ID"] = last_event_id

        async def pump() -> None:
            try:
                timeout = httpx.Timeout(None, connect=15)
                url = f"/api/v1/meetings/{self.meeting_id}/events"
                async with (
                    httpx.AsyncClient(base_url=self.base, timeout=timeout) as client,
                    client.stream("GET", url, headers=headers) as response,
                ):
                    assert response.status_code == 200, response.status_code
                    capture.connected.set()
                    name, data, event_id = "message", [], None
                    async for line in response.aiter_lines():
                        if line.startswith("event:"):
                            name = line[6:].strip()
                        elif line.startswith("data:"):
                            data.append(line[5:].strip())
                        elif line.startswith("id:"):
                            event_id = line[3:].strip()
                        elif line == "" and data:
                            capture.events.append((time.monotonic(), name, json.loads("\n".join(data)), event_id))
                            name, data, event_id = "message", [], None
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - recorded for the report
                capture.error = f"{type(exc).__name__}: {exc}"

        capture.task = asyncio.create_task(pump())
        return capture

    @staticmethod
    async def stop_events(capture: SseCapture) -> None:
        """Close an SSE connection."""
        if capture.task:
            capture.task.cancel()
            await asyncio.gather(capture.task, return_exceptions=True)

    async def wait_status(self, targets: set[str], timeout: float) -> dict[str, Any]:
        """Poll the REST API until the meeting reaches one of the statuses."""
        deadline = time.monotonic() + timeout
        while True:
            meeting = await self.meeting()
            if meeting["status"] in targets:
                return meeting
            assert time.monotonic() < deadline, f"status stayed '{meeting['status']}' for {timeout}s"
            await asyncio.sleep(3)


async def run(args: argparse.Namespace) -> tuple[list[StepResult], dict[str, Any]]:
    """Execute every step in order."""
    r = Run(args)
    r.pcm = decode_pcm(args.audio)
    total_frames = len(r.pcm) // FRAME_BYTES
    total_seconds = total_frames * FRAME_SECONDS
    cut_frame = int(total_frames * 0.45)
    state: dict[str, Any] = {}

    async def health() -> str:
        body = expect(await r.client.get("/health/ready"), 200)
        return json.dumps(body.get("checks", body), ensure_ascii=False)

    async def start() -> str:
        session = await r.start_session(f"E2E live {time.strftime('%H:%M:%S')}")
        meeting = await r.meeting()
        assert meeting["status"] == "recording", meeting["status"]
        assert session["status"] == "active" and session["last_seq"] == 0
        state["capture"] = r.watch_events()
        await asyncio.wait_for(state["capture"].connected.wait(), 15)
        return f"meeting {r.meeting_id}, audio {total_seconds:.0f}s, {total_frames} frames"

    async def stream_first_part() -> str:
        sock = await r.open_socket()
        state["sock"] = sock
        await r.wait_flag(sock, "ready")
        assert sock.next_seq == 1, sock.next_seq
        sent = await r.send_frames(sock, cut_frame)
        deadline = time.monotonic() + 15
        while sock.acked < cut_frame - 100 and time.monotonic() < deadline:
            await asyncio.sleep(0.2)
        assert sock.acked > 0, "server acknowledged nothing"
        return f"sent {sent} frames, acked up to {sock.acked}, finals {len(sock.finals)}, partials {sock.partials}"

    async def draft_during_recording() -> str:
        sock: Socket = state["sock"]
        capture: SseCapture = state["capture"]
        deadline = time.monotonic() + 20
        while not capture.segments("draft") and time.monotonic() < deadline:
            await asyncio.sleep(0.5)
        assert sock.finals, "no final draft sentence arrived over the WebSocket"
        draft = capture.segments("draft")
        assert draft, "no draft segment arrived over SSE while recording"
        orders = [item["sequence_order"] for item in draft]
        assert orders == sorted(set(orders)), "draft segments out of order or repeated"
        assert "recording" in capture.statuses(), capture.statuses()
        first_text = draft[0]["content"][:60]
        return f"ws finals {len(sock.finals)}, sse draft segments {len(draft)}, first: {first_text!r}"

    async def drop_connection() -> str:
        sock: Socket = state["sock"]
        state["last_acked_before_drop"] = sock.acked
        await sock.ws.close()
        await asyncio.sleep(2)
        sessions = expect(await r.client.get("/api/v1/live/sessions", headers=r.headers), 200)
        mine = [s for s in sessions if s["meeting_id"] == r.meeting_id]
        assert mine, "open session not listed after the drop"
        assert mine[0]["status"] == "interrupted", mine[0]["status"]
        assert mine[0]["last_seq"] > 0
        state["server_last_seq"] = mine[0]["last_seq"]
        return f"status interrupted, server last_seq {mine[0]['last_seq']}, client last ack {sock.acked}"

    async def stay_disconnected() -> str:
        await asyncio.sleep(args.disconnect_seconds)
        meeting = await r.meeting()
        assert meeting["status"] == "recording", meeting["status"]
        capture: SseCapture = state["capture"]
        assert capture.task and not capture.task.done(), f"SSE stream closed during the outage: {capture.error}"
        return f"{args.disconnect_seconds}s offline; meeting still recording; SSE still open"

    async def resume() -> str:
        sock = await r.open_socket()
        await r.wait_flag(sock, "ready")
        assert sock.next_seq == state["server_last_seq"] + 1, (sock.next_seq, state["server_last_seq"])
        resent = cut_frame - sock.next_seq + 1
        offline_frames = int(args.disconnect_seconds / FRAME_SECONDS)
        state["sock"] = sock
        burst = await r.send_frames(sock, cut_frame + offline_frames, pace=False)
        sent = await r.send_frames(sock, total_frames)
        deadline = time.monotonic() + 20
        while sock.acked < total_frames - 50 and time.monotonic() < deadline:
            await asyncio.sleep(0.2)
        return f"server asked for frame {state['server_last_seq'] + 1}; resent {max(resent, 0)} unacknowledged frames, burst {burst} frames buffered during the outage, then {sent} more paced; acked {sock.acked}"

    async def finish_recording() -> str:
        sock: Socket = state["sock"]
        await sock.ws.send(json.dumps({"type": "finish"}))
        await asyncio.wait_for(sock.finished.wait(), 30)
        assert not sock.errors, sock.errors
        assert abs(sock.audio_seconds - total_seconds) <= 1.0, (sock.audio_seconds, total_seconds)
        state["draft_finals"] = len(sock.finals)
        return f"stored {sock.audio_seconds:.1f}s of {total_seconds:.1f}s; draft sentences over WS {len(sock.finals)}"

    async def finalize() -> str:
        first = expect(await r.client.post(f"/api/v1/meetings/{r.meeting_id}/live:finalize", headers=r.headers), 200)
        assert not first["discarded"] and first["audio_file_id"], first
        again = expect(await r.client.post(f"/api/v1/meetings/{r.meeting_id}/live:finalize", headers=r.headers), 200)
        assert again["audio_file_id"] == first["audio_file_id"], "finalize is not idempotent"
        state["finalized_at"] = time.monotonic()
        return f"status {first['status']}, audio file {first['audio_file_id']}, repeat call gave the same file"

    async def leave_page_and_wait() -> str:
        capture: SseCapture = state["capture"]
        deadline = time.monotonic() + 60
        while "transcribing" not in capture.statuses() and time.monotonic() < deadline:
            await asyncio.sleep(1)
        await r.stop_events(capture)
        left = capture.statuses()
        meeting = await r.wait_status({"ready", "failed"}, PROCESSING_TIMEOUT_SECONDS)
        assert meeting["status"] == "ready", f"{meeting['status']}: {meeting.get('failure_reason')}"
        state["processing_seconds"] = time.monotonic() - state["finalized_at"]
        state["first_capture"] = capture
        return f"closed the stream after {left}; processing still reached ready in {state['processing_seconds']:.0f}s"

    async def stream_events_were_complete() -> str:
        capture: SseCapture = state["first_capture"]
        statuses = capture.statuses()
        assert statuses[0] == "recording", statuses
        assert "uploaded" in statuses or "transcribing" in statuses, statuses
        return f"statuses seen before leaving: {statuses}"

    async def reopen_meeting_stream() -> str:
        capture = r.watch_events()
        deadline = time.monotonic() + 30
        while "ready" not in capture.statuses() and time.monotonic() < deadline:
            await asyncio.sleep(0.5)
        while time.monotonic() < deadline and not capture.segments("final"):
            await asyncio.sleep(0.5)
        await asyncio.sleep(1)
        await r.stop_events(capture)
        final = capture.segments("final")
        transcript = expect(await r.client.get(f"/api/v1/meetings/{r.meeting_id}/transcript", headers=r.headers), 200)
        assert not capture.segments("draft"), "draft segments sent for a meeting that already has the official transcript"
        assert len(final) == len(transcript), (len(final), len(transcript))
        assert [i["sequence_order"] for i in final] == sorted(i["sequence_order"] for i in transcript)
        state["transcript"] = transcript
        state["final_capture"] = capture
        batches = len(capture.of_kind("segment"))
        return f"{len(final)} official segments in {batches} batch(es); statuses {capture.statuses()}"

    async def resume_with_last_event_id() -> str:
        capture: SseCapture = state["final_capture"]
        ids = [event_id for _, event, _, event_id in capture.events if event == "segment" and event_id]
        assert ids, "segment events carry no id"
        marker = ids[0]
        _, revision, order = marker.split(":")
        again = r.watch_events(last_event_id=f"final:{revision}:{max(int(order) - 10, 0)}")
        await asyncio.sleep(4)
        await r.stop_events(again)
        resumed = again.segments("final")
        assert resumed, "no segments after Last-Event-ID"
        assert min(i["sequence_order"] for i in resumed) == max(int(order) - 10, 0) + 1
        return f"resumed after {revision}/{max(int(order) - 10, 0)} with {len(resumed)} segments, none repeated"

    async def official_content() -> str:
        transcript = state["transcript"]
        speakers = {s["speaker_label"] for s in transcript}
        assert len(speakers) >= 2, speakers
        meeting = await r.meeting()
        assert abs(meeting["duration_seconds"] - total_seconds) <= 3, (meeting["duration_seconds"], total_seconds)
        draft = expect(await r.client.get(f"/api/v1/meetings/{r.meeting_id}/draft-transcript", headers=r.headers), 200)
        assert draft == [], f"{len(draft)} draft segments remain after the official transcript exists"
        summary = expect(await r.client.get(f"/api/v1/meetings/{r.meeting_id}/summary", headers=r.headers), 200)
        assert summary.get("executive_summary"), "empty summary"
        return f"{len(speakers)} speakers, duration {meeting['duration_seconds']}s, draft endpoint empty, summary present"

    async def draft_quality() -> str:
        capture: SseCapture = state["first_capture"]
        draft_text = " ".join(item["content"] for item in capture.segments("draft"))
        final_text = " ".join(s["content"] for s in state["transcript"])
        reference, hypothesis = words(final_text), words(draft_text)
        assert hypothesis, "no draft text was captured before leaving"
        wer = word_error_rate(reference, hypothesis)
        r.metrics["draft_vs_official_wer"] = round(wer, 4)
        r.metrics["draft_words"] = len(hypothesis)
        r.metrics["official_words"] = len(reference)
        assert wer <= 0.30, f"draft differs from the official transcript by {wer:.1%} (limit 30%)"
        return f"draft {len(hypothesis)} words vs official {len(reference)} words, WER {wer:.1%}"

    async def closed_session_rejects() -> str:
        sock = await r.open_socket()
        await r.wait_flag(sock, "ready", timeout=10)
        codes = [e["code"] for e in sock.errors]
        assert codes == ["LIVE_SESSION_CLOSED"], (codes, sorted(sock.flags))
        return "a finished recording refuses new connections with LIVE_SESSION_CLOSED"

    async def bad_token_rejects() -> str:
        sock = await r.open_socket(token="not-a-token")
        await r.wait_flag(sock, "ready", timeout=10)
        assert sock.errors, "invalid token was accepted"
        return f"invalid token refused with {sock.errors[0]['code']}"

    async def newer_connection_replaces() -> str:
        session = expect(await r.client.post("/api/v1/live/sessions", headers=r.headers, json={"title": "E2E live replace"}), 201)
        spare = session["meeting_id"]
        state["spare"] = spare
        first = await r.open_socket(spare)
        await r.wait_flag(first, "ready")
        second = await r.open_socket(spare)
        await r.wait_flag(second, "ready")
        await r.wait_flag(first, "closed", timeout=10)
        assert "closed" in first.flags, "older connection stayed open"
        assert "closed" not in second.flags, "newer connection was closed too"
        await second.ws.close()
        return "the second connection replaced the first one, which was closed"

    async def empty_recording_discarded() -> str:
        spare = state["spare"]
        result = expect(await r.client.post(f"/api/v1/meetings/{spare}/live:finalize", headers=r.headers), 200)
        assert result["discarded"] is True and result["audio_file_id"] is None, result
        gone = await r.client.get(f"/api/v1/meetings/{spare}", headers=r.headers)
        assert gone.status_code == 404, gone.status_code
        return "a recording without audio is discarded and the meeting is gone"

    steps = [
        ("health", health),
        ("register and sign in", r.register),
        ("start live session", start),
        ("stream the first part over WebSocket", stream_first_part),
        ("draft transcript arrives while recording (WS and SSE)", draft_during_recording),
        ("drop the connection, session becomes interrupted", drop_connection),
        ("stay offline, meeting and SSE survive", stay_disconnected),
        ("reconnect, server asks for the missing frames, stream the rest", resume),
        ("finish recording, no audio lost", finish_recording),
        ("finalize starts processing and is idempotent", finalize),
        ("leave the page, processing still completes", leave_page_and_wait),
        ("events seen before leaving follow the lifecycle", stream_events_were_complete),
        ("reopen the meeting, official segments stream", reopen_meeting_stream),
        ("resume the stream with Last-Event-ID", resume_with_last_event_id),
        ("official transcript, duration, summary, draft cleared", official_content),
        ("draft is close to the official transcript", draft_quality),
        ("finished recording refuses new connections", closed_session_rejects),
        ("invalid token is refused", bad_token_rejects),
        ("newer connection replaces the older one", newer_connection_replaces),
        ("empty recording is discarded", empty_recording_discarded),
    ]
    for name, action in steps:
        ok = await r.step(name, action)
        if not ok and name in {"health", "register and sign in", "start live session"}:
            break
    sock = state.get("sock")
    if sock is not None:
        await sock.ws.close()
    await r.client.aclose()
    return r.results, r.metrics


def main(argv: list[str]) -> int:
    """Entry point; exits 1 when any step failed."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--base-url", default="http://localhost:8200")
    parser.add_argument("--speed", type=float, default=4.0, help="1 sends in real time")
    parser.add_argument("--disconnect-seconds", type=float, default=60.0)
    parser.add_argument("--report", type=Path, help="write the results as JSON")
    args = parser.parse_args(argv)
    if not args.audio.exists():
        print(f"audio not found: {args.audio.name}", file=sys.stderr)
        return 2
    results, metrics = asyncio.run(run(args))
    passed = sum(1 for item in results if item.ok)
    print(f"\n{passed}/{len(results)} steps passed")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "audio": args.audio.name,
            "speed": args.speed,
            "disconnect_seconds": args.disconnect_seconds,
            "metrics": metrics,
            "steps": [asdict(item) for item in results],
        }
        args.report.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
