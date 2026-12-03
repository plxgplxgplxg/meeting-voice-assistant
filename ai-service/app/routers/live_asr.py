"""Local streaming ASR endpoints: live websocket and draft transcription of stored files."""

from __future__ import annotations

import asyncio
import json
import secrets
from collections.abc import AsyncIterator
from pathlib import Path

import anyio.to_thread
import structlog
from fastapi import APIRouter, Depends, Request, WebSocket
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.auth import require_service_token
from app.core.config import ai_settings
from app.core.errors import ProviderNotConfiguredError, ServiceError
from app.deps import download_storage_key
from app.live_asr.pcm import MAX_FRAME_BYTES, s16le_to_float32
from app.live_asr.protocols import SAMPLE_RATE, AsrEngine
from app.live_asr.session_registry import SessionRegistry
from app.storage import MinioStorage

logger = structlog.get_logger(__name__)

ws_router = APIRouter()
router = APIRouter(prefix="/audio", tags=["Draft ASR"], dependencies=[Depends(require_service_token)])

CLOSE_POLICY = 1008
CLOSE_TOO_BIG = 1009
CLOSE_UNAVAILABLE = 1013
DRAFT_CHUNK_SECONDS = 1.0


def token_matches(provided: str) -> bool:
    """Constant-time comparison of a service token.

    Args:
        provided: Token sent by the caller.

    Returns:
        True when it equals the configured service token.
    """
    return bool(provided) and secrets.compare_digest(provided.encode(), ai_settings.ai_service_token.encode())


async def send_error(websocket: WebSocket, code: str, message: str, close_code: int) -> None:
    """Report a fatal session error and close.

    Args:
        websocket: Accepted connection.
        code: Stable error code.
        message: Human-readable detail.
        close_code: WebSocket close code.
    """
    await websocket.send_json({"type": "error", "code": code, "message": message})
    await websocket.close(code=close_code)


@ws_router.websocket("/internal/live-asr")
async def live_asr(websocket: WebSocket) -> None:
    """Recognise streamed PCM and push partial and final text back.

    Protocol: binary frames are 16 kHz mono signed 16-bit little-endian PCM (at most 64 KB each);
    the text frame ``{"type": "finish"}`` flushes the last sentence, answered by ``done``.
    The backend authenticates with the ``X-Service-Token`` header.
    """
    if not token_matches(websocket.headers.get("x-service-token", "")):
        await websocket.close(code=CLOSE_POLICY)
        return
    await websocket.accept()
    engine: AsrEngine | None = getattr(websocket.app.state, "asr_engine", None)
    registry = getattr(websocket.app.state, "asr_sessions", None)
    if engine is None or registry is None:
        await send_error(websocket, "LIVE_ASR_UNAVAILABLE", "Local ASR is not configured.", CLOSE_UNAVAILABLE)
        return
    if not registry.try_acquire():
        await send_error(websocket, "LIVE_CAPACITY", "All live ASR slots are busy.", CLOSE_UNAVAILABLE)
        return
    stream = engine.new_stream()
    try:
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                return
            data: bytes | None = message.get("bytes")
            if data is not None:
                if len(data) > MAX_FRAME_BYTES:
                    await send_error(websocket, "FRAME_TOO_LARGE", "Audio frame exceeds 64 KB.", CLOSE_TOO_BIG)
                    return
                for update in await anyio.to_thread.run_sync(stream.accept, s16le_to_float32(data)):
                    await websocket.send_json(update.as_dict())
                continue
            text = message.get("text")
            if text is not None and json.loads(text).get("type") == "finish":
                for update in await anyio.to_thread.run_sync(stream.finish):
                    await websocket.send_json(update.as_dict())
                await websocket.send_json({"type": "done"})
                await websocket.close()
                return
    except json.JSONDecodeError:
        await send_error(websocket, "BAD_MESSAGE", "Text frames must be JSON.", CLOSE_POLICY)
    finally:
        registry.release()


class DraftTranscribeRequest(BaseModel):
    """Payload to produce a draft transcript of a stored recording."""

    storage_key: str = Field(description="Recording key relative to the storage root")


async def decode_to_pcm(path: str) -> AsyncIterator[bytes]:
    """Stream a file as 16 kHz mono s16le PCM through ffmpeg.

    Args:
        path: Local audio file.

    Yields:
        Chunks of about one second of PCM.
    """
    process = await asyncio.create_subprocess_exec(
        "ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    chunk_bytes = int(SAMPLE_RATE * DRAFT_CHUNK_SECONDS) * 2
    assert process.stdout is not None
    try:
        while chunk := await process.stdout.read(chunk_bytes):
            yield chunk
    finally:
        if process.returncode is None:
            process.kill()
        await process.wait()


async def draft_lines(engine: AsrEngine, path: Path, registry: SessionRegistry) -> AsyncIterator[str]:
    """Run the recording through the engine faster than real time and yield NDJSON lines.

    Args:
        engine: Loaded ASR engine.
        path: Local copy of the recording; deleted when the stream ends.
        registry: Slot registry whose slot is released when the stream ends.

    Yields:
        One JSON line per closed sentence, then a ``done`` line (or an ``error`` line on failure).
    """
    stream = engine.new_stream()
    try:
        async for chunk in decode_to_pcm(str(path)):
            for update in await anyio.to_thread.run_sync(stream.accept, s16le_to_float32(chunk)):
                if update.kind == "final":
                    yield json.dumps(update.as_dict(), ensure_ascii=False) + "\n"
        for update in await anyio.to_thread.run_sync(stream.finish):
            yield json.dumps(update.as_dict(), ensure_ascii=False) + "\n"
        yield json.dumps({"type": "done"}) + "\n"
    except Exception as exc:
        logger.warning("draft_transcribe_failed", exc_info=True)
        yield json.dumps({"type": "error", "message": type(exc).__name__}) + "\n"
    finally:
        registry.release()
        MinioStorage().delete_temp(path)


@router.post("/draft-transcribe")
async def draft_transcribe(payload: DraftTranscribeRequest, request: Request) -> StreamingResponse:
    """Stream a draft transcript of a stored recording as NDJSON, one line per sentence.

    Raises:
        ProviderNotConfiguredError: If no local ASR engine is configured.
        ServiceError: ``LIVE_CAPACITY`` (503) when every ASR slot is busy.
    """
    engine: AsrEngine | None = getattr(request.app.state, "asr_engine", None)
    registry: SessionRegistry | None = getattr(request.app.state, "asr_sessions", None)
    if engine is None or registry is None:
        raise ProviderNotConfiguredError("Local ASR is not configured.", code="LIVE_ASR_UNAVAILABLE")
    if not registry.try_acquire():
        raise ServiceError("All ASR slots are busy.", code="LIVE_CAPACITY", status_code=503)
    try:
        path = await download_storage_key(payload.storage_key)
    except Exception:
        registry.release()
        raise
    return StreamingResponse(draft_lines(engine, path, registry), media_type="application/x-ndjson")
