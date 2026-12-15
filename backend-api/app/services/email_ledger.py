"""Idempotent email sending backed by the ``email_deliveries`` ledger."""

import uuid

import structlog
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.models.integration import EmailDeliveryModel
from app.services.mailer import Mailer, OutgoingEmail

logger = structlog.get_logger(__name__)


class EmailLedger:
    """Sends an email at most once per idempotency key.

    A retried job or a repeated trigger finds the key already ``sent`` and does nothing, which is
    what keeps recaps and task emails from being delivered twice.
    """

    def __init__(self, session: AsyncSession, mailer: Mailer) -> None:
        """Initialize the ledger.

        Args:
            session: Active SQLAlchemy session.
            mailer: Delivers the message.
        """
        self.session = session
        self.mailer = mailer

    async def send_once(
        self, key: str, message: OutgoingEmail, meeting_id: uuid.UUID | None = None
    ) -> bool:
        """Send ``message`` unless a message with the same key was already sent.

        Args:
            key: Idempotency key, for example ``recap:{meeting}:{revision}:{email}``.
            message: Email to send.
            meeting_id: Meeting the email belongs to, for audit.

        Returns:
            True when the email was sent now, False when the key was already used.

        Raises:
            OSError: If the mail server cannot be reached; the row stays ``failed`` so a retry
                with the same key sends again.
        """
        query = (
            select(EmailDeliveryModel).where(EmailDeliveryModel.idempotency_key == key).with_for_update()
        )
        row = await self.session.scalar(query)
        if row is None:
            row = EmailDeliveryModel(
                idempotency_key=key, to_email=message.to, kind=message.kind, meeting_id=meeting_id
            )
            try:
                async with self.session.begin_nested():
                    self.session.add(row)
                    await self.session.flush()
            except IntegrityError:
                row = await self.session.scalar(query)
                if row is None:
                    raise
        if row.status == "sent":
            return False
        try:
            await self.mailer.send_message(message)
        except OSError as exc:
            row.status = "failed"
            row.error = str(exc)[:500]
            await self.session.flush()
            logger.warning("email_send_failed", key=key, error=type(exc).__name__)
            raise
        row.status = "sent"
        row.error = None
        row.sent_at = utc_now()
        await self.session.flush()
        return True
