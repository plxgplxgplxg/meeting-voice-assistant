"""Worker-side half of task delivery: performs one queued delivery with retries."""

import uuid
from collections.abc import Mapping

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.config import settings
from app.domain.enums import DeliveryStatus, ReviewState
from app.models.integration import ExternalTaskLinkModel
from app.models.meeting import MeetingModel
from app.models.summary import ActionItemModel
from app.models.user import UserModel
from app.services.delivery.ports import DeliveryError, TaskDelivery, TaskDeliveryProvider
from app.services.delivery.task_delivery_service import DELIVER_TASK, RETRY_DELAYS_SECONDS
from app.services.processing.outbox import OutboxService

logger = structlog.get_logger(__name__)
MAX_ATTEMPTS = len(RETRY_DELAYS_SECONDS)


class DeliveryRunner:
    """Runs a ``deliver_task`` job: create, update or cancel the external artifact of one link."""

    def __init__(
        self,
        session: AsyncSession,
        providers: Mapping[str, TaskDeliveryProvider],
        outbox: OutboxService,
    ) -> None:
        """Initialize the runner.

        Args:
            session: Active SQLAlchemy session.
            providers: Channel implementations keyed by provider name.
            outbox: Used to schedule retries.
        """
        self.session = session
        self.providers = providers
        self.outbox = outbox

    async def run(self, link_id: uuid.UUID) -> ExternalTaskLinkModel | None:
        """Perform the delivery described by a link.

        The job is idempotent: a link that is already ``sent`` with the current content hash is left
        alone, and an email is never sent twice for the same content. Failures retry after 30 s,
        2 min and 10 min, then the link becomes ``failed`` with the last error.

        Args:
            link_id: Link to work on.

        Returns:
            The link, or None when it no longer exists.
        """
        link = await self.session.get(ExternalTaskLinkModel, link_id, with_for_update=True)
        if link is None or link.status == DeliveryStatus.CANCELLED:
            return link
        item = await self.session.get(ActionItemModel, link.action_item_id)
        provider = self.providers.get(link.provider)
        if item is None or provider is None:
            return await self._fail(link, "unknown_item_or_provider", permanent=True)
        task = await self._build_task(item, link)
        try:
            if item.review_state == ReviewState.DISMISSED or (link.external_id and not item.assignee_email):
                await self._cancel(link, provider, task)
            elif not item.assignee_email or task is None:
                return await self._fail(link, "no_assignee", permanent=True)
            elif link.external_id and link.payload_hash == task.payload_hash and link.synced_at:
                link.status = DeliveryStatus.SENT
                link.last_error = None
            else:
                await self._deliver(link, provider, task)
        except DeliveryError as exc:
            return await self._fail(link, str(exc), permanent=exc.permanent)
        await self.session.flush()
        return link

    async def _deliver(
        self, link: ExternalTaskLinkModel, provider: TaskDeliveryProvider, task: TaskDelivery
    ) -> None:
        if link.external_id is None:
            link.external_id = await provider.create(task, link.owner_user_id)
        else:
            link.external_id = await provider.update(task, link.external_id, link.owner_user_id)
        link.status = DeliveryStatus.SENT
        link.payload_hash = task.payload_hash
        link.last_assignee_email = task.assignee_email
        link.attempts = 0
        link.last_error = None
        link.synced_at = utc_now()

    async def _cancel(
        self, link: ExternalTaskLinkModel, provider: TaskDeliveryProvider, task: TaskDelivery | None
    ) -> None:
        if link.external_id and task is not None:
            await provider.cancel(task, link.external_id, link.owner_user_id)
        link.status = DeliveryStatus.CANCELLED
        link.external_id = None
        link.payload_hash = None
        link.synced_at = utc_now()

    async def _fail(
        self, link: ExternalTaskLinkModel, reason: str, permanent: bool
    ) -> ExternalTaskLinkModel:
        link.attempts += 1
        link.last_error = reason[:500]
        if permanent or link.attempts >= MAX_ATTEMPTS:
            link.status = DeliveryStatus.FAILED
        else:
            link.status = DeliveryStatus.PENDING
            await self.outbox.enqueue(
                DELIVER_TASK, [str(link.id)], delay_seconds=RETRY_DELAYS_SECONDS[link.attempts - 1]
            )
        await self.session.flush()
        logger.warning(
            "task_delivery_failed", link_id=str(link.id), attempts=link.attempts, status=link.status
        )
        return link

    async def _build_task(
        self, item: ActionItemModel, link: ExternalTaskLinkModel
    ) -> TaskDelivery | None:
        meeting = await self.session.get(MeetingModel, item.meeting_id)
        email = item.assignee_email or link.last_assignee_email
        if meeting is None or not email:
            return None
        sender_id = link.owner_user_id or meeting.host_id or meeting.created_by
        sender = await self.session.get(UserModel, sender_id)
        base = settings.frontend_url.rstrip("/")
        return TaskDelivery(
            item_id=item.id,
            meeting_id=meeting.id,
            meeting_title=meeting.title,
            meeting_url=f"{base}/meetings/{meeting.id}",
            description=item.description,
            assignee_email=email,
            assignee_name=item.assignee,
            organizer_email=sender.email if sender else settings.smtp_from,
            organizer_name=sender.full_name if sender else "Cuộc họp",
            due_date=item.due_date,
            previous_assignee_email=link.last_assignee_email,
        )
