import uuid

from fastapi import APIRouter, Query, status

from app.api.deps import (
    ActorDep,
    CurrentUser,
    MeetingForEdit,
    MeetingForManage,
    MeetingForView,
    MeetingServiceDep,
    OptionalUser,
    ShareLinkServiceDep,
)
from app.schemas.meeting import (
    MeetingCreate,
    MeetingDetailResponse,
    MeetingShareLinkResponse,
    MeetingUpdate,
    ShareLinkInfo,
)

router = APIRouter(prefix="/meetings", tags=["Meetings"])


@router.get("", response_model=list[MeetingDetailResponse])
async def list_meetings(
    current_user: CurrentUser,
    actor: ActorDep,
    service: MeetingServiceDep,
    search: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
) -> list[MeetingDetailResponse]:
    """List the meetings visible to the authenticated user."""
    meetings = await service.list_meetings(
        user=current_user, search=search, status_filter=status_filter
    )
    return await service.describe_for_actor(meetings, actor, current_user)


@router.post("", response_model=MeetingDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_meeting(
    payload: MeetingCreate,
    current_user: CurrentUser,
    actor: ActorDep,
    service: MeetingServiceDep,
) -> MeetingDetailResponse:
    """Create a new meeting owned by the authenticated user."""
    meeting = await service.create_meeting(payload, user=current_user)
    return (await service.describe_for_actor([meeting], actor, current_user))[0]


@router.get("/{meeting_id}", response_model=MeetingDetailResponse)
async def get_meeting(
    meeting: MeetingForView,
    actor: ActorDep,
    user: OptionalUser,
    service: MeetingServiceDep,
) -> MeetingDetailResponse:
    """Retrieve meeting details and the caller's permission (view access or a share token)."""
    return (await service.describe_for_actor([meeting], actor, user))[0]


@router.patch("/{meeting_id}", response_model=MeetingDetailResponse)
async def update_meeting(
    payload: MeetingUpdate,
    meeting: MeetingForEdit,
    actor: ActorDep,
    user: OptionalUser,
    service: MeetingServiceDep,
) -> MeetingDetailResponse:
    """Update the meeting title (requires edit access)."""
    updated = await service.update_meeting(meeting, payload)
    return (await service.describe_for_actor([updated], actor, user))[0]


@router.delete("/{meeting_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_meeting(meeting: MeetingForManage, service: MeetingServiceDep) -> None:
    """Soft delete a meeting (creator only)."""
    await service.soft_delete_meeting(meeting)


@router.post("/{meeting_id}/share", response_model=MeetingShareLinkResponse)
async def create_share_link(
    meeting: MeetingForManage,
    current_user: CurrentUser,
    service: ShareLinkServiceDep,
    permission: str = Query(default="viewer", pattern="^(viewer|editor)$"),
    expires_in_days: int | None = Query(default=None, ge=1, le=365),
) -> MeetingShareLinkResponse:
    """Issue a new share link with its own token (creator only).

    Each call creates an independent link, so issuing an editor link never widens
    viewer links created earlier. The token is only returned here.
    """
    return await service.create(meeting, permission, current_user.id, expires_in_days)


@router.get("/{meeting_id}/share-links", response_model=list[ShareLinkInfo])
async def list_share_links(
    meeting: MeetingForManage, service: ShareLinkServiceDep
) -> list[ShareLinkInfo]:
    """List the share links issued for a meeting, without their tokens (creator only)."""
    links = await service.list_links(meeting)
    return [ShareLinkInfo.model_validate(link) for link in links]


@router.delete(
    "/{meeting_id}/share-links/{link_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def revoke_share_link(
    link_id: uuid.UUID, meeting: MeetingForManage, service: ShareLinkServiceDep
) -> None:
    """Revoke a share link so its token stops working (creator only)."""
    await service.revoke(meeting, link_id)
