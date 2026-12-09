"""Seeding helper for the agent evaluation harness (scripts/agent_eval/run_eval.py).

Reads one JSON command per line on stdin and answers with one JSON line on stdout, so the harness can
keep a single process (and its database pool) per worker slot. It writes transcripts directly because
the product has no public API for importing a transcript, and it indexes them with the real embedding
service so retrieval behaves as in production.

Commands:
    {"cmd": "upgrade", "email": "...", "plan": "pro"}
    {"cmd": "seed", "owner": "...", "title": "...", "segments": [...], "summary": {...},
     "action_items": [...], "index": true}
    {"cmd": "seed_workspace", "meetings": [...], "projects": [...]}
    {"cmd": "age_proposal", "action_id": "...", "minutes": 31}
    {"cmd": "delete_meeting", "meeting_id": "..."}
"""

import asyncio
import json
import sys
import uuid
from datetime import UTC, datetime, timedelta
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
from app.models.project import ProjectMeetingModel, ProjectMemberModel, ProjectModel
from app.models.summary import ActionItemModel, SummaryModel
from app.models.transcript import TranscriptSegmentModel
from app.models.user import UserModel
from app.services.billing.subscription_service import SubscriptionService
from app.services.retrieval_service import RetrievalService
from app.services.workspace_search.digest_indexer import DigestIndexer


def _parse_due(value: str | None) -> datetime | None:
    """Parse an ISO date such as ``2026-12-10`` into a UTC datetime, or None."""
    if not value:
        return None
    return datetime.fromisoformat(value).replace(tzinfo=UTC)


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


def _parse_moment(value: str) -> datetime:
    """Parse an ISO timestamp with offset into UTC."""
    return datetime.fromisoformat(value).astimezone(UTC)


async def seed_workspace(command: dict[str, Any], http: httpx.AsyncClient) -> dict[str, Any]:
    """Create the meetings of a workspace fixture with dates, owners, projects, digests and trash state.

    Each meeting dict carries ``key``, ``title``, ``created_at``, ``owner`` (email), ``processing``,
    ``deleted``, ``category``, ``topics``, ``summary``, ``segments`` and ``action_items`` (each with a
    fixture ``id``). Projects are ``{"name", "owner", "meetings": [keys]}``.

    Returns:
        ``{"meetings": {key: {"id", "segments": {fixture_id: db_id}, "tasks": {fixture_id: db_id}}}}``.
    """
    async with async_session_factory() as session:
        ai_client = HttpAIServiceClient(settings.ai_service_url, settings.ai_service_token, http)
        owners: dict[str, UserModel] = {}
        created: dict[str, MeetingModel] = {}
        result: dict[str, Any] = {}
        for spec in command["meetings"]:
            email = spec["owner"].lower()
            if email not in owners:
                owner = await session.scalar(select(UserModel).where(UserModel.email == email))
                if owner is None:
                    raise ValueError(f"unknown owner {email}")
                owners[email] = owner
            segments = spec["segments"]
            processing = bool(spec.get("processing"))
            moment = _parse_moment(spec["created_at"])
            meeting = MeetingModel(
                title=spec["title"], created_by=owners[email].id, created_at=moment, updated_at=moment,
                status="transcribing" if processing else "ready",
                duration_seconds=float(spec.get("duration_seconds") or max((s["end"] for s in segments), default=0.0)),
                summary_status="none" if processing else "ready", index_status="none",
                is_deleted=bool(spec.get("deleted")), deleted_at=moment if spec.get("deleted") else None,
            )
            session.add(meeting)
            await session.flush()
            created[spec["key"]] = meeting
            rows = {
                s["id"]: TranscriptSegmentModel(
                    meeting_id=meeting.id, speaker_label=s["speaker"], start_time=s["start"], end_time=s["end"],
                    content=s["text"], sequence_order=i + 1,
                )
                for i, s in enumerate(segments)
            }
            session.add_all(rows.values())
            tasks: dict[str, ActionItemModel] = {}
            for item in spec.get("action_items", []):
                tasks[item["id"]] = ActionItemModel(
                    meeting_id=meeting.id, description=item["title"], assignee=item["assignee"],
                    status=item["status"], source=item.get("source", "ai"), due_date=_parse_due(item.get("due")),
                    created_at=moment,
                )
            session.add_all(tasks.values())
            await session.flush()
            if not processing:
                summary_data = spec["summary"]
                summary = SummaryModel(
                    meeting_id=meeting.id, executive_summary=summary_data.get("executive_summary", ""),
                    key_points=list(summary_data.get("key_points", [])), topics=list(spec.get("topics", [])),
                    category=spec.get("category", "other"),
                )
                session.add(summary)
                await session.flush()
                await DigestIndexer(session, ai_client).upsert(meeting, summary)
                await RetrievalService(session, ai_client).rebuild_index(meeting.id, meeting.transcript_revision)
                meeting.index_status = "ready"
            result[spec["key"]] = {
                "id": str(meeting.id),
                "segments": {key: str(row.id) for key, row in rows.items()},
                "tasks": {key: str(row.id) for key, row in tasks.items()},
            }
        for project_spec in command.get("projects", []):
            owner = owners[project_spec["owner"].lower()]
            project = ProjectModel(name=project_spec["name"], owner_id=owner.id)
            session.add(project)
            await session.flush()
            session.add(ProjectMemberModel(project_id=project.id, user_id=owner.id, role="owner"))
            for key in project_spec["meetings"]:
                session.add(ProjectMeetingModel(project_id=project.id, meeting_id=created[key].id, added_by=owner.id))
        await session.commit()
        return {"meetings": result}


async def reset_workspace(command: dict[str, Any]) -> dict[str, Any]:
    """Delete every meeting and project owned by the given users, so a seed starts from a clean workspace."""
    async with async_session_factory() as session:
        users = await session.scalars(select(UserModel).where(UserModel.email.in_([e.lower() for e in command["emails"]])))
        ids = [user.id for user in users]
        for meeting in await session.scalars(select(MeetingModel).where(MeetingModel.created_by.in_(ids))):
            await session.delete(meeting)
        for project in await session.scalars(select(ProjectModel).where(ProjectModel.owner_id.in_(ids))):
            await session.delete(project)
        await session.commit()
        return {}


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
                elif handler == "seed_workspace":
                    result = await seed_workspace(command, http)
                elif handler == "reset_workspace":
                    result = await reset_workspace(command)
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
