from datetime import UTC, datetime

import pytest

from app.domain.enums import MeetingPhase
from app.domain.phase import derive_phase

NOW = datetime(2026, 12, 16, 9, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("status", "scheduled", "cancelled", "expected"),
    [
        ("draft", None, None, MeetingPhase.DRAFT),
        ("draft", NOW, None, MeetingPhase.SCHEDULED),
        ("draft", NOW, NOW, MeetingPhase.CANCELLED),
        ("recording", None, None, MeetingPhase.LIVE),
        ("recording", NOW, None, MeetingPhase.LIVE),
        ("uploaded", None, None, MeetingPhase.PROCESSING),
        ("transcribing", None, None, MeetingPhase.PROCESSING),
        ("summarizing", None, None, MeetingPhase.PROCESSING),
        ("indexing", None, None, MeetingPhase.PROCESSING),
        ("ready", NOW, None, MeetingPhase.READY),
        ("failed", None, None, MeetingPhase.FAILED),
        ("ready", None, NOW, MeetingPhase.CANCELLED),
    ],
)
def test_phase_is_a_pure_function_of_status_schedule_and_cancellation(
    status: str, scheduled: datetime | None, cancelled: datetime | None, expected: MeetingPhase
) -> None:
    assert derive_phase(status, scheduled, cancelled) == expected
