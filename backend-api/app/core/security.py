import hashlib
import re
import uuid
from datetime import timedelta
from typing import Any

import bcrypt
import jwt

from app.core.clock import utc_now
from app.core.config import settings
from app.core.errors import AuthenticationError

BCRYPT_MAX_PASSWORD_BYTES = 72
REQUIRED_CLAIMS = ["exp", "sub", "type"]


def sanitize_filename(filename: str) -> str:
    """Reduce an uploaded filename to a safe display name.

    Only used for the display name stored in the database. Files on disk are
    named from generated identifiers, never from user input.

    Args:
        filename: Original file name string.

    Returns:
        File name without path separators or control characters.
    """
    base = re.split(r"[\\/]", filename)[-1]
    cleaned = re.sub(r"[\x00-\x1f]", "", base).strip()
    return cleaned or "recording"


def hash_share_token(token: str) -> str:
    """Return the SHA-256 hex digest under which a share token is stored.

    Share tokens carry 192 bits of entropy, so an unsalted fast hash is enough to
    keep a leaked table from exposing working links and allows an indexed lookup.

    Args:
        token: Plain share token as presented by a guest.

    Returns:
        Lower-case hex digest, 64 characters.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt.

    Args:
        password: Plain text password string.

    Returns:
        Hashed password string.
    """
    pwd_bytes = password.encode("utf-8")[:BCRYPT_MAX_PASSWORD_BYTES]
    return bcrypt.hashpw(pwd_bytes, bcrypt.gensalt(rounds=settings.bcrypt_rounds)).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash.

    Args:
        plain_password: Plain text password to check.
        hashed_password: Stored bcrypt password hash.

    Returns:
        True if matching, False otherwise.
    """
    try:
        plain_bytes = plain_password.encode("utf-8")[:BCRYPT_MAX_PASSWORD_BYTES]
        return bcrypt.checkpw(plain_bytes, hashed_password.encode("utf-8"))
    except ValueError:
        return False


def _encode_token(data: dict[str, Any], token_type: str, lifetime: timedelta) -> str:
    now = utc_now()
    claims = {**data, "exp": now + lifetime, "iat": now, "type": token_type}
    return jwt.encode(claims, settings.secret_key, algorithm=settings.algorithm)


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT access token.

    Args:
        data: Payload dictionary to encode (must include ``sub``).
        expires_delta: Optional custom lifetime.

    Returns:
        Encoded JWT token string.
    """
    return _encode_token(
        data, "access", expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )


def create_refresh_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT refresh token.

    Args:
        data: Payload dictionary to encode (must include ``sub`` and ``jti``).
        expires_delta: Optional custom lifetime.

    Returns:
        Encoded JWT refresh token string.
    """
    return _encode_token(
        data, "refresh", expires_delta or timedelta(days=settings.refresh_token_expire_days)
    )


def decode_jwt_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT signature and expiration.

    Args:
        token: JWT string to decode.

    Returns:
        Decoded payload dictionary.

    Raises:
        AuthenticationError: If the token is invalid or expired. The parser
            error is deliberately not echoed to the client.
    """
    try:
        return jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"require": REQUIRED_CLAIMS},
        )
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError(
            "Invalid or expired token.", code="INVALID_TOKEN"
        ) from exc


AGENT_AUDIENCE = "agent"
AGENT_TOKEN_TTL = timedelta(minutes=5)


def create_agent_token(
    user_id: uuid.UUID, meeting_id: uuid.UUID | None, conversation_id: uuid.UUID, token_version: int,
    turn_id: uuid.UUID | None = None, attempt: uuid.UUID | None = None,
) -> str:
    """Mint the short-lived token the AI service uses to call tools as the user.

    The token is scoped to one meeting (or to the whole workspace, read-only, when
    ``meeting_id`` is None) and one conversation and carries ``aud="agent"``, so it
    cannot be used as an ordinary access token.

    Args:
        user_id: User the agent acts for.
        meeting_id: The only meeting the token may edit, or None for a workspace thread.
        conversation_id: Conversation the turn belongs to.
        token_version: User's current token version, so a password change revokes it.
        turn_id: Tracked user message ID, if any.
        attempt: Current execution attempt for the tracked turn.

    Returns:
        Encoded JWT valid for five minutes.
    """
    return _encode_token(
        {
            "sub": str(user_id),
            "aud": AGENT_AUDIENCE,
            "scope": f"meeting:{meeting_id}" if meeting_id else "workspace",
            "conv": str(conversation_id),
            **({"turn": str(turn_id), "attempt": str(attempt)} if turn_id and attempt else {}),
            "tv": token_version,
        },
        "agent",
        AGENT_TOKEN_TTL,
    )


def decode_agent_token(token: str) -> dict[str, Any]:
    """Validate a delegated agent token, including its audience.

    Args:
        token: Encoded JWT.

    Returns:
        Decoded claims.

    Raises:
        AuthenticationError: If the token is invalid, expired, or not an agent token.
    """
    try:
        claims = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            audience=AGENT_AUDIENCE,
            options={"require": [*REQUIRED_CLAIMS, "aud"]},
        )
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid or expired token.", code="INVALID_TOKEN") from exc
    if claims.get("type") != "agent":
        raise AuthenticationError("Invalid or expired token.", code="INVALID_TOKEN")
    return claims
