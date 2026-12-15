from datetime import UTC, datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from app.services.processing.summary_mapper import (
    PersonRef,
    clean_points,
    clean_tags,
    format_transcript,
    match_assignee,
    resolve_due_hint,
)

PEOPLE = [
    PersonRef("u1", "ha@example.com", "Nguyễn Thu Hà"),
    PersonRef("u2", "minh@example.com", "Trần Quang Minh"),
    PersonRef(None, "linh@example.com", "Lê Linh"),
    PersonRef("u4", "minh2@example.com", "Phạm Minh"),
]
# Wednesday 2026-12-16 10:00 local (UTC+7).
NOW = datetime(2026, 12, 16, 3, 0, tzinfo=UTC)


def local_day(value: datetime) -> str:
    return value.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%Y-%m-%d %H:%M")


@pytest.mark.parametrize(
    ("hint", "expected"),
    [
        ("Nguyễn Thu Hà", "u1"),
        ("nguyen thu ha", "u1"),
        ("Hà", "u1"),
        ("ha@EXAMPLE.com", "u1"),
        ("Linh", None),
        ("Minh", None),
        ("Quang Minh", None),
        ("Trần Quang Minh", "u2"),
        ("Tuấn", None),
        ("", None),
        (None, None),
    ],
)
def test_assignee_matching_never_guesses_between_people(hint: str | None, expected: str | None) -> None:
    person = match_assignee(hint, PEOPLE)
    assert (person.user_id if person else None) == expected


def test_invitee_without_account_can_be_matched_by_name() -> None:
    person = match_assignee("Lê Linh", PEOPLE)
    assert person is not None and person.user_id is None and person.email == "linh@example.com"


@pytest.mark.parametrize(
    ("hint", "expected"),
    [
        ("hôm nay", "2026-12-16 17:00"),
        ("ngày mai", "2026-12-17 17:00"),
        ("mai", "2026-12-17 17:00"),
        ("ngày kia", "2026-12-18 17:00"),
        ("3 ngày nữa", "2026-12-19 17:00"),
        ("thứ sáu", "2026-12-18 17:00"),
        ("thứ sáu tuần này", "2026-12-18 17:00"),
        ("thứ sáu tuần sau", "2026-12-25 17:00"),
        ("thứ hai", "2026-12-21 17:00"),
        ("thứ tư", "2026-12-16 17:00"),
        ("thứ hai tuần này", "2026-12-14 17:00"),
        ("chủ nhật", "2026-12-20 17:00"),
        ("cuối tuần", "2026-12-18 17:00"),
        ("tuần sau", "2026-12-21 17:00"),
        ("cuối tháng", "2026-12-31 17:00"),
        ("20/12", "2026-12-20 17:00"),
        ("ngày 5/1", "2027-01-05 17:00"),
        ("25/12/2026", "2026-12-25 17:00"),
        ("30/2", None),
        ("sớm nhất có thể", None),
        ("", None),
        (None, None),
    ],
)
def test_due_hints_resolve_to_the_end_of_the_local_working_day(hint: str | None, expected: str | None) -> None:
    result = resolve_due_hint(hint, NOW)
    assert (local_day(result) if result else None) == expected


def test_naive_reference_time_is_read_as_utc() -> None:
    assert resolve_due_hint("hôm nay", NOW.replace(tzinfo=None)) == resolve_due_hint("hôm nay", NOW)


def test_transcript_lines_carry_the_order_the_summarizer_must_cite() -> None:
    segments = [
        SimpleNamespace(sequence_order=0, speaker_label="Hà", content="Xin chào", redacted_spans=[]),
        SimpleNamespace(sequence_order=1, speaker_label="Minh", content="Gửi file", redacted_spans=[]),
    ]
    assert format_transcript(segments) == "[0] Hà: Xin chào\n[1] Minh: Gửi file"


def test_tags_are_deduplicated_ignoring_case_and_accents_and_capped() -> None:
    raw = ["Thiết kế", "thiet ke", "  Sprint  ", "", "A", "B", "C", "D"]
    assert clean_tags(raw) == ["Thiết kế", "Sprint", "A", "B", "C"]


def test_points_accept_strings_and_drop_empty_entries() -> None:
    assert clean_points(["a", {"text": " b ", "segment_order": 3}, {"text": "  "}]) == [
        {"text": "a", "segment_order": None},
        {"text": "b", "segment_order": 3},
    ]
    assert clean_points([{"title": "Mở đầu"}], "title") == [{"title": "Mở đầu", "segment_order": None}]
