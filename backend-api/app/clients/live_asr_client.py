"""WebSocket client of the AI service's live speech recognition."""

import json
from collections.abc import AsyncIterator
from typing import Any, Protocol

import structlog
from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import WebSocketException

from app.core.config import settings
from app.core.errors import DomainError

logger = structlog.get_logger(__name__)


class LiveAsrUnavailableError(DomainError):
    """The local recogniser cannot take this session (not configured, full, or unreachable)."""

    default_code = "LIVE_ASR_UNAVAILABLE"
    default_status = 503

    def __init__(self, message: str = "Live transcription is unavailable.") -> None:
        super().__init__(message)


class LiveAsrStream(Protocol):
    """One recognition session: audio in, partial and final text out."""

    async def send_audio(self, pcm: bytes) -> None:
        """Send 16 kHz mono signed 16-bit little-endian PCM."""
        ...

    async def finish(self) -> None:
        """Flush the last sentence; ``updates`` ends after the closing ``done``."""
        ...

    def updates(self) -> AsyncIterator[dict[str, Any]]:
        """Yield ``partial``, ``final``, ``error`` and ``done`` messages."""
        ...

    async def close(self) -> None:
        """Release the connection."""
        ...


class LiveAsrConnector(Protocol):
    """Opens recognition sessions."""

    async def open(self) -> LiveAsrStream:
        """Start a session.

        Raises:
            LiveAsrUnavailableError: If the recogniser cannot be reached or has no free slot.
        """
        ...


class WebsocketLiveAsrStream:
    """Recognition session over a WebSocket to the AI service."""

    def __init__(self, connection: ClientConnection) -> None:
        self.connection = connection

    async def send_audio(self, pcm: bytes) -> None:
        await self.connection.send(pcm)

    async def finish(self) -> None:
        await self.connection.send(json.dumps({"type": "finish"}))

    async def updates(self) -> AsyncIterator[dict[str, Any]]:
        try:
            async for raw in self.connection:
                if isinstance(raw, str):
                    yield json.loads(raw)
        except WebSocketException as exc:
            logger.warning("live_asr_stream_closed", error=type(exc).__name__)

    async def close(self) -> None:
        await self.connection.close()


class WebsocketLiveAsrConnector:
    """Connects to ``/internal/live-asr`` of the AI service with the service token."""

    def __init__(self, base_url: str | None = None, service_token: str | None = None) -> None:
        """Initialize the connector.

        Args:
            base_url: AI service origin (http or https); defaults to ``AI_SERVICE_URL``.
            service_token: Shared secret; defaults to ``AI_SERVICE_TOKEN``.
        """
        origin = (base_url or settings.ai_service_url).rstrip("/")
        ws_origin = origin.replace("https://", "wss://", 1).replace("http://", "ws://", 1)
        self.url = f"{ws_origin}/internal/live-asr"
        self.service_token = service_token or settings.ai_service_token

    async def open(self) -> LiveAsrStream:
        try:
            connection = await connect(
                self.url,
                additional_headers={"X-Service-Token": self.service_token},
                max_size=2**20,
                open_timeout=5,
            )
        except (OSError, WebSocketException, TimeoutError) as exc:
            raise LiveAsrUnavailableError() from exc
        return WebsocketLiveAsrStream(connection)
