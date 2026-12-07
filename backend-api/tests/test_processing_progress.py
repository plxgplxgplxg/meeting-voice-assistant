import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.domain.enums import JobKind, JobStatus, MeetingStatus
from app.models.audio_file import AudioFileModel
from app.models.meeting import MeetingModel
from app.models.processing_job import ProcessingJobModel
from app.models.user import UserModel
from app.services import meeting_progress_stream as progress_stream
from app.services.meeting_progress_stream import diff_frames, read_processing
from app.services.processing.progress import (
    ProgressSubject,
    StepTiming,
    estimate_progress,
    load_progress,
)

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
MEETING_ID = uuid.uuid4()


def subject(status: str, summary: str = "none", index: str = "none") -> ProgressSubject:
    return ProgressSubject(MEETING_ID, status, summary, index)


def transcribing(elapsed: float, audio_seconds: float = 600.0) -> StepTiming:
    return StepTiming(NOW - timedelta(seconds=elapsed), audio_seconds)


@pytest.mark.parametrize("status", ["draft", "recording", "ready", "failed"])
def test_settled_meetings_have_no_progress(status: str) -> None:
    assert estimate_progress(subject(status), None, None, NOW) is None


def test_uploaded_meeting_is_queued() -> None:
    progress = estimate_progress(subject("uploaded"), None, None, NOW)
    assert (progress.percent, progress.stage) == (3, "queued")


def test_transcription_rises_monotonically_and_stays_below_the_next_stage() -> None:
    values = [
        estimate_progress(subject("transcribing"), transcribing(seconds), None, NOW).percent
        for seconds in (0, 5, 30, 120, 600, 36000)
    ]
    assert values[0] == 5
    assert values == sorted(values)
    assert values[-1] < 75
    assert len(set(values)) > 3


def test_transcription_without_timing_or_audio_length_still_reports_the_stage() -> None:
    assert estimate_progress(subject("transcribing"), None, None, NOW).percent == 5
    unknown_length = transcribing(60, audio_seconds=0.0)
    assert 5 < estimate_progress(subject("transcribing"), unknown_length, None, NOW).percent < 75


def test_finalizing_adds_each_finished_part_and_never_reaches_100() -> None:
    pending = estimate_progress(subject("summarizing", "pending", "pending"), None, None, NOW)
    summary_done = estimate_progress(subject("summarizing", "ready", "pending"), None, None, NOW)
    both_done = estimate_progress(subject("summarizing", "ready", "ready"), None, None, NOW)
    assert (pending.percent, summary_done.percent, both_done.percent) == (75, 85, 95)
    assert pending.stage == "finalizing"


def test_summary_creeps_while_the_model_is_working() -> None:
    waiting = StepTiming(NOW - timedelta(seconds=40))
    progress = estimate_progress(subject("summarizing", "pending", "pending"), None, waiting, NOW)
    assert 75 < progress.percent < 85


def test_diff_frames_report_changes_and_settled_meetings() -> None:
    kept, gone = uuid.uuid4(), uuid.uuid4()
    old = {kept: {"meeting_id": str(kept), "progress": 10}, gone: {"meeting_id": str(gone), "progress": 50}}
    new = {kept: {"meeting_id": str(kept), "progress": 10}}
    frames = diff_frames(old, new)
    assert len(frames) == 1 and frames[0].startswith("event: settled") and str(gone) in frames[0]

    changed = {kept: {"meeting_id": str(kept), "progress": 11}}
    assert [f.split("\n")[0] for f in diff_frames(new, changed)] == ["event: progress"]
    assert diff_frames(changed, changed) == []


@pytest.fixture
def factory(test_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch):
    maker = async_sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    @asynccontextmanager
    async def make():
        async with maker() as session:
            yield session

    monkeypatch.setattr(progress_stream, "async_session_factory", make)
    return make


async def seed_processing_meeting(factory, status: str, user: UserModel | None = None) -> tuple[uuid.UUID, uuid.UUID]:
    async with factory() as db:
        if user is None:
            user = UserModel(email=f"{uuid.uuid4().hex[:8]}@example.com", full_name="E", password_hash="x")
            db.add(user)
            await db.flush()
        meeting = MeetingModel(title="m", status=status, created_by=user.id)
        db.add(meeting)
        await db.flush()
        audio = AudioFileModel(
            meeting_id=meeting.id, storage_key=f"k/{meeting.id}", file_name="a.mp3",
            file_size_bytes=1, duration_seconds=300.0,
        )
        db.add(audio)
        await db.flush()
        db.add(
            ProcessingJobModel(
                meeting_id=meeting.id, audio_file_id=audio.id, kind=JobKind.TRANSCRIBE,
                status=JobStatus.RUNNING, idempotency_key=f"t:{meeting.id}",
                started_at=datetime.now(timezone.utc) - timedelta(seconds=30),
            )
        )
        await db.commit()
        return user.id, meeting.id


@pytest.mark.asyncio
async def test_load_progress_uses_the_running_job_and_audio_length(factory) -> None:
    _, meeting_id = await seed_processing_meeting(factory, MeetingStatus.TRANSCRIBING)
    async with factory() as db:
        found = await load_progress(db, [ProgressSubject(meeting_id, "transcribing", "none", "none")])
    assert found[meeting_id].stage == "transcribing"
    assert 5 < found[meeting_id].percent < 75


@pytest.mark.asyncio
async def test_user_stream_reads_only_processing_meetings_of_that_user(factory) -> None:
    owner_id, mine = await seed_processing_meeting(factory, MeetingStatus.TRANSCRIBING)
    await seed_processing_meeting(factory, MeetingStatus.TRANSCRIBING)
    await seed_processing_meeting(factory, MeetingStatus.READY, user=None)

    current = await read_processing(owner_id)
    assert list(current) == [mine]
    assert current[mine]["progress"]["stage"] == "transcribing"
