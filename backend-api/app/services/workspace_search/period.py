from datetime import datetime, time, timedelta
from typing import Literal, get_args
from zoneinfo import ZoneInfo

from app.core.errors import ValidationFailedError

Period = Literal[
    "today", "yesterday", "this_week", "last_week", "this_month", "last_month", "last_7_days", "last_30_days"
]
PERIODS: tuple[str, ...] = get_args(Period)
DEFAULT_TIMEZONE = "Asia/Ho_Chi_Minh"


def resolve_period(period: str, now: datetime, timezone: str = DEFAULT_TIMEZONE) -> tuple[datetime, datetime]:
    """Turn a named period into a half-open time range.

    Weeks start on Monday. Rolling periods (``last_7_days``, ``last_30_days``) end at the end of today,
    so they include today.

    Args:
        period: One of :data:`PERIODS`.
        now: Current time; naive values are read as UTC.
        timezone: IANA zone the calendar boundaries are drawn in.

    Returns:
        Tuple ``(start, end)`` of aware datetimes, ``start`` included and ``end`` excluded.

    Raises:
        ValidationFailedError: If the period is unknown.
    """
    if period not in PERIODS:
        raise ValidationFailedError(f"Unknown period '{period}'.", code="PERIOD_INVALID")
    zone = ZoneInfo(timezone)
    local = now.astimezone(zone) if now.tzinfo else now.replace(tzinfo=ZoneInfo("UTC")).astimezone(zone)
    today = local.date()

    def at(day):  # noqa: ANN001, ANN202
        return datetime.combine(day, time.min, tzinfo=zone)

    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)
    next_month = (month_start + timedelta(days=32)).replace(day=1)
    last_month_start = (month_start - timedelta(days=1)).replace(day=1)
    ranges = {
        "today": (today, today + timedelta(days=1)),
        "yesterday": (today - timedelta(days=1), today),
        "this_week": (week_start, week_start + timedelta(days=7)),
        "last_week": (week_start - timedelta(days=7), week_start),
        "this_month": (month_start, next_month),
        "last_month": (last_month_start, month_start),
        "last_7_days": (today - timedelta(days=6), today + timedelta(days=1)),
        "last_30_days": (today - timedelta(days=29), today + timedelta(days=1)),
    }
    start, end = ranges[period]
    return at(start), at(end)
