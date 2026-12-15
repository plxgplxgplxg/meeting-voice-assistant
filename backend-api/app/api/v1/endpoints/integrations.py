from fastapi import APIRouter, Query, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from app.api.deps import CalendarConnectorDep, CurrentUser
from app.core.config import settings
from app.core.errors import DomainError

router = APIRouter(prefix="/integrations", tags=["Integrations"])


class GoogleCalendarStatus(BaseModel):
    """Whether the user's Google Calendar is connected."""

    connected: bool
    account_email: str | None = None


class IntegrationsResponse(BaseModel):
    """Connection state of every external integration."""

    google_calendar: GoogleCalendarStatus
    calendar_provider: str


class AuthUrlResponse(BaseModel):
    """URL the browser must open to grant calendar access."""

    auth_url: str


def settings_url(**query: str) -> str:
    """Link to the integrations settings page with a result flag."""
    suffix = "&".join(f"{key}={value}" for key, value in query.items())
    return f"{settings.frontend_url.rstrip('/')}/settings/integrations?{suffix}"


@router.get("", response_model=IntegrationsResponse)
async def list_integrations(user: CurrentUser, connector: CalendarConnectorDep) -> IntegrationsResponse:
    """Connection state of the caller's integrations."""
    account = await connector.get(user.id)
    return IntegrationsResponse(
        google_calendar=GoogleCalendarStatus(
            connected=account is not None, account_email=account.account_email if account else None
        ),
        calendar_provider=settings.calendar_provider,
    )


@router.post("/google-calendar", response_model=AuthUrlResponse)
async def connect_google_calendar(user: CurrentUser, connector: CalendarConnectorDep) -> AuthUrlResponse:
    """Start connecting Google Calendar; the client navigates to the returned URL."""
    return AuthUrlResponse(auth_url=connector.authorization_url(user.id))


@router.delete("/google-calendar", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_google_calendar(user: CurrentUser, connector: CalendarConnectorDep) -> None:
    """Revoke and forget the Google Calendar connection."""
    await connector.disconnect(user.id)


@router.get("/google-calendar/callback", include_in_schema=False)
async def google_calendar_callback(
    connector: CalendarConnectorDep,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
) -> RedirectResponse:
    """Finish the OAuth flow and send the browser back to the settings page.

    The signed ``state`` identifies the user, so no bearer token is needed here.
    """
    if error or not code or not state:
        return RedirectResponse(settings_url(error=error or "missing_code"))
    try:
        await connector.complete(code, state)
    except DomainError as exc:
        return RedirectResponse(settings_url(error=exc.code), status_code=status.HTTP_303_SEE_OTHER)
    return RedirectResponse(settings_url(connected="google_calendar"), status_code=status.HTTP_303_SEE_OTHER)
