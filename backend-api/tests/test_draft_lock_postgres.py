"""PostgreSQL concurrency regression for draft inserts during official processing."""

import asyncio
import uuid

import pytest
from sqlalchemy import insert, select

from app.models.live import DraftSegmentModel
from app.models.meeting import MeetingModel
from tests.conftest import TEST_DATABASE_URL


@pytest.mark.asyncio
@pytest.mark.skipif(not TEST_DATABASE_URL, reason="requires an isolated PostgreSQL test database")
async def test_draft_insert_does_not_wait_for_processing_meeting_lock(
    test_engine, db_session, register_user, make_meeting,
) -> None:
    owner = await register_user("lock-regression@example.com")
    meeting = await make_meeting(owner.id)
    await db_session.commit()
    async with test_engine.connect() as holder, test_engine.connect() as writer:
        transaction = await holder.begin()
        write_transaction = await writer.begin()
        try:
            await holder.execute(
                select(MeetingModel.id).where(MeetingModel.id == meeting.id).with_for_update(key_share=True)
            )
            await asyncio.wait_for(
                writer.execute(insert(DraftSegmentModel).values(
                    id=uuid.uuid4(), meeting_id=meeting.id, sequence_order=1,
                    start_time=0.0, end_time=1.0, content="bản nháp",
                )), timeout=2,
            )
        finally:
            await write_transaction.rollback()
            await transaction.rollback()
