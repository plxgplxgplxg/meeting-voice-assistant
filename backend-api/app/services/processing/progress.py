"""Estimated progress of a meeting that is being processed.

The speech provider reports only ``processing`` or ``done``, never a percentage, so the figure is
an estimate built from facts the backend does know: which stage the meeting is in, how long the
current step has been running and how long that kind of step usually takes for the recording's
length. Inside a step the estimate approaches, but never reaches, the end of the step's range; the
real transition to the next stage is what moves it forward. That keeps the figure monotonic and
honest: it cannot claim completion before the work has finished.

Stage ranges (percent): queued 0-5, transcribing 5-75, summarizing and indexing 75-100.
"""

import math
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.domain.enums import IndexStatus, JobKind, JobStatus, MeetingStatus, SummaryStatus
from app.models.audio_file import AudioFileModel
from app.models.processing_job import ProcessingJobModel

QUEUED_PERCENT = 3
TRANSCRIBE_START = 5
TRANSCRIBE_SPAN = 70
FINALIZE_START = 75
SUMMARY_SPAN = 10
INDEX_SPAN = 10
MAX_STEP_FRACTION = 0.97

TRANSCRIBE_BASE_SECONDS = 8.0
TRANSCRIBE_SECONDS_PER_AUDIO_SECOND = 0.08
UNKNOWN_AUDIO_SECONDS = 300.0
SUMMARY_EXPECTED_SECONDS = 25.0

PROCESSING_STATUSES = frozenset(
    {MeetingStatus.UPLOADED, MeetingStatus.TRANSCRIBING, MeetingStatus.SUMMARIZING, MeetingStatus.INDEXING}
)

STAGE_QUEUED = "queued"
STAGE_TRANSCRIBING = "transcribing"
STAGE_FINALIZING = "finalizing"


@dataclass(frozen=True, slots=True)
class ProcessingProgress:
    """Where a meeting is in processing.

    Attributes:
        percent: Estimated completion, 0 to 100.
        stage: ``queued``, ``transcribing`` or ``finalizing`` (summary and search index).
    """

    percent: int
    stage: str


@dataclass(frozen=True, slots=True)
class ProgressSubject:
    """The meeting fields progress is derived from."""

    meeting_id: uuid.UUID
    status: str
    summary_status: str
    index_status: str


@dataclass(frozen=True, slots=True)
class StepTiming:
    """How long a running step has been going.

    Attributes:
        started_at: When the step started, or was queued when it has not started yet.
        audio_seconds: Length of the recording being processed; 0 when not probed yet.
    """

    started_at: datetime
    audio_seconds: float = 0.0


def _approach(elapsed_seconds: float, expected_seconds: float) -> float:
    """Fraction of a step done: rises quickly at first and flattens below ``MAX_STEP_FRACTION``."""
    if expected_seconds <= 0:
        return 0.0
    return min(1.0 - math.exp(-max(elapsed_seconds, 0.0) / expected_seconds), MAX_STEP_FRACTION)


def estimate_progress(
    subject: ProgressSubject,
    transcribe: StepTiming | None,
    summarize: StepTiming | None,
    now: datetime,
) -> ProcessingProgress | None:
    """Estimate how far a meeting is through processing.

    Args:
        subject: The meeting's status fields.
        transcribe: Timing of its transcription step, if known.
        summarize: Timing of its summary step, if known.
        now: The current time.

    Returns:
        The estimate, or None when the meeting is not being processed (settled or failed).
    """
    if subject.status not in PROCESSING_STATUSES:
        return None
    if subject.status == MeetingStatus.UPLOADED:
        return ProcessingProgress(QUEUED_PERCENT, STAGE_QUEUED)

    if subject.status == MeetingStatus.TRANSCRIBING:
        fraction = 0.0
        if transcribe is not None:
            audio = transcribe.audio_seconds or UNKNOWN_AUDIO_SECONDS
            expected = TRANSCRIBE_BASE_SECONDS + TRANSCRIBE_SECONDS_PER_AUDIO_SECOND * audio
            fraction = _approach((now - transcribe.started_at).total_seconds(), expected)
        return ProcessingProgress(round(TRANSCRIBE_START + TRANSCRIBE_SPAN * fraction), STAGE_TRANSCRIBING)

    percent = float(FINALIZE_START)
    if subject.summary_status == SummaryStatus.READY:
        percent += SUMMARY_SPAN
    elif summarize is not None:
        elapsed = (now - summarize.started_at).total_seconds()
        percent += SUMMARY_SPAN * _approach(elapsed, SUMMARY_EXPECTED_SECONDS)
    if subject.index_status == IndexStatus.READY:
        percent += INDEX_SPAN
    return ProcessingProgress(min(round(percent), 99), STAGE_FINALIZING)


async def load_progress(
    session: AsyncSession,
    subjects: Iterable[ProgressSubject],
    clock: Callable[[], datetime] = utc_now,
) -> dict[uuid.UUID, ProcessingProgress]:
    """Estimate progress for every processing meeting among ``subjects`` with one query.

    Args:
        session: Active session.
        subjects: Meetings to look at; settled ones are skipped.
        clock: Source of the current time.

    Returns:
        Progress by meeting id, only for meetings still being processed.
    """
    active = [s for s in subjects if s.status in PROCESSING_STATUSES]
    if not active:
        return {}

    rows = await session.execute(
        select(
            ProcessingJobModel.meeting_id,
            ProcessingJobModel.kind,
            ProcessingJobModel.started_at,
            ProcessingJobModel.created_at,
            AudioFileModel.duration_seconds,
        )
        .outerjoin(AudioFileModel, AudioFileModel.id == ProcessingJobModel.audio_file_id)
        .where(
            ProcessingJobModel.meeting_id.in_([s.meeting_id for s in active]),
            ProcessingJobModel.kind.in_([JobKind.TRANSCRIBE, JobKind.SUMMARIZE]),
            ProcessingJobModel.status.in_([JobStatus.PENDING, JobStatus.RUNNING]),
        )
        .order_by(ProcessingJobModel.created_at)
    )
    timings: dict[tuple[uuid.UUID, str], StepTiming] = {}
    for meeting_id, kind, started_at, created_at, audio_seconds in rows.all():
        timings[(meeting_id, kind)] = StepTiming(started_at or created_at, audio_seconds or 0.0)

    now = clock()
    result: dict[uuid.UUID, ProcessingProgress] = {}
    for subject in active:
        progress = estimate_progress(
            subject,
            timings.get((subject.meeting_id, JobKind.TRANSCRIBE)),
            timings.get((subject.meeting_id, JobKind.SUMMARIZE)),
            now,
        )
        if progress is not None:
            result[subject.meeting_id] = progress
    return result
