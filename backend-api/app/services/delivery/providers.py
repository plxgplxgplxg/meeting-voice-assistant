"""Delivery channels: email and Google Calendar."""

import uuid
from collections.abc import Awaitable, Callable

from app.services.delivery.ports import (
    CalendarClient,
    CalendarEventSpec,
    DeliveryError,
    TaskDelivery,
    is_date_only,
)
from app.services.delivery.templates import compose_task_email, format_due
from app.services.email_ledger import EmailLedger

CalendarClientFactory = Callable[[uuid.UUID | None], Awaitable[CalendarClient]]


class EmailTaskProvider:
    """Tells the assignee about a task by email, once per distinct content."""

    name = "email"

    def __init__(self, ledger: EmailLedger) -> None:
        """Initialize the provider.

        Args:
            ledger: Idempotent email sender.
        """
        self.ledger = ledger

    async def create(self, task: TaskDelivery, owner_id: uuid.UUID | None) -> str:
        """Email the assignee that a task was given to them."""
        key = f"task:{task.item_id}:{task.payload_hash}"
        await self._send(key, task, "assigned", task.meeting_id)
        return key

    async def update(self, task: TaskDelivery, external_id: str, owner_id: uuid.UUID | None) -> str:
        """Email the change; when the owner changed, the previous owner is told it was withdrawn."""
        previous = task.previous_assignee_email
        if previous and previous.lower() != task.assignee_email.lower():
            await self._cancel_for(task, previous)
            action = "assigned"
        else:
            action = "updated"
        key = f"task:{task.item_id}:{task.payload_hash}"
        await self._send(key, task, action, task.meeting_id)
        return key

    async def cancel(self, task: TaskDelivery, external_id: str, owner_id: uuid.UUID | None) -> None:
        """Email the assignee that the task was withdrawn."""
        await self._cancel_for(task, task.assignee_email)

    async def _cancel_for(self, task: TaskDelivery, email: str) -> None:
        recipient = TaskDelivery(**{**_fields(task), "assignee_email": email})
        key = f"task-cancel:{task.item_id}:{email.lower()}"
        await self._send(key, recipient, "cancelled", task.meeting_id)

    async def _send(self, key: str, task: TaskDelivery, action: str, meeting_id: uuid.UUID) -> None:
        try:
            await self.ledger.send_once(key, compose_task_email(task, action), meeting_id)
        except OSError as exc:
            raise DeliveryError(f"Email could not be sent: {exc}") from exc


class GoogleCalendarTaskProvider:
    """Puts the task on the sender's Google Calendar with the assignee as attendee."""

    name = "gcal"

    def __init__(self, clients: CalendarClientFactory) -> None:
        """Initialize the provider.

        Args:
            clients: Builds a calendar client for the sender's account.
        """
        self.clients = clients

    async def create(self, task: TaskDelivery, owner_id: uuid.UUID | None) -> str:
        """Insert the event."""
        client = await self.clients(owner_id)
        return await client.insert_event(self._spec(task))

    async def update(self, task: TaskDelivery, external_id: str, owner_id: uuid.UUID | None) -> str:
        """Patch the event; a changed assignee replaces the attendee."""
        client = await self.clients(owner_id)
        await client.patch_event(external_id, self._spec(task))
        return external_id

    async def cancel(self, task: TaskDelivery, external_id: str, owner_id: uuid.UUID | None) -> None:
        """Delete the event."""
        client = await self.clients(owner_id)
        await client.delete_event(external_id)

    @staticmethod
    def _spec(task: TaskDelivery) -> CalendarEventSpec:
        if task.due_date is None:
            raise DeliveryError("A calendar event needs a deadline.", permanent=True)
        return CalendarEventSpec(
            item_id=task.item_id,
            title=task.description[:200],
            description=(
                f"Từ cuộc họp: {task.meeting_title}\nHạn: {format_due(task.due_date)}\n{task.meeting_url}"
            ),
            attendee_email=task.assignee_email,
            start=task.due_date,
            all_day=is_date_only(task.due_date),
        )


def _fields(task: TaskDelivery) -> dict[str, object]:
    return {name: getattr(task, name) for name in task.__dataclass_fields__}
