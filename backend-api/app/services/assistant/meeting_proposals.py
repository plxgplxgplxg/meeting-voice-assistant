"""Validate and later apply meeting proposals through existing command services."""

import uuid
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import agent_now
from app.core.errors import ValidationFailedError
from app.domain.actor import Actor
from app.domain.enums import ParticipantRole, ParticipantStatus, Permission, ReviewState
from app.models.agent import AgentActionModel
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.project import ProjectMeetingModel
from app.models.user import UserModel
from app.schemas.meeting_proposal import MeetingProposalData
from app.services.access_policy import MeetingAccessPolicy
from app.services.integrations.google_calendar_connect import GoogleCalendarConnector
from app.services.invitations.calendar_scheduler import CalendarScheduler
from app.services.meeting_lifecycle_service import CreateMeetingCommand, MeetingLifecycleService
from app.services.processing.outbox import OutboxService
from app.services.recap_service import compose_recap
from app.services.room.room_service import RoomService
from app.services.summary_service import SummaryService
from app.services.tag_service import TagService, slugify
from app.services.task_service import TaskService

MEETING_KINDS = frozenset(
    {"task_create", "task_send", "email_follow_up", "meeting_create", "tags_set", "agenda_set"}
)
MANAGED = frozenset({"task_send", "email_follow_up", "meeting_create"})
LOCAL_ZONE = ZoneInfo("Asia/Ho_Chi_Minh")


