import uuid
from collections.abc import Awaitable, Callable, Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError, PermissionDeniedError, ValidationFailedError
from app.domain.enums import ParticipantStatus, Permission, ReviewState
from app.models.integration import ExternalTaskLinkModel
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.project import ProjectMeetingModel, ProjectMemberModel, ProjectModel
from app.models.summary import ActionItemModel
from app.models.user import UserModel
from app.schemas.summary import (
    ActionItemResponse,
    ActionItemUpdate,
    DeliveryLinkResponse,
    MyActionItemResponse,
)
from app.services.access_policy import MeetingAccessPolicy
from app.services.room.room_events import RoomEvents

ItemChangeHook = Callable[[ActionItemModel, set[str]], Awaitable[None]]
EDITABLE_BY_ASSIGNEE = frozenset({"status"})
UNASSIGNED = "Unassigned"


class TaskService:
    """Action items with real assignees: create, edit with role checks, list per person."""

    def __init__(
        self,
        session: AsyncSession,
        policy: MeetingAccessPolicy,
        room_events: RoomEvents | None = None,
        on_changed: ItemChangeHook | None = None,
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            policy: Meeting access policy.
            room_events: Room event writer.
            on_changed: Called after an item changed, with the names of the changed fields; the
                delivery service uses it to keep emails and calendar events in sync.
        """
        self.session = session
        self.policy = policy
        self.room_events = room_events or RoomEvents(session)
        self.on_changed = on_changed

    async def get(self, item_id: uuid.UUID) -> ActionItemModel:
        """Load an action item.

        Raises:
            NotFoundError: If it does not exist.
        """
        item = await self.session.get(ActionItemModel, item_id)
        if item is None:
            raise NotFoundError("Action item not found.", code="ACTION_ITEM_NOT_FOUND")
        return item

    async def get_link(self, item_id: uuid.UUID, link_id: uuid.UUID) -> ExternalTaskLinkModel:
        """Load a delivery link of an item.

        Raises:
            NotFoundError: If the link does not belong to the item.
        """
        link = await self.session.get(ExternalTaskLinkModel, link_id)
        if link is None or link.action_item_id != item_id:
            raise NotFoundError("Delivery link not found.", code="DELIVERY_LINK_NOT_FOUND")
        return link

    async def create(
        self,
        meeting: MeetingModel,
        creator: UserModel,
        description: str,
        assignee_user_id: uuid.UUID | None = None,
        due_date: datetime | None = None,
        source_segment_order: int | None = None,
        source: str = "user",
        review_state: ReviewState = ReviewState.APPROVED,
    ) -> ActionItemModel:
        """Create an action item.

        Args:
            meeting: Meeting the item comes from.
            creator: User creating it.
            description: What has to be done.
            assignee_user_id: Responsible person, who must belong to the meeting or its project.
            due_date: Deadline.
            source_segment_order: Transcript line that triggered the item.
            source: ``user`` or ``ai``.
            review_state: ``approved`` for human-made items, ``suggested`` for AI proposals.

        Returns:
            The persisted item.

        Raises:
            ValidationFailedError: If the assignee is not part of the meeting.
        """
        assignee = await self.resolve_assignee(meeting.id, assignee_user_id)
        item = ActionItemModel(
            meeting_id=meeting.id,
            description=description.strip(),
            assignee=assignee.full_name if assignee else UNASSIGNED,
            assignee_user_id=assignee.id if assignee else None,
            assignee_email=assignee.email.lower() if assignee else None,
            due_date=due_date,
            status="pending",
            source=source,
            created_by=creator.id,
            review_state=review_state,
            source_segment_order=source_segment_order,
        )
        self.session.add(item)
        await self.session.flush()
        await self.room_events.append(
            meeting.id,
            "task.created",
            creator.id,
            {"id": str(item.id), "assignee_user_id": _s(item.assignee_user_id)},
        )
        return item

    async def update(
        self, item: ActionItemModel, actor: UserModel, patch: ActionItemUpdate
    ) -> ActionItemModel:
        """Apply a partial update with role checks.

        The assignee may only change the status. The creator, a meeting manager, or (for items with
        no creator) any editor may change everything.

        Args:
            item: Item to change.
            actor: User making the change.
            patch: Fields to change.

        Returns:
            The updated item.

        Raises:
            PermissionDeniedError: If the actor may not change the requested fields.
            ValidationFailedError: If the new assignee is not part of the meeting.
        """
        changes = patch.model_dump(exclude_unset=True)
        if not changes:
            return item
        await self._check_update_rights(item, actor, set(changes))
        changed: set[str] = set()
        for field in ("status", "description", "due_date", "review_state"):
            if field in changes and getattr(item, field) != changes[field]:
                setattr(item, field, changes[field])
                changed.add(field)
        if "assignee_user_id" in changes:
            await self._reassign(item, changes["assignee_user_id"])
            changed.add("assignee")
        elif changes.get("assignee") is not None:
            item.assignee = changes["assignee"]
            item.assignee_user_id = None
            item.assignee_email = None
            changed.add("assignee")
        if changed:
            await self.session.flush()
            await self.room_events.append(
                item.meeting_id,
                "task.updated",
                actor.id,
                {"id": str(item.id), "fields": sorted(changed)},
            )
            if self.on_changed is not None:
                await self.on_changed(item, changed)
        return item

    async def links_for(
        self, item_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[DeliveryLinkResponse]]:
        """Delivery links of several items with one query."""
        if not item_ids:
            return {}
        rows = await self.session.scalars(
            select(ExternalTaskLinkModel).where(ExternalTaskLinkModel.action_item_id.in_(item_ids))
        )
        result: dict[uuid.UUID, list[DeliveryLinkResponse]] = {}
        for row in rows:
            result.setdefault(row.action_item_id, []).append(DeliveryLinkResponse.model_validate(row))
        return result

    async def describe(self, items: Sequence[ActionItemModel]) -> list[ActionItemResponse]:
        """Map items to responses including their delivery links."""
        links = await self.links_for([i.id for i in items])
        out: list[ActionItemResponse] = []
        for item in items:
            response = ActionItemResponse.model_validate(item)
            response.links = links.get(item.id, [])
            out.append(response)
        return out

    async def list_for_user(
        self,
        user: UserModel,
        view: str,
        status: str | None = None,
        project_id: uuid.UUID | None = None,
        due_before: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[MyActionItemResponse]:
        """Action items assigned to, or created by, the user across visible meetings.

        Args:
            user: Signed-in user.
            view: ``assigned`` or ``created``.
            status: Optional ``pending`` or ``completed`` filter.
            project_id: Only items of meetings in this project.
            due_before: Only items due before this instant.
            limit: Page size.
            offset: Items to skip.

        Returns:
            Items ordered by deadline (undated last), with meeting and project names.

        Raises:
            ValidationFailedError: If ``view`` is unknown.
        """
        if view not in ("assigned", "created"):
            raise ValidationFailedError("view must be 'assigned' or 'created'.", code="VIEW_INVALID")
        query: Select[Any] = (
            select(ActionItemModel, MeetingModel.title, ProjectModel.id, ProjectModel.name)
            .join(MeetingModel, MeetingModel.id == ActionItemModel.meeting_id)
            .outerjoin(ProjectMeetingModel, ProjectMeetingModel.meeting_id == MeetingModel.id)
            .outerjoin(ProjectModel, ProjectModel.id == ProjectMeetingModel.project_id)
            .where(
                MeetingModel.is_deleted.is_(False),
                self.policy.visible_meetings_clause(user.id),
                ActionItemModel.review_state != ReviewState.DISMISSED,
            )
        )
        column = ActionItemModel.assignee_user_id if view == "assigned" else ActionItemModel.created_by
        query = query.where(column == user.id)
        if view == "assigned":
            query = query.where(ActionItemModel.review_state == ReviewState.APPROVED)
        if status:
            query = query.where(ActionItemModel.status == status)
        if project_id:
            query = query.where(ProjectModel.id == project_id)
        if due_before:
            query = query.where(ActionItemModel.due_date < due_before)
        query = query.order_by(
            ActionItemModel.due_date.is_(None), ActionItemModel.due_date, ActionItemModel.created_at
        ).limit(limit).offset(offset)
        rows = (await self.session.execute(query)).all()
        items = [row[0] for row in rows]
        links = await self.links_for([i.id for i in items])
        names = await self._names({u for i in items for u in (i.assignee_user_id, i.created_by) if u})
        out: list[MyActionItemResponse] = []
        for item, title, pid, pname in rows:
            base = ActionItemResponse.model_validate(item).model_dump()
            base["links"] = links.get(item.id, [])
            out.append(
                MyActionItemResponse(
                    **base,
                    meeting_title=title,
                    project_id=pid,
                    project_name=pname,
                    assignee_name=names.get(item.assignee_user_id),
                    created_by_name=names.get(item.created_by),
                )
            )
        return out

    async def _names(self, user_ids: set[uuid.UUID]) -> dict[uuid.UUID, str]:
        if not user_ids:
            return {}
        rows = await self.session.execute(
            select(UserModel.id, UserModel.full_name).where(UserModel.id.in_(user_ids))
        )
        return {uid: name for uid, name in rows}

    async def _check_update_rights(
        self, item: ActionItemModel, actor: UserModel, fields: set[str]
    ) -> None:
        from app.domain.actor import Actor

        granted = await self.policy.granted_permission(
            Actor(user_id=actor.id), await self._meeting(item)
        )
        is_manager = granted == Permission.MANAGE
        is_creator = item.created_by == actor.id
        legacy_editor = item.created_by is None and granted in (Permission.EDIT, Permission.MANAGE)
        if is_manager or is_creator or legacy_editor:
            return
        if item.assignee_user_id == actor.id and fields <= EDITABLE_BY_ASSIGNEE:
            return
        raise PermissionDeniedError("You cannot change this action item.", code="ACTION_ITEM_FORBIDDEN")

    async def _meeting(self, item: ActionItemModel) -> MeetingModel:
        meeting = await self.session.get(MeetingModel, item.meeting_id)
        if meeting is None:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")
        return meeting

    async def _reassign(self, item: ActionItemModel, user_id: uuid.UUID | None) -> None:
        assignee = await self.resolve_assignee(item.meeting_id, user_id)
        item.assignee = assignee.full_name if assignee else UNASSIGNED
        item.assignee_user_id = assignee.id if assignee else None
        item.assignee_email = assignee.email.lower() if assignee else None

    async def resolve_assignee(
        self, meeting_id: uuid.UUID, user_id: uuid.UUID | None
    ) -> UserModel | None:
        """Resolve an assignee who belongs to the meeting or its project."""
        if user_id is None:
            return None
        user = await self.session.get(UserModel, user_id)
        in_meeting = await self.session.scalar(
            select(MeetingParticipantModel.id).where(
                MeetingParticipantModel.meeting_id == meeting_id,
                MeetingParticipantModel.user_id == user_id,
                MeetingParticipantModel.status.in_(
                    [ParticipantStatus.INVITED, ParticipantStatus.JOINED, ParticipantStatus.LEFT]
                ),
            )
        )
        in_project = await self.session.scalar(
            select(ProjectMemberModel.id)
            .join(ProjectMeetingModel, ProjectMeetingModel.project_id == ProjectMemberModel.project_id)
            .join(ProjectModel, ProjectModel.id == ProjectMemberModel.project_id)
            .where(
                ProjectMeetingModel.meeting_id == meeting_id, ProjectMemberModel.user_id == user_id,
                ProjectModel.deleted_at.is_(None),
            )
        )
        if user is None or not user.is_active or not (in_meeting or in_project):
            raise ValidationFailedError(
                "The assignee must be a participant of the meeting or its project.",
                code="ASSIGNEE_NOT_IN_MEETING",
            )
        return user


def _s(value: uuid.UUID | None) -> str | None:
    return str(value) if value else None
