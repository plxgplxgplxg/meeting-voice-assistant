"""Run meeting-centric smoke flows against an isolated local stack."""

import argparse
import asyncio
import io
import math
import json
import re
import secrets
import statistics
import subprocess
import time
import wave
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

API = "/api/v1"
LOOPBACK = {"localhost", "127.0.0.1", "::1"}


@dataclass(frozen=True)
class Person:
    """An isolated E2E account and its browser session."""

    id: str
    email: str
    tokens: dict[str, str]

    @property
    def headers(self) -> dict[str, str]:
        """Authorization for this person's API requests."""
        return {"Authorization": "Bearer " + self.tokens["access_token"]}


class Run:
    """Maintain one run's users, meetings, and report."""

    def __init__(self, http: httpx.AsyncClient, args: argparse.Namespace) -> None:
        self.http, self.args = http, args
        self.run_id = secrets.token_hex(4)
        self.meeting_id = ""
        self.upcoming_id = ""
        self.final_id = ""
        self.members: dict[str, Person] = {}
        self.results: list[dict[str, Any]] = []
        self.latencies: dict[str, dict[str, float]] = {}

    async def request(
        self, method: str, path: str, user: Person | None = None, expected: int = 200, **kwargs: Any,
    ) -> Any:
        """Call the local API and require the expected response status."""
        if not path.startswith("/") or path.startswith("//"):
            raise AssertionError("Only local relative routes are accepted")
        response = await self.http.request(method, path, headers=user.headers if user else {}, **kwargs)
        if response.status_code == 429 and expected != 429 and path.startswith(API + "/auth/"):
            retry = int(response.headers.get("Retry-After", "60")) + 1
            await asyncio.sleep(min(max(retry, 1), 61))
            response = await self.http.request(method, path, headers=user.headers if user else {}, **kwargs)
        if response.status_code != expected:
            code = ""
            if response.headers.get("content-type", "").startswith("application/json"):
                detail = response.json().get("error")
                if isinstance(detail, dict):
                    code = detail.get("code", "")
            raise AssertionError(f"{method} {urlsplit(path).path}: expected {expected}, got {response.status_code} {code}")
        return response.json() if response.content else None

    async def seed(self) -> None:
        """Create fresh participants and verify addresses using only the file mailbox."""
        for name in ("Ha", "Minh", "Linh", "Tuan"):
            email = f"mc-{name.lower()}-{self.run_id}@example.com"
            response = await self.request("POST", API + "/auth/register", expected=201, json={
                "email": email, "password": secrets.token_urlsafe(18) + "Aa1!", "full_name": name,
            })
            person = Person(response["user"]["id"], email, response["tokens"])
            mail = await self.request("GET", API + "/dev/mailbox", person, params={"to": email})
            code = re.search(r"\b[0-9]{6}\b", mail[-1]["text"]) if mail else None
            if not code:
                raise AssertionError("No verification code in the local file mailbox")
            await self.request("POST", API + "/auth/email/verify", person, json={"code": code[0]})
            self.members[name] = person

    @property
    def host(self) -> Person:
        """Return the current run's host."""
        return self.members["Ha"]

    async def case(self, identifier: str, fn: Callable[[], Awaitable[None]]) -> None:
        """Capture the observed result and time for one case."""
        start = time.monotonic()
        try:
            await fn()
        except Exception as exc:
            result = {"case": identifier, "pass": False, "detail": f"{type(exc).__name__}: {exc}"}
        else:
            result = {"case": identifier, "pass": True}
        result["seconds"] = round(time.monotonic() - start, 3)
        self.results.append(result)
        print(f"{identifier} {'PASS' if result['pass'] else 'FAIL'} {result['seconds']}s {result.get('detail', '')}", flush=True)

    async def eventually(self, fetch: Callable[[], Awaitable[Any]], check: Callable[[Any], bool], seconds: int = 25) -> Any:
        """Poll a concrete condition and return the last matching result."""
        expiry = time.monotonic() + seconds
        while True:
            value = await fetch()
            if check(value):
                return value
            if time.monotonic() >= expiry:
                raise AssertionError(f"Expected condition did not occur within {seconds} seconds")
            await asyncio.sleep(0.4)

    async def lifecycle(self) -> None:
        """Schedule a meeting, verify ICS delivery and check the invitee's list."""
        start = datetime.now(UTC) + timedelta(days=1)
        member = self.members["Minh"]
        planned = await self.request("POST", API + "/meetings", self.host, 201, json={
            "title": f"Thiết kế đăng nhập {self.run_id}",
            "scheduled_start": start.isoformat(),
            "tags": ["giao-ban"],
            "participants": [{"email": member.email, "role": "member"}],
        })
        self.upcoming_id = planned["id"]
        assert planned["phase"] == "scheduled" and planned["join_code"]
        invitations = await self.request("GET", API + "/dev/mailbox", member, params={"to": member.email, "kind": "invite"})
        assert len(invitations) == 1 and invitations[0]["attachments"][0]["filename"] == "invite.ics"
        assert "DTSTART:" + start.strftime("%Y%m%dT%H%M%SZ") in invitations[0]["attachments"][0]["content"]
        known = await self.request("GET", API + "/meetings", member, params={"phase": "scheduled"})
        assert planned["id"] in {meeting["id"] for meeting in known}

    async def room(self) -> None:
        """Exercise lobby admission, consent, two turns and shared room data."""
        member, visitor = self.members["Minh"], self.members["Linh"]
        meeting = await self.request("POST", API + "/meetings", self.host, 201, json={
            "title": "Kế hoạch phát hành " + self.run_id, "start_now": True,
            "participants": [{"email": member.email, "role": "member"}],
        })
        self.meeting_id = meeting["id"]
        base = f"{API}/meetings/{meeting['id']}"
        for person, status in ((member, "joined"), (visitor, "requested")):
            joined = await self.request("POST", API + "/meetings/join", person, json={"code": meeting["join_code"]})
            assert joined["status"] == status
        await self.request("GET", base + "/room", visitor, 403)
        snapshot = await self.request("GET", base + "/room", self.host)
        pending = next(row for row in snapshot["participants"] if row["user_id"] == visitor.id)
        await self.request("POST", base + f"/participants/{pending['id']}:admit", self.host)
        for person in (self.host, member, visitor):
            consent = await self.request("POST", base + "/consent", person)
            assert consent["consent_at"]
        first = await self.request("POST", base + "/turns", self.host, 201, json={"label": "Thiết kế"})
        await self.request("POST", base + "/turns", member, 409, json={"label": "Trùng lượt"})
        utter = await self.request("POST", f"{API}/dev/meetings/{meeting['id']}/utterances", self.host,
                                   json={"text": "Hạn chót là thứ sáu. Minh sẽ gửi thiết kế."})
        await self.request("POST", base + "/turns:request", member, 201)
        second = await self.request("POST", base + "/turns:pass", self.host,
                                    json={"to_user_id": member.id, "label": "Kiểm thử"})
        assert second["audio_offset_start"] == utter["end_time"]
        await self.request("GET", base + "/live-session", self.host, 403)
        await self.request("GET", base + "/live-session", member)
        saved = await self.request("PUT", base + "/notes", member, json={"content": "Ghi chú chung", "version": 0})
        assert saved["version"] == 1
        conflict = await self.request("PUT", base + "/notes", visitor, 409, json={"content": "Cũ", "version": 0})
        assert conflict["error"]["code"] == "NOTE_VERSION_CONFLICT"
        await self.request("POST", base + "/messages", member, 201, json={
            "body": "Đã rõ", "quote_segment_order": utter["sequence_order"],
        })
        chat = await self.request("GET", base + "/messages", visitor)
        assert chat[-1]["quote_text"].startswith("Hạn chót")
        cards = await self.eventually(
            lambda: self.request("GET", base + "/room/cards", member),
            lambda rows: any(card["kind"] == "turn_recap" for card in rows),
        )
        assert cards[0]["payload"]["first"]["segment_order"] == utter["sequence_order"]
        snapshot = await self.request("GET", base + "/room", visitor)
        assert [row["id"] for row in snapshot["turns"]] == [first["id"], second["id"]]

    async def room_race(self) -> None:
        """Simultaneous recording requests must produce one open turn."""
        member = self.members["Minh"]
        meeting = await self.request("POST", API + "/meetings", self.host, 201, json={
            "title": "Ghi đồng thời " + self.run_id, "start_now": True,
            "participants": [{"email": member.email, "role": "member"}],
        })
        await self.request("POST", API + "/meetings/join", member, json={"code": meeting["join_code"]})
        base = f"{API}/meetings/{meeting['id']}"
        for person in (self.host, member):
            await self.request("POST", base + "/consent", person)
        responses = await asyncio.gather(*(
            self.http.post(base + "/turns", headers=person.headers, json={"label": label})
            for person, label in [(self.host, "Thiết kế"), (member, "Phát triển")]
        ))
        assert sorted(response.status_code for response in responses) == [201, 409]
        rejected = next(response for response in responses if response.status_code == 409)
        assert rejected.json()["error"]["code"] == "TURN_ALREADY_OPEN"
        room = await self.request("GET", base + "/room", self.host)
        assert sum(turn["ended_at"] is None for turn in room["turns"]) == 1

    async def join_limit(self) -> None:
        """Wrong join codes stay user-scoped and the eleventh attempt is rejected."""
        visitor = self.members["Tuan"]
        for _ in range(10):
            await self.request("POST", API + "/meetings/join", visitor, 404, json={"code": "00000000"})
        limited = await self.request("POST", API + "/meetings/join", visitor, 429, json={"code": "00000000"})
        assert limited["error"]["code"] == "JOIN_RATE_LIMITED"

    async def realtime_latency(self) -> None:
        """Measure when a subscribed participant receives draft, chat and turn events."""
        viewer = self.members["Minh"]
        room = f"{API}/meetings/{self.meeting_id}"
        senders = {"draft": viewer, "chat": self.host, "turn": self.host}
        latencies: dict[str, list[float]] = {kind: [] for kind in senders}
        before = time.time()
        snapshot = await self.request("GET", room + "/room", viewer)
        after = time.time()
        offset = datetime.fromisoformat(snapshot["server_time"]).timestamp() - ((before + after) / 2)
        headers = {**viewer.headers, "Last-Event-ID": f"draft:0:0:{snapshot['last_event_id']}"}
        async with self.http.stream("GET", room + "/events", headers=headers) as stream:
            assert stream.status_code == 200
            lines = stream.aiter_lines()

            async def next_match(kind: str, marker: str | int) -> float:
                event = ""
                async with asyncio.timeout(5):
                    async for line in lines:
                        if line.startswith("event: "):
                            event = line[7:]
                        if not line.startswith("data: "):
                            continue
                        data = json.loads(line[6:])
                        created = None
                        if kind == "draft" and event == "segment":
                            created = next(
                                (row["created_at"] for row in data["items"] if row["sequence_order"] == marker),
                                None,
                            )
                        elif event == "room" and kind == "chat" and data["kind"] == "chat.message":
                            if data["payload"]["id"] == marker:
                                created = data["created_at"]
                        elif event == "room" and kind == "turn" and data["kind"] == "turn.changed":
                            if data["payload"].get("turn_id") == marker:
                                created = data["created_at"]
                        if created:
                            return max(0, (time.time() + offset - datetime.fromisoformat(created).timestamp()) * 1000)
                raise AssertionError(f"No SSE event for {kind}")

            for index in range(5):
                draft = await self.request(
                    "POST", f"{API}/dev/meetings/{self.meeting_id}/utterances", self.host,
                    json={"text": f"Thử độ trễ {index}"},
                )
                latencies["draft"].append(await next_match("draft", draft["sequence_order"]))
                chat = await self.request("POST", room + "/messages", self.host, 201, json={"body": f"Tin thử {index}"})
                latencies["chat"].append(await next_match("chat", chat["id"]))
                await self.request("POST", room + "/turns:stop", self.host)
                turn = await self.request("POST", room + "/turns", self.host, 201, json={"label": f"Đo độ trễ {index}"})
                latencies["turn"].append(await next_match("turn", turn["id"]))
        for kind, values in latencies.items():
            index = math.ceil(len(values) * .95) - 1
            self.latencies[kind] = {"p50_ms": round(statistics.median(values), 2), "p95_ms": round(sorted(values)[index], 2)}
        limits = {"draft": 3000, "chat": 500, "turn": 1000}
        for kind, limit in limits.items():
            assert self.latencies[kind]["p50_ms"] <= limit, f"{kind} p50 exceeds {limit} ms"

    async def search(self) -> None:
        """Validate folded and misspelled search, tag filters, and permission boundaries."""
        for query in ("thiet ke dang nhap", "thiet k", "#giao-ban"):
            result = await self.request("GET", API + "/search", self.host, params={"q": query, "mode": "lexical"})
            assert self.upcoming_id in {item["meeting_id"] for item in result["groups"]["meetings"]}
        hidden = await self.request("GET", API + "/search", self.members["Tuan"],
                                    params={"q": "thiet ke dang nhap", "mode": "hybrid"})
        assert self.upcoming_id not in {item["meeting_id"] for item in hidden["groups"]["meetings"]}

    async def project_search(self) -> None:
        """Search from a project and widen the results to all visible meetings."""
        from playwright.async_api import async_playwright, expect

        title = "Thiết kế giao diện " + self.run_id
        project = await self.request("POST", API + "/projects", self.host, 201, json={"name": "Website " + self.run_id})
        assigned = await self.request("POST", API + "/meetings", self.host, 201, json={
            "title": title + " trong dự án", "project_id": project["id"],
        })
        outside = await self.request("POST", API + "/meetings", self.host, 201, json={
            "title": title + " ngoài dự án",
        })
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(channel=self.args.browser_channel)
            context = await browser.new_context()
            await context.add_init_script(script=f"""
                for (const [key, value] of Object.entries({json.dumps(self.host.tokens)})) {{
                    if (!localStorage.getItem(key)) localStorage.setItem(key, value);
                }}
            """)
            page = await context.new_page()
            await page.goto(self.args.web + f"/projects/{project['id']}")
            await expect(page.get_by_role("heading", name=project["name"]).last).to_be_visible()
            await page.keyboard.press("Control+k")
            dialog = page.get_by_role("dialog")
            await expect(dialog).to_be_visible()
            await dialog.get_by_role("textbox").fill(title)
            inside = dialog.get_by_role("link", name=assigned["title"])
            external = dialog.get_by_role("link", name=outside["title"])
            await expect(inside).to_be_visible()
            await expect(external).to_have_count(0)
            await dialog.get_by_role("button", name="Mở rộng ra tất cả").click()
            await expect(external).to_be_visible()
            await context.close()
            await browser.close()

    async def tasks(self) -> None:
        """Send an approved task and verify its Calendar event and email."""
        member = self.members["Minh"]
        integration = await self.request("POST", API + "/integrations/google-calendar", self.host)
        callback = urlsplit(integration["auth_url"])
        if callback.hostname not in LOOPBACK:
            raise AssertionError("Mock calendar callback must be local")
        response = await self.http.get(integration["auth_url"], follow_redirects=False)
        assert response.status_code == 303 and "connected=google_calendar" in response.headers["location"]
        scheduled = await self.request("POST", API + "/meetings", self.host, 201, json={
            "title": "Lời mời qua lịch " + self.run_id,
            "scheduled_start": (datetime.now(UTC) + timedelta(days=3)).isoformat(),
            "participants": [{"email": member.email, "role": "member"}],
        })
        calendar_events = await self.request(
            "GET", API + "/dev/fake-calendar/events", self.host, params={"attendee": member.email}
        )
        calendar_event = next(row for row in calendar_events if row.get("summary") == scheduled["title"])
        assert calendar_event["status"] == "confirmed"
        await self.request("POST", f"{API}/meetings/{scheduled['id']}/cancel", self.host)
        calendar_events = await self.request(
            "GET", API + "/dev/fake-calendar/events", self.host, params={"attendee": member.email}
        )
        assert any(row["id"] == calendar_event["id"] and row["status"] == "cancelled" for row in calendar_events)
        base = f"{API}/meetings/{self.meeting_id}"
        task = await self.request("POST", base + "/action-items", self.host, 201, json={
            "description": "Gửi bản thiết kế", "assignee_user_id": member.id,
            "due_date": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
        })
        result = await self.request("POST", base + "/action-items:send", self.host, json={
            "item_ids": [task["id"]], "channels": {"email": True, "gcal": True},
        })
        assert result["sent"] == [task["id"]]
        await self.eventually(lambda: self.request("GET", API + "/dev/fake-calendar/events", self.host,
                                                   params={"attendee": member.email}),
                              lambda rows: any(row.get("action_item_id") == task["id"] for row in rows))
        mails = await self.request("GET", API + "/dev/mailbox", member, params={"to": member.email, "kind": "task"})
        assert [message for message in mails if "Gửi bản thiết kế" in message["text"]]
        mine = await self.request("GET", API + "/me/action-items", member)
        assert task["id"] in {item["id"] for item in mine}
        await self.request("PATCH", f"{API}/action-items/{task['id']}", member, 403, json={"description": "Sửa trái quyền"})
        await self.request("PATCH", f"{API}/action-items/{task['id']}", member, json={"status": "completed"})

    async def assistant(self) -> None:
        """Ask the live mock assistant for a grounded fact, then test scope and privacy."""
        base = f"{API}/meetings/{self.meeting_id}"
        member, outsider = self.members["Minh"], self.members["Tuan"]
        thread = await self.request("POST", API + "/conversations", member, 201, json={
            "scope": "live_meeting", "meeting_id": self.meeting_id,
        })
        turns = f"{API}/conversations/{thread['id']}/turns"
        wrong = await self.request("POST", turns, member, 422, json={"message": "Tóm tắt", "recipe_id": "weekly"})
        assert wrong["error"]["code"] == "RECIPE_SCOPE_MISMATCH"
        await self.request("GET", f"{API}/conversations/{thread['id']}", outsider, 404)
        answer = await self.http.post(turns, headers=member.headers, json={"message": "Hạn chót là khi nào?"})
        assert answer.status_code == 200, f"Assistant returned HTTP {answer.status_code}"
        assert "event: citation" in answer.text, "Assistant did not cite the live transcript"
        assert re.search(r"thứ (?:sáu|6)\b", answer.text.lower()), "Assistant omitted the spoken deadline"
        await self.request("PATCH", base, self.host, json={"ai_enabled": False})
        denied = await self.request("POST", turns, member, 403, json={"message": "Hạn chót là khi nào?"})
        assert denied["error"]["code"] == "ROOM_AI_DISABLED"
        await self.request("PATCH", base, self.host, json={"ai_enabled": True})

    async def post_meeting(self, *, force_script: bool = False) -> None:
        """Process a scripted final transcript and verify its structured summary."""
        member = self.members["Minh"]
        meeting = await self.request("POST", API + "/meetings", self.host, 201, json={
            "title": "Biên bản kiểm thử " + self.run_id,
            "participants": [{"email": member.email, "role": "member"}],
        })
        self.final_id = meeting["id"]
        base = f"{API}/meetings/{meeting['id']}"
        real_audio = self.args.mode == "real" and not force_script
        if real_audio:
            content = self.args.audio_file.read_bytes()
        else:
            await self.request("POST", f"{API}/dev/meetings/{meeting['id']}/final-script", self.host, 204, json={
                "segments": [
                    {"speaker": "Ha", "text": "Chốt phạm vi thiết kế nút đăng nhập.", "start": 0, "end": 1.5},
                    {"speaker": "Minh", "text": "Hạn chót là thứ sáu.", "start": 1.5, "end": 3.0},
                ],
            })
            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as wav:
                wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                wav.writeframes(bytes(16000 * 2 * 4))
            content = buffer.getvalue()
        upload = await self.http.post(
            base + "/audio", headers=self.host.headers, files={"file": ("sample.wav", content, "audio/wav")},
        )
        assert upload.status_code == 201, f"Upload returned {upload.status_code}"
        await self.eventually(lambda: self.request("GET", base, self.host), lambda row: row["phase"] == "ready", 180 if real_audio else 40)
        summary = await self.request("GET", base + "/summary", self.host)
        assert summary["decisions"] and summary["chapters"] and summary["suggested_tags"]
        tags = await self.request("POST", base + "/tags:apply-suggested", self.host)
        assert tags
        rows = await self.request("GET", base + "/transcript", self.host)
        if real_audio:
            assert any(
                re.search(r"hạn ch[óố]t là thứ (?:sáu|6)\b", row["content"].lower())
                for row in rows
            ), "ASR did not preserve the deadline stated in the audio"
        else:
            assert any("hạn chót" in row["content"].lower() for row in rows)
        await self.eventually(lambda: self.request("GET", API + "/dev/mailbox", member,
                                                   params={"to": member.email, "kind": "recap"}),
                              lambda rows: any(meeting["title"] in row["subject"] for row in rows))

    async def security(self) -> None:
        """Check room access, scoped conversation isolation and per-account tag ownership."""
        outsider, member = self.members["Tuan"], self.members["Minh"]
        base = f"{API}/meetings/{self.meeting_id}"
        for suffix in ("/room", "/messages", "/notes", "/room/cards", "/brief"):
            await self.request("GET", base + suffix, outsider, 403)
        private = await self.request("POST", API + "/conversations", self.host, 201, json={
            "scope": "meeting_set", "meeting_ids": [self.meeting_id],
        })
        await self.request("GET", f"{API}/conversations/{private['id']}", member, 404)
        label = "Mẫu " + self.run_id
        own = await self.request("POST", API + "/tags", self.host, 201, json={"label": label})
        separate = await self.request("POST", API + "/tags", outsider, 201, json={"label": label})
        assert own["name"] == separate["name"] and own["id"] != separate["id"]
        await self.request("PATCH", f"{API}/tags/{own['id']}", outsider, 404, json={"label": label})

    async def demo(self) -> None:
        """Open the isolated sample twice and check that its transcript and summary are usable."""
        outsider = self.members["Tuan"]
        route = API + "/meetings/demo"
        one = await self.request("POST", route, outsider)
        two = await self.eventually(
            lambda: self.request("POST", route, outsider), lambda row: row["id"] == one["id"]
        )
        assert two["is_demo"] and two["phase"] == "ready"
        base = f"{API}/meetings/{one['id']}"
        assert await self.request("GET", base + "/transcript", outsider)
        assert (await self.request("GET", base + "/summary", outsider))["key_points"]
        await self.request("GET", base, self.host, 403)

    async def onboarding(self) -> None:
        """Walk through first sign-in in a fresh browser and verify completion survives reload."""
        from playwright.async_api import async_playwright, expect

        tokens = self.members["Tuan"].tokens
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(channel=self.args.browser_channel)
            context = await browser.new_context(viewport={"width": 390, "height": 844})
            await context.add_init_script(script=f"""
                for (const [key, value] of Object.entries({json.dumps(tokens)})) {{
                    if (!localStorage.getItem(key)) localStorage.setItem(key, value);
                }}
            """)
            page = await context.new_page()
            await page.goto(self.args.web + "/home")
            purpose = page.get_by_role("dialog", name="Bạn thường họp về việc gì?")
            await expect(purpose).to_be_visible()
            await purpose.get_by_role("combobox").select_option("study")
            await purpose.get_by_role("button", name="Tiếp tục").click()
            calendar = page.get_by_role("dialog", name="Google Calendar")
            await calendar.get_by_role("button", name="Bỏ qua").click()
            await page.reload()
            await expect(page.get_by_role("heading", name="Trang chủ")).to_be_visible()
            await expect(purpose).to_have_count(0)
            await expect(page.get_by_role("button", name="Mở cuộc họp mẫu")).to_be_visible()
            await context.close()
            await browser.close()

    async def browser(self) -> None:
        """Verify signed-in home and room on desktop and mobile in separate contexts."""
        from playwright.async_api import async_playwright, expect

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(channel=self.args.browser_channel)
            for profile, viewport, person in (
                ("desktop", {"width": 1440, "height": 900}, self.host),
                ("tablet", {"width": 768, "height": 1024}, self.members["Minh"]),
                ("mobile", {"width": 390, "height": 844}, self.members["Linh"]),
            ):
                context = await browser.new_context(viewport=viewport)
                await context.add_init_script(script=f"""
                    for (const [key, value] of Object.entries({json.dumps(person.tokens)})) {{
                        if (!localStorage.getItem(key)) localStorage.setItem(key, value);
                    }}
                """)
                page = await context.new_page()
                await page.goto(self.args.web + "/home")
                await expect(page.get_by_role("heading", name="Trang chủ")).to_be_visible()
                await expect(page.get_by_role("link", name=re.compile("Kế hoạch phát hành"))).to_be_visible()
                await page.screenshot(path=self.args.output.parent / f"home-{profile}.png", full_page=True)
                await page.goto(self.args.web + f"/meetings/{self.meeting_id}/room")
                await expect(page.get_by_role("heading", name=re.compile("Kế hoạch phát hành")).last).to_be_visible()
                await page.get_by_role("button", name="Chat", exact=True).click()
                await expect(page.get_by_text("Đã rõ", exact=True)).to_be_visible()
                await page.screenshot(path=self.args.output.parent / f"room-{profile}.png", full_page=True)
                await context.close()
            await browser.close()

    async def offline_recording(self) -> None:
        """Disconnect a recording browser for 30 seconds and verify the stored frame sequence."""
        from playwright.async_api import async_playwright, expect

        meeting = await self.request("POST", API + "/meetings", self.host, 201, json={
            "title": "Ghi âm ngoài mạng " + self.run_id, "start_now": True,
        })
        base = f"{API}/meetings/{meeting['id']}"
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                channel=self.args.browser_channel,
                args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
            )
            context = await browser.new_context(
                viewport={"width": 390, "height": 844}, permissions=["microphone"],
            )
            await context.add_init_script(script=f"""
                for (const [key, value] of Object.entries({json.dumps(self.host.tokens)})) {{
                    if (!localStorage.getItem(key)) localStorage.setItem(key, value);
                }}
            """)
            page = await context.new_page()
            await page.goto(self.args.web + f"/meetings/{meeting['id']}/room")
            await page.get_by_role("checkbox", name="Tôi đồng ý ghi âm").check()
            await page.get_by_role("button", name="Xác nhận", exact=True).click()
            await page.get_by_role("button", name="Ghi âm", exact=True).click()
            await expect(page.get_by_role("button", name="Dừng", exact=True)).to_be_visible()
            initial = await self.eventually(
                lambda: self.request("GET", base + "/live-session", self.host),
                lambda session: session["audio_seconds"] >= 5, 15,
            )
            await context.set_offline(True)
            await expect(page.get_by_text("Đang chờ mạng", exact=True)).to_be_visible()
            await asyncio.sleep(30)
            queue = await page.evaluate("""async () => new Promise((resolve, reject) => {
                const database = indexedDB.open('voiceassistant-offline-audio', 1);
                database.onerror = () => reject(database.error);
                database.onsuccess = () => {
                    const rows = database.result.transaction('pending').objectStore('pending').getAll();
                    rows.onerror = () => reject(rows.error);
                    rows.onsuccess = () => {
                        const seq = rows.result.map((row) => row.key[1]);
                        database.result.close();
                        resolve({count: seq.length, last: Math.max(0, ...seq)});
                    };
                };
            })""")
            assert queue["count"] >= 290, f"Only {queue['count']} frames buffered during the disconnection"
            await context.set_offline(False)
            await expect(page.get_by_text("Đang chờ mạng", exact=True)).to_have_count(0, timeout=15000)
            await page.get_by_role("button", name="Dừng", exact=True).click()
            stored = await self.eventually(
                lambda: self.request("GET", base + "/room", self.host),
                lambda snapshot: len(snapshot["turns"]) == 1 and snapshot["open_turn"] is None,
            )
            actual = stored["turns"][0]["audio_offset_end"]
            assert actual is not None and actual >= initial["audio_seconds"] + 29
            assert actual >= queue["last"] / 10 - 1, f"Lost frames up to {queue['last']}, stored {actual}s"
            self.latencies["offline_audio_seconds"] = {"initial": initial["audio_seconds"], "final": actual}
            await context.close()
            await browser.close()

    async def screenshots(self) -> None:
        """Capture all 48 screen and locale combinations, checking document width."""
        from playwright.async_api import async_playwright, expect

        demo = await self.request("POST", API + "/meetings/demo", self.host)
        screens = {
            "home": "/home", "meetings": "/meetings",
            "room": f"/meetings/{self.meeting_id}/room", "detail": f"/meetings/{demo['id']}",
            "tasks": "/tasks", "projects": "/projects", "assistant": "/assistant", "create": "/home?new=1",
        }
        accessibility = []
        directory = self.args.shots_dir
        directory.mkdir(parents=True, exist_ok=True)
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(channel=self.args.browser_channel)
            for locale in ("vi", "en"):
                for width in (390, 820, 1440):
                    context = await browser.new_context(viewport={"width": width, "height": 900})
                    await context.add_cookies([{"name": "mv-lang", "value": locale, "url": self.args.web}])
                    await context.add_init_script(script=f"""
                        for (const [key, value] of Object.entries({json.dumps(self.host.tokens)})) {{
                            if (!localStorage.getItem(key)) localStorage.setItem(key, value);
                        }}
                    """)
                    page = await context.new_page()
                    for name, path in screens.items():
                        await page.goto(self.args.web + path)
                        if name == "create":
                            await expect(page.get_by_role("dialog")).to_be_visible()
                        elif name in {"room", "detail"}:
                            title = demo["title"] if name == "detail" else "Kế hoạch phát hành"
                            await expect(page.get_by_role("heading", name=re.compile(title)).last).to_be_visible()
                        else:
                            await expect(page.locator("main").get_by_role("heading").first).to_be_visible()
                        assert "/login" not in page.url
                        assert (await page.evaluate(
                            "document.scrollingElement.scrollWidth <= innerWidth"
                        )), f"{name} overflows {width}px in {locale}"
                        if self.args.axe_script and width == 1440:
                            await page.add_script_tag(path=self.args.axe_script)
                            violations = await page.evaluate("""async () => (await axe.run(document)).violations
                                .map(({id, impact, nodes}) => ({id, impact, targets: nodes.map((node) => node.target)}))""")
                            accessibility.append({"screen": name, "locale": locale, "violations": violations})
                        await page.screenshot(
                            path=directory / f"{name}-{width}-{locale}.png", full_page=True,
                            animations="disabled", style="nextjs-portal { visibility: hidden }",
                        )
                    await context.close()
            await browser.close()
        if self.args.axe_script:
            self.args.output.with_name("axe-results.json").write_text(
                json.dumps(accessibility, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            critical = [
                f"{row['screen']}/{row['locale']}: {issue['id']}"
                for row in accessibility for issue in row["violations"] if issue["impact"] == "critical"
            ]
            assert not critical, f"Critical axe violations: {', '.join(critical)}"


async def main(args: argparse.Namespace) -> int:
    """Validate local isolation, execute the selected checks and write a JSON report."""
    urls = (args.api, args.ai, args.web, args.database_url)
    if any(urlsplit(url).hostname not in LOOPBACK for url in urls):
        raise ValueError("E2E targets must be on localhost")
    expected_database = "mva_meeting_centric_e2e" if args.mode == "mock" else "meeting_mc_eval"
    if urlsplit(args.database_url).path != f"/{expected_database}":
        raise ValueError(f"Use the dedicated database {expected_database}")
    if args.mode == "real" and (not args.only or "POST" in args.only.split(",")) and args.audio_file is None:
        raise ValueError("Real POST requires --audio-file with synthetic speech matching the test fixture")
    started = datetime.now(UTC).isoformat()
    source = subprocess.run(["git", "rev-parse", "HEAD"], text=True, capture_output=True, check=True).stdout.strip()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    async with httpx.AsyncClient(base_url=args.api, timeout=30) as http:
        run = Run(http, args)
        config = await run.request("GET", API + "/dev/config")
        if not config["database_is_local"] or config["database_name"] != expected_database:
            raise ValueError("The API must use the dedicated local E2E database")
        assert config["environment"] != "production" and config["enable_dev_endpoints"]
        assert config["mail_backend"] == "file" and config["calendar_provider"] == "fake"
        if args.mode == "real":
            health = await http.get(args.ai + "/health")
            health.raise_for_status()
            if health.json()["audio_pipeline_engine"] == "mock":
                raise ValueError("Real-mode checks need the real AI pipeline")
        await run.seed()
        checks = [
            ("LIFE-02", run.lifecycle), ("ROOM-SMOKE", run.room), ("SRCH-SMOKE", run.search),
            ("ROOM-05", run.room_race), ("LIFE-06", run.join_limit),
            ("TASK-SMOKE", run.tasks), ("AGT-SMOKE", run.assistant), ("POST-SMOKE", run.post_meeting),
            ("SEC-SMOKE", run.security), ("ONB-01", run.onboarding), ("DEMO-SMOKE", run.demo), ("UI-SMOKE", run.browser),
        ]
        if args.search_ui:
            checks.append(("SRCH-04", run.project_search))
        if args.offline_check:
            checks.append(("ROOM-15", run.offline_recording))
        if args.measure_realtime:
            checks.append(("ROOM-LATENCY", run.realtime_latency))
        if args.shots_dir:
            checks.append(("UI-01", run.screenshots))
        requested = set(args.only.split(",")) if args.only else set()
        for name, check in checks:
            dependencies = (
                (name == "LIFE-02" and "SRCH" in requested)
                or (name == "ROOM-SMOKE" and bool(requested & {"TASK", "AGT", "SEC", "UI"}))
            )
            if requested and name.split("-")[0] not in requested and not dependencies:
                continue
            await run.case(name, check)
        report = {
            "run": {"mode": args.mode, "round": args.round, "started_at": started, "git_sha": source,
                    "env": {key: config[key] for key in ("environment", "mail_backend", "calendar_provider")}},
            "cases": run.results,
            "metrics": {"case_elapsed_seconds": {row["case"]: row["seconds"] for row in run.results},
                        "realtime_ms": run.latencies},
        }
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return int(any(not row["pass"] for row in run.results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--web", default="http://localhost:3000")
    parser.add_argument("--ai", default="http://localhost:8001")
    parser.add_argument("--audio-file", type=Path, help="Synthetic Vietnamese speech in WAV format for the real POST case")
    parser.add_argument("--database-url", required=True)
    parser.add_argument("--browser-channel", help="Use an installed browser channel such as chrome")
    parser.add_argument("--round", type=int, default=1)
    parser.add_argument("--mode", choices=["mock", "real"], default="mock")
    parser.add_argument("--only", help="Comma-separated LIFE,ROOM,SRCH,TASK,AGT,POST,SEC,ONB,DEMO,UI")
    parser.add_argument("--search-ui", action="store_true")
    parser.add_argument("--offline-check", action="store_true")
    parser.add_argument("--measure-realtime", action="store_true")
    parser.add_argument("--axe-script", type=Path, help="Local axe.min.js to scan all eight screens")
    parser.add_argument("--shots-dir", type=Path, help="Capture all screen, viewport and language combinations")
    parser.add_argument("--output", type=Path, default=Path(".local-run/meeting-centric/report.json"))
    raise SystemExit(asyncio.run(main(parser.parse_args())))
