import asyncio
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.clients.live_asr_client import LiveAsrUnavailableError
from app.core.errors import InvalidStateError
from app.domain.enums import JobKind, LiveSessionStatus, MeetingStatus
from app.models.audio_file import AudioFileModel
from app.models.live import DraftSegmentModel
from app.models.meeting import MeetingModel
from app.models.outbox import OutboxEventModel
from app.models.processing_job import ProcessingJobModel
from app.models.user import UserModel
from app.services.billing.quota_service import QuotaService
from app.services.live.ingest import LiveIngest
from app.services.live.session_service import (
    PCM_BYTES_PER_SECOND,
    LiveSessionService,
    part_key,
)
from app.services.processing.jobs import JobService
from app.services.processing.state import transition
from app.services.storage_service import StorageService

FRAME_BYTES = PCM_BYTES_PER_SECOND // 10


def frame(seq: int, size: int = FRAME_BYTES) -> bytes:
    return seq.to_bytes(4, "big") + bytes([seq % 251]) * size


class FakeEncoder:
    """Writes the PCM it receives, so the stored recording can be compared byte for byte."""

    def __init__(self) -> None:
        self.encoded: list[bytes] = []

    async def encode(self, pcm_path: Path, output_path: Path) -> None:
        data = pcm_path.read_bytes()
        self.encoded.append(data)
        output_path.write_bytes(b"fLaC" + data)


@dataclass
class FakeStream:
    """Recogniser session that answers each audio chunk with a scripted update."""

    script: list[dict[str, Any]] = field(default_factory=list)
    received: int = 0
    finished: bool = False
    closed: bool = False
    queue: asyncio.Queue = field(default_factory=asyncio.Queue)

    async def send_audio(self, pcm: bytes) -> None:
        self.received += len(pcm)
        if self.script:
            await self.queue.put(self.script.pop(0))

    async def finish(self) -> None:
        self.finished = True
        await self.queue.put({"type": "done"})

    async def updates(self) -> AsyncIterator[dict[str, Any]]:
        while True:
            update = await self.queue.get()
            yield update
            if update["type"] == "done":
                return

    async def close(self) -> None:
        self.closed = True


@dataclass
class FakeConnector:
    stream: FakeStream | None = None
    unavailable: bool = False

    async def open(self) -> FakeStream:
        if self.unavailable:
            raise LiveAsrUnavailableError()
        assert self.stream is not None
        return self.stream


class FakeChannel:
    """Client side of the socket: scripted incoming messages, recorded outgoing ones."""

    def __init__(self, incoming: list[dict[str, Any]]) -> None:
        self.incoming = list(incoming)
        self.sent: list[dict[str, Any]] = []

    async def receive(self) -> dict[str, Any]:
        await asyncio.sleep(0)
        if self.incoming:
            return self.incoming.pop(0)
        return {"type": "websocket.disconnect"}

    async def send_json(self, data: dict[str, Any]) -> None:
        self.sent.append(data)

    def kinds(self) -> list[str]:
        return [m["type"] for m in self.sent]


def binary(seq: int) -> dict[str, Any]:
    return {"type": "websocket.receive", "bytes": frame(seq)}


@pytest.fixture
def session_factory(test_engine: AsyncEngine):
    """Short sessions that never overlap, like the single in-memory SQLite connection requires."""
    maker = async_sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    lock = asyncio.Lock()

    @asynccontextmanager
    async def factory() -> AsyncIterator[AsyncSession]:
        async with lock, maker() as session:
            yield session

    return factory


class Env:
    """Sequential short sessions plus the collaborators every test needs."""

    def __init__(self, factory, storage: StorageService, user: UserModel) -> None:
        self.factory, self.storage, self.user = factory, storage, user
        self.encoder = FakeEncoder()

    def service(self, db: AsyncSession) -> LiveSessionService:
        return build_service(db, self.storage, self.encoder)

    async def start(self, title: str | None = None) -> uuid.UUID:
        async with self.factory() as db:
            meeting, _ = await self.service(db).start(self.user, title)
            await db.commit()
            return meeting.id

    async def live(self, meeting_id: uuid.UUID):
        async with self.factory() as db:
            return await self.service(db).get(meeting_id)

    def ingest(self, meeting_id: uuid.UUID, connector=None, **kw: Any) -> LiveIngest:
        return make_ingest(meeting_id, self.user, self.factory, self.storage, self.encoder, connector, **kw)


@pytest_asyncio.fixture(loop_scope="function")
async def env(db_session: AsyncSession, session_factory, storage: StorageService) -> Env:
    owner = UserModel(email="live@example.com", full_name="Live", password_hash="x")
    db_session.add(owner)
    await db_session.commit()
    await db_session.close()
    return Env(session_factory, storage, owner)


