import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.outbox import OutboxEventModel
from app.models.summary import SummaryModel
from app.services.email_ledger import EmailLedger
from app.services.processing.outbox import OutboxService
from app.services.recap_service import RecapService
from tests.conftest import RecordingMailer, RegisterUser
from tests.test_task_delivery import add_item, setup_meeting


async def finished_meeting(client, register_user, db_session):
    host, people, meeting_id = await setup_meeting(client, register_user, db_session, 2)
    first = await add_item(client, host, meeting_id, people[0], "Việc của Một")
    second = await add_item(client, host, meeting_id, people[1], "Việc của Hai")
    import uuid

    db_session.add(
        SummaryModel(
            meeting_id=uuid.UUID(meeting_id),
            executive_summary="Đã chốt phạm vi.",
            key_points=[],
            decisions=[{"text": "Dùng xanh đậm", "segment_order": 1}],
        )
    )
    await db_session.flush()
    return host, people, uuid.UUID(meeting_id), (first, second)


def service(db: AsyncSession, mailer: RecordingMailer) -> RecapService:
    return RecapService(db, EmailLedger(db, mailer), OutboxService(db))


@pytest.mark.asyncio
async def test_each_recipient_sees_only_their_own_tasks_and_the_shared_summary(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession, mailer: RecordingMailer
) -> None:
    host, people, meeting_id, _ = await finished_meeting(client, register_user, db_session)

    sent = await service(db_session, mailer).send(meeting_id, 0)

    bodies = {m.to: m.text for m in mailer.messages}
    assert sent == 3 and set(bodies) == {host.email, people[0].email, people[1].email}
    assert "Việc của Một" in bodies[people[0].email] and "Việc của Hai" not in bodies[people[0].email]
    assert "Việc của Hai" in bodies[people[1].email] and "Việc của Một" not in bodies[people[1].email]
    assert "Việc của" not in bodies[host.email]
    assert all("Đã chốt phạm vi." in b and "Dùng xanh đậm" in b for b in bodies.values())


@pytest.mark.asyncio
async def test_a_recap_is_sent_once_per_revision_unless_forced(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession, mailer: RecordingMailer
) -> None:
    _, _, meeting_id, _ = await finished_meeting(client, register_user, db_session)
    recap = service(db_session, mailer)

    first = await recap.send(meeting_id, 0)
    again = await recap.send(meeting_id, 0)
    forced = await recap.send(meeting_id, 0, force=True)

    assert (first, again, forced) == (3, 0, 3)


@pytest.mark.asyncio
async def test_a_job_for_an_outdated_revision_sends_nothing(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession, mailer: RecordingMailer
) -> None:
    _, _, meeting_id, _ = await finished_meeting(client, register_user, db_session)

    assert await service(db_session, mailer).send(meeting_id, 7) == 0
    assert mailer.messages == []


@pytest.mark.asyncio
async def test_manual_resend_endpoint_queues_an_immediate_job_for_the_host_only(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession
) -> None:
    host, people, meeting_id, _ = await finished_meeting(client, register_user, db_session)

    denied = await client.post(f"/api/v1/meetings/{meeting_id}/recap:send", headers=people[0].headers)
    queued = await client.post(f"/api/v1/meetings/{meeting_id}/recap:send", headers=host.headers)

    assert denied.status_code == 403 and queued.status_code == 202
    jobs = list(await db_session.scalars(select(OutboxEventModel).where(OutboxEventModel.task_name == "send_recap")))
    assert [j.payload["args"][2] for j in jobs] == [True]


@pytest.mark.asyncio
async def test_meeting_becoming_ready_queues_the_recap_after_the_configured_delay(
    db_session, make_meeting, register_user, fake_ai, fake_probe, fake_indexer, storage, monkeypatch
) -> None:
    from tests.test_processing import SEGMENTS, SUMMARY, drain, make_pipeline, uploaded_meeting

    monkeypatch.setattr(settings, "recap_delay_seconds", 90)
    owner = await register_user("owner-rc@example.com")
    meeting, _, _ = await uploaded_meeting(db_session, make_meeting, owner.id)
    fake_ai.segments, fake_ai.summary = SEGMENTS, SUMMARY
    pipe = make_pipeline(db_session, fake_ai, fake_probe, fake_indexer, storage)

    await drain(pipe, db_session)

    job = await db_session.scalar(select(OutboxEventModel).where(OutboxEventModel.task_name == "send_recap"))
    assert job is not None and job.payload["args"] == [str(meeting.id), meeting.transcript_revision]
    assert 80 <= (job.available_at - job.created_at).total_seconds() <= 100
