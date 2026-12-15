import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.services.redaction import visible_text
from app.services.workspace_search.period import DEFAULT_TIMEZONE
from app.services.workspace_search.ranking import fold

WEEKDAYS = {"hai": 0, "ba": 1, "tu": 2, "nam": 3, "sau": 4, "bay": 5}
WEEKDAY_PATTERN = re.compile(r"\bthu (hai|ba|tu|nam|sau|bay)\b|\bchu nhat\b")
DATE_PATTERN = re.compile(r"\b(\d{1,2})\s*[/-]\s*(\d{1,2})(?:\s*[/-]\s*(\d{2,4}))?\b")
RELATIVE_DAYS = re.compile(r"\b(\d{1,2}) ngay (?:nua|sau|toi)\b")
DEADLINE_HOUR = time(17, 0)
MAX_TAGS = 5


@dataclass(frozen=True, slots=True)
class PersonRef:
    """A meeting member an action item can be assigned to.

    Attributes:
        user_id: Account id, or None for an invitee without an account.
        email: Lower-cased email address.
        name: Display name.
    """

    user_id: Any
    email: str
    name: str


def format_transcript(segments: Sequence[Any]) -> str:
    """Render segments one per line with the ``[order]`` marker the summarizer cites.

    Args:
        segments: Transcript segments ordered by ``sequence_order``.

    Returns:
        One ``[order] speaker: text`` line per segment, with redacted spans masked.
    """
    return "\n".join(
        f"[{s.sequence_order}] {s.speaker_label}: {visible_text(s.content, s.redacted_spans)}"
        for s in segments
    )


def match_assignee(hint: str | None, people: Sequence[PersonRef]) -> PersonRef | None:
    """Find the meeting member a spoken name or email refers to.

    An email matches exactly. A name matches when its folded form equals a member's name, or
    when it is a whole-word part of exactly one member's name (a first name). An ambiguous
    name matches nobody, so a task is never given to the wrong person.

    Args:
        hint: Name or email heard in the meeting.
        people: Members of the meeting.

    Returns:
        The matching member, or None.
    """
    if not hint or not hint.strip():
        return None
    needle = fold(hint.strip())
    if "@" in needle:
        return next((p for p in people if p.email == needle), None)
    exact = [p for p in people if fold(p.name) == needle]
    if len(exact) == 1:
        return exact[0]
    words = [p for p in people if needle in fold(p.name).split()]
    return words[0] if len(words) == 1 else None


def resolve_due_hint(hint: str | None, now: datetime, timezone: str = DEFAULT_TIMEZONE) -> datetime | None:
    """Turn a spoken deadline into a UTC timestamp at the end of the working day.

    Understands: hôm nay, ngày mai, ngày kia, N ngày nữa, thứ hai..thứ bảy and chủ nhật
    (optionally with tuần này or tuần sau), cuối tuần (Friday), tuần sau (next Monday), cuối
    tháng, and dd/mm[/yyyy]. A bare weekday means its next occurrence, today included.

    Args:
        hint: Deadline phrase.
        now: Reference time; naive values are read as UTC.
        timezone: IANA zone the phrase was spoken in.

    Returns:
        The deadline in UTC, or None when the phrase is not understood.
    """
    if not hint or not hint.strip():
        return None
    zone = ZoneInfo(timezone)
    reference = now if now.tzinfo else now.replace(tzinfo=UTC)
    today = reference.astimezone(zone).date()
    day = _resolve_day(fold(hint), today)
    if day is None:
        return None
    return datetime.combine(day, DEADLINE_HOUR, tzinfo=zone).astimezone(UTC)


def _resolve_day(text: str, today: date) -> date | None:
    if "hom nay" in text:
        return today
    if "ngay kia" in text:
        return today + timedelta(days=2)
    if "ngay mai" in text or re.search(r"\bmai\b", text):
        return today + timedelta(days=1)
    relative = RELATIVE_DAYS.search(text)
    if relative:
        return today + timedelta(days=int(relative.group(1)))
    explicit = DATE_PATTERN.search(text)
    if explicit:
        return _explicit_date(explicit, today)
    weekday = WEEKDAY_PATTERN.search(text)
    if weekday:
        return _weekday(weekday, text, today)
    if "cuoi tuan" in text:
        return today - timedelta(days=today.weekday()) + timedelta(days=4)
    if re.search(r"tuan (sau|toi)", text):
        return today - timedelta(days=today.weekday()) + timedelta(days=7)
    if "cuoi thang" in text:
        first_next = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
        return first_next - timedelta(days=1)
    return None


def _explicit_date(match: re.Match[str], today: date) -> date | None:
    day, month = int(match.group(1)), int(match.group(2))
    year_text = match.group(3)
    try:
        if year_text:
            year = int(year_text) + (2000 if len(year_text) == 2 else 0)
            return date(year, month, day)
        candidate = date(today.year, month, day)
        return candidate if candidate >= today else date(today.year + 1, month, day)
    except ValueError:
        return None


def _weekday(match: re.Match[str], text: str, today: date) -> date:
    target = WEEKDAYS[match.group(1)] if match.group(1) else 6
    week_start = today - timedelta(days=today.weekday())
    if re.search(r"tuan (sau|toi)", text):
        return week_start + timedelta(days=7 + target)
    if "tuan nay" in text:
        return week_start + timedelta(days=target)
    ahead = (target - today.weekday()) % 7
    return today + timedelta(days=ahead)


def clean_tags(raw: Sequence[Any]) -> list[str]:
    """Normalize suggested tags: trimmed, unique ignoring accents and case, at most five.

    Args:
        raw: Values returned by the summarizer.

    Returns:
        Clean tag names in their original order.
    """
    seen: set[str] = set()
    tags: list[str] = []
    for value in raw:
        name = " ".join(str(value).split())[:40]
        key = fold(name)
        if name and key not in seen:
            seen.add(key)
            tags.append(name)
    return tags[:MAX_TAGS]


def clean_points(raw: Sequence[Any], text_key: str = "text") -> list[dict[str, Any]]:
    """Normalize cited entries to ``{text|title, segment_order, ...}`` dicts, dropping empty ones.

    Args:
        raw: Entries from the summarizer; plain strings are accepted.
        text_key: Name of the text field (``text`` or ``title``).

    Returns:
        Entries with a non-empty text.
    """
    cleaned: list[dict[str, Any]] = []
    for entry in raw:
        item = {text_key: entry} if isinstance(entry, str) else dict(entry)
        text = str(item.get(text_key, "")).strip()
        if text:
            item[text_key] = text
            item.setdefault("segment_order", None)
            cleaned.append(item)
    return cleaned
