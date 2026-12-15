"""Validate and queue proposals that remind assignees about outstanding work."""

import uuid
from collections import defaultdict
from typing import Any

from sqlalchemy import select

from app.core.config import settings
from app.core.errors import ValidationFailedError
from app.domain.actor import Actor
from app.models.agent import AgentConversationModel
from app.models.meeting import MeetingModel
from app.models.project import ProjectMeetingModel
from app.models.summary import ActionItemModel
from app.models.user import UserModel
from app.services.access_policy import MeetingAccessPolicy
from app.services.assistant.project_scope import require_project


async def reminders(
    policy: MeetingAccessPolicy,
    conversation: AgentConversationModel,
    item_ids: list[uuid.UUID],
) -> dict[str, list[dict[str, Any]]]:
    """Group visible, approved and pending tasks by their current assignee email."""
    user_id = conversation.user_id
    if not item_ids or user_id is None:
        raise ValidationFailedError("Select tasks to remind.", code="PROPOSAL_TASK_INVALID")
    stmt = (
        select(ActionItemModel, MeetingModel, UserModel.email)
        .join(MeetingModel, MeetingModel.id == ActionItemModel.meeting_id)
        .join(UserModel, UserModel.id == ActionItemModel.assignee_user_id)
        .where(
            ActionItemModel.id.in_(item_ids),
            ActionItemModel.created_by == user_id,
            ActionItemModel.status == "pending",
            ActionItemModel.review_state == "approved",
            UserModel.is_active.is_(True),
            MeetingModel.is_deleted.is_(False),
            policy.visible_meetings_clause(user_id),
        )
    )
    if conversation.meeting_ids is not None:
        stmt = stmt.where(MeetingModel.id.in_([uuid.UUID(value) for value in conversation.meeting_ids]))
    if conversation.project_id is not None:
        await require_project(policy.session, user_id, conversation.project_id)
        stmt = stmt.join(ProjectMeetingModel).where(
            ProjectMeetingModel.project_id == conversation.project_id
        )
    rows = (await policy.session.execute(stmt)).all()
    if {row[0].id for row in rows} != set(item_ids):
        raise ValidationFailedError("One or more tasks cannot be reminded.", code="PROPOSAL_TASK_INVALID")
    grouped = defaultdict(list)
    for item, meeting, email in rows:
        if await policy.granted_permission(Actor(user_id=item.assignee_user_id), meeting) is None:
            raise ValidationFailedError(
                "Assignee can no longer read the meeting.", code="PROPOSAL_TASK_INVALID"
            )
        grouped[email].append(
            {
                "id": str(item.id),
                "description": item.description,
                "meeting_title": meeting.title,
                "assignee_email": email,
                "url": f"{settings.frontend_url.rstrip('/')}/meetings/{item.meeting_id}?task={item.id}",
            }
        )
    return dict(grouped)
