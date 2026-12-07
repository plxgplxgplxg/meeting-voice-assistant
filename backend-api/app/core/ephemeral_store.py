"""Short-lived key/value storage shared by every worker (Redis in production, memory in tests).

It backs state that must expire on its own and be visible to all processes: revoked session ids,
OAuth state and one-time login codes, password-reset codes and their attempt counters.
"""

import time
from typing import Protocol

from redis.asyncio import Redis


class EphemeralStore(Protocol):
    """Key/value store whose entries expire after a time to live."""

    async def put(self, key: str, value: str, ttl_seconds: int) -> None:
        """Store ``value`` under ``key`` for ``ttl_seconds``, replacing any previous entry."""

    async def put_if_absent(self, key: str, value: str, ttl_seconds: int) -> bool:
        """Store only when the key is free; return whether it was stored."""

    async def get(self, key: str) -> str | None:
        """Read a live entry, or None."""

    async def pop(self, key: str) -> str | None:
        """Read and delete an entry atomically, so a one-time value is used once."""

    async def delete(self, key: str) -> None:
        """Remove an entry if present."""

    async def increment(self, key: str, ttl_seconds: int) -> int:
        """Add one to a counter, starting its time to live on the first increment; return the new count."""


class RedisEphemeralStore:
    """``EphemeralStore`` on a Redis connection."""

    PREFIX = "mva:eph:"

    def __init__(self, redis: Redis) -> None:
        """Wrap a Redis client created with ``decode_responses`` left off (values are decoded here).

        Args:
            redis: Async Redis client.
        """
        self._redis = redis

    def _key(self, key: str) -> str:
        return f"{self.PREFIX}{key}"

    async def put(self, key: str, value: str, ttl_seconds: int) -> None:
        """Store a value with a time to live."""
        await self._redis.set(self._key(key), value, ex=ttl_seconds)

    async def put_if_absent(self, key: str, value: str, ttl_seconds: int) -> bool:
        """Store a value only when the key does not exist."""
        return bool(await self._redis.set(self._key(key), value, ex=ttl_seconds, nx=True))

    async def get(self, key: str) -> str | None:
        """Read a value."""
        raw = await self._redis.get(self._key(key))
        return raw.decode() if isinstance(raw, bytes) else raw

    async def pop(self, key: str) -> str | None:
        """Read and delete a value in one Redis command."""
        raw = await self._redis.getdel(self._key(key))
        return raw.decode() if isinstance(raw, bytes) else raw

    async def delete(self, key: str) -> None:
        """Delete a value."""
        await self._redis.delete(self._key(key))

    async def increment(self, key: str, ttl_seconds: int) -> int:
        """Increment a counter; the first increment sets its expiry."""
        full = self._key(key)
        count = int(await self._redis.incr(full))
        if count == 1:
            await self._redis.expire(full, ttl_seconds)
        return count


class InMemoryEphemeralStore:
    """Process-local ``EphemeralStore`` for tests and single-process development."""

    def __init__(self) -> None:
        """Create an empty store."""
        self._entries: dict[str, tuple[str, float]] = {}

    def _live(self, key: str) -> str | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        if entry[1] <= time.monotonic():
            del self._entries[key]
            return None
        return entry[0]

    async def put(self, key: str, value: str, ttl_seconds: int) -> None:
        """Store a value with a time to live."""
        self._entries[key] = (value, time.monotonic() + ttl_seconds)

    async def put_if_absent(self, key: str, value: str, ttl_seconds: int) -> bool:
        """Store a value only when the key is free."""
        if self._live(key) is not None:
            return False
        await self.put(key, value, ttl_seconds)
        return True

    async def get(self, key: str) -> str | None:
        """Read a value."""
        return self._live(key)

    async def pop(self, key: str) -> str | None:
        """Read and delete a value."""
        value = self._live(key)
        self._entries.pop(key, None)
        return value

    async def delete(self, key: str) -> None:
        """Delete a value."""
        self._entries.pop(key, None)

    async def increment(self, key: str, ttl_seconds: int) -> int:
        """Increment a counter; the first increment sets its expiry."""
        current = self._live(key)
        if current is None:
            self._entries[key] = ("1", time.monotonic() + ttl_seconds)
            return 1
        count = int(current) + 1
        self._entries[key] = (str(count), self._entries[key][1])
        return count
