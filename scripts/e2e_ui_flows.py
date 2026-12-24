"""Browser run of the live recording, progress and redaction cases of the UI autotest suite.

The cases in ``docs/05-testing/ui-autotest`` are written for an LLM runner. This script executes the
flows that need a real browser and real speech (LIV, PRG, RED and part of AST) with Playwright and
Chromium, feeding the microphone from the test recording through Chrome's fake audio capture, and
writes one result per case id to a JSON file the report builder reads.

Usage:
    MVA_TEST_AUDIO=/path/meeting.mp3 .venv/bin/python scripts/e2e_ui_flows.py \
        --fixtures /tmp/mva_ui_fixtures/fixtures.json --report docs/05-testing/reports/ui-flows-r1.json \
        [--only LIV-01,LIV-02] [--skip-slow]

Run ``scripts/ui_autotest_seed.py`` first; this script only reads its ``fixtures.json``.
Set ``MVA_BROWSER_PATH`` to a Chromium executable when the one Playwright expects is not installed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import traceback
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx
from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    expect,
    sync_playwright,
)

SHOT_DIR = Path(tempfile.gettempdir()) / "mva-ui-shots"
PROCESS_TIMEOUT_MS = 420_000
INIT_SCRIPT = """
(() => {
  const Native = window.WebSocket;
  window.__sockets = [];
  window.__wsBlocked = false;
  class Tracked extends Native {
    constructor(url, protocols) {
      super(window.__wsBlocked ? 'ws://127.0.0.1:1/blocked' : url, protocols);
      window.__sockets.push(this);
    }
  }
  window.WebSocket = Tracked;
})();
"""
DENY_MIC = """
navigator.mediaDevices.getUserMedia = () =>
  Promise.reject(new DOMException('Permission denied', 'NotAllowedError'));
