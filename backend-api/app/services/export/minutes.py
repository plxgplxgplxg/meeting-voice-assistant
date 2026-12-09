from collections import Counter
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from app.services.export.document import ActionItemView, MeetingDocument

DOCUMENT_TITLE = "TÀI LIỆU BẢN GHI"
EMPTY_SUMMARY_TEXT = "Chưa có tóm tắt cho bản ghi này."
NO_DUE_DATE_TEXT = "Chưa đặt"

_ROMAN_NUMERALS = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")


class SectionKind(StrEnum):
    """Kinds of content block a minutes document can contain."""

    SPEAKERS = "speakers"
    SUMMARY = "summary"
    KEY_POINTS = "key_points"
    ACTION_ITEMS = "action_items"
    TRANSCRIPT = "transcript"


_SECTION_TITLES: dict[SectionKind, str] = {
    SectionKind.SPEAKERS: "NGƯỜI PHÁT BIỂU",
    SectionKind.SUMMARY: "TÓM TẮT NỘI DUNG",
    SectionKind.KEY_POINTS: "Ý CHÍNH",
    SectionKind.ACTION_ITEMS: "VIỆC CẦN LÀM",
    SectionKind.TRANSCRIPT: "PHIÊN ÂM THEO NGƯỜI NÓI",
}


@dataclass(frozen=True, slots=True)
class SpeakerStat:
    """How often one speaker talked.

    Attributes:
        name: Speaker label as shown in the transcript.
        turns: Number of transcript segments attributed to the speaker.
    """

    name: str
    turns: int


@dataclass(frozen=True, slots=True)
class MinutesSection:
    """One numbered block of the minutes.

    Attributes:
        kind: What the block contains.
        heading: Heading text including its Roman numeral, e.g. ``II. TÓM TẮT NỘI DUNG``.
    """

    kind: SectionKind
    heading: str


@dataclass(frozen=True, slots=True)
class MinutesPlan:
    """Content of a minutes document, decided once and shared by every renderer.

    Attributes:
        title: Meeting title.
        meta: Label and value pairs for the summary table at the top.
        sections: Blocks to render, in order. Blocks without data are absent.
        speakers: Per-speaker turn counts, most active first.
        summary: Summary text, or a placeholder when none exists.
        key_points: Non-empty key point strings.
        action_items: Action items in creation order.
    """

    title: str
    meta: tuple[tuple[str, str], ...]
    sections: tuple[MinutesSection, ...]
    speakers: tuple[SpeakerStat, ...]
    summary: str
    key_points: tuple[str, ...]
    action_items: tuple[ActionItemView, ...]


def format_duration(seconds: float) -> str:
    """Format a recording length in minutes with a decimal comma.

    Args:
        seconds: Recording length in seconds.

    Returns:
        Text such as ``3,8 phút``.
    """
    return f"{max(seconds, 0) / 60:.1f}".replace(".", ",") + " phút"


def action_status_label(status: str) -> str:
    """Return the Vietnamese label of an action item status."""
    return "Hoàn thành" if status == "completed" else "Đang chờ"


def action_due_label(item: ActionItemView) -> str:
    """Return the due date of an action item as ``dd/mm/yyyy`` or a placeholder."""
    return item.due_date.strftime("%d/%m/%Y") if item.due_date else NO_DUE_DATE_TEXT


def count_speakers(doc: MeetingDocument) -> tuple[SpeakerStat, ...]:
    """Count transcript turns per speaker.

    Args:
        doc: Meeting read model.

    Returns:
        Speakers ordered by turn count, ties kept in order of first appearance.
    """
    counts = Counter(segment.speaker for segment in doc.segments)
    return tuple(SpeakerStat(name, turns) for name, turns in counts.most_common())


def clean_key_points(raw_points: list[Any]) -> tuple[str, ...]:
    """Keep key points that carry text.

    Args:
        raw_points: Key points as stored; values are coerced to strings.

    Returns:
        Stripped, non-empty key points in their original order.
    """
    points = (str(point).strip() for point in raw_points if point is not None)
    return tuple(point for point in points if point)


def build_minutes_plan(doc: MeetingDocument) -> MinutesPlan:
    """Decide which sections a meeting's minutes contain.

    The summary section is always present. Speakers and transcript need transcript
    segments, key points and action items need stored data; a section without data is
    dropped entirely and the remaining headings are renumbered.

    Args:
        doc: Meeting read model.

    Returns:
        The plan shared by the Word and text renderers.
    """
    speakers = count_speakers(doc)
    summary = (doc.executive_summary or "").strip() or EMPTY_SUMMARY_TEXT
    key_points = clean_key_points(doc.key_points)

    kinds: list[SectionKind] = []
    if speakers:
        kinds.append(SectionKind.SPEAKERS)
    kinds.append(SectionKind.SUMMARY)
    if key_points:
        kinds.append(SectionKind.KEY_POINTS)
    if doc.action_items:
        kinds.append(SectionKind.ACTION_ITEMS)
    if doc.segments:
        kinds.append(SectionKind.TRANSCRIPT)

    sections = tuple(
        MinutesSection(kind, f"{_ROMAN_NUMERALS[index]}. {_SECTION_TITLES[kind]}")
        for index, kind in enumerate(kinds)
    )
    meta = (
        ("Ngày tạo", doc.created_at.strftime("%d/%m/%Y %H:%M")),
        ("Thời lượng", format_duration(doc.duration_seconds)),
        ("Mã bản ghi", str(doc.meeting_id)[:8]),
        ("Số lượt phát biểu", str(len(doc.segments))),
    )
    return MinutesPlan(
        title=doc.title,
        meta=meta,
        sections=sections,
        speakers=speakers,
        summary=summary,
        key_points=key_points,
        action_items=tuple(doc.action_items),
    )
