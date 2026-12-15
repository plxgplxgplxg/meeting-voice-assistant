"""Minimal RFC 5545 calendar invitations (``.ics``) for meetings."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

PRODID = "-//Meeting Voice Assistant//EN"
DEFAULT_DURATION = timedelta(hours=1)


@dataclass(frozen=True)
class IcsEvent:
    """What a calendar invitation describes.

    Attributes:
        uid: Stable identifier; the meeting id, so a later update replaces the event.
        title: Event summary.
        start: Start time (any timezone, written in UTC).
        end: End time; defaults to one hour after ``start``.
        location: Optional place or link.
        description: Optional free text.
        organizer_email: Address of the host.
        attendees: Addresses invited to the event.
        method: ``REQUEST`` for invitations, ``CANCEL`` for cancellations.
        sequence: Increments with every update of the same event.
    """

    uid: str
    title: str
    start: datetime
    organizer_email: str
    attendees: list[str]
    end: datetime | None = None
    location: str | None = None
    description: str | None = None
    method: str = "REQUEST"
    sequence: int = 0


def format_utc(value: datetime) -> str:
    """Format a datetime as an iCalendar UTC date-time (``20261216T070000Z``)."""
    aware = value if value.tzinfo else value.replace(tzinfo=UTC)
    return aware.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def escape_text(value: str) -> str:
    """Escape a value for an iCalendar TEXT property."""
    escaped = value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return escaped.replace("\r\n", "\\n").replace("\n", "\\n")


def fold_line(line: str) -> list[str]:
    """Fold a content line to at most 75 octets, as RFC 5545 requires."""
    encoded = line.encode()
    if len(encoded) <= 75:
        return [line]
    parts: list[str] = []
    current = ""
    for char in line:
        limit = 75 if not parts else 74
        if len((current + char).encode()) > limit:
            parts.append(current)
            current = char
        else:
            current += char
    parts.append(current)
    return [parts[0], *(" " + part for part in parts[1:])]


def build_ics(event: IcsEvent, now: datetime | None = None) -> bytes:
    """Build the VCALENDAR document of an event.

    Args:
        event: Event to describe.
        now: Value of DTSTAMP; defaults to the current time.

    Returns:
        UTF-8 encoded calendar with CRLF line endings.
    """
    end = event.end or (event.start + DEFAULT_DURATION)
    stamp = format_utc(now or datetime.now(UTC))
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:{PRODID}",
        "CALSCALE:GREGORIAN",
        f"METHOD:{event.method}",
        "BEGIN:VEVENT",
        f"UID:{event.uid}",
        f"DTSTAMP:{stamp}",
        f"DTSTART:{format_utc(event.start)}",
        f"DTEND:{format_utc(end)}",
        f"SEQUENCE:{event.sequence}",
        f"SUMMARY:{escape_text(event.title)}",
        f"STATUS:{'CANCELLED' if event.method == 'CANCEL' else 'CONFIRMED'}",
        f"ORGANIZER:mailto:{event.organizer_email}",
    ]
    if event.location:
        lines.append(f"LOCATION:{escape_text(event.location)}")
    if event.description:
        lines.append(f"DESCRIPTION:{escape_text(event.description)}")
    lines.extend(
        f"ATTENDEE;ROLE=REQ-PARTICIPANT;RSVP=TRUE:mailto:{email}" for email in event.attendees
    )
    lines.extend(["END:VEVENT", "END:VCALENDAR"])
    folded = [part for line in lines for part in fold_line(line)]
    return ("\r\n".join(folded) + "\r\n").encode()
