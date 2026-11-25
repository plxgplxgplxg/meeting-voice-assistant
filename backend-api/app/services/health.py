import asyncio
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol

import httpx
import structlog
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger(__name__)

PROBE_TIMEOUT_SECONDS = 3.0


class CheckStatus(StrEnum):
    """Outcome of one dependency check."""

    OK = "ok"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True, slots=True)
class CheckResult:
    """Result of probing one dependency.

    Attributes:
        status: Whether the dependency answered, answered partially, or did not answer.
        latency_ms: Time the probe took.
    """

    status: CheckStatus
    latency_ms: int


@dataclass(frozen=True, slots=True)
class ReadinessReport:
    """Aggregated readiness of the service.

    Attributes:
        ready: True when every critical dependency is ``ok``.
        checks: Per-dependency results keyed by probe name.
    """

    ready: bool
    checks: dict[str, CheckResult] = field(default_factory=dict)


class DependencyProbe(Protocol):
    """Seam for checking one dependency without leaking connection details."""

    name: str
    critical: bool

    async def check(self) -> CheckStatus:
        """Probe the dependency once.

        Returns:
            ``ok`` when it works, ``degraded`` when it works with reduced function.

        Raises:
            Exception: Any failure; the caller reports the dependency as unavailable.
        """
        ...


class DatabaseProbe:
    """Runs ``SELECT 1`` on a fresh session."""

    name = "database"
    critical = True

    def __init__(self, session_factory: Callable[[], AsyncSession]) -> None:
        """Initialize the probe.

        Args:
            session_factory: Builds an async session, normally ``async_session_factory``.
        """
        self.session_factory = session_factory

    async def check(self) -> CheckStatus:
        async with self.session_factory() as session:
            await session.execute(text("SELECT 1"))
        return CheckStatus.OK


class RedisProbe:
    """Pings the Redis broker used by Celery."""

    name = "redis"
    critical = True

    def __init__(self, url: str) -> None:
        """Initialize the probe.

        Args:
            url: Redis connection URL.
        """
        self.url = url

    async def check(self) -> CheckStatus:
        client = Redis.from_url(self.url, socket_connect_timeout=PROBE_TIMEOUT_SECONDS)
        try:
            await client.ping()
        finally:
            await client.aclose()
        return CheckStatus.OK


class AIServiceProbe:
    """Asks the AI service for its own health.

    Not critical: a provider outage must not take the backend out of rotation, because
    uploads, transcript editing and exports still work without the AI service.
    """

    name = "ai_service"
    critical = False

    def __init__(self, base_url: str, http_client: httpx.AsyncClient) -> None:
        """Initialize the probe.

        Args:
            base_url: AI service origin.
            http_client: Shared HTTP client of the application.
        """
        self.base_url = base_url.rstrip("/")
        self.http = http_client

    async def check(self) -> CheckStatus:
        response = await self.http.get(f"{self.base_url}/health", timeout=PROBE_TIMEOUT_SECONDS)
        response.raise_for_status()
        return CheckStatus.OK if response.json().get("status") == "healthy" else CheckStatus.DEGRADED


class ReadinessChecker:
    """Runs dependency probes concurrently, each bounded by a timeout."""

    def __init__(
        self, probes: Sequence[DependencyProbe], timeout_seconds: float = PROBE_TIMEOUT_SECONDS
    ) -> None:
        """Initialize the checker.

        Args:
            probes: Dependencies to check.
            timeout_seconds: Upper bound for each probe.
        """
        self.probes = probes
        self.timeout_seconds = timeout_seconds

    async def run(self) -> ReadinessReport:
        """Probe every dependency concurrently.

        Returns:
            A report that is ready only when all critical probes are ``ok``.
        """
        results = await asyncio.gather(*(self._run_probe(probe) for probe in self.probes))
        checks = {probe.name: result for probe, result in zip(self.probes, results, strict=True)}
        ready = all(
            checks[probe.name].status == CheckStatus.OK for probe in self.probes if probe.critical
        )
        return ReadinessReport(ready=ready, checks=checks)

    async def _run_probe(self, probe: DependencyProbe) -> CheckResult:
        started = time.perf_counter()
        try:
            status = await asyncio.wait_for(probe.check(), self.timeout_seconds)
        except Exception as exc:
            # Only the exception type is logged: driver messages can contain connection strings.
            logger.warning("readiness_probe_failed", probe=probe.name, error=type(exc).__name__)
            status = CheckStatus.UNAVAILABLE
        return CheckResult(status=status, latency_ms=round((time.perf_counter() - started) * 1000))
