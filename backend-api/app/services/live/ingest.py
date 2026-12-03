"""One live recording connection: audio frames in, stored parts and draft transcript out.

Wire protocol (client to server): binary frames made of a 4-byte big-endian frame number followed by
16 kHz mono s16le PCM; text frames ``{"type": "finish"}`` (other types are ignored). Server to client:
``ready``, ``ack`` (frames up to a number are stored), ``resync``, ``partial``, ``final``,
``quota_warning``, ``quota_exhausted``, ``draft_unavailable``, ``finished``, ``ping``, ``error``.
"""

import asyncio
import contextlib
import json
import uuid
from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Any, Protocol

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.live_asr_client import LiveAsrConnector, LiveAsrStream, LiveAsrUnavailableError
from app.core.config import settings
from app.models.user import UserModel
from app.services.billing.quota_service import QuotaService
from app.services.draft_service import DraftSegmentService
from app.services.live.session_service import PCM_BYTES_PER_SECOND, LiveSessionService
from app.services.meeting_events import notify_meeting

logger = structlog.get_logger(__name__)

SEQ_BYTES = 4
PING_SECONDS = 15.0
QUOTA_WARNING_SECONDS = 300.0
ASR_FLUSH_TIMEOUT_SECONDS = 10.0

SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]
ServiceFactory = Callable[[AsyncSession], LiveSessionService]
RemainingSeconds = Callable[[uuid.UUID, AsyncSession], Awaitable[float | None]]


class ClientChannel(Protocol):
    """The browser side of the connection."""

    async def receive(self) -> dict[str, Any]:
        """Next ASGI-style message: ``{"bytes": ...}``, ``{"text": ...}`` or a disconnect."""
        ...

    async def send_json(self, data: dict[str, Any]) -> None:
        """Send one JSON message."""
        ...


async def remaining_plan_seconds(user_id: uuid.UUID, db: AsyncSession) -> float | None:
    """Recording time left in the user's plan.

    Args:
        user_id: Recording owner.
        db: Database session.

    Returns:
        Seconds left, or None when the plan has no limit.
    """
    user = await db.get(UserModel, user_id)
    if user is None:
        return 0.0
    summary = await QuotaService(db).get_user_subscription_summary(user)
    if summary.total_duration_limit_minutes <= 0:
        return None
    return float(summary.remaining_duration_minutes * 60)


