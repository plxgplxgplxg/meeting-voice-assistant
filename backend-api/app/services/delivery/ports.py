"""Abstractions the delivery service depends on; concrete channels live next to it."""

import hashlib
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


class DeliveryError(Exception):
    """A channel failed in a way that may succeed on retry.

    Attributes:
        permanent: True when retrying cannot help (for example a revoked Google authorization).
    """

    def __init__(self, message: str, permanent: bool = False) -> None:
        """Initialize the error.

        Args:
            message: Reason, stored on the link as ``last_error``.
            permanent: Skip further retries.
        """
        super().__init__(message)
        self.permanent = permanent


@dataclass(frozen=True, slots=True)
class TaskDelivery:
    """Everything a channel needs to announce one action item.

    Attributes:
        item_id: Action item identifier.
        meeting_id: Meeting the item came from.
        meeting_title: Meeting title, shown for context.
        meeting_url: Link to the meeting page.
        description: What has to be done.
        assignee_email: Person responsible.
        assignee_name: Display name of that person.
        organizer_email: Person who sent the task.
        organizer_name: Display name of the sender.
        due_date: Deadline, or None.
        previous_assignee_email: Previous owner, told that the task moved on.
    """

    item_id: uuid.UUID
    meeting_id: uuid.UUID
    meeting_title: str
    meeting_url: str
    description: str
    assignee_email: str
    assignee_name: str
    organizer_email: str
    organizer_name: str
    due_date: datetime | None
    previous_assignee_email: str | None = None

    @property
    def payload_hash(self) -> str:
        """Fingerprint of what the assignee would see; an unchanged hash needs no new delivery."""
        raw = "|".join(
            [
                self.description,
                self.assignee_email.lower(),
                self.due_date.isoformat() if self.due_date else "",
                self.meeting_title,
            ]
        )
        return hashlib.sha256(raw.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class CalendarEventSpec:
    """A calendar event for one task.

    Attributes:
        item_id: Action item, stored as a private extended property for lookups.
        title: Event title.
        description: Event body.
        attendee_email: Task owner invited to the event.
        start: Start instant; for all-day events only its local date matters.
        all_day: True when the deadline has no time of day.
        duration_minutes: Length of timed events.
        zone_name: Time zone used to interpret an all-day deadline.
    """

    item_id: uuid.UUID
    title: str
    description: str
    attendee_email: str
    start: datetime
    all_day: bool
    duration_minutes: int = 30
    zone_name: str = "Asia/Ho_Chi_Minh"


class CalendarClient(Protocol):
    """Writes events to a calendar of the person who sends tasks."""

    async def insert_event(self, event: CalendarEventSpec) -> str:
        """Create an event, notify the attendee and return the event id.

        Raises:
            DeliveryError: If the calendar rejects the request.
        """
        ...

    async def patch_event(self, event_id: str, event: CalendarEventSpec) -> None:
        """Change an existing event and notify the attendee.

        Raises:
            DeliveryError: If the calendar rejects the request.
        """
        ...

    async def delete_event(self, event_id: str) -> None:
        """Remove an event and notify the attendee; a missing event is not an error."""
        ...


class TaskDeliveryProvider(Protocol):
    """One way of telling a person about a task."""

    name: str

    async def create(self, task: TaskDelivery, owner_id: uuid.UUID | None) -> str:
        """Announce a new task and return the identifier of what was created.

        Raises:
            DeliveryError: If the channel fails.
        """
        ...

    async def update(self, task: TaskDelivery, external_id: str, owner_id: uuid.UUID | None) -> str:
        """Announce a change and return the (possibly new) external identifier.

        Raises:
            DeliveryError: If the channel fails.
        """
        ...

    async def cancel(self, task: TaskDelivery, external_id: str, owner_id: uuid.UUID | None) -> None:
        """Withdraw a task that no longer applies.

        Raises:
            DeliveryError: If the channel fails.
        """
        ...


def is_date_only(due: datetime, zone_name: str = "Asia/Ho_Chi_Minh") -> bool:
    """Whether a deadline carries no time of day.

    A date-only deadline is stored at local midnight or at 17:00 (the end-of-day default the summary
    step and the web date picker use). Calendar events for such deadlines last all day; others get a
    30 minute slot at the stated time.

    Args:
        due: Deadline instant.
        zone_name: Zone the user thinks in.

    Returns:
        True for a date-only deadline.
    """
    from zoneinfo import ZoneInfo

    local = due.astimezone(ZoneInfo(zone_name))
    return (local.hour, local.minute, local.second) in {(0, 0, 0), (17, 0, 0)}
