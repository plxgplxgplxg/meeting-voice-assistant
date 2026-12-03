from collections.abc import Awaitable, Callable
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from redis.exceptions import ConnectionError
from starlette.requests import Request

from app.api.rate_limit import (
    LOGIN_LIMIT,
    limit_assistant,
    limit_login,
    limit_refresh,
    limit_registration,
    limit_upload,
)


class FakeRedis:
    """In-memory counter for testing the login limiter's decisions."""

    def __init__(self) -> None:
        self.counts: dict[str, int] = {}
        self.unavailable = False

    async def eval(self, script: str, numkeys: int, key: str, seconds: int) -> list[int]:
        """Increment a simulated counter or raise when the store is unavailable."""
        if self.unavailable:
            raise ConnectionError("unavailable")
        self.counts[key] = self.counts.get(key, 0) + 1
        return [self.counts[key], seconds]


def request_for(redis: FakeRedis, address: str) -> Request:
    """Build a request using an injected store and client address."""
    app = SimpleNamespace(state=SimpleNamespace(rate_limit_redis=redis))
    return Request({"type": "http", "app": app, "client": (address, 1234), "headers": []})


@pytest.mark.asyncio
async def test_login_limit_is_per_address_and_returns_retry_after() -> None:
    """The next request is rejected after the limit, without blocking another address."""
    redis = FakeRedis()
    first = request_for(redis, "192.0.2.1")
    for _ in range(LOGIN_LIMIT):
        await limit_login(first)
    with pytest.raises(HTTPException) as failure:
        await limit_login(first)
    assert failure.value.status_code == 429
    assert failure.value.headers == {"Retry-After": "60"}
    await limit_login(request_for(redis, "192.0.2.2"))


@pytest.mark.asyncio
async def test_login_fails_closed_when_rate_store_is_unavailable() -> None:
    """A failed Redis connection cannot silently disable the login limiter."""
    redis = FakeRedis()
    redis.unavailable = True
    with pytest.raises(HTTPException) as failure:
        await limit_login(request_for(redis, "192.0.2.1"))
    assert failure.value.status_code == 503


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("limiter", "limit"),
    [(limit_registration, 10), (limit_refresh, 30), (limit_assistant, 30), (limit_upload, 10)],
)
async def test_other_sensitive_operations_have_separate_limits(
    limiter: Callable[[Request], Awaitable[None]], limit: int
) -> None:
    """Each operation is blocked after its own request budget is exhausted."""
    redis = FakeRedis()
    request = request_for(redis, "192.0.2.1")
    for _ in range(limit):
        await limiter(request)
    with pytest.raises(HTTPException) as failure:
        await limiter(request)
    assert failure.value.status_code == 429
    assert int(failure.value.headers["Retry-After"]) > 0
    await limit_login(request)
