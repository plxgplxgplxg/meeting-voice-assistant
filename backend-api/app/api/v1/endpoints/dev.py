"""Development-only endpoints used by the end-to-end harness (``ENABLE_DEV_ENDPOINTS``)."""

import json
import uuid
from email import policy
from email.parser import BytesParser
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession, MeetingForManage
from app.core.config import settings
from app.core.errors import NotFoundError
from app.models.live import DraftSegmentModel, LiveSessionModel
from app.services.dev_script import save_final_script
from app.services.draft_service import DraftSegmentService
from app.services.meeting_events import notify_meeting


async def require_dev_endpoints() -> None:
    """Hide the whole router unless dev endpoints are enabled.

    Raises:
        NotFoundError: When ``ENABLE_DEV_ENDPOINTS`` is off, so the routes look absent.
    """
    if not settings.enable_dev_endpoints:
        raise NotFoundError("Not found.", code="NOT_FOUND")


router = APIRouter(prefix="/dev", tags=["Development"], dependencies=[Depends(require_dev_endpoints)])


class UtteranceRequest(BaseModel):
    """One scripted sentence appended to the live draft transcript."""

    text: str = Field(min_length=1, max_length=2000)
    speaker_user_id: uuid.UUID | None = None
    at_seconds: float | None = Field(default=None, ge=0)
    duration_seconds: float = Field(default=3.0, gt=0, le=60)


class UtteranceResponse(BaseModel):
    """The draft segment that was stored."""

    sequence_order: int
    start_time: float
    end_time: float


class ScriptSegment(BaseModel):
    """One line of a scripted official transcript."""

    speaker: str
    text: str
    start: float = Field(ge=0)
    end: float = Field(ge=0)


class FinalScriptRequest(BaseModel):
    """Segments the mock pipeline uses instead of the provider's output."""

    segments: list[ScriptSegment] = Field(min_length=1)


@router.get("/config")
async def dev_config() -> dict[str, Any]:
    """The settings an end-to-end run depends on, so the harness can refuse a wrong setup."""
    database = urlsplit(settings.database_url)
    return {
        "database_is_local": database.hostname in {"localhost", "127.0.0.1", "::1"},
        "database_name": database.path.lstrip("/"),
        "environment": settings.environment,
        "mail_backend": settings.mail_backend,
        "calendar_provider": settings.calendar_provider,
        "recap_delay_seconds": settings.recap_delay_seconds,
        "room_card_min_interval_seconds": settings.room_card_min_interval_seconds,
        "agent_clock_override": settings.agent_clock_override.isoformat()
        if settings.agent_clock_override
        else None,
        "enable_dev_endpoints": settings.enable_dev_endpoints,
        "fake_calendar_fail": settings.fake_calendar_fail,
    }


@router.post("/meetings/{meeting_id}/utterances", response_model=UtteranceResponse)
async def add_utterance(
    payload: UtteranceRequest, meeting: MeetingForManage, db: DbSession
) -> UtteranceResponse:
    """Append a scripted sentence to the draft transcript and move the audio clock forward.

    Without real audio the live session never advances, so the clock is advanced here; turns
    opened afterwards then start at a consistent offset.
    """
    drafts = DraftSegmentService(db)
    live = await db.scalar(select(LiveSessionModel).where(LiveSessionModel.meeting_id == meeting.id))
    last_end = await db.scalar(
        select(func.coalesce(func.max(DraftSegmentModel.end_time), 0.0)).where(
            DraftSegmentModel.meeting_id == meeting.id
        )
    )
    start = payload.at_seconds if payload.at_seconds is not None else float(last_end or 0.0)
    segment = await drafts.append(meeting.id, payload.text, start, start + payload.duration_seconds)
    if live is not None:
        live.audio_seconds = max(live.audio_seconds, segment.end_time)
    await db.commit()
    await notify_meeting(meeting.id)
    return UtteranceResponse(
        sequence_order=segment.sequence_order, start_time=segment.start_time, end_time=segment.end_time
    )


@router.post("/meetings/{meeting_id}/final-script", status_code=204)
async def set_final_script(payload: FinalScriptRequest, meeting: MeetingForManage) -> None:
    """Make the mock pipeline use these segments as the official transcript."""
    save_final_script(meeting.id, [s.model_dump() for s in payload.segments])


def _mailbox() -> Path:
    return Path(settings.mail_outbox_dir)


@router.get("/mailbox")
async def read_mailbox(
    _: CurrentUser, to: str | None = Query(default=None), kind: str | None = Query(default=None)
) -> list[dict[str, Any]]:
    """Emails written by the file mailer, newest last, with their attachments' names and text."""
    results: list[dict[str, Any]] = []
    for path in sorted(_mailbox().glob("*.eml")):
        message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
        if to and message["To"] != to:
            continue
        if kind and message["X-MVA-Kind"] != kind:
            continue
        body = message.get_body(preferencelist=("plain",))
        attachments = [
            {
                "filename": part.get_filename(),
                "content": part.get_content() if part.get_content_maintype() == "text" else None,
            }
            for part in message.iter_attachments()
        ]
        results.append(
            {
                "file": path.name,
                "to": message["To"],
                "subject": message["Subject"],
                "kind": message["X-MVA-Kind"],
                "text": body.get_content() if body else "",
                "attachments": attachments,
            }
        )
    return results


@router.delete("/mailbox", status_code=204)
async def clear_mailbox(_: CurrentUser) -> None:
    """Remove every stored email."""
    for path in _mailbox().glob("*.eml"):
        path.unlink()


@router.get("/fake-calendar/events")
async def read_fake_calendar(
    _: CurrentUser, attendee: str | None = Query(default=None)
) -> list[dict[str, Any]]:
    """Events written by the fake calendar client, optionally for one attendee."""
    events: list[dict[str, Any]] = []
    for path in sorted(Path(settings.fake_calendar_dir).glob("*.json")):
        event = json.loads(path.read_text(encoding="utf-8"))
        emails = [a.get("email") for a in event.get("attendees", [])]
        if attendee and attendee not in emails:
            continue
        events.append(event)
    return events
