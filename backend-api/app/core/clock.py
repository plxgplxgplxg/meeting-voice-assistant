from datetime import UTC, datetime


def utc_now() -> datetime:
    """Return the current time as a timezone-aware UTC datetime.

    Returns:
        Aware datetime in UTC, the single source of "now" for the backend.
    """
    return datetime.now(UTC)


def agent_now() -> datetime:
    """Return the time the assistant reasons about, normally the real current time.

    ``AGENT_CLOCK_OVERRIDE`` pins it so evaluations of relative dates ("last week") are
    reproducible; production refuses to start with the override set.

    Returns:
        Aware datetime in UTC.
    """
    from app.core.config import settings

    pinned = settings.agent_clock_override
    if pinned is None:
        return utc_now()
    return pinned.astimezone(UTC) if pinned.tzinfo else pinned.replace(tzinfo=UTC)
