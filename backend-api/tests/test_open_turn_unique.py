import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.models.turn import RecordingTurnModel
from tests.conftest import MakeMeeting, RegisterUser


@pytest.mark.asyncio
async def test_a_second_open_turn_in_the_same_meeting_is_rejected(
    db_session: AsyncSession, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    owner = await register_user("turn-owner@example.com")
    meeting = await make_meeting(owner.id, status="recording")
    db_session.add(RecordingTurnModel(meeting_id=meeting.id, recorder_user_id=owner.id))
    await db_session.flush()

    db_session.add(RecordingTurnModel(meeting_id=meeting.id, recorder_user_id=owner.id))
    with pytest.raises(IntegrityError):
        await db_session.flush()


@pytest.mark.asyncio
async def test_closed_turns_do_not_block_a_new_open_turn(
    db_session: AsyncSession, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    owner = await register_user("turn-owner2@example.com")
    meeting = await make_meeting(owner.id, status="recording")
    db_session.add(
        RecordingTurnModel(
            meeting_id=meeting.id, recorder_user_id=owner.id, ended_at=utc_now(), ended_reason="stopped"
        )
    )
    db_session.add(RecordingTurnModel(meeting_id=meeting.id, recorder_user_id=owner.id))

    await db_session.flush()
