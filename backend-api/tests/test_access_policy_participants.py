import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.actor import Actor
from app.domain.enums import Permission
from app.models.participant import MeetingParticipantModel
from app.models.project import ProjectMeetingModel, ProjectMemberModel, ProjectModel
from app.services.access_policy import MeetingAccessPolicy
from tests.conftest import MakeMeeting, RegisterUser


async def add_participant(
    session: AsyncSession, meeting_id: uuid.UUID, user_id: uuid.UUID, role: str, status: str
) -> None:
    session.add(
        MeetingParticipantModel(
            meeting_id=meeting_id, user_id=user_id, email=f"{user_id}@x.test", role=role, status=status
        )
    )
    await session.flush()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("role", "status", "expected"),
    [
        ("host", "joined", Permission.MANAGE),
        ("host", "invited", Permission.MANAGE),
        ("member", "invited", Permission.EDIT),
        ("member", "joined", Permission.EDIT),
        ("viewer", "joined", Permission.VIEW),
        ("member", "requested", None),
        ("member", "left", None),
        ("member", "declined", None),
        ("viewer", "requested", None),
    ],
)
async def test_participant_role_and_status_decide_the_grant(
    db_session: AsyncSession,
    register_user: RegisterUser,
    make_meeting: MakeMeeting,
    role: str,
    status: str,
    expected: Permission | None,
) -> None:
    owner = await register_user(f"owner-{role}-{status}@example.com")
    guest = await register_user(f"guest-{role}-{status}@example.com")
    meeting = await make_meeting(owner.id)
    await add_participant(db_session, meeting.id, guest.id, role, status)

    granted = await MeetingAccessPolicy(db_session).granted_permission(
        Actor(user_id=guest.id), meeting
    )

    assert granted == expected


@pytest.mark.asyncio
async def test_highest_of_project_and_participant_grants_wins(
    db_session: AsyncSession, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    owner = await register_user("p-owner@example.com")
    guest = await register_user("p-guest@example.com")
    meeting = await make_meeting(owner.id)
    project = ProjectModel(name="Website", owner_id=owner.id)
    db_session.add(project)
    await db_session.flush()
    db_session.add_all(
        [
            ProjectMemberModel(project_id=project.id, user_id=guest.id, role="viewer"),
            ProjectMeetingModel(project_id=project.id, meeting_id=meeting.id, added_by=owner.id),
        ]
    )
    await add_participant(db_session, meeting.id, guest.id, "member", "joined")

    granted = await MeetingAccessPolicy(db_session).granted_permission(
        Actor(user_id=guest.id), meeting
    )

    assert granted == Permission.EDIT


@pytest.mark.asyncio
async def test_visible_clause_includes_invited_and_joined_but_not_requested(
    db_session: AsyncSession, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    from sqlalchemy import select

    from app.models.meeting import MeetingModel

    owner = await register_user("v-owner@example.com")
    guest = await register_user("v-guest@example.com")
    invited = await make_meeting(owner.id, title="invited")
    requested = await make_meeting(owner.id, title="requested")
    await add_participant(db_session, invited.id, guest.id, "member", "invited")
    await add_participant(db_session, requested.id, guest.id, "member", "requested")

    clause = MeetingAccessPolicy(db_session).visible_meetings_clause(guest.id)
    titles = set(await db_session.scalars(select(MeetingModel.title).where(clause)))

    assert titles == {"invited"}
