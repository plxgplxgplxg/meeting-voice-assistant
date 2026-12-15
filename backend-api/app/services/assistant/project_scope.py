"""Project access and visibility for assistant conversations."""

import uuid
from hashlib import sha256

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PermissionDeniedError
from app.models.meeting import MeetingModel
from app.models.project import ProjectMeetingModel, ProjectMemberModel, ProjectModel
from app.services.access_policy import MeetingAccessPolicy


def visible_project(user_id: uuid.UUID) -> ColumnElement[bool]:
    """Return the condition for a project the user can currently access.

    Args:
        user_id: User whose membership authorizes project access.

    Returns:
        SQL predicate on the project table.
    """
    membership = select(ProjectMemberModel.id).where(
        ProjectMemberModel.project_id == ProjectModel.id, ProjectMemberModel.user_id == user_id
    )
    return ProjectModel.deleted_at.is_(None) & membership.exists()


async def get_visible_project(
    session: AsyncSession, user_id: uuid.UUID, project_id: uuid.UUID
) -> ProjectModel | None:
    """Find a live project belonging to the caller.

    Args:
        session: Active database session.
        user_id: Caller.
        project_id: Requested project.

    Returns:
        The project, if it is visible.
    """
    statement = select(ProjectModel).where(ProjectModel.id == project_id, visible_project(user_id))
    return await session.scalar(statement)


async def require_project(session: AsyncSession, user_id: uuid.UUID, project_id: uuid.UUID) -> ProjectModel:
    """Resolve a live project through the user's current membership.

    Args:
        session: Active database session.
        user_id: Caller.
        project_id: Project fixed to the conversation.

    Returns:
        The accessible project.

    Raises:
        PermissionDeniedError: The project is unavailable to the caller.
    """
    project = await get_visible_project(session, user_id, project_id)
    if project is None:
        raise PermissionDeniedError(
            "This project is no longer accessible.", code="ASSISTANT_PROJECT_UNAVAILABLE"
        )
    return project


async def project_scope_stamp(
    session: AsyncSession, policy: MeetingAccessPolicy, user_id: uuid.UUID, project_id: uuid.UUID
) -> str:
    """Fingerprint the accessible recordings and their transcript revisions for history and agent memory.

    Args:
        session: Active database session.
        policy: Meeting permission policy.
        user_id: Caller.
        project_id: Project already authorized for the caller.

    Returns:
        A stable digest that changes when accessible recordings or their revisions change.
    """
    statement = (
        select(MeetingModel.id, MeetingModel.transcript_revision)
        .join(ProjectMeetingModel, ProjectMeetingModel.meeting_id == MeetingModel.id)
        .where(
            ProjectMeetingModel.project_id == project_id,
            MeetingModel.is_deleted.is_(False),
            policy.visible_meetings_clause(user_id),
        )
        .order_by(MeetingModel.id)
    )
    rows = await session.execute(statement)
    return sha256(
        "|".join(f"{meeting_id}:{revision}" for meeting_id, revision in rows).encode()
    ).hexdigest()


async def meeting_set_stamp(
    session: AsyncSession,
    policy: MeetingAccessPolicy,
    user_id: uuid.UUID,
    meeting_ids: list[str],
) -> str:
    """Fingerprint current revision and access for each selected meeting."""
    selected = {uuid.UUID(mid) for mid in meeting_ids}
    rows = (
        await session.execute(
            select(MeetingModel.id, MeetingModel.transcript_revision).where(
                MeetingModel.id.in_(selected),
                MeetingModel.is_deleted.is_(False),
                policy.visible_meetings_clause(user_id),
            )
        )
    ).all()
    if {row.id for row in rows} != selected:
        raise PermissionDeniedError(
            "A selected meeting is unavailable.", code="ASSISTANT_MEETING_SET_UNAVAILABLE"
        )
    return sha256(
        "|".join(sorted(f"{row.id}:{row.transcript_revision}" for row in rows)).encode()
    ).hexdigest()
