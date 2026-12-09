"""Sign in with Google: authorization code flow with PKCE and a one-time code for the frontend."""

import base64
import hashlib
import json
import secrets
import uuid
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlencode

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.config import settings
from app.core.ephemeral_store import EphemeralStore
from app.core.errors import AuthenticationError, DomainError
from app.models.auth_session import OAuthAccountModel
from app.models.user import UserModel
from app.services.billing.subscription_service import SubscriptionService

PROVIDER = "google"
AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
STATE_TTL_SECONDS = 600
LOGIN_CODE_TTL_SECONDS = 60
STATE_KEY = "oauth-state:"
CODE_KEY = "oauth-code:"


class GoogleNotConfiguredError(DomainError):
    """Google sign-in is not enabled on this deployment."""

    default_code = "GOOGLE_NOT_CONFIGURED"
    default_status = 404


@dataclass(frozen=True, slots=True)
class GoogleProfile:
    """The verified identity Google reports for the signed-in person."""

    subject: str
    email: str
    full_name: str
    avatar_url: str | None


class GoogleClient(Protocol):
    """Talks to Google's token and userinfo endpoints."""

    async def fetch_profile(self, code: str, code_verifier: str) -> GoogleProfile:
        """Exchange an authorization code for the signed-in person's verified profile."""


class HttpGoogleClient:
    """``GoogleClient`` over HTTPS."""

    def __init__(self, http: httpx.AsyncClient) -> None:
        """Remember the shared HTTP client.

        Args:
            http: Client from the application lifespan.
        """
        self._http = http

    async def fetch_profile(self, code: str, code_verifier: str) -> GoogleProfile:
        """Exchange the code, then read the userinfo of the access token.

        Raises:
            AuthenticationError: If Google rejects the code or the email is not verified.
        """
        failure = AuthenticationError("Google sign-in failed.", code="GOOGLE_AUTH_FAILED")
        try:
            token = await self._http.post(
                TOKEN_URL,
                data={
                    "code": code,
                    "client_id": settings.google_client_id,
                    "client_secret": settings.google_client_secret,
                    "redirect_uri": settings.google_redirect_uri,
                    "grant_type": "authorization_code",
                    "code_verifier": code_verifier,
                },
            )
            if token.status_code != 200:
                raise failure
            info = await self._http.get(
                USERINFO_URL, headers={"Authorization": f"Bearer {token.json()['access_token']}"}
            )
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise failure from exc
        if info.status_code != 200:
            raise failure
        data = info.json()
        if not data.get("email") or not data.get("email_verified") or not data.get("sub"):
            raise AuthenticationError(
                "Google account email is not verified.", code="GOOGLE_EMAIL_NOT_VERIFIED"
            )
        return GoogleProfile(
            subject=str(data["sub"]),
            email=str(data["email"]).lower(),
            full_name=str(data.get("name") or data["email"].split("@")[0])[:255],
            avatar_url=data.get("picture"),
        )


def _challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def google_enabled() -> bool:
    """Whether Google sign-in is configured."""
    return bool(settings.google_client_id and settings.google_client_secret)


class GoogleOAuthService:
    """Runs the Google sign-in flow and finds or creates the matching account."""

    def __init__(
        self,
        session: AsyncSession,
        store: EphemeralStore,
        google: GoogleClient,
        subscriptions: SubscriptionService | None = None,
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            store: Shared store for the flow state and the one-time login code.
            google: Client for Google's endpoints.
            subscriptions: Creates the Free subscription for new accounts.
        """
        self.session = session
        self.store = store
        self.google = google
        self.subscriptions = subscriptions or SubscriptionService(session)

    async def authorization_url(self) -> str:
        """Create the Google consent URL and remember its PKCE verifier under the state.

        Returns:
            The URL to send the browser to.

        Raises:
            GoogleNotConfiguredError: If no Google client is configured.
        """
        if not google_enabled():
            raise GoogleNotConfiguredError("Google sign-in is not enabled.")
        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        await self.store.put(f"{STATE_KEY}{state}", verifier, STATE_TTL_SECONDS)
        query = urlencode(
            {
                "client_id": settings.google_client_id,
                "redirect_uri": settings.google_redirect_uri,
                "response_type": "code",
                "scope": "openid email profile",
                "state": state,
                "code_challenge": _challenge(verifier),
                "code_challenge_method": "S256",
                "prompt": "select_account",
            }
        )
        return f"{AUTHORIZE_URL}?{query}"

    async def complete_callback(self, code: str, state: str) -> str:
        """Verify the callback, resolve the account and issue a one-time login code.

        Args:
            code: Authorization code from Google.
            state: State returned by Google; it must match a pending flow and works once.

        Returns:
            A one-time code the frontend exchanges for tokens.

        Raises:
            AuthenticationError: If the state is unknown or expired, or Google rejects the code.
        """
        verifier = await self.store.pop(f"{STATE_KEY}{state}")
        if verifier is None:
            raise AuthenticationError(
                "Google sign-in expired. Please try again.", code="GOOGLE_STATE_INVALID"
            )
        profile = await self.google.fetch_profile(code, verifier)
        user = await self._resolve_user(profile)
        login_code = secrets.token_urlsafe(32)
        await self.store.put(
            f"{CODE_KEY}{login_code}", json.dumps({"user_id": str(user.id)}), LOGIN_CODE_TTL_SECONDS
        )
        return login_code

    async def redeem_login_code(self, login_code: str) -> UserModel:
        """Exchange the one-time code for the user it was issued to.

        Raises:
            AuthenticationError: If the code is unknown, expired or already used.
        """
        raw = await self.store.pop(f"{CODE_KEY}{login_code}")
        invalid = AuthenticationError("Sign-in code is invalid or expired.", code="GOOGLE_CODE_INVALID")
        if raw is None:
            raise invalid
        user = await self.session.get(UserModel, uuid.UUID(json.loads(raw)["user_id"]))
        if user is None or not user.is_active:
            raise invalid
        return user

    async def _resolve_user(self, profile: GoogleProfile) -> UserModel:
        email = profile.email.lower()
        linked = await self.session.scalar(
            select(OAuthAccountModel).where(
                OAuthAccountModel.provider == PROVIDER, OAuthAccountModel.provider_user_id == profile.subject
            )
        )
        if linked is not None:
            user = await self.session.get(UserModel, linked.user_id)
            if user is not None:
                return user
        user = await self.session.scalar(
            select(UserModel).where(func.lower(UserModel.email) == email)
        )
        if user is None:
            user = UserModel(
                email=email,
                full_name=profile.full_name,
                password_hash=None,
                role="user",
                is_active=True,
                avatar_url=profile.avatar_url,
                email_verified_at=utc_now(),
            )
            self.session.add(user)
            await self.session.flush()
            await self.subscriptions.create_free_subscription(user.id)
        elif not user.avatar_url and profile.avatar_url:
            user.avatar_url = profile.avatar_url
        self.session.add(
            OAuthAccountModel(
                user_id=user.id, provider=PROVIDER, provider_user_id=profile.subject, email=profile.email
            )
        )
        await self.session.flush()
        return user
