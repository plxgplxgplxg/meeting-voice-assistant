"""Shared request limits for authentication endpoints."""

import hashlib
from typing import Any

from fastapi import HTTPException, Request
from redis.exceptions import RedisError

LOGIN_LIMIT = 10
LOGIN_WINDOW_SECONDS = 60
_COUNT_REQUEST = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return {count, redis.call('TTL', KEYS[1])}
"""


async def _limit(request: Request, bucket: str, limit: int) -> None:
    client = request.client.host if request.client else "unknown"
    digest = hashlib.sha256(client.encode()).hexdigest()
    redis: Any = request.app.state.rate_limit_redis
    try:
        count, ttl = await redis.eval(_COUNT_REQUEST, 1, f"mva:rate:{bucket}:{digest}", LOGIN_WINDOW_SECONDS)
    except RedisError as exc:
        raise HTTPException(status_code=503, detail="This operation is temporarily unavailable.") from exc
    if int(count) > limit:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(max(1, int(ttl)))},
        )


async def limit_login(request: Request) -> None:
    """Limit login requests per client address across application workers.

    Args:
        request: Incoming request with its address resolved by the trusted proxy.

    Raises:
        HTTPException: With 429 and Retry-After on excess, or 503 when Redis is unavailable.
    """
    await _limit(request, "login", LOGIN_LIMIT)


async def limit_registration(request: Request) -> None:
    """Limit registrations per client address to ten per minute."""
    await _limit(request, "registration", 10)


async def limit_refresh(request: Request) -> None:
    """Limit refresh requests per client address to thirty per minute."""
    await _limit(request, "refresh", 30)


async def limit_assistant(request: Request) -> None:
    """Limit assistant and chat requests per client address to thirty per minute."""
    await _limit(request, "assistant", 30)


async def limit_upload(request: Request) -> None:
    """Limit recording upload requests per client address to ten per minute."""
    await _limit(request, "upload", 10)


async def limit_password_reset(request: Request) -> None:
    """Limit password reset requests per client address to five per minute."""
    await _limit(request, "password-reset", 5)
