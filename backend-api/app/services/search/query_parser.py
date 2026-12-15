"""Turn a typed search query into terms and filters (time range, tags, people, projects)."""

import re
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.services.workspace_search.period import DEFAULT_TIMEZONE, resolve_period
from app.services.workspace_search.ranking import fold

PROJECT_MATCH_THRESHOLD = 0.45
# Unambiguous function words only. Words that are also common content when accents are dropped
# (dang/đăng, minh/Minh, anh/Anh, chi/Chi, nam/Nam, ma, da, se, co) must stay searchable.
SEARCH_STOPWORDS = frozenset(
    """
    la va cua cho cac nhung nao gi nhu trong ve voi cuoc hop buoi khi
    the a an of to in on for and or is are was were what which who when where how about meeting meetings
    """.split()
)
TAG_PATTERN = re.compile(r"(?<![\w])#([\w\-]+)", re.UNICODE)
PERSON_PATTERN = re.compile(r"(?<![\w])@([\w.\-]+)", re.UNICODE)
WEEKDAY_WORDS = {
    "hai": 0,
    "ba": 1,
    "tu": 2,
    "nam": 3,
    "sau": 4,
    "bay": 5,
    "2": 0,
    "3": 1,
    "4": 2,
    "5": 3,
    "6": 4,
    "7": 5,
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}
WEEKDAY_PATTERN = re.compile(
    r"\b(?:thu (hai|ba|tu|nam|sau|bay|[2-7])|chu nhat|"
    r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday))"
    r"(?: (tuan nay|tuan truoc|tuan roi|tuan qua|this week|last week))?\b"
)
NAMED_PERIODS: tuple[tuple[str, str], ...] = (
    (r"\b(?:hom nay|today)\b", "today"),
    (r"\b(?:hom qua|yesterday)\b", "yesterday"),
    (r"\b(?:tuan truoc|tuan roi|tuan qua|last week)\b", "last_week"),
    (r"\b(?:tuan nay|this week)\b", "this_week"),
    (r"\b(?:thang truoc|thang roi|thang qua|last month)\b", "last_month"),
    (r"\b(?:thang nay|this month)\b", "this_month"),
    (r"\b(?:7 ngay qua|7 ngay gan day|last 7 days)\b", "last_7_days"),
    (r"\b(?:30 ngay qua|30 ngay gan day|last 30 days)\b", "last_30_days"),
)
MONTH_PATTERN = re.compile(r"\b(?:thang|month) (1[0-2]|[1-9])\b")


@dataclass(frozen=True, slots=True)
class ParsedQuery:
    """A query split into searchable words and filters.

    Attributes:
        raw: The text as typed.
        terms: Folded words left after removing filters and stopwords.
        period_key: Name of the recognized time expression, for the filter chip, or None.
        period: Half-open ``(start, end)`` range of the time expression, or None.
        tags: Tag slugs from ``#tag``.
        people: Folded names from ``@person``.
        project_ids: Projects whose name appeared in the query.
        project_labels: Names of those projects, for chips.
    """

    raw: str
    terms: list[str] = field(default_factory=list)
    period_key: str | None = None
    period: tuple[datetime, datetime] | None = None
    tags: list[str] = field(default_factory=list)
    people: list[str] = field(default_factory=list)
    project_ids: list[uuid.UUID] = field(default_factory=list)
    project_labels: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        """The searchable words joined by spaces."""
        return " ".join(self.terms)

    @property
    def has_filters(self) -> bool:
        """Whether any filter was recognized."""
        return bool(self.period or self.tags or self.people or self.project_ids)


def trigrams(text: str) -> set[str]:
    """Trigram set of a folded text the way PostgreSQL ``pg_trgm`` builds it (words padded by spaces)."""
    grams: set[str] = set()
    for word in re.findall(r"\w+", fold(text)):
        padded = f"  {word} "
        grams.update(padded[i : i + 3] for i in range(len(padded) - 2))
    return grams


def trigram_similarity(left: str, right: str) -> float:
    """Jaccard similarity of the trigram sets, like ``similarity()`` in ``pg_trgm``."""
    a, b = trigrams(left), trigrams(right)
    return len(a & b) / len(a | b) if a and b else 0.0


