"""Schedule and cancel meetings on a connected organizer's calendar."""

import uuid
from datetime import datetime, timedelta

import structlog

from app.core.config import settings
from app.models.meeting import MeetingModel
from app.services.delivery.calendar_clients import FakeCalendarClient, GoogleCalendarClient
from app.services.delivery.ports import DeliveryError
from app.services.integrations.google_calendar_connect import GoogleCalendarConnector
from app.services.invitations.invite_mailer import join_url

logger = structlog.get_logger(__name__)
FOLLOW_UP_DURATION = timedelta(hours=1)


class CalendarScheduler:
    """Route scheduled meetings and availability checks through the authenticated calendar."""

    def __init__(self, connector: GoogleCalendarConnector) -> None:
        self.connector = connector

    async def invite(self, meeting: MeetingModel, organizer_id: uuid.UUID, attendees: list[str]) -> bool:
        """Create or refresh a calendar invitation if the organizer has a connected account."""
        if meeting.scheduled_start is None or await self.connector.get(organizer_id) is None:
            return False
        start = meeting.scheduled_start
        end = meeting.scheduled_end or start + FOLLOW_UP_DURATION
        description = "\n\n".join(filter(None, [meeting.description, join_url(meeting)]))
        body = {
            "summary": meeting.title,
            "description": description,
            "location": meeting.location or "",
            "start": {"dateTime": start.isoformat()},
            "end": {"dateTime": end.isoformat()},
            "attendees": [{"email": email} for email in attendees],
            "extendedProperties": {"private": {"meeting_id": str(meeting.id)}},
        }
        existing = meeting.gcal_event_id
        try:
            meeting.gcal_event_id = await self._client(organizer_id).upsert_meeting(
                existing or "m" + meeting.id.hex, body, update=bool(existing)
            )
        except DeliveryError as exc:
            logger.warning(
                "calendar_meeting_invite_failed", meeting_id=str(meeting.id), reason=type(exc).__name__
            )
            return False
        return True

    async def cancel(self, meeting: MeetingModel, organizer_id: uuid.UUID) -> bool:
        """Cancel the calendar invitation when an event has already been created."""
        if meeting.gcal_event_id is None:
            return False
        try:
            await self._client(organizer_id).delete_event(meeting.gcal_event_id)
        except DeliveryError as exc:
            logger.warning(
                "calendar_meeting_cancel_failed", meeting_id=str(meeting.id), reason=type(exc).__name__
            )
            return False
        return True

    async def suggest_slot(self, organizer_id: uuid.UUID, default: datetime) -> datetime:
        """Find a weekday slot at ten within the next ten days, falling back to the default."""
        if await self.connector.get(organizer_id) is None:
            return default
        last = default + timedelta(days=10)
        try:
            busy = await self._client(organizer_id).busy_intervals(default, last)
        except (DeliveryError, ValueError):
            logger.info("calendar_availability_unavailable", organizer_id=str(organizer_id))
            return default
        for days in range(10):
            candidate = default + timedelta(days=days)
            if candidate.weekday() < 5 and not any(
                begin < candidate + FOLLOW_UP_DURATION and end > candidate for begin, end in busy
            ):
                return candidate
        return default

    def _client(self, organizer_id: uuid.UUID) -> GoogleCalendarClient | FakeCalendarClient:
        if settings.calendar_provider == "fake":
            return FakeCalendarClient()

        async def access_token() -> str:
            return await self.connector.access_token(organizer_id)

        return GoogleCalendarClient(access_token)
