import json
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.errors import AIUnavailableError
from app.domain.enums import JobKind, JobStatus, MeetingStatus
from app.models.audio_file import AudioFileModel
from app.models.live import DraftSegmentModel
from app.models.meeting import MeetingModel
from app.models.processing_job import ProcessingJobModel
from app.models.transcript import TranscriptSegmentModel
from app.models.user import UserModel
from app.services import meeting_event_stream as stream_module
from app.services.draft_service import DraftSegmentService
from app.services.meeting_event_stream import BATCH_SIZE, StreamPosition, collect_frames
from app.services.processing import draft as draft_module
from app.services.processing.draft import DraftTranscriber


def parse(frame: str) -> tuple[str, Any, str | None]:
    event_id = None
    for line in frame.strip().splitlines():
        if line.startswith("id:"):
            event_id = line[3:].strip()
        elif line.startswith("event:"):
            name = line[6:].strip()
        elif line.startswith("data:"):
            data = json.loads(line[5:])
    return name, data, event_id


class Seed:
    """A meeting with an owner, created through a factory of short sequential sessions."""

    def __init__(self, factory) -> None:
        self.factory = factory
        self.meeting_id: uuid.UUID = uuid.uuid4()

    async def create(self, status: str = MeetingStatus.RECORDING) -> "Seed":
        async with self.factory() as db:
            user = UserModel(email=f"{uuid.uuid4().hex[:8]}@example.com", full_name="E", password_hash="x")
            db.add(user)
            await db.flush()
            meeting = MeetingModel(title="m", status=status, created_by=user.id)
            db.add(meeting)
            await db.commit()
            self.meeting_id = meeting.id
        return self

    async def add_drafts(self, texts: list[str]) -> None:
        async with self.factory() as db:
            for index, text in enumerate(texts):
                await DraftSegmentService(db).append(self.meeting_id, text, float(index), float(index) + 0.9)
            await db.commit()

    async def add_final(self, count: int, revision: int = 1) -> None:
        async with self.factory() as db:
            await DraftSegmentService(db).clear(self.meeting_id)
            for order in range(1, count + 1):
                db.add(TranscriptSegmentModel(
                    meeting_id=self.meeting_id, speaker_label="SPEAKER_00", start_time=float(order),
                    end_time=order + 0.5, content=f"câu {order}", sequence_order=order,
                ))
            meeting = await db.get(MeetingModel, self.meeting_id)
            meeting.transcript_revision = revision
            meeting.status = MeetingStatus.READY
            await db.commit()


@pytest.fixture
def factory(test_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch):
    maker = async_sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    @asynccontextmanager
    async def make() -> AsyncIterator[AsyncSession]:
        async with maker() as session:
            yield session

    monkeypatch.setattr(stream_module, "async_session_factory", make)

    async def silent(_meeting_id: uuid.UUID) -> None:
        return None

    monkeypatch.setattr(draft_module, "notify_meeting", silent)
    return make


@pytest.mark.asyncio
async def test_stream_starts_with_status_and_existing_drafts_then_sends_only_new_ones(factory) -> None:
    seed = await Seed(factory).create()
    await seed.add_drafts(["một", "hai"])

    frames, state, position = await collect_frames(seed.meeting_id, None, StreamPosition())
    names = [parse(f)[0] for f in frames]
    assert names == ["status", "summary.status", "index.status", "segment"]
    kind, payload, event_id = (parse(frames[-1])[1]["kind"], parse(frames[-1])[1], parse(frames[-1])[2])
    assert kind == "draft" and [i["content"] for i in payload["items"]] == ["một", "hai"]
    assert event_id == "draft:0:2"

    quiet, state, position = await collect_frames(seed.meeting_id, state, position)
    assert quiet == []

    await seed.add_drafts(["ba"])
    more, state, position = await collect_frames(seed.meeting_id, state, position)
    assert [parse(f)[0] for f in more] == ["segment"]
    assert [i["content"] for i in parse(more[0])[1]["items"]] == ["ba"]


@pytest.mark.asyncio
async def test_reconnect_with_last_event_id_skips_what_the_client_has(factory) -> None:
    seed = await Seed(factory).create()
    await seed.add_drafts(["một", "hai", "ba"])
    position = StreamPosition.parse("draft:0:2")
    frames, _, _ = await collect_frames(seed.meeting_id, None, position)
    segment = next(parse(f)[1] for f in frames if parse(f)[0] == "segment")
    assert [i["content"] for i in segment["items"]] == ["ba"]


@pytest.mark.asyncio
async def test_official_transcript_replaces_drafts_in_batches(factory) -> None:
    seed = await Seed(factory).create()
    await seed.add_drafts(["nháp"])
    _, state, position = await collect_frames(seed.meeting_id, None, StreamPosition())

    await seed.add_final(BATCH_SIZE * 2 + 20)
    frames, state, position = await collect_frames(seed.meeting_id, state, position)
    names = [parse(f)[0] for f in frames]
    assert names[:2] == ["status", "summary.status"] or names[0] == "status"
    assert "transcript.replaced" in names
    batches = [parse(f)[1] for f in frames if parse(f)[0] == "segment"]
    assert [len(b["items"]) for b in batches] == [BATCH_SIZE, BATCH_SIZE, 20]
    assert all(b["kind"] == "final" for b in batches)
    assert position == StreamPosition("final", 1, BATCH_SIZE * 2 + 20)
    assert [parse(f)[2] for f in frames if parse(f)[0] == "segment"][-1] == "final:1:120"


@pytest.mark.asyncio
async def test_late_client_gets_the_official_transcript_without_a_replaced_event(factory) -> None:
    seed = await Seed(factory).create(MeetingStatus.READY)
    await seed.add_final(3)
    frames, _, _ = await collect_frames(seed.meeting_id, None, StreamPosition())
    names = [parse(f)[0] for f in frames]
    assert "transcript.replaced" not in names and names[-1] == "segment"
    assert parse(frames[0])[1]["status"] == MeetingStatus.READY