def parse(
    query: str,
    now: datetime,
    timezone: str = DEFAULT_TIMEZONE,
    projects: Mapping[uuid.UUID, str] | None = None,
) -> ParsedQuery:
    """Split a query into terms and filters.

    Understands time words in accented Vietnamese, unaccented Vietnamese and English (hôm nay,
    tuần trước, tháng 11, thứ 6 tuần trước, last week), ``#tag``, ``@person`` and project names
    (matched by trigram similarity so small typos still work).

    Args:
        query: Text typed by the user.
        now: Current time; naive values are read as UTC.
        timezone: IANA zone the user lives in.
        projects: Projects the user can see, by id and name.

    Returns:
        The parsed query. Everything not recognized as a filter becomes a term.
    """
    tags = [fold(m).strip("-") for m in TAG_PATTERN.findall(query)]
    people = [fold(m) for m in PERSON_PATTERN.findall(query)]
    text = PERSON_PATTERN.sub(" ", TAG_PATTERN.sub(" ", query))
    folded = " ".join(re.findall(r"[\w'\-]+", fold(text)))

    folded, period_key, period = _extract_period(folded, now, timezone)
    folded, project_ids, labels = _extract_projects(folded, projects or {})
    terms = [w for w in folded.split() if len(w) > 1 and w not in SEARCH_STOPWORDS]
    return ParsedQuery(
        raw=query,
        terms=terms,
        period_key=period_key,
        period=period,
        tags=list(dict.fromkeys(tags)),
        people=list(dict.fromkeys(people)),
        project_ids=project_ids,
        project_labels=labels,
    )


def _extract_period(
    text: str, now: datetime, timezone: str
) -> tuple[str, str | None, tuple[datetime, datetime] | None]:
    zone = ZoneInfo(timezone)
    local_today = (
        now.astimezone(zone) if now.tzinfo else now.replace(tzinfo=ZoneInfo("UTC")).astimezone(zone)
    ).date()

    weekday = WEEKDAY_PATTERN.search(text)
    if weekday:
        day = _weekday_date(weekday, local_today)
        return (
            _cut(text, weekday),
            "weekday",
            (_midnight(day, zone), _midnight(day + timedelta(days=1), zone)),
        )
    month = MONTH_PATTERN.search(text)
    if month:
        number = int(month.group(1))
        year = local_today.year if number <= local_today.month else local_today.year - 1
        start = date(year, number, 1)
        end = date(year + (number == 12), number % 12 + 1, 1)
        return _cut(text, month), "month", (_midnight(start, zone), _midnight(end, zone))
    for pattern, key in NAMED_PERIODS:
        match = re.search(pattern, text)
        if match:
            return _cut(text, match), key, resolve_period(key, now, timezone)
    return text, None, None


def _weekday_date(match: re.Match[str], today: date) -> date:
    word = match.group(1) or match.group(2)
    target = WEEKDAY_WORDS[word] if word else 6
    week_start = today - timedelta(days=today.weekday())
    qualifier = match.group(3) or ""
    if qualifier in ("tuan truoc", "tuan roi", "tuan qua", "last week"):
        return week_start - timedelta(days=7) + timedelta(days=target)
    if qualifier in ("tuan nay", "this week"):
        return week_start + timedelta(days=target)
    return today - timedelta(days=(today.weekday() - target) % 7)


def _midnight(day: date, zone: ZoneInfo) -> datetime:
    return datetime.combine(day, time.min, tzinfo=zone)


def _cut(text: str, match: re.Match[str]) -> str:
    return f"{text[: match.start()]} {text[match.end() :]}".strip()


def _extract_projects(
    text: str, projects: Mapping[uuid.UUID, str]
) -> tuple[str, list[uuid.UUID], list[str]]:
    words = text.split()
    found: list[uuid.UUID] = []
    labels: list[str] = []
    for project_id, name in projects.items():
        size = len(name.split())
        if size == 0 or size > len(words):
            continue
        best = max(
            (
                (trigram_similarity(" ".join(words[i : i + size]), name), i)
                for i in range(len(words) - size + 1)
            ),
            default=(0.0, 0),
        )
        if best[0] >= PROJECT_MATCH_THRESHOLD:
            found.append(project_id)
            labels.append(name)
            words = words[: best[1]] + words[best[1] + size :]
    return " ".join(words), found, labels
