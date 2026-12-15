import uuid

from fastapi import APIRouter, BackgroundTasks, Query, status

from app.api.deps import (
    AccessPolicy,
    ActorDep,
    CurrentUser,
    DbSession,
    LifecycleServiceDep,
    LiveSessionServiceDep,
    MeetingForEdit,
    MeetingForManage,
    MeetingForView,
    MeetingServiceDep,
    MeetingTrashServiceDep,
    OptionalUser,
    RelatedMeetingsDep,
    RoomEventsDep,
    ShareLinkServiceDep,
    VerifiedUser,
)
from app.domain.enums import ParticipantRole, Permission
from app.schemas.meeting import (
    DeletedMeetingResponse,
    MeetingBatchResult,
    MeetingCreate,
    MeetingDetailResponse,
    MeetingIdsRequest,
    MeetingShareLinkResponse,
    MeetingUpdate,
    RelatedMeetingResponse,
    ShareLinkInfo,
)
from app.services.demo_meeting import ensure_demo
from app.services.meeting_lifecycle_service import CreateMeetingCommand
from app.services.meeting_trash_service import TRASH_RETENTION

router = APIRouter(prefix="/meetings", tags=["Meetings"])


@router.get("", response_model=list[MeetingDetailResponse])
async def list_meetings(
    current_user: CurrentUser,
    actor: ActorDep,
    service: MeetingServiceDep,
    search: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    phase: str | None = Query(default=None),
    project_id: uuid.UUID | None = Query(default=None),
    tag: str | None = Query(default=None),
) -> list[MeetingDetailResponse]:
    """List the meetings visible to the authenticated user, optionally by phase, project or tag."""
    meetings = await service.list_meetings(
        user=current_user,
        search=search,
        status_filter=status_filter,
        phase=phase,
        project_id=project_id,
        tag=tag,
    )
    return await service.describe_for_actor(meetings, actor, current_user)


