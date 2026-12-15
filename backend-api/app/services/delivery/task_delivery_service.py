"""Schedule delivery of approved action items and keep deliveries in sync with later edits."""

import uuid
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import DeliveryProvider, DeliveryStatus, ReviewState
from app.models.integration import ExternalTaskLinkModel
from app.models.meeting import MeetingModel
from app.models.summary import ActionItemModel
from app.models.user import UserModel
from app.services.integrations.google_calendar_connect import GoogleCalendarConnector
from app.services.processing.outbox import OutboxService

DELIVER_TASK = "deliver_task"
SYNC_FIELDS = frozenset({"description", "due_date", "assignee", "review_state"})
RETRY_DELAYS_SECONDS = (30, 120, 600)


@dataclass
class SendOutcome:
    """Result of asking to deliver several items.

    Attributes:
        sent: Items for which at least one delivery was scheduled.
        skipped: Items or channels left out, each with a machine-readable reason.
    """

    sent: list[uuid.UUID] = field(default_factory=list)
    skipped: list[dict[str, str]] = field(default_factory=list)


class TaskDeliveryService:
    """Request-side half of task delivery: creates links and queues the jobs that perform them."""

    def __init__(
        self, session: AsyncSession, outbox: OutboxService, connector: GoogleCalendarConnector
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            outbox: Queues ``deliver_task`` jobs in the same transaction.
            connector: Tells whether the sender's Google Calendar is connected.
        """
        self.session = session
        self.outbox = outbox
        self.connector = connector

    async def send(
        self,
        meeting: MeetingModel,
        item_ids: list[uuid.UUID],
        channels: dict[str, bool],
        actor: UserModel,
    ) -> SendOutcome:
        """Approve and deliver action items.

        Items that were dismissed, belong to another meeting or have no assignee are skipped and
        reported. Email is always on; Google Calendar needs a connected account and a deadline.

        Args:
            meeting: Meeting the items belong to.
            item_ids: Items to deliver.
            channels: ``{"email": bool, "gcal": bool}``; email is forced on.
            actor: User sending the tasks; owns the calendar events.

        Returns:
            Which items were scheduled and which were skipped with a reason.
        """
        outcome = SendOutcome()
        wants_calendar = bool(channels.get("gcal"))
        connected = wants_calendar and await self.connector.get(actor.id) is not None
        items = {
            item.id: item
            for item in await self.session.scalars(
                select(ActionItemModel).where(
                    ActionItemModel.id.in_(item_ids), ActionItemModel.meeting_id == meeting.id
                )
            )
        }
        for item_id in dict.fromkeys(item_ids):
            item = items.get(item_id)
            reason = self._skip_reason(item)
            if item is None or reason:
                outcome.skipped.append({"id": str(item_id), "reason": reason or "not_in_meeting"})
                continue
            item.review_state = ReviewState.APPROVED
            providers = [DeliveryProvider.EMAIL]
            if wants_calendar:
                if not connected:
                    outcome.skipped.append({"id": str(item.id), "reason": "gcal_not_connected"})
                elif item.due_date is None:
                    outcome.skipped.append({"id": str(item.id), "reason": "gcal_needs_due_date"})
                else:
                    providers.append(DeliveryProvider.GCAL)
            for provider in providers:
                await self._schedule(item, provider, actor.id)
            outcome.sent.append(item.id)
        await self.session.flush()
        return outcome

    async def retry(self, link: ExternalTaskLinkModel) -> ExternalTaskLinkModel:
        """Queue another attempt for a failed link, resetting its attempt counter."""
        link.status = DeliveryStatus.PENDING
        link.attempts = 0
        link.last_error = None
        await self.session.flush()
        await self.outbox.enqueue(DELIVER_TASK, [str(link.id)])
        return link

    async def on_item_changed(self, item: ActionItemModel, changed: set[str]) -> None:
        """Re-deliver an item whose content, owner, deadline or approval changed.

        Args:
            item: The edited item.
            changed: Names of the changed fields.
        """
        if not changed & SYNC_FIELDS:
            return
        links = await self.session.scalars(
            select(ExternalTaskLinkModel).where(
                ExternalTaskLinkModel.action_item_id == item.id,
                ExternalTaskLinkModel.status.in_(
                    [DeliveryStatus.SENT, DeliveryStatus.PENDING, DeliveryStatus.FAILED]
                ),
            )
        )
        for link in links:
            link.status = DeliveryStatus.PENDING
            link.attempts = 0
            await self.outbox.enqueue(DELIVER_TASK, [str(link.id)])

    @staticmethod
    def _skip_reason(item: ActionItemModel | None) -> str | None:
        if item is None:
            return "not_in_meeting"
        if item.review_state == ReviewState.DISMISSED:
            return "dismissed"
        if not item.assignee_email:
            return "no_assignee"
        return None

    async def _schedule(self, item: ActionItemModel, provider: DeliveryProvider, owner_id: uuid.UUID) -> None:
        link = await self.session.scalar(
            select(ExternalTaskLinkModel).where(
                ExternalTaskLinkModel.action_item_id == item.id,
                ExternalTaskLinkModel.provider == provider,
            )
        )
        if link is None:
            link = ExternalTaskLinkModel(
                action_item_id=item.id, provider=provider, owner_user_id=owner_id
            )
            self.session.add(link)
        link.status = DeliveryStatus.PENDING
        link.attempts = 0
        link.last_error = None
        await self.session.flush()
        await self.outbox.enqueue(DELIVER_TASK, [str(link.id)])
