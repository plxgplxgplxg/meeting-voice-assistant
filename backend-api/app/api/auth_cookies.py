from typing import Annotated, Literal, TypedDict

from fastapi import Cookie, Response

from app.core.config import settings
from app.schemas.auth import TokenResponse
from app.services.auth_service import IssuedTokens

REFRESH_COOKIE_NAME = "refresh_token"
# Only the auth endpoints read the cookie, so the browser attaches it to nothing else.
REFRESH_COOKIE_PATH = "/api/v1/auth"

RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE_NAME, include_in_schema=False)]


class _CookieScope(TypedDict):
    path: str
    secure: bool
    httponly: bool
    samesite: Literal["strict"]


def _cookie_scope() -> _CookieScope:
    return {
        "path": REFRESH_COOKIE_PATH,
        "secure": settings.is_production,
        "httponly": True,
        "samesite": "strict",
    }


def deliver_tokens(response: Response, tokens: IssuedTokens) -> TokenResponse:
    """Put the refresh token in an HttpOnly cookie and return the part scripts may read.

    Args:
        response: Response that will carry the cookie.
        tokens: Token pair issued by the authentication service.

    Returns:
        The response body, holding only the access token.
    """
    response.set_cookie(
        REFRESH_COOKIE_NAME,
        tokens.refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        **_cookie_scope(),
    )
    return TokenResponse(access_token=tokens.access_token, expires_in=tokens.expires_in)


def clear_refresh_cookie(response: Response) -> None:
    """Remove the refresh cookie from the browser.

    Args:
        response: Response that will carry the expired cookie.
    """
    response.delete_cookie(REFRESH_COOKIE_NAME, **_cookie_scope())
