"""Connect a user's Google Calendar through OAuth and keep its access token fresh."""

import base64
import hashlib
import hmac
import json
import time
import uuid
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import urlencode

import httpx
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.config import settings
from app.core.errors import AuthenticationError, DomainError, ValidationFailedError
from app.models.integration import IntegrationAccountModel
from app.services.delivery.ports import DeliveryError
from app.services.integrations.token_crypto import TokenCipher

logger = structlog.get_logger(__name__)

PROVIDER = "google_calendar"
CALENDAR_SCOPE = (
    "https://www.googleapis.com/auth/calendar.events "
    "https://www.googleapis.com/auth/calendar.events.freebusy"
)
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
STATE_TTL_SECONDS = 600
REFRESH_MARGIN_SECONDS = 60
FAKE_CODE = "fake-authorization-code"
HTTP_TIMEOUT_SECONDS = 15.0


class IntegrationNotConfiguredError(DomainError):
    """Google OAuth credentials are missing, so the integration cannot start."""

    default_code = "INTEGRATION_NOT_CONFIGURED"
    default_status = 503


@dataclass(frozen=True, slots=True)
class OAuthTokens:
    """Tokens returned by the OAuth token endpoint."""

    access_token: str
    refresh_token: str | None
    expires_in: int
    scope: str
    email: str | None = None


def sign_state(user_id: uuid.UUID, now: float | None = None) -> str:
    """Create a tamper-proof OAuth ``state`` carrying the user and an expiry.

    Args:
        user_id: User starting the connection.
        now: Current Unix time; injectable for tests.

    Returns:
        ``payload.signature``, both URL-safe base64.
    """
    expires = int((now if now is not None else time.time()) + STATE_TTL_SECONDS)
    payload = base64.urlsafe_b64encode(json.dumps({"u": str(user_id), "e": expires}).encode()).decode()
    return f"{payload}.{_signature(payload)}"


def verify_state(state: str, now: float | None = None) -> uuid.UUID:
    """Check an OAuth ``state`` and return the user it was issued to.

    Args:
        state: Value returned by Google to the callback.
        now: Current Unix time; injectable for tests.

    Returns:
        The user id inside the state.

    Raises:
        ValidationFailedError: If the state is malformed, forged or expired.
    """
    payload, _, signature = state.partition(".")
    if not payload or not hmac.compare_digest(signature, _signature(payload)):
        raise ValidationFailedError("Invalid OAuth state.", code="OAUTH_STATE_INVALID")
    try:
        data = json.loads(base64.urlsafe_b64decode(payload.encode()))
        user_id = uuid.UUID(data["u"])
        expires = int(data["e"])
    except (ValueError, KeyError, TypeError) as exc:
        raise ValidationFailedError("Invalid OAuth state.", code="OAUTH_STATE_INVALID") from exc
    if (now if now is not None else time.time()) > expires:
        raise ValidationFailedError("The connection attempt expired.", code="OAUTH_STATE_EXPIRED")
    return user_id


