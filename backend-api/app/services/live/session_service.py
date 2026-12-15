import asyncio
import contextlib
import tempfile
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import DomainError, InvalidStateError, NotFoundError, ValidationFailedError
from app.domain.enums import JobKind, LiveSessionStatus, MeetingStatus
from app.models.audio_file import AudioFileModel
from app.models.live import LiveSessionModel
from app.models.meeting import MeetingModel
from app.models.user import UserModel
from app.services.billing.quota_service import QuotaService
from app.services.processing.jobs import JobService
from app.services.processing.state import transition
from app.services.storage_service import StorageService

logger = structlog.get_logger(__name__)

SAMPLE_RATE = 16000
PCM_BYTES_PER_SECOND = SAMPLE_RATE * 2
DEFAULT_TITLE = "Bản ghi âm trực tiếp"


def part_key(meeting_id: uuid.UUID, number: int) -> str:
    """Object key of one stored audio part (raw 16 kHz mono s16le PCM)."""
    return f"live/{meeting_id}/part-{number:05d}.pcm"


class PcmEncoder(Protocol):
    """Turns raw PCM into a compressed recording."""

    async def encode(self, pcm_path: Path, output_path: Path) -> None:
        """Encode ``pcm_path`` into ``output_path``.

        Raises:
            ValidationFailedError: If encoding fails.
        """
        ...


