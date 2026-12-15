"""Calendar clients: the Google Calendar REST API and a file-backed fake for tests."""

import json
import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import httpx
import structlog

from app.core.config import settings
from app.services.delivery.ports import CalendarEventSpec, DeliveryError

logger = structlog.get_logger(__name__)

GOOGLE_FREEBUSY_URL = "https://www.googleapis.com/calendar/v3/freeBusy"
GOOGLE_EVENTS_URL = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
REQUEST_TIMEOUT_SECONDS = 15.0
AccessTokenProvider = Callable[[], Awaitable[str]]


def build_google_event_body(event: CalendarEventSpec) -> dict[str, Any]:
    """Map an event spec to the Google Calendar ``Event`` resource.

    All-day events use ``start.date`` and an exclusive next-day ``end.date``; timed events use
    ``dateTime`` with a duration. The action item id is stored as a private extended property.

    Args:
        event: Event to describe.

    Returns:
        JSON-serializable event body.
    """
    if event.all_day:
        day = event.start.astimezone(ZoneInfo(event.zone_name)).date()
        start: dict[str, str] = {"date": day.isoformat()}
        end = {"date": (day + timedelta(days=1)).isoformat()}
    else:
        start = {"dateTime": event.start.isoformat()}
        end = {"dateTime": (event.start + timedelta(minutes=event.duration_minutes)).isoformat()}
    return {
        "summary": event.title,
        "description": event.description,
        "start": start,
        "end": end,
        "attendees": [{"email": event.attendee_email}],
        "extendedProperties": {"private": {"action_item_id": str(event.item_id)}},
    }