@pytest.mark.asyncio
async def test_a_new_revision_after_reconnect_resends_everything(factory) -> None:
    seed = await Seed(factory).create(MeetingStatus.READY)
    await seed.add_final(2, revision=2)
    frames, _, _ = await collect_frames(seed.meeting_id, None, StreamPosition.parse("final:1:2"))
    names = [parse(f)[0] for f in frames]
    assert "transcript.replaced" in names
    assert [len(parse(f)[1]["items"]) for f in frames if parse(f)[0] == "segment"] == [2]


@pytest.mark.asyncio
async def test_deleted_meeting_ends_the_stream(factory) -> None:
    seed = await Seed(factory).create()
    async with factory() as db:
        (await db.get(MeetingModel, seed.meeting_id)).is_deleted = True
        await db.commit()
    frames, state, _ = await collect_frames(seed.meeting_id, None, StreamPosition())
    assert [parse(f)[0] for f in frames] == ["gone"] and state is None


def test_malformed_last_event_id_starts_from_the_beginning() -> None:
    for value in (None, "", "abc", "final:x:1", "other:1:1", "draft:1"):
        assert StreamPosition.parse(value) == StreamPosition()


class ScriptedDraftClient:
    def __init__(self, updates: list[dict[str, Any]], error: AIUnavailableError | None = None) -> None:
        self.updates, self.error, self.keys = updates, error, []

    async def stream_draft(self, storage_key: str) -> AsyncIterator[dict[str, Any]]:
        self.keys.append(storage_key)
        for update in self.updates:
            yield update
        if self.error:
            raise self.error


@pytest_asyncio.fixture(loop_scope="function")
async def upload(factory) -> tuple[Seed, uuid.UUID]:
    seed = await Seed(factory).create(MeetingStatus.UPLOADED)
    async with factory() as db:
        audio = AudioFileModel(meeting_id=seed.meeting_id, file_name="a.mp3", storage_key=f"{seed.meeting_id}/a.mp3")
        db.add(audio)
        await db.flush()
        job = ProcessingJobModel(
            meeting_id=seed.meeting_id, audio_file_id=audio.id, kind=JobKind.DRAFT_TRANSCRIBE,
            idempotency_key=f"draft:{audio.id}",
        )
        db.add(job)
        await db.commit()
        return seed, job.id


async def job_state(factory, job_id: uuid.UUID) -> ProcessingJobModel:
    async with factory() as db:
        return await db.get(ProcessingJobModel, job_id)


@pytest.mark.asyncio
async def test_draft_job_stores_sentences_and_succeeds(factory, upload) -> None:
    seed, job_id = upload
    client = ScriptedDraftClient([
        {"type": "final", "text": "xin chào", "start": 0.0, "end": 1.0},
        {"type": "final", "text": "  ", "start": 1.0, "end": 1.5},
        {"type": "final", "text": "tạm biệt", "start": 2.0, "end": 3.0},
        {"type": "done"},
    ])
    await DraftTranscriber(factory, client, max_seconds=60).run(job_id)

    async with factory() as db:
        drafts = (await db.scalars(select(DraftSegmentModel).order_by(DraftSegmentModel.sequence_order))).all()
        meeting = await db.get(MeetingModel, seed.meeting_id)
    assert [d.content for d in drafts] == ["xin chào", "tạm biệt"]
    assert (await job_state(factory, job_id)).status == JobStatus.SUCCEEDED
    assert meeting.status == MeetingStatus.UPLOADED


@pytest.mark.asyncio
async def test_draft_job_stops_once_the_official_transcript_exists(factory, upload) -> None:
    seed, job_id = upload
    await seed.add_final(2)
    client = ScriptedDraftClient([{"type": "final", "text": "muộn", "start": 0.0, "end": 1.0}])
    await DraftTranscriber(factory, client, max_seconds=60).run(job_id)
    assert client.keys == []
    assert (await job_state(factory, job_id)).status == JobStatus.SUCCEEDED
    async with factory() as db:
        assert (await db.scalars(select(DraftSegmentModel))).all() == []


@pytest.mark.asyncio
async def test_draft_failure_is_recorded_on_the_job_and_never_fails_the_meeting(factory, upload) -> None:
    seed, job_id = upload
    client = ScriptedDraftClient(
        [{"type": "final", "text": "một câu", "start": 0.0, "end": 1.0}],
        error=AIUnavailableError("AI service is unreachable.", retryable=True),
    )
    await DraftTranscriber(factory, client, max_seconds=60).run(job_id)

    job = await job_state(factory, job_id)
    assert job.status == JobStatus.FAILED and "unreachable" in job.error
    async with factory() as db:
        meeting = await db.get(MeetingModel, seed.meeting_id)
        assert meeting.status == MeetingStatus.UPLOADED and meeting.failure_reason is None
        assert len((await db.scalars(select(DraftSegmentModel))).all()) == 1


@pytest.mark.asyncio
async def test_draft_job_gives_up_after_its_time_budget(factory, upload) -> None:
    seed, job_id = upload
    ticks = iter(range(0, 1000, 100))
    client = ScriptedDraftClient([{"type": "final", "text": f"câu {n}", "start": n, "end": n + 1} for n in range(5)])
    await DraftTranscriber(factory, client, max_seconds=150, clock=lambda: float(next(ticks))).run(job_id)
    async with factory() as db:
        stored = (await db.scalars(select(DraftSegmentModel))).all()
    assert 0 < len(stored) < 5
    assert (await job_state(factory, job_id)).status == JobStatus.SUCCEEDED