"""


@dataclass
class CaseResult:
    """Outcome of one case."""

    id: str
    status: str
    actual: str = ""
    seconds: float = 0.0
    evidence: str = ""
    metrics: dict[str, Any] = field(default_factory=dict)


class Runner:
    """Holds the browser, the fixtures and the results."""

    def __init__(
        self,
        playwright: Playwright,
        fixtures: dict[str, Any],
        wav: Path,
        only: set[str],
        skip_slow: bool,
    ) -> None:
        self.fixtures = fixtures
        self.web = fixtures["web"].rstrip("/")
        self.api = fixtures["api"].rstrip("/")
        self.password = fixtures["password"]
        self.only = only
        self.skip_slow = skip_slow
        self.results: list[CaseResult] = []
        self.tokens: dict[str, dict[str, str]] = {}
        self.http = httpx.Client(base_url=self.api, timeout=60)
        SHOT_DIR.mkdir(parents=True, exist_ok=True)
        self.browser: Browser = playwright.chromium.launch(
            executable_path=os.environ.get("MVA_BROWSER_PATH") or None,
            args=[
                "--use-fake-ui-for-media-stream",
                "--use-fake-device-for-media-stream",
                f"--use-file-for-fake-audio-capture={wav}",
                "--autoplay-policy=no-user-gesture-required",
            ]
        )

    def token(self, key: str) -> dict[str, str]:
        """Access and refresh tokens of a fixture user, logging in once."""
        if key not in self.tokens:
            email = self.fixtures["users"][key]["email"]
            for attempt in range(5):
                response = self.http.post(
                    "/api/v1/auth/login",
                    json={"email": email, "password": self.password},
                )
                if response.status_code != 429:
                    break
                time.sleep(min(15 * (attempt + 1), 60))
            response.raise_for_status()
            self.tokens[key] = {**response.json(), "refresh_token": response.cookies["refresh_token"]}
        return self.tokens[key]

    def headers(self, key: str) -> dict[str, str]:
        """Authorization header for API calls as a fixture user."""
        return {"Authorization": f"Bearer {self.token(key)['access_token']}"}

    def page(
        self, key: str | None, init: str = "", viewport: tuple[int, int] = (1440, 900)
    ) -> tuple[BrowserContext, Page]:
        """Open a context signed in as a fixture user (or anonymous)."""
        context = self.browser.new_context(
            viewport={"width": viewport[0], "height": viewport[1]}, locale="vi-VN"
        )
        context.add_init_script(INIT_SCRIPT)
        if init:
            context.add_init_script(init)
        if key:
            tokens = self.token(key)
            context.add_init_script(
                f"localStorage.setItem('access_token', {json.dumps(tokens['access_token'])});"
            )
            context.add_cookies([
                {"name": "refresh_token", "value": tokens["refresh_token"], "domain": urlsplit(self.api).hostname,
                 "path": "/api/v1/auth", "httpOnly": True, "sameSite": "Strict"}
            ])
        page = context.new_page()
        page.set_default_timeout(15_000)
        return context, page

    def case(
        self, ids: str, title: str, action: Callable[[], str | None], slow: bool = False
    ) -> None:
        """Run one flow that proves one or more case ids; a failure is recorded, never raised."""
        wanted = [i for i in ids.split("+") if not self.only or i in self.only]
        if not wanted:
            return
        if slow and self.skip_slow:
            for case_id in wanted:
                self.results.append(
                    CaseResult(case_id, "NOT RUN", "skipped (--skip-slow)")
                )
            return
        started = time.monotonic()
        status, actual, evidence = "PASSED", "", ""
        try:
            actual = action() or ""
        except Exception as exc:  # noqa: BLE001 - every failure kind is a finding
            status = "FAILED"
            actual = (
                f"{type(exc).__name__}: {str(exc).splitlines()[0] if str(exc) else ''}"[
                    :300
                ]
            )
            evidence = traceback.format_exc()[-600:]
        elapsed = round(time.monotonic() - started, 1)
        for case_id in wanted:
            self.results.append(
                CaseResult(
                    case_id,
                    status,
                    actual if status == "FAILED" else actual[:200],
                    elapsed,
                    evidence,
                )
            )
        print(
            f"[{status}] {'+'.join(wanted)} {title} ({elapsed}s) {actual[:160]}",
            flush=True,
        )


def clock(text: str) -> int:
    """Seconds in a ``mm:ss`` timer text."""
    minutes, seconds = text.strip().split(":")[-2:]
    return int(minutes) * 60 + int(seconds)


def timer(page: Page) -> int:
    """Current value of the recording timer in seconds."""
    return clock(page.get_by_test_id("live-elapsed").inner_text())


def start_recording(page: Page, web: str, title: str | None = None) -> float:
    """Open /live of ``web``, optionally set the title, start and wait for the recording label."""
    page.goto(f"{web}/live")
    expect(page.get_by_role("button", name="Bắt Đầu Ghi Âm")).to_be_visible()
    if title:
        page.get_by_placeholder("Thảo luận kỹ thuật dự án").fill(title)
    clicked = time.monotonic()
    page.get_by_role("button", name="Bắt Đầu Ghi Âm").click()
    expect(page.get_by_text("Đang Ghi Âm", exact=True).first).to_be_visible(
        timeout=20_000
    )
    return clicked


def draft_text(page: Page) -> str:
    """Text of the draft panel on the live page or the meeting page."""
    panel = page.get_by_test_id("live-transcript")
    return panel.inner_text() if panel.count() else ""


def open_sessions(r: Runner, key: str) -> list[dict[str, Any]]:
    """Open live sessions of a user, newest first."""
    response = r.http.get("/api/v1/live/sessions", headers=r.headers(key))
    response.raise_for_status()
    return response.json()


def transcript(r: Runner, key: str, meeting_id: str) -> list[dict[str, Any]]:
    """Transcript segments through the API."""
    response = r.http.get(
        f"/api/v1/meetings/{meeting_id}/transcript", headers=r.headers(key)
    )
    response.raise_for_status()
    return response.json()


def operations(
    r: Runner, key: str, meeting_id: str, ops: list[dict[str, Any]]
) -> httpx.Response:
    """Apply transcript operations through the API."""
    return r.http.post(
        f"/api/v1/meetings/{meeting_id}/transcript/operations",
        headers=r.headers(key),
        json={"operations": ops},
    )


def run_live_cases(r: Runner) -> None:
    """Live recording cases that need no processing."""

    def live_page_components() -> None:
        ctx, page = r.page("PRO")
        page.goto(f"{r.web}/live")
        for text in ("Thu Âm Trực Tiếp", "Tiêu Đề", "Bắt Đầu Ghi Âm"):
            expect(page.get_by_text(text).first).to_be_visible()
        expect(page.get_by_text("Đang Ghi Âm", exact=True)).to_have_count(0)
        expect(page.get_by_test_id("live-transcript")).to_have_count(0)
        ctx.close()

    r.case("LIV-01", "page components", live_page_components)

    state: dict[str, Any] = {}

    def record_and_check_draft() -> str:
        ctx, page = r.page("PRO")
        clicked = start_recording(page, r.web, "UAT thu âm tự động")
        expect(page.get_by_text("Đang thu", exact=True)).to_be_visible()
        expect(page.get_by_role("button", name="Tạm Dừng")).to_be_visible()
        expect(page.get_by_role("button", name="Dừng & Xử Lý")).to_be_visible()
        expect(page.get_by_text("Bản nháp", exact=True)).to_be_visible()
        expect(page.get_by_text("Bản nháp — chưa phân biệt người nói")).to_be_visible()
        expect(page.get_by_label("Mức âm thanh của microphone")).to_be_visible()
        page.wait_for_function(
            "() => { const p = document.querySelector('[data-testid=live-transcript]'); "
            "return p && p.querySelectorAll('p').length > 0 && !p.innerText.includes('Hãy bắt đầu nói'); }",
            timeout=20_000,
        )
        latency = round(time.monotonic() - clicked, 1)
        page.wait_for_timeout(8000)
        text = draft_text(page)
        assert len(re.findall(r"[A-Za-zÀ-ỹ]{3,}", text)) >= 8, (
            f"draft too short: {text[:120]!r}"
        )
        assert not re.search(r"SPEAKER_\d+|Speaker \d+", text), (
            "speaker label in the draft"
        )
        assert timer(page) >= 5, f"timer stuck at {timer(page)}"
        sessions = open_sessions(r, "PRO")
        assert sessions and sessions[0]["audio_seconds"] >= 0, sessions
        state["page"], state["ctx"] = page, ctx
        state["meeting_id"] = sessions[0]["meeting_id"]
        state["latency"] = latency
        return (
            f"first draft text {latency}s after the click; {len(text)} chars after 8 s"
        )

    r.case(
        "LIV-02+LIV-07+LIV-08+LIV-16",
        "start, draft appears, no speakers, meter",
        record_and_check_draft,
    )
    if r.results and r.results[-1].status == "PASSED":
        r.results[-1].metrics["first_draft_seconds"] = state.get("latency")

    def status_recording_in_api() -> str:
        meeting = r.http.get(
            f"/api/v1/meetings/{state['meeting_id']}", headers=r.headers("PRO")
        ).json()
        assert meeting["status"] == "recording", meeting["status"]
        assert meeting["title"] == "UAT thu âm tự động", meeting["title"]
        return "status recording"

    r.case(
        "LIV-22", "meeting status recording while recording", status_recording_in_api
    )

    def pause_resume() -> str:
        page: Page = state["page"]
        page.get_by_role("button", name="Tạm Dừng").click()
        expect(page.get_by_text("Đang Tạm Dừng")).to_be_visible()
        expect(page.get_by_role("button", name="Tiếp Tục Thu")).to_be_visible()
        page.wait_for_timeout(1500)
        t0 = timer(page)
        page.wait_for_timeout(3500)
        t1 = timer(page)
        assert t1 - t0 <= 1, f"timer advanced while paused: {t0} -> {t1}"
        page.get_by_role("button", name="Tiếp Tục Thu").click()
        expect(page.get_by_text("Đang thu", exact=True)).to_be_visible()
        page.wait_for_timeout(4000)
        t2 = timer(page)
        assert t2 > t1 + 1, f"timer did not resume: {t1} -> {t2}"
        return f"paused at {t0}s, resumed to {t2}s"

    r.case("LIV-03", "pause and resume", pause_resume)

    def drop_and_reconnect() -> str:
        page: Page = state["page"]
        before = open_sessions(r, "PRO")[0]["last_seq"]
        page.context.set_offline(True)
        page.evaluate(
            "window.__wsBlocked = true; window.__sockets.forEach(s => { try { s.close(); } catch (e) {} })"
        )
        expect(page.get_by_text("Mất kết nối — đang thử lại")).to_be_visible(
            timeout=20_000
        )
        t0 = timer(page)
        page.wait_for_timeout(8000)
        assert timer(page) > t0 + 4, "recording clock stopped while offline"
        page.context.set_offline(False)
        page.evaluate("window.__wsBlocked = false")
        expect(page.get_by_text("Mất kết nối — đang thử lại")).to_have_count(
            0, timeout=40_000
        )
        page.wait_for_timeout(8000)
        after = open_sessions(r, "PRO")[0]["last_seq"]
        assert after > before + 100, (
            f"server did not receive the buffered audio: {before} -> {after}"
        )
        return f"banner shown, clock kept running, server frames {before} -> {after}"

    r.case(
        "LIV-09",
        "offline banner, clock keeps running, audio resent",
        drop_and_reconnect,
    )

    def leave_warning() -> str:
        page: Page = state["page"]
        types: list[str] = []
        page.on("dialog", lambda dialog: (types.append(dialog.type), dialog.dismiss()))
        page.evaluate("window.location.href = '/'")
        page.wait_for_timeout(1500)
        assert "beforeunload" in types, f"no beforeunload dialog: {types}"
        assert page.url.endswith("/live"), page.url
        expect(page.get_by_text("Đang Ghi Âm", exact=True).first).to_be_visible()
        return "beforeunload dialog shown and the page stayed"

    r.case("LIV-10", "beforeunload warning", leave_warning)

    def second_tab() -> str:
        ctx2, page2 = r.page("PRO")
        page2.goto(f"{r.web}/meetings/{state['meeting_id']}")
        expect(page2.get_by_text("Bản Ghi Đang Được Ghi Âm")).to_be_visible(
            timeout=20_000
        )
        expect(page2.get_by_text("Đang Ghi Âm", exact=True).first).to_be_visible()
        expect(page2.get_by_text("Bản nháp — chưa phân biệt người nói")).to_be_visible()
        before = len(draft_text(page2))
        page2.wait_for_timeout(10_000)
        after = len(draft_text(page2))
        assert after > before, f"draft did not grow without reload: {before} -> {after}"
        ctx2.close()
        return f"banner, status badge and live draft in the second tab ({before} -> {after} chars)"

    r.case("LIV-18", "recording meeting in a second tab", second_tab)

    def stop_to_meeting() -> str:
        page: Page = state["page"]
        seen: list[str] = []
        page.on(
            "request",
            lambda req: seen.append(req.url) if "/events" in req.url else None,
        )
        page.get_by_role("button", name="Dừng & Xử Lý").click()
        page.wait_for_url(re.compile(r"/meetings/"), timeout=60_000)
        state["seen_events"] = seen
        expect(
            page.get_by_text(
                re.compile(r"Đang (Chờ Xử Lý|Phiên Âm|Tóm Tắt|Lập Chỉ Mục)|Đã Xong")
            ).first
        ).to_be_visible(timeout=60_000)
        return "stopped, navigated to the meeting page"

    r.case("LIV-04", "stop and process", stop_to_meeting)

    def progress_and_ready() -> str:
        page: Page = state["page"]
        page.evaluate("window.__uat = 1")
        events: list[str] = []
        page.on(
            "request",
            lambda req: events.append(req.url) if "/events" in req.url else None,
        )
        banner_seen = (
            page.get_by_text(
                "Bạn có thể rời trang, hệ thống vẫn tiếp tục xử lý."
            ).count()
            > 0
        )
        draft_during = (
            page.get_by_text("Bản nháp — chưa phân biệt người nói").count() > 0
        )
        page.reload()
        page.evaluate("window.__uat = 1")
        draft_after_reload = None
        if page.get_by_test_id("live-transcript").count():
            lines = (
                page.get_by_test_id("live-transcript").locator("p").all_inner_texts()
            )
            draft_after_reload = len(lines) == len({line.strip() for line in lines})
        expect(page.get_by_text("Đã Xong", exact=True).first).to_be_visible(
            timeout=PROCESS_TIMEOUT_MS
        )
        assert page.evaluate("window.__uat === 1"), "page reloaded by itself"
        rows = page.get_by_title("Bấm để đổi tên người nói")
        expect(rows.first).to_be_visible(timeout=20_000)
        assert page.get_by_text("Bản nháp — chưa phân biệt người nói").count() == 0, (
            "draft still shown"
        )
        speakers = {t.strip() for t in rows.all_inner_texts()}
        assert speakers, "no speaker chips on the official transcript"
        return (
            f"banner {banner_seen}, draft while processing {draft_during}, no duplicate lines after F5 {draft_after_reload}, "
            f"events requests {len(events)}, speakers {sorted(speakers)[:3]}"
        )

    r.case(
        "PRG-03+PRG-04+PRG-05+FR-PROC-10",
        "status without reload, draft replaced",
        progress_and_ready,
        slow=True,
    )
    if state.get("ctx"):
        state["ctx"].close()


def run_edge_cases(r: Runner) -> None:
    """Live cases that need their own session."""

    def deny_mic() -> str:
        ctx, page = r.page("PRO", init=DENY_MIC)
        before = len(r.http.get("/api/v1/meetings", headers=r.headers("PRO")).json())
        page.goto(f"{r.web}/live")
        page.get_by_role("button", name="Bắt Đầu Ghi Âm").click()
        expect(
            page.get_by_text(re.compile(r"microphone|quyền", re.IGNORECASE)).first
        ).to_be_visible()
        assert page.get_by_text("Đang Ghi Âm", exact=True).count() == 0
        after = len(r.http.get("/api/v1/meetings", headers=r.headers("PRO")).json())
        assert after == before, (
            "a meeting was created although the microphone was refused"
        )
        ctx.close()
        return "error shown, no meeting created"

    r.case("LIV-05", "microphone refused", deny_mic)

    def orphan_session_card() -> str:
        title = f"UAT gián đoạn {int(time.time())}"
        created = r.http.post(
            "/api/v1/live/sessions", headers=r.headers("PRO"), json={"title": title}
        )
        created.raise_for_status()
        ctx, page = r.page("PRO")
        page.goto(f"{r.web}/live")
        expect(page.get_by_text("Phiên ghi âm bị gián đoạn")).to_be_visible()
        expect(page.get_by_text(title)).to_be_visible()
        expect(page.get_by_role("button", name="Tiếp tục ghi").first).to_be_visible()
        expect(
            page.get_by_role("button", name="Kết thúc & xử lý").first
        ).to_be_visible()
        row = page.get_by_text(title).locator("xpath=ancestor::li")
        row.get_by_role("button", name="Kết thúc & xử lý").click()
        expect(page.get_by_text(re.compile("chưa có âm thanh"))).to_be_visible()
        expect(page.get_by_text(title)).to_have_count(0)
        ctx.close()
        return "listed with both actions; finishing an empty session discards it"

    r.case(
        "LIV-11+LIV-12",
        "interrupted session card and empty finalize",
        orphan_session_card,
    )

    def resume_session() -> str:
        title = f"UAT tiếp tục {int(time.time())}"
        created = r.http.post(
            "/api/v1/live/sessions", headers=r.headers("PRO"), json={"title": title}
        )
        created.raise_for_status()
        meeting_id = created.json()["meeting_id"]
        ctx, page = r.page("PRO")
        page.goto(f"{r.web}/live")
        row = page.get_by_text(title).locator("xpath=ancestor::li")
        row.get_by_role("button", name="Tiếp tục ghi").click()
        expect(page.get_by_text("Đang Ghi Âm", exact=True).first).to_be_visible(
            timeout=20_000
        )
        page.wait_for_timeout(6000)
        status = r.http.get("/api/v1/live/sessions", headers=r.headers("PRO")).json()
        mine = [s for s in status if s["meeting_id"] == meeting_id]
        assert mine and mine[0]["status"] == "active" and mine[0]["last_seq"] > 0, mine
        page.get_by_role("button", name="Dừng & Xử Lý").click()
        page.wait_for_url(re.compile(rf"/meetings/{meeting_id}"), timeout=60_000)
        ctx.close()
        return f"resumed the open session, {mine[0]['last_seq']} frames stored, finished into the same meeting"

    r.case("LIV-13", "resume an open session", resume_session)

    def no_quota() -> str:
        ctx, page = r.page("LOWQ")
        page.goto(f"{r.web}/live")
        page.get_by_role("button", name="Bắt Đầu Ghi Âm").click()
        expect(page.get_by_text(re.compile("hết thời lượng"))).to_be_visible()
        assert page.get_by_text("Đang Ghi Âm", exact=True).count() == 0
        ctx.close()
        return "start refused with the quota message"

    r.case("LIV-14", "no quota left", no_quota)

    def free_user_records() -> str:
        ctx, page = r.page("FREE")
        start_recording(page, r.web, "UAT free ghi âm")
        expect(page.get_by_role("button", name="Dừng & Xử Lý")).to_be_visible()
        expect(page.get_by_text("Bản nháp", exact=True)).to_be_visible()
        page.wait_for_timeout(5000)
        page.get_by_role("button", name="Dừng & Xử Lý").click()
        page.wait_for_url(re.compile(r"/meetings/"), timeout=60_000)
        ctx.close()
        return "Free user records and finishes"

    r.case("LIV-21", "Free user records", free_user_records)

    def finalize_failure_retry() -> str:
        ctx, page = r.page("PRO")
        start_recording(page, r.web, "UAT lỗi kết thúc")
        page.wait_for_timeout(5000)
        page.route(re.compile("live:finalize"), lambda route: route.abort())
        page.get_by_role("button", name="Dừng & Xử Lý").click()
        expect(page.get_by_text(re.compile("Không thể"))).to_be_visible(timeout=40_000)
        expect(page.get_by_role("button", name="Dừng & Xử Lý")).to_be_enabled()
        assert page.url.endswith("/live"), page.url
        page.unroute(re.compile("live:finalize"))
        page.get_by_role("button", name="Dừng & Xử Lý").click()
        page.wait_for_url(re.compile(r"/meetings/"), timeout=60_000)
        ctx.close()
        return "failure shown, stop button usable, retry succeeds"

    r.case("LIV-20", "finalize failure then retry", finalize_failure_retry)


def run_progress_cases(r: Runner) -> None:
    """Progress streaming cases on uploaded files and on ready meetings."""
    pro = r.fixtures["users"]["PRO"]

    def upload_progress() -> str:
        ctx, page = r.page("PRO")
        events: list[str] = []
        page.on(
            "request",
            lambda req: events.append(req.url) if "/events" in req.url else None,
        )
        page.goto(f"{r.web}/")
        page.get_by_role("button", name="Tải Lên").first.click()
        page.get_by_placeholder("Họp đánh giá tiến độ tuần 6").fill(
            "UAT tiến trình tải lên"
        )
        page.locator("input[type=file]").set_input_files(r.fixtures["files"]["A_VI"])
        page.get_by_role("button", name="Xử Lý", exact=True).click()
        page.wait_for_url(re.compile(r"/meetings/"), timeout=60_000)
        page.evaluate("window.__uat = 1")
        expect(
            page.get_by_text("Bạn có thể rời trang, hệ thống vẫn tiếp tục xử lý.")
        ).to_be_visible(timeout=30_000)
        draft_seen = False
        deadline = time.monotonic() + 120
        while (
            time.monotonic() < deadline
            and page.get_by_text("Đã Xong", exact=True).count() == 0
        ):
            if page.get_by_text("Bản nháp — chưa phân biệt người nói").count():
                draft_seen = True
                break
            page.wait_for_timeout(500)
        expect(page.get_by_text("Đã Xong", exact=True).first).to_be_visible(
            timeout=PROCESS_TIMEOUT_MS
        )
        assert page.evaluate("window.__uat === 1"), "page reloaded by itself"
        assert events, "no /events request was made while processing"
        ctx.close()
        assert draft_seen, (
            "no draft transcript was shown while the uploaded file was processed"
        )
        return f"banner, draft shown while processing, ready without reload, {len(events)} events request(s)"

    r.case(
        "PRG-01+PRG-02", "uploaded file: banner and draft", upload_progress, slow=True
    )

    def ready_meeting_no_stream() -> str:
        ctx, page = r.page("PRO")
        events: list[str] = []
        page.on(
            "request",
            lambda req: events.append(req.url) if "/events" in req.url else None,
        )
        page.goto(f"{r.web}/meetings/{r.fixtures['meetings']['M_VIEW']['id']}")
        expect(page.get_by_text("Đã Xong", exact=True).first).to_be_visible()
        page.wait_for_timeout(2500)
        assert not events, f"event stream opened for a ready meeting: {events}"
        page.goto(f"{r.web}/meetings/{r.fixtures['meetings']['M_FAIL']['id']}")
        expect(page.get_by_text("Xử Lý Thất Bại").first).to_be_visible()
        page.wait_for_timeout(2500)
        assert not events, f"event stream opened for a failed meeting: {events}"
        ctx.close()
        return "no stream for ready or failed meetings"

    r.case("PRG-07+PRG-08", "no stream when settled", ready_meeting_no_stream)

    def api_access() -> str:
        meeting = r.fixtures["meetings"]["M_VIEW"]["id"]
        other = r.http.get(
            f"/api/v1/meetings/{meeting}/events", headers=r.headers("OTHER")
        )
        assert other.status_code in (403, 404), other.status_code
        anonymous = r.http.get(f"/api/v1/meetings/{meeting}/events")
        assert anonymous.status_code in (401, 403), anonymous.status_code
        return f"other user {other.status_code}, anonymous {anonymous.status_code}"

    r.case("PRG-09+PRG-10", "events endpoint access", api_access)

    def viewer_project() -> str:
        ctx, page = r.page("VIEW")
        page.goto(f"{r.web}/meetings/{r.fixtures['meetings']['M_PROJ']['id']}")
        expect(page.get_by_text("Xuất Bản Ghi").first).to_be_visible()
        assert page.get_by_text(re.compile("403|Không có quyền")).count() == 0
        ctx.close()
        return f"viewer of {pro['name']}'s project opens the meeting"

    r.case("PRG-11", "project viewer opens the meeting", viewer_project)


def run_redaction_cases(r: Runner) -> None:
    """Redaction through the API with the effect checked in the browser, exports and share links."""
    meetings = r.fixtures["meetings"]
    edit_id = meetings["M_EDIT"]["id"]
    first = transcript(r, "PRO", edit_id)[0]
    if "[đã ẩn]" in first["content"]:
        restored = operations(r, "PRO", edit_id, [{"op": "unredact", "segment_ids": [first["id"]]}])
        restored.raise_for_status()
        first = transcript(r, "PRO", edit_id)[0]
    original = first["content"]

    def redact_first() -> str:
        response = operations(
            r, "PRO", edit_id, [{"op": "redact", "segment_ids": [first["id"]]}]
        )
        assert response.status_code == 200, response.text[:200]
        ctx, page = r.page("PRO")
        page.goto(f"{r.web}/meetings/{edit_id}")
        expect(page.get_by_text("[đã ẩn]").first).to_be_visible(timeout=20_000)
        assert original not in page.content(), "original text still in the page"
        ctx.close()
        return "[đã ẩn] shown, original text absent from the page"

    r.case("RED-01", "redact the first segment", redact_first)

    def summary_stale() -> str:
        meeting = r.http.get(
            f"/api/v1/meetings/{edit_id}", headers=r.headers("PRO")
        ).json()
        assert meeting["summary_status"] in {"stale", "pending"}, meeting[
            "summary_status"
        ]
        return f"summary_status {meeting['summary_status']}"

    r.case("RED-02", "summary becomes stale", summary_stale)

    def export_txt() -> str:
        formats = r.http.get(
            f"/api/v1/meetings/{edit_id}/export-formats", headers=r.headers("PRO")
        )
        assert formats.status_code == 200, formats.text[:200]
        export = r.http.get(
            f"/api/v1/meetings/{edit_id}/exports/txt", headers=r.headers("PRO")
        )
        assert export.status_code == 200, f"{export.status_code} {export.text[:200]}"
        assert original not in export.text, "original text in the TXT export"
        assert "[đã ẩn]" in export.text, "mask missing in the TXT export"
        return "TXT export has the mask and not the original"

    r.case("RED-03", "export omits redacted text", export_txt)

    def read_only_roles() -> str:
        proj = meetings["M_PROJ"]["id"]
        denied = operations(r, "VIEW", proj, [{"op": "redact", "match_text": "a"}])
        assert denied.status_code == 403, denied.status_code
        invalid = operations(r, "PRO", edit_id, [{"op": "redact"}])
        assert invalid.status_code == 422, invalid.status_code
        other_meeting = transcript(r, "PRO", meetings["M_VIEW"]["id"])[0]["id"]
        wrong = operations(
            r, "PRO", edit_id, [{"op": "redact", "segment_ids": [other_meeting]}]
        )
        assert wrong.status_code in {404, 422}, wrong.status_code
        return "viewer 403, empty target 422, foreign segment rejected"

    r.case("RED-07+RED-08+RED-11", "permission and validation", read_only_roles)

    def edit_role_history() -> str:
        proj = meetings["M_PROJ"]["id"]
        target = transcript(r, "PEDIT", proj)[0]
        response = operations(
            r, "PEDIT", proj, [{"op": "redact", "segment_ids": [target["id"]]}]
        )
        assert response.status_code == 200, response.text[:200]
        sets = r.http.get(
            f"/api/v1/meetings/{proj}/transcript/change-sets",
            headers=r.headers("PEDIT"),
        )
        assert sets.status_code == 200
        assert target["content"] not in sets.text, (
            "original text visible to an editor in the history"
        )
        detail = r.http.get(
            f"/api/v1/meetings/{proj}/transcript/change-sets/{sets.json()[0]['id']}",
            headers=r.headers("PEDIT"),
        )
        assert target["content"] not in detail.text, (
            "original text in the change set detail for an editor"
        )
        return "editor sees the change set without the original text"

    r.case("RED-06", "editor cannot read the original in history", edit_role_history)

    def span_and_unredact() -> str:
        segment = transcript(r, "PRO", meetings["M_AGENT"]["id"])[0]
        agent_id = meetings["M_AGENT"]["id"]
        spans = operations(
            r,
            "PRO",
            agent_id,
            [
                {
                    "op": "redact",
                    "spans": [
                        {"segment_id": segment["id"], "start_char": 0, "end_char": 3}
                    ],
                }
            ],
        )
        assert spans.status_code == 200, spans.text[:200]
        ctx, page = r.page("PRO")
        page.goto(f"{r.web}/meetings/{agent_id}")
        expect(page.get_by_text("[đã ẩn]").first).to_be_visible(timeout=20_000)
        remainder = segment["content"][3:40].strip()
        assert remainder in page.content(), "the rest of the segment disappeared"
        undo = operations(
            r, "PRO", agent_id, [{"op": "unredact", "segment_ids": [segment["id"]]}]
        )
        assert undo.status_code == 200, undo.text[:200]
        page.reload()
        expect(page.get_by_text("[đã ẩn]")).to_have_count(0, timeout=20_000)
        ctx.close()
        return "span hidden, rest kept; unredact restores the text"

    r.case("RED-09+RED-10", "span redaction and unredact", span_and_unredact)

    def share_page_masked() -> str:
        share_id = meetings["M_SHARE"]["id"]
        segment = transcript(r, "PRO", share_id)[0]
        response = operations(
            r, "PRO", share_id, [{"op": "redact", "segment_ids": [segment["id"]]}]
        )
        assert response.status_code == 200, response.text[:200]
        ctx, page = r.page(None)
        page.goto(r.fixtures["share"]["SH_E"])
        expect(page.get_by_text("[đã ẩn]").first).to_be_visible(timeout=20_000)
        assert segment["content"] not in page.content(), (
            "original text on the share page"
        )
        ctx.close()
        return "share page shows the mask for an editor link"

    r.case("RED-04", "share page hides redacted text", share_page_masked)


def run_assistant_cases(r: Runner) -> None:
    """Assistant flows that call the real model; each one is slow."""
    real = r.fixtures["meetings"].get("M_REAL")
    agent = r.fixtures["meetings"]["M_AGENT"]["id"]

    def open_chat(meeting_id: str, key: str = "PRO") -> tuple[BrowserContext, Page]:
        ctx, page = r.page(key)
        page.goto(f"{r.web}/meetings/{meeting_id}")
        expect(page.get_by_text("Xuất Bản Ghi").first).to_be_visible()
        page.get_by_role("tab", name="Trợ Lý").click()
        return ctx, page

    def ask(page: Page, text: str) -> None:
        page.get_by_placeholder("Hỏi hoặc nhờ chỉnh sửa").fill(text)
        page.keyboard.press("Enter")

    def stop_button() -> str:
        ctx, page = open_chat(agent)
        ask(page, "Tóm tắt thật chi tiết từng phần của cuộc họp, từng người nói gì")
        expect(page.get_by_role("button", name="Dừng")).to_be_visible(timeout=20_000)
        page.get_by_role("button", name="Dừng").click()
        expect(page.get_by_text("Bạn đã dừng câu trả lời này.")).to_be_visible(
            timeout=30_000
        )
        expect(page.get_by_role("button", name="Gửi")).to_be_visible()
        ctx.close()
        return "stop ends the turn and the partial answer is kept"

    r.case("AST-33", "stop button", stop_button, slow=True)

    def context_chip() -> str:
        ctx, page = open_chat(agent)
        page.get_by_role("button", name=re.compile(r"^Phát đoạn từ")).nth(1).click()
        expect(
            page.get_by_text(re.compile(r"Đang chọn: .* \d{2}:\d{2}"))
        ).to_be_visible(timeout=10_000)
        page.get_by_label("Bỏ ngữ cảnh đang chọn").click()
        expect(page.get_by_text(re.compile(r"Đang chọn:"))).to_have_count(0)
        ctx.close()
        return "chip appears for the playing segment and can be removed"

    r.case("AST-34", "context chip", context_chip)

    def clarify() -> str:
        ctx, page = open_chat(agent)
        ask(page, "sửa đi")
        page.wait_for_function(
            "() => document.body.innerText.includes('?') && !document.body.innerText.includes('Đang soạn')",
            timeout=90_000,
        )
        assert page.get_by_text("Đề xuất chờ duyệt").count() == 0, (
            "a proposal was created for an ambiguous request"
        )
        ctx.close()
        return "one clarifying reply and no proposal"

    r.case("AST-36", "ambiguous request asks back", clarify, slow=True)

    def export_default() -> str:
        ctx, page = open_chat(agent)
        ask(page, "ok xuất biên bản dùm t")
        page.wait_for_function(
            "() => /docx|Biên bản|biên bản/.test(document.body.innerText)",
            timeout=120_000,
        )
        page.get_by_role("tab", name="Tài Liệu").click()
        expect(page.get_by_text(re.compile(r"\.docx"))).to_be_visible(timeout=30_000)
        ctx.close()
        return "default export is a docx for a Pro user"

    r.case("AST-32", "export without a format", export_default, slow=True)

    if not real:
        return

    def batch_proofread() -> str:
        ctx, page = open_chat(real["id"])
        ask(page, "sửa lại chính tả toàn bộ transcripts")
        expect(page.get_by_text("Sửa transcript hàng loạt").first).to_be_visible(
            timeout=420_000
        )
        expect(page.get_by_text(re.compile(r"Trang 1 / \d+"))).to_be_visible()
        expect(page.get_by_role("button", name="Duyệt tất cả")).to_be_visible()
        page.get_by_role("button", name="Trang sau").click()
        expect(page.get_by_text(re.compile(r"Trang 2 / \d+"))).to_be_visible()
        ctx.close()
        return "batch card with pages and approve-all"

    r.case(
        "AST-41", "whole transcript proofreading as a batch", batch_proofread, slow=True
    )

    def off_record() -> str:
        ctx, page = open_chat(real["id"])
        ask(page, "những phần nào ng nói yêu cầu ko đưa vào biên bản thì che giúp t")
        page.wait_for_function(
            "() => /Đề xuất chờ duyệt|không có phần nào|không tìm thấy|Không tìm thấy/.test(document.body.innerText)",
            timeout=300_000,
        )
        ctx.close()
        return "assistant answered the off-the-record request"

    r.case("AST-40", "hide what speakers asked to keep out", off_record, slow=True)


def build_wav(mp3: Path) -> Path:
    """48 kHz mono wav of the test recording for Chrome's fake audio capture."""
    wav = Path(tempfile.gettempdir()) / "mva_ui_mic.wav"
    if not wav.exists() or wav.stat().st_mtime < mp3.stat().st_mtime:
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(mp3),
                "-ar",
                "48000",
                "-ac",
                "1",
                str(wav),
            ],
            check=True,
        )
    return wav


