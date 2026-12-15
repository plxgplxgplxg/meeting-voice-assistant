"""The authenticated meeting dashboard."""

from datetime import timedelta

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import ActorDep, CurrentUser, MeetingServiceDep, TaskServiceDep
from app.core.clock import utc_now
from app.domain.enums import MeetingPhase
from app.schemas.meeting import MeetingDetailResponse
from app.schemas.summary import MyActionItemResponse

router = APIRouter(prefix="/home", tags=["Home"])


class HomeOverview(BaseModel):
    """Rooms, scheduled meetings, recently changed meetings and assigned deadlines."""

    live: list[MeetingDetailResponse]
    upcoming: list[MeetingDetailResponse]
    recent: list[MeetingDetailResponse]
    due_tasks: list[MyActionItemResponse]


@router.get("/overview", response_model=HomeOverview)
async def overview(
    user: CurrentUser, actor: ActorDep, meetings: MeetingServiceDep, tasks: TaskServiceDep
) -> HomeOverview:
    """Return the dashboard for the signed-in user, enforcing meeting visibility."""
    rows = await meetings.list_meetings(user)
    live = [row for row in rows if row.phase == MeetingPhase.LIVE]
    upcoming = sorted(
        (row for row in rows if row.phase == MeetingPhase.SCHEDULED and row.scheduled_start is not None),
        key=lambda row: row.scheduled_start,
    )
    recent = sorted(
        (row for row in rows if row.phase not in {MeetingPhase.LIVE, MeetingPhase.SCHEDULED}),
        key=lambda row: row.updated_at or row.created_at,
        reverse=True,
    )[:10]
    selected = [*live, *upcoming, *recent]
    details = {row.id: row for row in await meetings.describe_for_actor(selected, actor, user)}
    return HomeOverview(
        live=[details[row.id] for row in live],
        upcoming=[details[row.id] for row in upcoming],
        recent=[details[row.id] for row in recent],
        due_tasks=await tasks.list_for_user(
            user,
            "assigned",
            "pending",
            due_before=utc_now() + timedelta(days=7),
            limit=5,
        ),
    )
