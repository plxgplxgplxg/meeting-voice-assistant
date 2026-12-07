"""Seeding helper for the agent evaluation harness (scripts/agent_eval/run_eval.py).

Reads one JSON command per line on stdin and answers with one JSON line on stdout, so the harness can
keep a single process (and its database pool) per worker slot. It writes transcripts directly because
the product has no public API for importing a transcript, and it indexes them with the real embedding
service so retrieval behaves as in production.

Commands:
    {"cmd": "upgrade", "email": "...", "plan": "pro"}
    {"cmd": "seed", "owner": "...", "title": "...", "segments": [...], "summary": {...},
     "action_items": [...], "index": true}
    {"cmd": "age_proposal", "action_id": "...", "minutes": 31}
    {"cmd": "delete_meeting", "meeting_id": "..."}
"""

import asyncio
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy import select

from app.clients.ai_service_client import HttpAIServiceClient
from app.core.clock import utc_now
from app.core.config import settings
from app.core.database import async_session_factory
from app.models.agent import AgentActionModel
from app.models.billing import PlanConfigModel
from app.models.meeting import MeetingModel
from app.models.summary import ActionItemModel, SummaryModel
from app.models.transcript import TranscriptSegmentModel
from app.models.user import UserModel
from app.services.billing.subscription_service import SubscriptionService
from app.services.retrieval_service import RetrievalService


def _parse_due(value: str | None) -> datetime | None:
    """Parse an ISO date such as ``2026-12-10`` into a UTC datetime, or None."""
    if not value:
        return None
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)


async def upgrade(command: dict[str, Any]) -> dict[str, Any]:
    """Move a user onto a paid plan."""
    async with async_session_factory() as session:
        user = await session.scalar(select(UserModel).where(UserModel.email == command["email"].lower()))
        plan = await session.scalar(select(PlanConfigModel).where(PlanConfigModel.slug == command["plan"]))
        if user is None or plan is None:
            raise ValueError("unknown user or plan")
        await SubscriptionService(session).activate_paid_plan(user.id, plan, utc_now())
        await session.commit()
        return {"user_id": str(user.id)}


async def seed(command: dict[str, Any], http: httpx.AsyncClient) -> dict[str, Any]:
    """Create a ready meeting with a transcript, summary, action items and (optionally) an index."""
    async with async_session_factory() as session:
        owner = await session.scalar(select(UserModel).where(UserModel.email == command["owner"].lower()))
        if owner is None:
            raise ValueError("unknown owner")
        segments = command["segments"]
        indexed = bool(command.get("index", True))
        meeting = MeetingModel(
            title=command["title"], status="ready", created_by=owner.id,
            duration_seconds=max((s["end"] for s in segments), default=0.0),
            summary_status="ready", index_status="none",
        )
        session.add(meeting)
        await session.flush()
        rows = [
            TranscriptSegmentModel(
                meeting_id=meeting.id, speaker_label=s["speaker"], start_time=s["start"], end_time=s["end"],
                content=s["text"], sequence_order=i + 1,
            )
            for i, s in enumerate(segments)
        ]
        session.add_all(rows)
        summary = command.get("summary") or {}
        session.add(SummaryModel(
            meeting_id=meeting.id, executive_summary=summary.get("executive_summary", ""),
            key_points=list(summary.get("key_points", [])),
        ))
        for item in command.get("action_items", []):
            session.add(ActionItemModel(
                meeting_id=meeting.id, description=item["description"], assignee=item["assignee"],
                status=item["status"], source=item["source"], due_date=_parse_due(item.get("due")),
            ))
        await session.flush()
        if indexed:
            ai_client = HttpAIServiceClient(settings.ai_service_url, settings.ai_service_token, http)
            await RetrievalService(session, ai_client).rebuild_index(meeting.id, meeting.transcript_revision)
            meeting.index_status = "ready"
        await session.commit()
        return {"meeting_id": str(meeting.id), "segment_ids": [str(r.id) for r in rows]}


async def age_proposal(command: dict[str, Any]) -> dict[str, Any]:
    """Make a proposal older, to exercise expiry."""
    async with async_session_factory() as session:
        action = await session.get(AgentActionModel, uuid.UUID(command["action_id"]))
        if action is None:
            raise ValueError("unknown proposal")
        action.created_at = utc_now() - timedelta(minutes=int(command["minutes"]))
        await session.commit()
        return {}


async def delete_meeting(command: dict[str, Any]) -> dict[str, Any]:
    """Remove a seeded meeting and everything that hangs off it."""
    async with async_session_factory() as session:
        meeting = await session.get(MeetingModel, uuid.UUID(command["meeting_id"]))
        if meeting is not None:
            await session.delete(meeting)
            await session.commit()
        return {}


async def main() -> None:
    """Serve commands until stdin closes."""
    protocol = sys.stdout
    sys.stdout = sys.stderr
    loop = asyncio.get_running_loop()
    # Long transcript fixtures exceed asyncio's default 64 KiB line limit.
    reader = asyncio.StreamReader(limit=16 * 1024 * 1024)
    await loop.connect_read_pipe(lambda: asyncio.StreamReaderProtocol(reader), sys.stdin)
    async with httpx.AsyncClient(timeout=120) as http:
        while line := await reader.readline():
            try:
                command = json.loads(line)
                handler = command["cmd"]
                if handler == "upgrade":
                    result = await upgrade(command)
                elif handler == "seed":
                    result = await seed(command, http)
                elif handler == "age_proposal":
                    result = await age_proposal(command)
                elif handler == "delete_meeting":
                    result = await delete_meeting(command)
                else:
                    raise ValueError(f"unknown command {handler}")
                reply = {"ok": True, **result}
            except Exception as exc:
                reply = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
            protocol.write(json.dumps(reply) + "\n")
            protocol.flush()


if __name__ == "__main__":
    asyncio.run(main())