class MeetingProposals:
    """Preview actions without effect and execute them only on explicit approval."""

    def __init__(self, db: AsyncSession, policy: MeetingAccessPolicy) -> None:
        self.db, self.policy = db, policy
        self.tasks = TaskService(db, policy)
        self.summaries = SummaryService(db)

    async def preview(
        self,
        actor: Actor,
        meeting: MeetingModel,
        kind: str,
        data: MeetingProposalData,
    ) -> dict[str, object]:
        """Validate a proposal and return the data to show before approval."""
        if kind in MANAGED:
            await self.policy.require(actor, meeting.id, Permission.MANAGE)
        if kind == "task_create":
            if not data.tasks:
                raise ValidationFailedError("Tasks are required.", code="PROPOSAL_DATA_REQUIRED")
            for item in data.tasks:
                await self.tasks.resolve_assignee(meeting.id, item.assignee_user_id)
        elif kind == "task_send":
            existing = {item.id for item in await self.summaries.list_action_items(meeting.id)}
            if not data.item_ids or any(item not in existing for item in data.item_ids):
                raise ValidationFailedError(
                    "Task must belong to the meeting.", code="PROPOSAL_TASK_INVALID"
                )
        elif kind == "tags_set":
            for label in data.tags:
                slugify(label)
        elif kind == "email_follow_up":
            summary = await self.summaries.get_summary(meeting.id)
            if summary is None:
                raise ValidationFailedError("A summary is required.", code="SUMMARY_NOT_READY")
            recipients = await self._recipients(meeting.id, data.recipient_ids)
            return {
                **data.model_dump(mode="json"),
                "recipients": [row.email for row in recipients],
                "summary": summary.executive_summary,
            }
        elif kind == "meeting_create":
            upcoming = data.when_hint
            if upcoming is None and actor.user_id is not None:
                calendar = CalendarScheduler(GoogleCalendarConnector(self.db))
                upcoming = await calendar.suggest_slot(actor.user_id, self._next_slot())
            upcoming = upcoming or self._next_slot()
            if upcoming.tzinfo is None or upcoming <= agent_now():
                raise ValidationFailedError("The meeting needs a future time.", code="SCHEDULE_INVALID")
            agenda = await self._follow_up_agenda(meeting.id)
            return {
                **data.model_dump(mode="json"),
                "when_hint": upcoming.isoformat(),
                "suggested_agenda": agenda,
            }
        return data.model_dump(mode="json")

    async def apply(
        self,
        action: AgentActionModel,
        meeting: MeetingModel,
        user: UserModel,
        lifecycle: MeetingLifecycleService | None,
    ) -> dict[str, object]:
        """Execute one validated proposal with the current approver's permissions."""
        data = MeetingProposalData.model_validate(action.payload)
        actor = Actor(user_id=user.id)
        await self.preview(actor, meeting, action.kind, data)
        match action.kind:
            case "task_create":
                ids = []
                for task in data.tasks:
                    item = await self.tasks.create(
                        meeting,
                        user,
                        task.description,
                        assignee_user_id=task.assignee_user_id,
                        due_date=task.due_date,
                        source_segment_order=task.source_segment_order,
                        source="ai",
                    )
                    ids.append(str(item.id))
                return {"item_ids": ids}
            case "task_send":
                return {
                    "review_tasks": True,
                    "item_ids": [str(mid) for mid in data.item_ids],
                    "channels": data.channels.model_dump(),
                }
            case "agenda_set":
                result = await RoomService(self.db).replace_agenda(meeting, user, data.agenda)
                return {"agenda_ids": [str(row.id) for row in result]}
            case "tags_set":
                tags = TagService(self.db)
                project = await self.db.scalar(
                    select(ProjectMeetingModel.project_id).where(
                        ProjectMeetingModel.meeting_id == meeting.id,
                    )
                )
                items = [await tags.create(user.id, label, project) for label in data.tags]
                items = list({tag.id: tag for tag in items}.values())
                await tags.set_for_meeting(meeting, items, source="ai")
                return {"tag_ids": [str(row.id) for row in items]}
            case "email_follow_up":
                return await self._queue_emails(action, meeting, data)
            case "meeting_create":
                if lifecycle is None:
                    raise ValidationFailedError(
                        "Meeting creation is unavailable.", code="PROPOSAL_APPLY_UNAVAILABLE"
                    )
                recipients = await self._recipients(meeting.id, data.recipient_ids)
                created = await lifecycle.create(
                    user,
                    CreateMeetingCommand(
                        title=f"Tiếp nối {meeting.title}"[:255],
                        scheduled_start=data.when_hint or self._next_slot(),
                        follows_meeting_id=meeting.id,
                        agenda=await self._follow_up_agenda(meeting.id),
                        participants=[(row.email, ParticipantRole.MEMBER) for row in recipients],
                    ),
                )
                return {"meeting_id": str(created.id)}
            case _:
                raise ValidationFailedError("Unsupported proposal.", code="PROPOSAL_KIND_INVALID")

    async def _recipients(
        self,
        meeting_id: uuid.UUID,
        selected: list[uuid.UUID],
    ) -> list[MeetingParticipantModel]:
        statement = select(MeetingParticipantModel).where(
            MeetingParticipantModel.meeting_id == meeting_id,
            MeetingParticipantModel.status.in_([ParticipantStatus.INVITED, ParticipantStatus.JOINED]),
        )
        if selected:
            statement = statement.where(MeetingParticipantModel.id.in_(selected))
        recipients = list(await self.db.scalars(statement))
        if selected and {row.id for row in recipients} != set(selected):
            raise ValidationFailedError(
                "Recipient is outside the meeting.", code="PROPOSAL_RECIPIENT_INVALID"
            )
        return recipients

    async def _queue_emails(
        self,
        action: AgentActionModel,
        meeting: MeetingModel,
        data: MeetingProposalData,
    ) -> dict[str, object]:
        summary = await self.summaries.get_summary(meeting.id)
        assert summary is not None
        items = await self.summaries.list_action_items(meeting.id)
        recipients = await self._recipients(meeting.id, data.recipient_ids)
        outbox = OutboxService(self.db)
        for recipient in recipients:
            own = [
                item
                for item in items
                if item.assignee_email == recipient.email and item.review_state == ReviewState.APPROVED
            ]
            email = compose_recap(meeting, summary, own, recipient.email)
            await outbox.enqueue(
                "send_assistant_email", [str(action.id), recipient.email, email.subject, email.text]
            )
        return {"queued": len(recipients)}

    async def _follow_up_agenda(self, meeting_id: uuid.UUID) -> list[str]:
        items = await self.summaries.list_action_items(meeting_id)
        return [
            item.description[:300]
            for item in items
            if item.status == "pending" and item.review_state == ReviewState.APPROVED
        ][:5]

    @staticmethod
    def _next_slot() -> datetime:
        day = agent_now().astimezone(LOCAL_ZONE).date() + timedelta(days=2)
        while day.weekday() >= 5:
            day += timedelta(days=1)
        return datetime.combine(day, time(10), tzinfo=LOCAL_ZONE)