@router.post("", response_model=MeetingDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_meeting(
    payload: MeetingCreate,
    current_user: CurrentUser,
    actor: ActorDep,
    service: MeetingServiceDep,
    lifecycle: LifecycleServiceDep,
    db: DbSession,
) -> MeetingDetailResponse:
    """Create a meeting: start it now, schedule it with invitations, or leave it as a draft."""
    command = CreateMeetingCommand(
        title=payload.title,
        project_id=payload.project_id,
        scheduled_start=payload.scheduled_start,
        scheduled_end=payload.scheduled_end,
        location=payload.location,
        description=payload.description,
        participants=[(p.email, ParticipantRole(p.role)) for p in payload.participants],
        tags=payload.tags,
        send_invites=payload.send_invites,
        start_now=payload.start_now,
        follows_meeting_id=payload.follows_meeting_id,
        agenda=payload.agenda,
    )
    meeting = await lifecycle.create(current_user, command)
    response = (await service.describe_for_actor([meeting], actor, current_user))[0]
    await db.commit()
    return response


@router.get("/deleted", response_model=list[DeletedMeetingResponse])
async def list_deleted_meetings(
    current_user: CurrentUser, trash: MeetingTrashServiceDep
) -> list[DeletedMeetingResponse]:
    """List the caller's meetings in the trash; they are deleted for good after 30 days."""
    meetings = await trash.list_deleted(current_user)
    return [
        DeletedMeetingResponse(
            id=meeting.id,
            title=meeting.title,
            status=meeting.status,
            duration_seconds=meeting.duration_seconds,
            created_at=meeting.created_at,
            deleted_at=meeting.deleted_at,
            purge_at=meeting.deleted_at + TRASH_RETENTION,
        )
        for meeting in meetings
    ]


@router.post("/trash", response_model=MeetingBatchResult)
async def trash_meetings(
    payload: MeetingIdsRequest, current_user: CurrentUser, trash: MeetingTrashServiceDep
) -> MeetingBatchResult:
    """Move several of the caller's meetings to the trash at once."""
    return MeetingBatchResult(affected=await trash.trash(current_user, payload.meeting_ids))


@router.post("/restore", response_model=MeetingBatchResult)
async def restore_meetings(
    payload: MeetingIdsRequest, current_user: CurrentUser, trash: MeetingTrashServiceDep
) -> MeetingBatchResult:
    """Bring meetings back from the trash."""
    return MeetingBatchResult(affected=await trash.restore(current_user, payload.meeting_ids))


@router.post("/purge", response_model=MeetingBatchResult)
async def purge_meetings(
    payload: MeetingIdsRequest, current_user: CurrentUser, trash: MeetingTrashServiceDep
) -> MeetingBatchResult:
    """Delete meetings in the trash for good, with their recordings and generated files."""
    return MeetingBatchResult(affected=await trash.purge(current_user, payload.meeting_ids))


@router.post("/demo", response_model=MeetingDetailResponse)
async def create_sample_meeting(
    db: DbSession,
    actor: ActorDep,
    user: CurrentUser,
    service: MeetingServiceDep,
) -> MeetingDetailResponse:
    """Open a private sample transcript for onboarding."""
    meeting = await ensure_demo(db, user)
    return (await service.describe_for_actor([meeting], actor, user))[0]


@router.get("/{meeting_id}", response_model=MeetingDetailResponse)
async def get_meeting(
    meeting: MeetingForView,
    actor: ActorDep,
    user: OptionalUser,
    service: MeetingServiceDep,
) -> MeetingDetailResponse:
    """Retrieve meeting details and the caller's permission (view access or a share token)."""
    return (await service.describe_for_actor([meeting], actor, user))[0]


@router.get("/{meeting_id}/related", response_model=list[RelatedMeetingResponse])
async def list_related_meetings(
    meeting: MeetingForView, user: CurrentUser, related: RelatedMeetingsDep
) -> list[RelatedMeetingResponse]:
    """Up to five meetings related by series, project, tag or similar content."""
    return [
        RelatedMeetingResponse(
            id=item.meeting.id,
            title=item.meeting.title,
            phase=str(item.meeting.phase),
            why=item.why,  # type: ignore[arg-type]
            score=item.score,
            created_at=item.meeting.created_at,
        )
        for item in await related.related(meeting, user.id)
    ]


@router.patch("/{meeting_id}", response_model=MeetingDetailResponse)
async def update_meeting(
    payload: MeetingUpdate,
    meeting: MeetingForEdit,
    actor: ActorDep,
    user: OptionalUser,
    service: MeetingServiceDep,
    policy: AccessPolicy,
    events: RoomEventsDep,
) -> MeetingDetailResponse:
    """Update the meeting; switching the assistant or the lobby needs manage access."""
    if payload.ai_enabled is not None or payload.lobby_enabled is not None:
        await policy.require(actor, meeting.id, Permission.MANAGE)
    ai_before = meeting.ai_enabled
    updated = await service.update_meeting(meeting, payload)
    if updated.ai_enabled != ai_before:
        await events.append(meeting.id, "ai.toggled", actor.user_id, {"ai_enabled": updated.ai_enabled})
    return (await service.describe_for_actor([updated], actor, user))[0]


@router.post("/{meeting_id}/start", response_model=MeetingDetailResponse)
async def start_meeting(
    meeting: MeetingForManage,
    actor: ActorDep,
    current_user: CurrentUser,
    service: MeetingServiceDep,
    lifecycle: LifecycleServiceDep,
) -> MeetingDetailResponse:
    """Open the room of a draft or scheduled meeting (host only)."""
    started = await lifecycle.start(meeting, current_user)
    return (await service.describe_for_actor([started], actor, current_user))[0]


@router.post("/{meeting_id}/end", response_model=MeetingDetailResponse)
async def end_meeting(
    meeting: MeetingForManage,
    actor: ActorDep,
    current_user: CurrentUser,
    service: MeetingServiceDep,
    lifecycle: LifecycleServiceDep,
    live_service: LiveSessionServiceDep,
    background: BackgroundTasks,
) -> MeetingDetailResponse:
    """End a live meeting and start processing its recording (host only)."""
    live = await live_service.get(meeting.id)
    parts = live.parts_count
    audio, _ = await lifecycle.end(meeting, current_user)
    if audio is not None:
        background.add_task(live_service.delete_parts, meeting.id, parts)
    return (await service.describe_for_actor([meeting], actor, current_user))[0]


@router.post("/{meeting_id}/cancel", response_model=MeetingDetailResponse)
async def cancel_meeting(
    meeting: MeetingForManage,
    actor: ActorDep,
    current_user: CurrentUser,
    service: MeetingServiceDep,
    lifecycle: LifecycleServiceDep,
) -> MeetingDetailResponse:
    """Cancel a scheduled meeting and notify the invitees (host only)."""
    cancelled = await lifecycle.cancel(meeting, current_user)
    return (await service.describe_for_actor([cancelled], actor, current_user))[0]


@router.delete("/{meeting_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_meeting(meeting: MeetingForManage, service: MeetingServiceDep) -> None:
    """Move a meeting to the trash (creator only); it can be restored for 30 days."""
    await service.soft_delete_meeting(meeting)


@router.post("/{meeting_id}/share", response_model=MeetingShareLinkResponse)
async def create_share_link(
    meeting: MeetingForManage,
    current_user: VerifiedUser,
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
async def list_share_links(meeting: MeetingForManage, service: ShareLinkServiceDep) -> list[ShareLinkInfo]:
    """List the share links issued for a meeting, without their tokens (creator only)."""
    links = await service.list_links(meeting)
    return [ShareLinkInfo.model_validate(link) for link in links]


@router.delete("/{meeting_id}/share-links/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_share_link(
    link_id: uuid.UUID, meeting: MeetingForManage, service: ShareLinkServiceDep
) -> None:
    """Revoke a share link so its token stops working (creator only)."""
    await service.revoke(meeting, link_id)
