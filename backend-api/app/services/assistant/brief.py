"""Build a cached, permission-scoped pre-meeting brief."""

import json
from hashlib import sha256
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.ai_service_client import AIServiceClient
from app.core.clock import utc_now
from app.domain.enums import MeetingStatus, ReviewState
from app.models.agent import MeetingBriefModel
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.project import ProjectMeetingModel
from app.models.room import AgendaItemModel
from app.models.summary import ActionItemModel, SummaryModel
from app.models.user import UserModel
from app.services.access_policy import ACTIVE_PARTICIPANT_STATUSES, MeetingAccessPolicy


class BriefService:
    """Collect agenda, prior decisions and open work visible to the requester."""

    def __init__(self, db: AsyncSession, policy: MeetingAccessPolicy, ai: AIServiceClient) -> None:
        self.db, self.policy, self.ai = db, policy, ai

    async def get(self, meeting: MeetingModel, viewer: UserModel) -> dict[str, Any]:
        """Return a brief cached by the visible data and its revision."""
        await self.db.get(MeetingModel, meeting.id, with_for_update=True)
        people = set(
            await self.db.scalars(
                select(MeetingParticipantModel.user_id).where(
                    MeetingParticipantModel.meeting_id == meeting.id,
                    MeetingParticipantModel.user_id.is_not(None),
                    MeetingParticipantModel.status.in_(ACTIVE_PARTICIPANT_STATUSES),
                )
            )
        )
        project_id = await self.db.scalar(
            select(ProjectMeetingModel.project_id).where(
                ProjectMeetingModel.meeting_id == meeting.id,
            )
        )
        ranked_sources = self._sources(meeting, viewer, people, project_id)
        previous = await self.db.scalar(ranked_sources.limit(1))
        summary = (
            await self.db.scalar(
                select(SummaryModel).where(
                    SummaryModel.meeting_id == previous.id,
                )
            )
            if previous
            else None
        )
        tasks = []
        if project_id and people:
            ids = select(ProjectMeetingModel.meeting_id).where(ProjectMeetingModel.project_id == project_id)
            tasks = list(
                await self.db.scalars(
                    select(ActionItemModel)
                    .join(MeetingModel)
                    .where(
                        ActionItemModel.meeting_id.in_(ids),
                        ActionItemModel.assignee_user_id.in_(people),
                        ActionItemModel.status == "pending",
                        ActionItemModel.review_state == ReviewState.APPROVED,
                        MeetingModel.is_deleted.is_(False),
                        self.policy.visible_meetings_clause(viewer.id),
                    )
                    .order_by(ActionItemModel.due_date.asc().nulls_last(), ActionItemModel.id)
                    .limit(12)
                )
            )
        existing = list(
            await self.db.scalars(
                select(AgendaItemModel.title)
                .where(
                    AgendaItemModel.meeting_id == meeting.id,
                )
                .order_by(AgendaItemModel.position)
            )
        )
        deferred = [
            item["text"]
            for item in (summary.decisions if summary else [])
            if isinstance(item, dict) and item.get("deferred") and item.get("text")
        ]
        cited = [
            item
            for item in (summary.key_points if summary else [])
            if isinstance(item, dict) and item.get("segment_order") is not None
        ][:3]
        content = {
            "previous": {
                "id": str(previous.id),
                "title": previous.title,
                "revision": previous.transcript_revision,
            }
            if previous
            else None,
            "key_points": cited,
            "open_tasks": [
                {
                    "id": str(task.id),
                    "description": task.description,
                    "assignee": task.assignee,
                    "updated_at": task.updated_at.isoformat(),
                }
                for task in tasks
            ],
            "deferred": deferred,
            "suggested_agenda": list(dict.fromkeys([*deferred, *(task.description for task in tasks[:3])]))[
                :8
            ],
        }
        fingerprint = sha256(
            json.dumps([meeting.title, existing, content], sort_keys=True).encode()
        ).hexdigest()
        cached = await self.db.get(MeetingBriefModel, meeting.id)
        if cached and cached.source_hash == fingerprint:
            return cached.content
        brief = {"title": meeting.title, "key_points": cited, "agenda": content["suggested_agenda"]}
        introduction = await self.ai.brief(brief) if cited or tasks else ""
        data = {**content, "introduction": introduction}
        if cached is None:
            cached = MeetingBriefModel(meeting_id=meeting.id)
            self.db.add(cached)
        cached.content, cached.source_hash, cached.generated_at = data, fingerprint, utc_now()
        await self.db.flush()
        return data

    def _sources(self, meeting: MeetingModel, viewer: UserModel, people: set, project_id: Any) -> Any:
        series = MeetingModel.id == meeting.follows_meeting_id
        if meeting.series_id is not None:
            series = or_(series, MeetingModel.series_id == meeting.series_id)
        project = False
        if project_id is not None and people:
            project = (
                select(ProjectMeetingModel.id)
                .where(
                    ProjectMeetingModel.project_id == project_id,
                    ProjectMeetingModel.meeting_id == MeetingModel.id,
                )
                .exists()
                & select(MeetingParticipantModel.id)
                .where(
                    MeetingParticipantModel.meeting_id == MeetingModel.id,
                    MeetingParticipantModel.user_id.in_(people),
                    MeetingParticipantModel.status.in_(ACTIVE_PARTICIPANT_STATUSES),
                )
                .exists()
            )
        return (
            select(MeetingModel)
            .where(
                MeetingModel.id != meeting.id,
                MeetingModel.status == MeetingStatus.READY,
                MeetingModel.is_deleted.is_(False),
                self.policy.visible_meetings_clause(viewer.id),
                or_(series, project),
            )
            .order_by(series.desc().nulls_last(), MeetingModel.created_at.desc())
        )