class FfmpegFlacEncoder:
    """Encodes 16 kHz mono s16le PCM into FLAC with ffmpeg."""

    def __init__(self, executable: str = "ffmpeg") -> None:
        self.executable = executable

    async def encode(self, pcm_path: Path, output_path: Path) -> None:
        process = await asyncio.create_subprocess_exec(
            self.executable, "-v", "error", "-y", "-f", "s16le", "-ar", str(SAMPLE_RATE), "-ac", "1",
            "-i", str(pcm_path), "-c:a", "flac", str(output_path),
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()
        if process.returncode != 0:
            logger.error("live_encode_failed", stderr=stderr.decode(errors="replace")[:300])
            raise ValidationFailedError("The recording could not be encoded.", code="LIVE_ENCODE_FAILED")


class LiveSessionService:
    """Lifecycle of live recordings: start, resume, store audio parts, finish, abandon."""

    def __init__(
        self,
        session: AsyncSession,
        storage: StorageService,
        quota: QuotaService,
        jobs: JobService,
        encoder: PcmEncoder | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            storage: Object storage for audio parts and the final recording.
            quota: Used to refuse new recordings when the quota is exhausted.
            jobs: Queues official processing through the transactional outbox.
            encoder: PCM to FLAC encoder; defaults to ffmpeg.
            clock: Time source.
        """
        self.session = session
        self.storage = storage
        self.quota = quota
        self.jobs = jobs
        self.encoder = encoder or FfmpegFlacEncoder()
        self.clock = clock

    async def start(self, user: UserModel, title: str | None) -> tuple[MeetingModel, LiveSessionModel]:
        """Create a meeting in the ``recording`` state with an active live session.

        Args:
            user: Recording owner.
            title: Optional meeting title.

        Returns:
            The meeting and its live session.

        Raises:
            QuotaExceededError: If the user has no recording quota left.
        """
        meeting = MeetingModel(
            title=(title or DEFAULT_TITLE).strip()[:255],
            status=MeetingStatus.DRAFT,
            created_by=user.id,
            host_id=user.id,
        )
        self.session.add(meeting)
        await self.session.flush()
        live = await self.start_for(meeting, user)
        return meeting, live

    async def start_for(self, meeting: MeetingModel, user: UserModel) -> LiveSessionModel:
        """Move an existing draft meeting to ``recording`` and open its live session.

        Args:
            meeting: Draft meeting created or scheduled earlier.
            user: Host starting the recording.

        Returns:
            The new live session.

        Raises:
            QuotaExceededError: If the user has no recording quota left.
            InvalidStateError: If the meeting is not a draft.
        """
        await self.quota.assert_within_quota(user)
        transition(meeting, MeetingStatus.RECORDING)
        meeting.started_at = self.clock()
        live = LiveSessionModel(meeting_id=meeting.id, user_id=user.id, last_seen_at=self.clock())
        self.session.add(live)
        await self.session.flush()
        return live

    async def get(self, meeting_id: uuid.UUID) -> LiveSessionModel:
        """Live session of a meeting.

        Raises:
            NotFoundError: If the meeting was not recorded live.
        """
        live = await self.session.scalar(
            select(LiveSessionModel).where(LiveSessionModel.meeting_id == meeting_id).with_for_update()
        )
        if live is None:
            raise NotFoundError("This meeting has no live recording.", code="LIVE_SESSION_NOT_FOUND")
        return live

    async def open_sessions(self, user: UserModel) -> list[tuple[LiveSessionModel, MeetingModel]]:
        """Recordings of the user that can still be continued or finished."""
        rows = await self.session.execute(
            select(LiveSessionModel, MeetingModel)
            .join(MeetingModel, MeetingModel.id == LiveSessionModel.meeting_id)
            .where(
                LiveSessionModel.user_id == user.id,
                LiveSessionModel.status.in_([LiveSessionStatus.ACTIVE, LiveSessionStatus.INTERRUPTED]),
                MeetingModel.status == MeetingStatus.RECORDING,
                MeetingModel.is_deleted.is_(False),
            )
            .order_by(LiveSessionModel.created_at.desc())
        )
        return [(live, meeting) for live, meeting in rows.all()]

    async def attach(self, meeting: MeetingModel) -> LiveSessionModel:
        """Mark the session active again when a client connects.

        Args:
            meeting: Meeting the client wants to record into.

        Returns:
            The live session, now ``active``.

        Raises:
            InvalidStateError: If the recording was already finished.
        """
        live = await self.get(meeting.id)
        if meeting.status != MeetingStatus.RECORDING or live.status in (
            LiveSessionStatus.FINALIZED, LiveSessionStatus.ABANDONED,
        ):
            raise InvalidStateError("This recording is already finished.", code="LIVE_SESSION_CLOSED")
        live.status = LiveSessionStatus.ACTIVE
        live.last_seen_at = self.clock()
        await self.session.flush()
        return live

    async def touch(self, meeting_id: uuid.UUID) -> None:
        """Record that a client is still connected."""
        live = await self.get(meeting_id)
        live.last_seen_at = self.clock()
        await self.session.flush()

    async def store_part(self, meeting_id: uuid.UUID, data: bytes, last_seq: int) -> LiveSessionModel:
        """Store one audio part and advance the session.

        Args:
            meeting_id: Meeting being recorded.
            data: Raw PCM of the part.
            last_seq: Number of the last audio frame the part contains.

        Returns:
            The updated session.
        """
        live = await self.get(meeting_id)
        await self.storage.save_bytes(part_key(meeting_id, live.parts_count + 1), data)
        live.parts_count += 1
        live.last_seq = max(live.last_seq, last_seq)
        live.audio_seconds += len(data) / PCM_BYTES_PER_SECOND
        live.last_seen_at = self.clock()
        await self.session.flush()
        return live

    async def mark_interrupted(self, meeting_id: uuid.UUID) -> None:
        """The client went away without finishing; keep the audio so it can continue or finish."""
        live = await self.get(meeting_id)
        if live.status == LiveSessionStatus.ACTIVE:
            live.status = LiveSessionStatus.INTERRUPTED
            live.last_seen_at = self.clock()
            await self.session.flush()

    async def finalize(self, meeting: MeetingModel) -> tuple[AudioFileModel | None, bool]:
        """Turn the stored parts into a recording and start official processing.

        A session with no audio is discarded together with its meeting. Repeating the call
        after success returns the same recording.

        Args:
            meeting: The meeting being recorded.

        Returns:
            ``(audio_file, discarded)``: the recording to process, or ``(None, True)`` when
            the session had no audio.

        Raises:
            InvalidStateError: If the meeting is neither recording nor already finished live.
        """
        live = await self.get(meeting.id)
        if live.status == LiveSessionStatus.FINALIZED:
            return await self._latest_audio(meeting.id), False
        if meeting.status != MeetingStatus.RECORDING:
            raise InvalidStateError("This recording is already finished.", code="LIVE_SESSION_CLOSED")
        if live.parts_count == 0:
            live.status = LiveSessionStatus.ABANDONED
            meeting.is_deleted = True
            await self.session.flush()
            return None, True

        audio_file_id = uuid.uuid4()
        key = f"{meeting.id}/{audio_file_id}.flac"
        size = await self._encode_parts(meeting.id, live.parts_count, key)
        audio = AudioFileModel(
            id=audio_file_id,
            meeting_id=meeting.id,
            file_name="live-recording.flac",
            storage_key=key,
            mime_type="audio/flac",
            duration_seconds=live.audio_seconds,
            file_size_bytes=size,
            upload_status="completed",
        )
        self.session.add(audio)
        meeting.duration_seconds = live.audio_seconds
        transition(meeting, MeetingStatus.UPLOADED)
        live.status = LiveSessionStatus.FINALIZED
        live.finalized_at = self.clock()
        await self.session.flush()
        await self.jobs.enqueue(meeting.id, JobKind.TRANSCRIBE, f"transcribe:{audio.id}", audio.id)
        return audio, False

    async def delete_parts(self, meeting_id: uuid.UUID, count: int) -> None:
        """Remove stored parts after a successful finalize; failures are logged, never raised."""
        for number in range(1, count + 1):
            with contextlib.suppress(DomainError, OSError):
                await self.storage.delete(part_key(meeting_id, number))

    async def reap(self, abandon_after: timedelta) -> int:
        """Finish sessions whose client has been gone longer than ``abandon_after`` (FR-REC-08).

        Args:
            abandon_after: Silence after which a session is finished automatically.

        Returns:
            Number of sessions finished or discarded.
        """
        cutoff = self.clock() - abandon_after
        stale = (
            await self.session.scalars(
                select(LiveSessionModel).where(
                    LiveSessionModel.status.in_([LiveSessionStatus.ACTIVE, LiveSessionStatus.INTERRUPTED]),
                    LiveSessionModel.last_seen_at < cutoff,
                )
            )
        ).all()
        handled = 0
        for live in stale:
            meeting = await self.session.get(MeetingModel, live.meeting_id)
            if meeting is None or meeting.status != MeetingStatus.RECORDING:
                live.status = LiveSessionStatus.ABANDONED
                continue
            try:
                parts = live.parts_count
                await self.finalize(meeting)
                await self.delete_parts(meeting.id, parts)
                handled += 1
            except DomainError as exc:
                logger.warning("live_reap_failed", meeting_id=str(meeting.id), code=exc.code)
        await self.session.flush()
        return handled

    async def _latest_audio(self, meeting_id: uuid.UUID) -> AudioFileModel | None:
        return await self.session.scalar(
            select(AudioFileModel)
            .where(AudioFileModel.meeting_id == meeting_id)
            .order_by(AudioFileModel.created_at.desc())
        )

    async def _encode_parts(self, meeting_id: uuid.UUID, parts: int, key: str) -> int:
        """Join the parts into one FLAC object and return its size."""
        with tempfile.TemporaryDirectory(prefix="live-") as directory:
            pcm_path, flac_path = Path(directory) / "audio.pcm", Path(directory) / "audio.flac"
            with pcm_path.open("wb") as handle:
                for number in range(1, parts + 1):
                    handle.write(await self.storage.read_bytes(part_key(meeting_id, number)))
            await self.encoder.encode(pcm_path, flac_path)
            await self.storage.upload_file(key, flac_path)
            return flac_path.stat().st_size
