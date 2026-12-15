import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Query, status

from app.api.deps import (
    AccessPolicy,
    ActorDep,
    CurrentUser,
    MeetingForEdit,
    MeetingForManage,
    RecapServiceDep,
    TaskDeliveryDep,
    TaskServiceDep,
)
from app.domain.enums import Permission
from app.schemas.summary import (
    ActionItemCreate,
    ActionItemResponse,
    ActionItemUpdate,
    DeliveryLinkResponse,
    MyActionItemResponse,
    SendTasksRequest,
    SendTasksResponse,
    SkippedItem,
)

router = APIRouter(tags=["Tasks"])


@router.post(
    "/meetings/{meeting_id}/action-items",
    response_model=ActionItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_action_item(
    payload: ActionItemCreate,
    meeting: MeetingForEdit,
    user: CurrentUser,
    service: TaskServiceDep,
) -> ActionItemResponse:
    """Add an action item, for example from a transcript line, assigned to a participant."""
    item = await service.create(
        meeting,
        user,
        payload.description,
        assignee_user_id=payload.assignee_user_id,
        due_date=payload.due_date,
        source_segment_order=payload.source_segment_order,
    )
    return (await service.describe([item]))[0]


@router.patch("/action-items/{action_item_id}", response_model=ActionItemResponse)
async def patch_action_item(
    action_item_id: uuid.UUID,
    payload: ActionItemUpdate,
    user: CurrentUser,
    actor: ActorDep,
    policy: AccessPolicy,
    service: TaskServiceDep,
) -> ActionItemResponse:
    """Change an action item: assignees mark it done, the creator or host edits everything."""
    item = await service.get(action_item_id)
    await policy.require(actor, item.meeting_id, Permission.VIEW)
    updated = await service.update(item, user, payload)
    return (await service.describe([updated]))[0]


@router.post("/meetings/{meeting_id}/action-items:send", response_model=SendTasksResponse)
async def send_action_items(
    payload: SendTasksRequest,
    meeting: MeetingForManage,
    user: CurrentUser,
    delivery: TaskDeliveryDep,
) -> SendTasksResponse:
    """Approve action items and deliver them by email and, when connected, Google Calendar."""
    outcome = await delivery.send(
        meeting, payload.item_ids, payload.channels.model_dump(), user
    )
    return SendTasksResponse(
        sent=outcome.sent, skipped=[SkippedItem(**entry) for entry in outcome.skipped]
    )


@router.post(
    "/action-items/{action_item_id}/links/{link_id}:retry", response_model=DeliveryLinkResponse
)
async def retry_delivery(
    action_item_id: uuid.UUID,
    link_id: uuid.UUID,
    actor: ActorDep,
    policy: AccessPolicy,
    service: TaskServiceDep,
    delivery: TaskDeliveryDep,
) -> DeliveryLinkResponse:
    """Try a failed delivery again."""
    item = await service.get(action_item_id)
    await policy.require(actor, item.meeting_id, Permission.MANAGE)
    link = await service.get_link(action_item_id, link_id)
    return DeliveryLinkResponse.model_validate(await delivery.retry(link))


@router.post("/meetings/{meeting_id}/recap:send", status_code=status.HTTP_202_ACCEPTED)
async def send_recap(meeting: MeetingForManage, recap: RecapServiceDep) -> dict[str, str]:
    """Queue the recap email for every participant again."""
    await recap.schedule(meeting, delay_seconds=0, force=True)
    return {"status": "queued"}


@router.get("/me/action-items", response_model=list[MyActionItemResponse])
async def my_action_items(
    user: CurrentUser,
    service: TaskServiceDep,
    view: Literal["assigned", "created"] = "assigned",
    status_filter: Literal["pending", "completed"] | None = Query(default=None, alias="status"),
    project_id: uuid.UUID | None = None,
    due_before: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
) -> list[MyActionItemResponse]:
    """Action items assigned to the caller, or created by them, across their meetings."""
    return await service.list_for_user(
        user,
        view,
        status=status_filter,
        project_id=project_id,
        due_before=due_before,
        limit=page_size,
        offset=(page - 1) * page_size,
    )