def build_service(db: AsyncSession, storage: StorageService, encoder: FakeEncoder) -> LiveSessionService:
    return LiveSessionService(db, storage, QuotaService(db), JobService(db), encoder)


async def no_limit(_user_id: uuid.UUID, _db: AsyncSession) -> float | None:
    return None


def make_ingest(
    meeting_id: uuid.UUID, user: UserModel, session_factory, storage, encoder, connector=None, **kw: Any
) -> LiveIngest:
    return LiveIngest(
        meeting_id, user.id, session_factory,
        lambda db: build_service(db, storage, encoder),
        kw.pop("remaining", no_limit), connector, part_seconds=0.5, **kw,
    )


@pytest.mark.parametrize(
    ("origin", "target", "allowed"),
    [
        (MeetingStatus.DRAFT, MeetingStatus.RECORDING, True),
        (MeetingStatus.RECORDING, MeetingStatus.UPLOADED, True),
        (MeetingStatus.RECORDING, MeetingStatus.READY, False),
        (MeetingStatus.RECORDING, MeetingStatus.TRANSCRIBING, False),
        (MeetingStatus.READY, MeetingStatus.RECORDING, False),
        (MeetingStatus.UPLOADED, MeetingStatus.RECORDING, False),
    ],
)
def test_recording_state_transitions(origin: MeetingStatus, target: MeetingStatus, allowed: bool) -> None:
    meeting = MeetingModel(title="t", status=origin)
    if allowed:
        transition(meeting, target)
        assert meeting.status == target
    else:
        with pytest.raises(InvalidStateError):
            transition(meeting, target)


@pytest.mark.asyncio
async def test_start_creates_a_recording_meeting_and_session(env: Env) -> None:
    async with env.factory() as db:
        service = env.service(db)
        meeting, live = await service.start(env.user, "  Họp tuần  ")
        assert meeting.status == MeetingStatus.RECORDING and meeting.title == "Họp tuần"
        assert live.status == LiveSessionStatus.ACTIVE and live.meeting_id == meeting.id
        assert [m.id for _, m in await service.open_sessions(env.user)] == [meeting.id]


@pytest.mark.asyncio
async def test_frames_are_stored_in_parts_and_acknowledged(env: Env) -> None:
    meeting_id = await env.start()
    finish = {"type": "websocket.receive", "text": '{"type":"finish"}'}
    channel = FakeChannel([binary(n) for n in range(1, 13)] + [finish])
    assert await env.ingest(meeting_id).run(channel) == "finished"

    assert [m["seq"] for m in channel.sent if m["type"] == "ack"] == [5, 10]
    assert channel.sent[0]["type"] == "ready" and channel.sent[0]["next_seq"] == 1
    assert channel.sent[-1]["type"] == "finished"
    live = await env.live(meeting_id)
    assert (live.parts_count, live.last_seq) == (3, 12)
    assert live.audio_seconds == pytest.approx(1.2)
    assert await env.storage.exists(part_key(meeting_id, 3))


@pytest.mark.asyncio
async def test_duplicate_frames_are_ignored_and_gaps_ask_for_resend(env: Env) -> None:
    meeting_id = await env.start()
    channel = FakeChannel([binary(1), binary(1), binary(3), binary(2), binary(3)])
    await env.ingest(meeting_id).run(channel)

    assert [m["next_seq"] for m in channel.sent if m["type"] == "resync"] == [2]
    live = await env.live(meeting_id)
    assert live.last_seq == 3 and live.audio_seconds == pytest.approx(0.3)


@pytest.mark.asyncio
async def test_disconnect_keeps_audio_and_a_reconnect_resumes_from_the_stored_frame(env: Env) -> None:
    meeting_id = await env.start()
    first = FakeChannel([binary(n) for n in range(1, 8)])
    assert await env.ingest(meeting_id).run(first) == "disconnected"

    async with env.factory() as db:
        service = env.service(db)
        live = await service.get(meeting_id)
        assert live.status == LiveSessionStatus.INTERRUPTED and live.last_seq == 7
        assert [m.id for _, m in await service.open_sessions(env.user)] == [meeting_id]
        await service.attach(await db.get(MeetingModel, meeting_id))
        await db.commit()

    second = FakeChannel([binary(n) for n in range(8, 11)])
    await env.ingest(meeting_id).run(second)
    assert second.sent[0]["next_seq"] == 8
    assert (await env.live(meeting_id)).last_seq == 10