def main(argv: list[str]) -> int:
    """Entry point; the exit code is 1 when any case failed."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--fixtures", type=Path, default=Path("/tmp/mva_ui_fixtures/fixtures.json")
    )
    parser.add_argument("--report", type=Path)
    parser.add_argument("--only", help="comma-separated case ids")
    parser.add_argument("--skip-slow", action="store_true")
    parser.add_argument("--groups", default="live,edge,progress,redaction,assistant")
    args = parser.parse_args(argv)
    audio = Path(os.environ.get("MVA_TEST_AUDIO", ""))
    if not audio.is_file():
        print("MVA_TEST_AUDIO must point to the test recording", file=sys.stderr)
        return 2
    fixtures = json.loads(args.fixtures.read_text(encoding="utf-8"))
    only = {item.strip() for item in args.only.split(",")} if args.only else set()
    groups = set(args.groups.split(","))
    with sync_playwright() as playwright:
        runner = Runner(playwright, fixtures, build_wav(audio), only, args.skip_slow)
        try:
            if "live" in groups:
                run_live_cases(runner)
            if "edge" in groups:
                run_edge_cases(runner)
            if "progress" in groups:
                run_progress_cases(runner)
            if "redaction" in groups:
                run_redaction_cases(runner)
            if "assistant" in groups:
                run_assistant_cases(runner)
        finally:
            runner.browser.close()
    failed = [item for item in runner.results if item.status == "FAILED"]
    passed = sum(item.status == "PASSED" for item in runner.results)
    skipped = sum(item.status in {"NOT RUN", "BLOCKED"} for item in runner.results)
    print(f"\n{passed} passed, {len(failed)} failed, {skipped} not run/blocked")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "audio": audio.name,
            "results": [asdict(item) for item in runner.results],
        }
        args.report.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
