"""Wiring of delivery channels from settings."""

import uuid
from collections.abc import Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.domain.enums import DeliveryProvider
from app.services.delivery.calendar_clients import FakeCalendarClient, GoogleCalendarClient
from app.services.delivery.ports import CalendarClient, DeliveryError, TaskDeliveryProvider
from app.services.delivery.providers import EmailTaskProvider, GoogleCalendarTaskProvider
from app.services.email_ledger import EmailLedger
from app.services.integrations.google_calendar_connect import GoogleCalendarConnector
from app.services.mailer import Mailer


def build_delivery_providers(
    session: AsyncSession, mailer: Mailer
) -> Mapping[str, TaskDeliveryProvider]:
    """Create the email and calendar channels for one unit of work.

    The calendar client is chosen by ``CALENDAR_PROVIDER``: the fake one writes JSON files, the
    Google one uses the sender's stored OAuth tokens.

    Args:
        session: Session shared with the caller.
        mailer: Mail backend.

    Returns:
        Providers keyed by delivery provider name.
    """
    connector = GoogleCalendarConnector(session)

    async def calendar_for(owner_id: uuid.UUID | None) -> CalendarClient:
        if settings.calendar_provider == "fake":
            return FakeCalendarClient()
        if owner_id is None:
            raise DeliveryError("The sender has no connected calendar.", permanent=True)

        async def token() -> str:
            return await connector.access_token(owner_id)

        return GoogleCalendarClient(token)

    return {
        DeliveryProvider.EMAIL.value: EmailTaskProvider(EmailLedger(session, mailer)),
        DeliveryProvider.GCAL.value: GoogleCalendarTaskProvider(calendar_for),
    }
