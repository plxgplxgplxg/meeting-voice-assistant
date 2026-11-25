from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel

from app.core.config import settings
from app.core.database import async_session_factory
from app.services.health import (
    AIServiceProbe,
    CheckStatus,
    DatabaseProbe,
    ReadinessChecker,
    RedisProbe,
)

router = APIRouter(tags=["Health"])


class LivenessResponse(BaseModel):
    """Process liveness; carries no dependency information."""

    status: str
    service: str


class DependencyStatus(BaseModel):
    """State of one dependency."""

    status: CheckStatus
    latency_ms: int


class ReadinessResponse(BaseModel):
    """Whether the service can take traffic, with the state of each dependency."""

    status: str
    service: str
    checks: dict[str, DependencyStatus]


def get_readiness_checker(request: Request) -> ReadinessChecker:
    """Build the checker over the database, Redis and the AI service."""
    return ReadinessChecker(
        [
            DatabaseProbe(async_session_factory),
            RedisProbe(settings.redis_url),
            AIServiceProbe(settings.ai_service_url, request.state.http_client),
        ]
    )


@router.get("/health", response_model=LivenessResponse)
@router.get("/health/live", response_model=LivenessResponse)
async def liveness() -> LivenessResponse:
    """Report that the process is running, without touching any dependency.

    Container healthchecks use this endpoint: a database outage must remove the
    service from rotation (readiness), not restart it.
    """
    return LivenessResponse(status="healthy", service="backend-api")


@router.get("/health/ready", response_model=ReadinessResponse)
async def readiness(
    response: Response,
    checker: Annotated[ReadinessChecker, Depends(get_readiness_checker)],
) -> ReadinessResponse:
    """Report whether the service can take traffic.

    Returns 503 when the database or Redis is unreachable. An unavailable or
    degraded AI service is reported but does not make the backend not ready.
    """
    report = await checker.run()
    if not report.ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(
        status="ready" if report.ready else "not_ready",
        service="backend-api",
        checks={
            name: DependencyStatus(status=result.status, latency_ms=result.latency_ms)
            for name, result in report.checks.items()
        },
    )