def _signature(payload: str) -> str:
    digest = hmac.new(settings.secret_key.encode(), payload.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


class GoogleCalendarConnector:
    """OAuth connect, token refresh and disconnect for Google Calendar."""

    def __init__(
        self,
        session: AsyncSession,
        cipher: TokenCipher | None = None,
        http: httpx.AsyncClient | None = None,
    ) -> None:
        """Initialize the connector.

        Args:
            session: Active SQLAlchemy session.
            cipher: Token encryption; defaults to the one configured in settings.
            http: Optional shared HTTP client.
        """
        self.session = session
        self.cipher = cipher or TokenCipher.from_settings()
        self.http = http

    @property
    def is_fake(self) -> bool:
        """Whether the fake calendar is active, which skips Google entirely."""
        return settings.calendar_provider == "fake"

    def authorization_url(self, user_id: uuid.UUID) -> str:
        """Build the URL the browser must open to grant access.

        With the fake provider the URL points straight at the callback with a canned code, so
        end-to-end tests can connect without Google.

        Raises:
            IntegrationNotConfiguredError: If Google credentials are not set.
        """
        state = sign_state(user_id)
        if self.is_fake:
            query = urlencode({"code": FAKE_CODE, "state": state})
            return f"{settings.google_calendar_redirect_uri}?{query}"
        if not settings.google_client_id or not settings.google_client_secret:
            raise IntegrationNotConfiguredError("Google OAuth credentials are not configured.")
        query = urlencode(
            {
                "client_id": settings.google_client_id,
                "redirect_uri": settings.google_calendar_redirect_uri,
                "response_type": "code",
                "scope": CALENDAR_SCOPE,
                "access_type": "offline",
                "prompt": "consent",
                "state": state,
            }
        )
        return f"{AUTH_URL}?{query}"

    async def complete(self, code: str, state: str) -> IntegrationAccountModel:
        """Finish the OAuth flow: verify the state, exchange the code and store the tokens.

        Args:
            code: Authorization code from Google.
            state: State issued by :meth:`authorization_url`.

        Returns:
            The stored account.

        Raises:
            ValidationFailedError: If the state is invalid.
            AuthenticationError: If Google rejects the code.
        """
        user_id = verify_state(state)
        tokens = self._fake_tokens() if self.is_fake else await self._exchange(code)
        account = await self.get(user_id) or IntegrationAccountModel(user_id=user_id, provider=PROVIDER)
        account.account_email = tokens.email
        account.access_token_enc = self.cipher.encrypt(tokens.access_token)
        if tokens.refresh_token:
            account.refresh_token_enc = self.cipher.encrypt(tokens.refresh_token)
        account.scopes = tokens.scope
        account.expires_at = utc_now() + timedelta(seconds=tokens.expires_in)
        self.session.add(account)
        await self.session.flush()
        return account

    async def get(self, user_id: uuid.UUID) -> IntegrationAccountModel | None:
        """The user's Google Calendar connection, if any."""
        return await self.session.scalar(
            select(IntegrationAccountModel).where(
                IntegrationAccountModel.user_id == user_id, IntegrationAccountModel.provider == PROVIDER
            )
        )

    async def access_token(self, user_id: uuid.UUID) -> str:
        """Return a valid access token, refreshing it when it is about to expire.

        Raises:
            DeliveryError: Permanent when the user is not connected or Google revoked access.
        """
        account = await self.get(user_id)
        if account is None or not account.access_token_enc:
            raise DeliveryError("Google Calendar is not connected.", permanent=True)
        expires = account.expires_at
        if expires is None or expires - utc_now() > timedelta(seconds=REFRESH_MARGIN_SECONDS):
            return self.cipher.decrypt(account.access_token_enc)
        if self.is_fake:
            account.expires_at = utc_now() + timedelta(hours=1)
            return self.cipher.decrypt(account.access_token_enc)
        return await self._refresh(account)

    async def disconnect(self, user_id: uuid.UUID) -> bool:
        """Revoke the grant at Google (best effort) and forget the tokens.

        Returns:
            True when a connection existed.
        """
        account = await self.get(user_id)
        if account is None:
            return False
        if not self.is_fake and account.refresh_token_enc:
            await self._revoke(self.cipher.decrypt(account.refresh_token_enc))
        await self.session.delete(account)
        await self.session.flush()
        return True

    @staticmethod
    def _fake_tokens() -> OAuthTokens:
        return OAuthTokens("fake-access", "fake-refresh", 3600, CALENDAR_SCOPE, "fake-user@example.com")

    async def _exchange(self, code: str) -> OAuthTokens:
        data = await self._post(
            TOKEN_URL,
            {
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_calendar_redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        if "access_token" not in data:
            raise AuthenticationError("Google did not return an access token.")
        return OAuthTokens(
            data["access_token"],
            data.get("refresh_token"),
            int(data.get("expires_in", 3600)),
            str(data.get("scope", CALENDAR_SCOPE)),
            _email_from_id_token(data.get("id_token")),
        )

    async def _refresh(self, account: IntegrationAccountModel) -> str:
        if not account.refresh_token_enc:
            raise DeliveryError("Google Calendar must be reconnected.", permanent=True)
        data = await self._post(
            TOKEN_URL,
            {
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "refresh_token": self.cipher.decrypt(account.refresh_token_enc),
                "grant_type": "refresh_token",
            },
        )
        if "access_token" not in data:
            raise DeliveryError("Google rejected the stored authorization.", permanent=True)
        account.access_token_enc = self.cipher.encrypt(data["access_token"])
        account.expires_at = utc_now() + timedelta(seconds=int(data.get("expires_in", 3600)))
        await self.session.flush()
        return str(data["access_token"])

    async def _revoke(self, token: str) -> None:
        try:
            await self._post(REVOKE_URL, {"token": token})
        except DeliveryError:
            logger.warning("google_revoke_failed")

    async def _post(self, url: str, form: dict[str, str]) -> dict[str, object]:
        client = self.http or httpx.AsyncClient()
        try:
            response = await client.post(url, data=form, timeout=HTTP_TIMEOUT_SECONDS)
        except httpx.HTTPError as exc:
            raise DeliveryError(f"Google unreachable: {type(exc).__name__}") from exc
        finally:
            if self.http is None:
                await client.aclose()
        if response.status_code >= 500:
            raise DeliveryError(f"Google answered {response.status_code}.")
        try:
            return dict(response.json()) if response.content else {}
        except ValueError:
            return {}


def _email_from_id_token(id_token: object) -> str | None:
    """Read the email claim of an ID token without verifying it (the token came from Google over TLS)."""
    if not isinstance(id_token, str) or id_token.count(".") != 2:
        return None
    try:
        padded = id_token.split(".")[1] + "=="
        return json.loads(base64.urlsafe_b64decode(padded.encode())).get("email")
    except (ValueError, TypeError):
        return None