class GoogleCalendarClient:
    """Google Calendar API v3 client acting on the sender's primary calendar.

    Every write sends ``sendUpdates=all`` so the attendee is emailed by Google.
    """

    def __init__(self, access_token: AccessTokenProvider, http: httpx.AsyncClient | None = None) -> None:
        """Initialize the client.

        Args:
            access_token: Async callable returning a valid OAuth access token.
            http: Optional shared HTTP client.
        """
        self.access_token = access_token
        self.http = http

    async def insert_event(self, event: CalendarEventSpec) -> str:
        """Create the event (``events.insert``) and return its id."""
        data = await self._call("POST", GOOGLE_EVENTS_URL, build_google_event_body(event))
        return str(data["id"])

    async def patch_event(self, event_id: str, event: CalendarEventSpec) -> None:
        """Change the event (``events.patch``)."""
        await self._call("PATCH", f"{GOOGLE_EVENTS_URL}/{event_id}", build_google_event_body(event))

    async def delete_event(self, event_id: str) -> None:
        """Delete the event (``events.delete``); 404 and 410 mean it is already gone."""
        await self._call("DELETE", f"{GOOGLE_EVENTS_URL}/{event_id}", None, tolerate=(404, 410))

    async def upsert_meeting(self, event_id: str, body: dict[str, Any], update: bool) -> str:
        """Create or refresh a scheduled meeting and notify its attendees."""
        event_url = f"{GOOGLE_EVENTS_URL}/{event_id}"
        if update:
            existing = await self._call("PATCH", event_url, body, tolerate=(404, 410))
            if existing:
                return event_id
        created = await self._call("POST", GOOGLE_EVENTS_URL, {"id": event_id, **body}, tolerate=(409,))
        if not created:
            await self._call("PATCH", event_url, body)
        return event_id

    async def busy_intervals(self, start: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
        """Return busy intervals on the organizer's primary calendar."""
        data = await self._call(
            "POST",
            GOOGLE_FREEBUSY_URL,
            {"timeMin": start.isoformat(), "timeMax": end.isoformat(), "items": [{"id": "primary"}]},
            notify_attendees=False,
        )
        calendar = data.get("calendars", {}).get("primary", {})
        if not calendar or calendar.get("errors"):
            raise DeliveryError("Could not read Google Calendar availability.")
        return [
            (datetime.fromisoformat(slot["start"]), datetime.fromisoformat(slot["end"]))
            for slot in calendar.get("busy", [])
        ]

    async def _call(
        self,
        method: str,
        url: str,
        body: dict[str, Any] | None,
        tolerate: tuple[int, ...] = (),
        *,
        notify_attendees: bool = True,
    ) -> dict[str, Any]:
        token = await self.access_token()
        client = self.http or httpx.AsyncClient()
        try:
            response = await client.request(
                method,
                url,
                params={"sendUpdates": "all"} if notify_attendees else None,
                json=body,
                headers={"Authorization": f"Bearer {token}"},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except httpx.HTTPError as exc:
            raise DeliveryError(f"Google Calendar unreachable: {type(exc).__name__}") from exc
        finally:
            if self.http is None:
                await client.aclose()
        if response.status_code in tolerate:
            return {}
        if response.status_code >= 400:
            permanent = response.status_code in (400, 401, 403)
            raise DeliveryError(
                f"Google Calendar answered {response.status_code}: {response.text[:200]}",
                permanent=permanent,
            )
        return response.json() if response.content else {}


class FakeCalendarClient:
    """Writes each event to ``{FAKE_CALENDAR_DIR}/{event_id}.json`` instead of calling Google.

    Deleting keeps the file with ``status: cancelled`` so tests can still read what happened.
    Setting ``FAKE_CALENDAR_FAIL`` makes every call fail, which exercises the retry path.
    """

    def __init__(self, directory: str | None = None) -> None:
        """Initialize the client.

        Args:
            directory: Folder for event files; defaults to ``FAKE_CALENDAR_DIR``.
        """
        self.directory = Path(directory or settings.fake_calendar_dir)

    async def insert_event(self, event: CalendarEventSpec) -> str:
        """Write a new event file and return its id."""
        self._fail_if_configured()
        event_id = f"fake-{uuid.uuid4().hex[:16]}"
        self._write(event_id, event, "confirmed", sequence=0)
        return event_id

    async def patch_event(self, event_id: str, event: CalendarEventSpec) -> None:
        """Rewrite the event file with the new content and a higher sequence number."""
        self._fail_if_configured()
        previous = self._read(event_id)
        self._write(event_id, event, "confirmed", sequence=int(previous.get("sequence", 0)) + 1)

    async def delete_event(self, event_id: str) -> None:
        """Mark the event cancelled."""
        self._fail_if_configured()
        previous = self._read(event_id)
        if previous:
            previous.update(status="cancelled", sequence=int(previous.get("sequence", 0)) + 1)
            self._path(event_id).write_text(json.dumps(previous, ensure_ascii=False, indent=2), "utf-8")

    async def upsert_meeting(self, event_id: str, body: dict[str, Any], update: bool) -> str:
        """Write a scheduled meeting using its stable event ID."""
        self._fail_if_configured()
        current = self._read(event_id)
        body = {
            **body,
            "id": event_id,
            "status": "confirmed",
            "sequence": int(current["sequence"]) + 1 if current else 0,
        }
        self.directory.mkdir(parents=True, exist_ok=True)
        self._path(event_id).write_text(json.dumps(body, ensure_ascii=False, indent=2), "utf-8")
        return event_id

    async def busy_intervals(self, start: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
        """The fake organizer is available; tests can replace this adapter to simulate conflicts."""
        self._fail_if_configured()
        return []

    def _fail_if_configured(self) -> None:
        if settings.fake_calendar_fail:
            raise DeliveryError("Fake calendar is configured to fail.")

    def _path(self, event_id: str) -> Path:
        return self.directory / f"{event_id}.json"

    def _read(self, event_id: str) -> dict[str, Any]:
        path = self._path(event_id)
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def _write(self, event_id: str, event: CalendarEventSpec, status: str, sequence: int) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        body = build_google_event_body(event)
        body.update(id=event_id, status=status, sequence=sequence, action_item_id=str(event.item_id))
        self._path(event_id).write_text(json.dumps(body, ensure_ascii=False, indent=2), "utf-8")
