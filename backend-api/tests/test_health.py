import asyncio
import time

import httpx
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.api.health import get_readiness_checker
from app.main import app
from app.services.health import (
    AIServiceProbe,
    CheckStatus,
    DatabaseProbe,
    ReadinessChecker,
    RedisProbe,
)


class StubProbe:
    def __init__(
        self,
        name: str,
        critical: bool = True,
        status: CheckStatus = CheckStatus.OK,
        error: Exception | None = None,
        delay: float = 0.0,
    ) -> None:
        self.name, self.critical, self.status, self.error, self.delay = (
            name, critical, status, error, delay,
        )

    async def check(self) -> CheckStatus:
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return self.status


@pytest_asyncio.fixture
async def http():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.pop(get_readiness_checker, None)


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/health", "/health/live"])
async def test_liveness_reports_healthy_without_touching_dependencies(http, path: str) -> None:
    response = await http.get(path)

    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "backend-api"}


@pytest.mark.asyncio
async def test_all_critical_probes_ok_means_ready() -> None:
    report = await ReadinessChecker([StubProbe("database"), StubProbe("redis")]).run()

    assert report.ready is True
    assert {name: result.status for name, result in report.checks.items()} == {
        "database": CheckStatus.OK,
        "redis": CheckStatus.OK,
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("broken", ["database", "redis"])
async def test_a_failing_critical_probe_means_not_ready(broken: str) -> None:
    probes = [
        StubProbe(name, error=OSError("down") if name == broken else None)
        for name in ("database", "redis")
    ]

    report = await ReadinessChecker(probes).run()

    assert report.ready is False
    assert report.checks[broken].status == CheckStatus.UNAVAILABLE


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "probe",
    [
        StubProbe("ai_service", critical=False, status=CheckStatus.DEGRADED),
        StubProbe("ai_service", critical=False, error=OSError("down")),
    ],
)
async def test_the_ai_service_never_makes_the_backend_not_ready(probe: StubProbe) -> None:
    report = await ReadinessChecker([StubProbe("database"), probe]).run()

    assert report.ready is True
    assert report.checks["ai_service"].status != CheckStatus.OK


@pytest.mark.asyncio
async def test_a_hanging_probe_is_cut_off_and_reported_unavailable() -> None:
    started = time.perf_counter()
    report = await ReadinessChecker([StubProbe("database", delay=5.0)], timeout_seconds=0.05).run()

    assert time.perf_counter() - started < 1.0
    assert report.ready is False
    assert report.checks["database"].status == CheckStatus.UNAVAILABLE


@pytest.mark.asyncio
async def test_probes_run_concurrently() -> None:
    probes = [StubProbe(name, delay=0.2) for name in ("database", "redis", "ai_service")]

    started = time.perf_counter()
    await ReadinessChecker(probes).run()

    assert time.perf_counter() - started < 0.5


@pytest.mark.asyncio
async def test_readiness_endpoint_returns_200_with_each_check(http) -> None:
    app.dependency_overrides[get_readiness_checker] = lambda: ReadinessChecker(
        [StubProbe("database"), StubProbe("ai_service", critical=False, status=CheckStatus.DEGRADED)]
    )

    response = await http.get("/health/ready")

    body = response.json()
    assert response.status_code == 200 and body["status"] == "ready"
    assert body["checks"]["database"]["status"] == "ok"
    assert body["checks"]["ai_service"]["status"] == "degraded"


@pytest.mark.asyncio
async def test_readiness_endpoint_returns_503_and_hides_connection_details(http) -> None:
    secret = "postgresql://user:hunter2@db.internal/app"
    app.dependency_overrides[get_readiness_checker] = lambda: ReadinessChecker(
        [StubProbe("database", error=RuntimeError(secret))]
    )

    response = await http.get("/health/ready")

    assert response.status_code == 503 and response.json()["status"] == "not_ready"
    assert "hunter2" not in response.text


@pytest.mark.asyncio
async def test_database_probe_runs_a_query(test_engine) -> None:
    factory = async_sessionmaker(bind=test_engine, expire_on_commit=False)

    assert await DatabaseProbe(factory).check() == CheckStatus.OK


@pytest.mark.asyncio
async def test_unreachable_redis_is_unavailable() -> None:
    report = await ReadinessChecker([RedisProbe("redis://127.0.0.1:1/0")], timeout_seconds=2.0).run()

    assert report.checks["redis"].status == CheckStatus.UNAVAILABLE


def ai_probe(handler) -> AIServiceProbe:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return AIServiceProbe("http://ai", client)


@pytest.mark.asyncio
async def test_ai_probe_maps_the_ai_service_health_payload() -> None:
    healthy = ai_probe(lambda request: httpx.Response(200, json={"status": "healthy"}))
    degraded = ai_probe(lambda request: httpx.Response(200, json={"status": "degraded"}))

    assert await healthy.check() == CheckStatus.OK
    assert await degraded.check() == CheckStatus.DEGRADED


@pytest.mark.asyncio
async def test_ai_probe_fails_on_http_errors() -> None:
    probe = ai_probe(lambda request: httpx.Response(500))

    with pytest.raises(httpx.HTTPStatusError):
        await probe.check()