class LiveIngest:
    """Runs the protocol for one connected client of a live session."""

    def __init__(
        self,
        meeting_id: uuid.UUID,
        user_id: uuid.UUID,
        session_factory: SessionFactory,
        service_factory: ServiceFactory,
        remaining_seconds: RemainingSeconds,
        connector: LiveAsrConnector | None,
        part_seconds: float | None = None,
        still_owner: Callable[[], bool] = lambda: True,
    ) -> None:
        """Initialize the ingest.

        Args:
            meeting_id: Meeting being recorded.
            user_id: Recording owner, used for quota checks.
            session_factory: Opens a short database session; none is held while waiting for audio.
            service_factory: Builds the session service for a database session.
            remaining_seconds: Gives the recording time left in the plan, None for unlimited.
            connector: Local recogniser, or None to record audio only.
            part_seconds: Seconds of audio per stored part.
            still_owner: False once a newer connection replaced this one, so leaving does not
                mark the session interrupted under the new connection.
        """
        self.meeting_id = meeting_id
        self.user_id = user_id
        self.session_factory = session_factory
        self.service_factory = service_factory
        self.remaining_seconds = remaining_seconds
        self.connector = connector
        self.part_bytes = int((part_seconds or settings.live_part_seconds) * PCM_BYTES_PER_SECOND)
        self.buffer = bytearray()
        self.buffered_frames = 0
        self.last_seq = 0
        self.stored_seconds = 0.0
        self.asr: LiveAsrStream | None = None
        self.asr_task: asyncio.Task[None] | None = None
        self.warned = False
        self.next_quota_check = settings.live_quota_check_seconds
        self.channel: ClientChannel | None = None
        self.send_lock = asyncio.Lock()
        self.still_owner = still_owner

    async def run(self, channel: ClientChannel) -> str:
        """Serve the connection until the client finishes, leaves or the quota ends.

        Args:
            channel: The connected client.

        Returns:
            ``finished`` when the client sent ``finish`` or the quota ran out, else ``disconnected``.
        """
        self.channel = channel
        async with self.session_factory() as db:
            live = await self.service_factory(db).get(self.meeting_id)
            self.last_seq, self.stored_seconds = live.last_seq, live.audio_seconds
        await self.open_recogniser()
        await self.send({
            "type": "ready",
            "next_seq": self.last_seq + 1,
            "audio_seconds": round(self.stored_seconds, 2),
            "draft": self.asr is not None,
        })
        pinger = asyncio.create_task(self.keepalive())
        outcome = "disconnected"
        try:
            outcome = await self.read_loop(channel)
        except Exception:
            logger.exception("live_ingest_failed", meeting_id=str(self.meeting_id))
        finally:
            pinger.cancel()
            await self.flush(final=True)
            await self.close_recogniser(wait_for_final=outcome == "finished")
            if outcome != "finished" and self.still_owner():
                await self.mark_interrupted()
        if outcome == "finished":
            await self.send({"type": "finished", "audio_seconds": round(self.stored_seconds, 2)})
        return outcome

    async def read_loop(self, channel: ClientChannel) -> str:
        """Process client messages until the client finishes or leaves."""
        while True:
            message = await channel.receive()
            if message.get("type") == "websocket.disconnect":
                return "disconnected"
            data = message.get("bytes")
            if data is not None:
                if len(data) > settings.live_max_frame_bytes:
                    await self.send(
                        {"type": "error", "code": "FRAME_TOO_LARGE", "message": "Audio frame is too large."}
                    )
                    return "disconnected"
                if await self.accept_frame(data):
                    return "finished"
                continue
            text = message.get("text")
            if text is None:
                continue
            try:
                kind = json.loads(text).get("type")
            except json.JSONDecodeError:
                continue
            if kind == "finish":
                return "finished"

    async def accept_frame(self, data: bytes) -> bool:
        """Handle one binary frame.

        Args:
            data: Frame number followed by PCM.

        Returns:
            True when the plan's recording time ended with this frame.
        """
        if len(data) <= SEQ_BYTES:
            return False
        seq = int.from_bytes(data[:SEQ_BYTES], "big")
        expected = self.last_seq + self.buffered_frames + 1
        if seq < expected:
            return False
        if seq > expected:
            await self.send({"type": "resync", "next_seq": expected})
            return False
        pcm = bytes(data[SEQ_BYTES:])
        self.buffer.extend(pcm)
        self.buffered_frames += 1
        await self.forward_to_recogniser(pcm)
        if len(self.buffer) >= self.part_bytes:
            await self.flush()
            return await self.check_quota()
        return False

    async def flush(self, final: bool = False) -> None:
        """Store the buffered audio as one part and acknowledge its frames.

        Args:
            final: True when the connection is closing; nothing is sent to the client then.
        """
        if not self.buffer:
            return
        data = bytes(self.buffer)
        last_seq = self.last_seq + self.buffered_frames
        try:
            async with self.session_factory() as db:
                live = await self.service_factory(db).store_part(self.meeting_id, data, last_seq)
                self.stored_seconds = live.audio_seconds
                await db.commit()
        except Exception:
            logger.exception("live_part_failed", meeting_id=str(self.meeting_id))
            if not final:
                await self.send(
                    {"type": "error", "code": "LIVE_STORE_FAILED", "message": "Audio could not be stored."}
                )
            return
        self.buffer.clear()
        self.buffered_frames = 0
        self.last_seq = last_seq
        if not final:
            await self.send(
                {"type": "ack", "seq": self.last_seq, "audio_seconds": round(self.stored_seconds, 2)}
            )

    async def check_quota(self) -> bool:
        """Warn when the plan is nearly used up.

        Returns:
            True when it is exhausted and the recording must stop (FR-REC-10).
        """
        if self.stored_seconds < self.next_quota_check:
            return False
        self.next_quota_check = self.stored_seconds + settings.live_quota_check_seconds
        async with self.session_factory() as db:
            left = await self.remaining_seconds(self.user_id, db)
        if left is None:
            return False
        left -= self.stored_seconds
        if left <= 0:
            await self.send({"type": "quota_exhausted"})
            return True
        if left <= QUOTA_WARNING_SECONDS and not self.warned:
            self.warned = True
            await self.send({"type": "quota_warning", "remaining_seconds": int(left)})
        return False

    async def open_recogniser(self) -> None:
        """Start the local recogniser; recording continues audio-only when it is unavailable."""
        if self.connector is None:
            return
        try:
            self.asr = await self.connector.open()
        except LiveAsrUnavailableError:
            await self.send({"type": "draft_unavailable"})
            return
        self.asr_task = asyncio.create_task(self.pump_recogniser(self.asr, self.stored_seconds))

    async def forward_to_recogniser(self, pcm: bytes) -> None:
        """Pass audio to the recogniser; a failure only costs the draft, never the recording."""
        if self.asr is None:
            return
        try:
            await self.asr.send_audio(pcm)
        except Exception:
            logger.warning("live_asr_send_failed", meeting_id=str(self.meeting_id))
            stream, self.asr = self.asr, None
            with contextlib.suppress(Exception):
                await stream.close()
            await self.send({"type": "draft_unavailable"})

    async def pump_recogniser(self, stream: LiveAsrStream, base_seconds: float) -> None:
        """Forward recogniser output to the client and store closed sentences as drafts."""
        try:
            async for update in stream.updates():
                kind = update.get("type")
                text = str(update.get("text", "")).strip()
                start = base_seconds + float(update.get("start", 0.0))
                end = base_seconds + float(update.get("end", 0.0))
                if kind == "partial":
                    await self.send({"type": "partial", "text": text, "start": start, "end": end})
                elif kind == "final" and text:
                    order = await self.store_draft(text, start, end)
                    await self.send(
                        {"type": "final", "text": text, "start": start, "end": end, "order": order}
                    )
                elif kind == "error":
                    await self.send({"type": "draft_unavailable"})
                    return
        except Exception:
            logger.exception("live_asr_pump_failed", meeting_id=str(self.meeting_id))
            await self.send({"type": "draft_unavailable"})

    async def store_draft(self, text: str, start: float, end: float) -> int:
        """Persist one closed sentence and wake the meeting's event streams."""
        async with self.session_factory() as db:
            segment = await DraftSegmentService(db).append(self.meeting_id, text, start, end)
            await db.commit()
        await notify_meeting(self.meeting_id)
        return segment.sequence_order

    async def close_recogniser(self, wait_for_final: bool) -> None:
        """Close the recogniser, letting it emit its last sentence after a normal finish."""
        stream, self.asr = self.asr, None
        if stream is None or self.asr_task is None:
            return
        if wait_for_final:
            with contextlib.suppress(Exception):
                await stream.finish()
                await asyncio.wait_for(asyncio.shield(self.asr_task), timeout=ASR_FLUSH_TIMEOUT_SECONDS)
        self.asr_task.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await self.asr_task
        with contextlib.suppress(Exception):
            await stream.close()

    async def mark_interrupted(self) -> None:
        """Record that the client left without finishing."""
        try:
            async with self.session_factory() as db:
                await self.service_factory(db).mark_interrupted(self.meeting_id)
                await db.commit()
        except Exception:
            logger.exception("live_interrupt_failed", meeting_id=str(self.meeting_id))

    async def keepalive(self) -> None:
        """Ping the client and refresh ``last_seen_at`` so a silent pause is not taken for abandonment."""
        while True:
            await asyncio.sleep(PING_SECONDS)
            await self.send({"type": "ping"})
            try:
                async with self.session_factory() as db:
                    await self.service_factory(db).touch(self.meeting_id)
                    await db.commit()
            except Exception:
                logger.warning("live_touch_failed", meeting_id=str(self.meeting_id))

    async def send(self, data: dict[str, Any]) -> None:
        """Send to the client; a failed send means the client is gone and surfaces as a disconnect."""
        if self.channel is None:
            return
        async with self.send_lock:
            with contextlib.suppress(Exception):
                await self.channel.send_json(data)