@pytest.mark.asyncio
async def test_finalize_joins_parts_and_queues_official_processing(env: Env) -> None:
    meeting_id = await env.start()
    finish = {"type": "websocket.receive", "text": '{"type":"finish"}'}
    await env.ingest(meeting_id).run(FakeChannel([binary(n) for n in range(1, 13)] + [finish]))

    async with env.factory() as db:
        service = env.service(db)
        meeting = await db.get(MeetingModel, meeting_id)
        audio, discarded = await service.finalize(meeting)
        await db.commit()

        assert not discarded and audio is not None
        assert meeting.status == MeetingStatus.UPLOADED
        assert audio.duration_seconds == pytest.approx(1.2) and audio.storage_key.endswith(".flac")
        expected = b"".join(bytes([n % 251]) * FRAME_BYTES for n in range(1, 13))
        assert env.encoder.encoded[0] == expected
        job = await db.scalar(select(ProcessingJobModel).where(ProcessingJobModel.meeting_id == meeting_id))
        assert job.kind == JobKind.TRANSCRIBE and job.audio_file_id == audio.id
        assert await db.scalar(select(func.count()).select_from(OutboxEventModel)) == 1

        again, discarded_again = await service.finalize(meeting)
        assert again.id == audio.id and not discarded_again
        assert await db.scalar(select(func.count()).select_from(AudioFileModel)) == 1


@pytest.mark.asyncio
async def test_finalize_without_audio_discards_the_meeting(env: Env) -> None:
    async with env.factory() as db:
        service = env.service(db)
        meeting, live = await service.start(env.user, None)
        audio, discarded = await service.finalize(meeting)
        assert audio is None and discarded
        assert meeting.is_deleted and live.status == LiveSessionStatus.ABANDONED


@pytest.mark.asyncio
async def test_reaper_finishes_stale_sessions_and_leaves_fresh_ones(env: Env) -> None:
    stale, fresh, empty = await env.start("cũ"), await env.start("mới"), await env.start("trống")
    await env.ingest(stale).run(FakeChannel([binary(1), binary(2)]))

    async with env.factory() as db:
        service = env.service(db)
        for meeting_id, age in ((stale, 45), (empty, 45), (fresh, 1)):
            live = await service.get(meeting_id)
            live.last_seen_at = live.last_seen_at - timedelta(minutes=age)
        await db.commit()
    async with env.factory() as db:
        assert await env.service(db).reap(timedelta(minutes=30)) == 2
        await db.commit()
    async with env.factory() as db:
        rows = (await db.scalars(select(MeetingModel).where(MeetingModel.id.in_([stale, fresh, empty])))).all()
        by_title = {row.title: row for row in rows}
    assert by_title["cũ"].status == MeetingStatus.UPLOADED
    assert by_title["mới"].status == MeetingStatus.RECORDING and not by_title["mới"].is_deleted
    assert by_title["trống"].is_deleted


@pytest.mark.asyncio
async def test_recogniser_output_is_forwarded_and_final_sentences_become_drafts(env: Env) -> None:
    meeting_id = await env.start()
    stream = FakeStream(script=[
        {"type": "partial", "text": "xin ch", "start": 0.0, "end": 0.1},
        {"type": "final", "text": "xin chào", "start": 0.0, "end": 0.2},
    ])
    finish = {"type": "websocket.receive", "text": '{"type":"finish"}'}
    channel = FakeChannel([binary(1), binary(2), finish])
    await env.ingest(meeting_id, FakeConnector(stream)).run(channel)

    assert channel.sent[0]["draft"] is True
    assert {"partial", "final"} <= set(channel.kinds())
    assert stream.finished and stream.closed
    async with env.factory() as db:
        drafts = (await db.scalars(select(DraftSegmentModel).where(DraftSegmentModel.meeting_id == meeting_id))).all()
    assert [(d.content, d.sequence_order) for d in drafts] == [("xin chào", 1)]


@pytest.mark.asyncio
async def test_recording_continues_audio_only_when_the_recogniser_is_unavailable(env: Env) -> None:
    meeting_id = await env.start()
    channel = FakeChannel([binary(n) for n in range(1, 7)])
    await env.ingest(meeting_id, FakeConnector(unavailable=True)).run(channel)

    ready = next(m for m in channel.sent if m["type"] == "ready")
    assert "draft_unavailable" in channel.kinds() and ready["draft"] is False
    assert (await env.live(meeting_id)).last_seq == 6


@pytest.mark.asyncio
async def test_exhausted_quota_ends_the_recording(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "live_quota_check_seconds", 0.4)
    meeting_id = await env.start()

    async def almost_out(_user_id: uuid.UUID, _db: AsyncSession) -> float:
        return 0.6

    channel = FakeChannel([binary(n) for n in range(1, 30)])
    assert await env.ingest(meeting_id, remaining=almost_out).run(channel) == "finished"
    assert "quota_exhausted" in channel.kinds() and channel.sent[-1]["type"] == "finished"


@pytest.mark.asyncio
async def test_a_replaced_connection_does_not_mark_the_session_interrupted(env: Env) -> None:
    meeting_id = await env.start()
    await env.ingest(meeting_id, still_owner=lambda: False).run(FakeChannel([binary(1)]))
    assert (await env.live(meeting_id)).status == LiveSessionStatus.ACTIVE
