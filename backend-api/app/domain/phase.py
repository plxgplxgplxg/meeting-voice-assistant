from datetime import datetime

from app.domain.enums import MeetingPhase, MeetingStatus

PROCESSING_STATUSES = frozenset(
    {
        MeetingStatus.UPLOADED,
        MeetingStatus.TRANSCRIBING,
        MeetingStatus.SUMMARIZING,
        MeetingStatus.INDEXING,
    }
)


def derive_phase(
    status: str, scheduled_start: datetime | None, cancelled_at: datetime | None
) -> MeetingPhase:
    """Derive the user-facing phase of a meeting from stored fields.

    There is no stored lifecycle column on purpose: the phase is a pure function of the
    processing status, the schedule and the cancellation stamp, so two state machines can
    never disagree.

    Args:
        status: Value of ``meetings.status``.
        scheduled_start: Planned start, if the meeting was scheduled.
        cancelled_at: Cancellation time, if the meeting was cancelled.

    Returns:
        The meeting phase.
    """
    if cancelled_at is not None:
        return MeetingPhase.CANCELLED
    if status == MeetingStatus.RECORDING:
        return MeetingPhase.LIVE
    if status in PROCESSING_STATUSES:
        return MeetingPhase.PROCESSING
    if status == MeetingStatus.READY:
        return MeetingPhase.READY
    if status == MeetingStatus.FAILED:
        return MeetingPhase.FAILED
    if status == MeetingStatus.DRAFT and scheduled_start is not None:
        return MeetingPhase.SCHEDULED
    return MeetingPhase.DRAFT
