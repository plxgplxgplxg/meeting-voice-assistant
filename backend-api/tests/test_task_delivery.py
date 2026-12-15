import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.integration import ExternalTaskLinkModel
from app.models.outbox import OutboxEventModel
from app.services.delivery.calendar_clients import GoogleCalendarClient, build_google_event_body
from app.services.delivery.delivery_runner import DeliveryRunner
from app.services.delivery.factory import build_delivery_providers
from app.services.delivery.ports import CalendarEventSpec, TaskDelivery, is_date_only
from app.services.integrations.google_calendar_connect import (
    FAKE_CODE,
    GoogleCalendarConnector,
    sign_state,
    verify_state,
)
from app.services.integrations.token_crypto import TokenCipher, TokenDecryptionError
from app.services.processing.outbox import OutboxService
from tests.conftest import RecordingMailer, RegisterUser

DUE = "2026-12-20T10:00:00+00:00"  # 17:00 local: date-only convention


@pytest.fixture(autouse=True)
def fake_calendar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "calendar"
    monkeypatch.setattr(settings, "calendar_provider", "fake")
    monkeypatch.setattr(settings, "fake_calendar_dir", str(directory))
    monkeypatch.setattr(settings, "fake_calendar_fail", False)
    return directory


def events(directory: Path) -> list[dict]:
    return [json.loads(p.read_text("utf-8")) for p in sorted(directory.glob("*.json"))]


async def drain_deliveries(db: AsyncSession, mailer: RecordingMailer) -> int:
    """Run every pending delivery the way the worker would, including scheduled retries."""
    runs = 0
    for _ in range(10):
        links = list(
            await db.scalars(
                select(ExternalTaskLinkModel).where(ExternalTaskLinkModel.status == "pending")
            )
        )
        if not links:
            return runs
        for link in links:
            runner = DeliveryRunner(
                db, build_delivery_providers(db, mailer), OutboxService(db)
            )
            await runner.run(link.id)
            runs += 1
    return runs


async def setup_meeting(client: AsyncClient, register_user: RegisterUser, db: AsyncSession, count: int = 2):
    host = await register_user("host-td@example.com")
    people = [await register_user(f"p{i}-td@example.com") for i in range(count)]
    created = await client.post(
        "/api/v1/meetings",
        headers=host.headers,
        json={"title": "Giao ban", "start_now": True, "participants": [{"email": p.email} for p in people]},
    )
    assert created.status_code == 201, created.text
    return host, people, created.json()["id"]


async def add_item(client, host, meeting_id, assignee, text="Gửi thiết kế", due=DUE) -> dict:
    response = await client.post(
        f"/api/v1/meetings/{meeting_id}/action-items",
        headers=host.headers,
        json={"description": text, "assignee_user_id": str(assignee.id) if assignee else None, "due_date": due},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def connect_calendar(client: AsyncClient, user, db: AsyncSession) -> None:
    started = await client.post("/api/v1/integrations/google-calendar", headers=user.headers)
    url = started.json()["auth_url"]
    callback = await client.get(url.replace("http://localhost:8000", ""), follow_redirects=False)
    assert callback.status_code == 303 and "connected=google_calendar" in callback.headers["location"]


async def send(client, host, meeting_id, ids, gcal=True) -> dict:
    response = await client.post(
        f"/api/v1/meetings/{meeting_id}/action-items:send",
        headers=host.headers,
        json={"item_ids": ids, "channels": {"email": True, "gcal": gcal}},
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.asyncio
async def test_four_approved_tasks_produce_four_emails_and_four_calendar_events(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession,
    mailer: RecordingMailer, fake_calendar: Path,
) -> None:
    host, people, meeting_id = await setup_meeting(client, register_user, db_session)
    await connect_calendar(client, host, db_session)
    items = [await add_item(client, host, meeting_id, people[i % 2], f"Việc {i}") for i in range(4)]

    body = await send(client, host, meeting_id, [i["id"] for i in items])
    await drain_deliveries(db_session, mailer)

    assert len(body["sent"]) == 4 and body["skipped"] == []
    task_mails = [m for m in mailer.messages if m.kind == "task"]
    assert len(task_mails) == 4
    found = events(fake_calendar)
    assert len(found) == 4
    assert all(e["extendedProperties"]["private"]["action_item_id"] for e in found)
    assert {e["attendees"][0]["email"] for e in found} == {p.email for p in people}
    assert all("date" in e["start"] for e in found)
    listing = await client.get(f"/api/v1/meetings/{meeting_id}/action-items", headers=host.headers)
    assert {link["status"] for item in listing.json() for link in item["links"]} == {"sent"}


@pytest.mark.asyncio
async def test_running_a_delivery_twice_sends_one_email_and_one_event(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession,
    mailer: RecordingMailer, fake_calendar: Path,
) -> None:
    host, people, meeting_id = await setup_meeting(client, register_user, db_session, 1)
    await connect_calendar(client, host, db_session)
    item = await add_item(client, host, meeting_id, people[0])
    await send(client, host, meeting_id, [item["id"]])
    await drain_deliveries(db_session, mailer)

    for link in await db_session.scalars(select(ExternalTaskLinkModel)):
        await DeliveryRunner(db_session, build_delivery_providers(db_session, mailer), OutboxService(db_session)).run(link.id)

    assert len([m for m in mailer.messages if m.kind == "task"]) == 1
    assert len(events(fake_calendar)) == 1


@pytest.mark.asyncio
async def test_editing_the_deadline_patches_the_event_and_emails_the_update(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession,
    mailer: RecordingMailer, fake_calendar: Path,
) -> None:
    host, people, meeting_id = await setup_meeting(client, register_user, db_session, 1)
    await connect_calendar(client, host, db_session)
    item = await add_item(client, host, meeting_id, people[0])
    await send(client, host, meeting_id, [item["id"]])
    await drain_deliveries(db_session, mailer)

    edited = await client.patch(
        f"/api/v1/action-items/{item['id']}", headers=host.headers, json={"due_date": "2026-12-24T03:00:00+00:00"}
    )
    await drain_deliveries(db_session, mailer)

    assert edited.status_code == 200
    (event,) = events(fake_calendar)
    assert event["sequence"] == 1 and event["start"]["dateTime"].startswith("2026-12-24T03:00")
    subjects = [m.subject for m in mailer.messages if m.kind == "task"]
    assert len(subjects) == 2 and subjects[1].startswith("[Cập nhật việc]")


@pytest.mark.asyncio
async def test_changing_the_assignee_moves_the_attendee_and_tells_both_people(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession,
    mailer: RecordingMailer, fake_calendar: Path,
) -> None:
    host, people, meeting_id = await setup_meeting(client, register_user, db_session, 2)
    await connect_calendar(client, host, db_session)
    item = await add_item(client, host, meeting_id, people[0])
    await send(client, host, meeting_id, [item["id"]])
    await drain_deliveries(db_session, mailer)

    await client.patch(
        f"/api/v1/action-items/{item['id']}", headers=host.headers, json={"assignee_user_id": str(people[1].id)}
    )
    await drain_deliveries(db_session, mailer)

    (event,) = events(fake_calendar)
    assert [a["email"] for a in event["attendees"]] == [people[1].email]
    by_recipient = {(m.to, m.subject.split("]")[0]) for m in mailer.messages if m.kind == "task"}
    assert (people[0].email, "[Thu hồi việc") in by_recipient
    assert (people[1].email, "[Việc mới") in by_recipient


@pytest.mark.asyncio
async def test_dismissing_a_delivered_task_cancels_the_event_and_emails_a_withdrawal(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession,
    mailer: RecordingMailer, fake_calendar: Path,
) -> None:
    host, people, meeting_id = await setup_meeting(client, register_user, db_session, 1)
    await connect_calendar(client, host, db_session)
    item = await add_item(client, host, meeting_id, people[0])
    await send(client, host, meeting_id, [item["id"]])
    await drain_deliveries(db_session, mailer)

    await client.patch(f"/api/v1/action-items/{item['id']}", headers=host.headers, json={"review_state": "dismissed"})
    await drain_deliveries(db_session, mailer)

    assert events(fake_calendar)[0]["status"] == "cancelled"
    assert mailer.messages[-1].subject.startswith("[Thu hồi việc]")
    statuses = {link.status for link in await db_session.scalars(select(ExternalTaskLinkModel))}
    assert statuses == {"cancelled"}


@pytest.mark.asyncio
async def test_failures_retry_with_backoff_then_fail_and_a_manual_retry_recovers(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession,
    mailer: RecordingMailer, fake_calendar: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    host, people, meeting_id = await setup_meeting(client, register_user, db_session, 1)
    await connect_calendar(client, host, db_session)
    item = await add_item(client, host, meeting_id, people[0])
    monkeypatch.setattr(settings, "fake_calendar_fail", True)
    await send(client, host, meeting_id, [item["id"]])

    await drain_deliveries(db_session, mailer)

    link = await db_session.scalar(select(ExternalTaskLinkModel).where(ExternalTaskLinkModel.provider == "gcal"))
    assert link.status == "failed" and link.attempts == 3 and "fail" in (link.last_error or "")
    delays = sorted(
        (e.available_at - e.created_at).total_seconds()
        for e in await db_session.scalars(select(OutboxEventModel).where(OutboxEventModel.task_name == "deliver_task"))
        if e.available_at is not None
    )
    assert [round(d, -1) for d in delays] == [30, 120]
    assert len([m for m in mailer.messages if m.kind == "task"]) == 1

    monkeypatch.setattr(settings, "fake_calendar_fail", False)
    retried = await client.post(
        f"/api/v1/action-items/{item['id']}/links/{link.id}:retry", headers=host.headers
    )
    await drain_deliveries(db_session, mailer)

    assert retried.status_code == 200
    await db_session.refresh(link)
    assert link.status == "sent" and len(events(fake_calendar)) == 1


@pytest.mark.asyncio
async def test_items_without_assignee_dismissed_or_uncalendared_are_skipped_with_reasons(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession, mailer: RecordingMailer
) -> None:
    host, people, meeting_id = await setup_meeting(client, register_user, db_session, 1)
    no_owner = await add_item(client, host, meeting_id, None, "Không người")
    dismissed = await add_item(client, host, meeting_id, people[0], "Đã bỏ")
    await client.patch(f"/api/v1/action-items/{dismissed['id']}", headers=host.headers, json={"review_state": "dismissed"})
    fine = await add_item(client, host, meeting_id, people[0], "Ổn")

    body = await send(client, host, meeting_id, [no_owner["id"], dismissed["id"], fine["id"]], gcal=True)

    reasons = {s["id"]: s["reason"] for s in body["skipped"]}
    assert reasons[no_owner["id"]] == "no_assignee"
    assert reasons[dismissed["id"]] == "dismissed"
    assert reasons[fine["id"]] == "gcal_not_connected"
    assert body["sent"] == [fine["id"]]


@pytest.mark.asyncio
async def test_only_the_host_can_send_tasks(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession
) -> None:
    host, people, meeting_id = await setup_meeting(client, register_user, db_session, 1)
    item = await add_item(client, host, meeting_id, people[0])

    response = await client.post(
        f"/api/v1/meetings/{meeting_id}/action-items:send",
        headers=people[0].headers,
        json={"item_ids": [item["id"]]},
    )

    assert response.status_code == 403


def test_state_is_signed_expires_and_rejects_tampering() -> None:
    user_id = uuid.uuid4()
    state = sign_state(user_id, now=1000.0)

    assert verify_state(state, now=1100.0) == user_id
    from app.core.errors import ValidationFailedError

    with pytest.raises(ValidationFailedError) as expired:
        verify_state(state, now=1000.0 + 601)
    assert expired.value.code == "OAUTH_STATE_EXPIRED"
    payload, signature = state.split(".")
    for forged in (f"{payload}.{signature[::-1]}", f"x{payload}.{signature}", "garbage", ""):
        with pytest.raises(ValidationFailedError):
            verify_state(forged, now=1100.0)


def test_tokens_round_trip_and_a_wrong_key_cannot_read_them() -> None:
    cipher = TokenCipher("one secret")
    token = cipher.encrypt("ya29.access")

    assert token != "ya29.access" and cipher.decrypt(token) == "ya29.access"
    with pytest.raises(TokenDecryptionError):
        TokenCipher("another secret").decrypt(token)


@pytest.mark.asyncio
async def test_connect_stores_encrypted_tokens_and_disconnect_removes_them(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession
) -> None:
    user = await register_user("conn@example.com")
    assert (await client.get("/api/v1/integrations", headers=user.headers)).json()["google_calendar"]["connected"] is False

    await connect_calendar(client, user, db_session)

    connector = GoogleCalendarConnector(db_session)
    account = await connector.get(user.id)
    assert account is not None and "fake-access" not in (account.access_token_enc or "")
    assert await connector.access_token(user.id) == "fake-access"
    status = (await client.get("/api/v1/integrations", headers=user.headers)).json()
    assert status["google_calendar"]["connected"] is True
    assert (await client.delete("/api/v1/integrations/google-calendar", headers=user.headers)).status_code == 204
    assert await connector.get(user.id) is None


@pytest.mark.asyncio
async def test_callback_with_a_forged_state_does_not_connect_anything(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    response = await client.get(
        "/api/v1/integrations/google-calendar/callback",
        params={"code": FAKE_CODE, "state": "forged.state"},
        follow_redirects=False,
    )

    assert response.status_code == 303 and "error=OAUTH_STATE_INVALID" in response.headers["location"]


def test_date_only_deadlines_become_all_day_events_and_timed_ones_last_thirty_minutes() -> None:
    item = uuid.uuid4()
    date_only = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
    timed = datetime(2026, 12, 20, 7, 30, tzinfo=UTC)
    base = {"item_id": item, "title": "t", "description": "d", "attendee_email": "a@x.com"}

    all_day = build_google_event_body(CalendarEventSpec(start=date_only, all_day=is_date_only(date_only), **base))
    slot = build_google_event_body(CalendarEventSpec(start=timed, all_day=is_date_only(timed), **base))

    assert all_day["start"] == {"date": "2026-12-20"} and all_day["end"] == {"date": "2026-12-21"}
    assert slot["end"]["dateTime"] == "2026-12-20T08:00:00+00:00"
    assert slot["extendedProperties"]["private"]["action_item_id"] == str(item)
    assert slot["attendees"] == [{"email": "a@x.com"}]


@pytest.mark.asyncio
async def test_google_client_sends_updates_to_all_and_tolerates_missing_events_on_delete() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.method == "DELETE":
            return httpx.Response(410)
        return httpx.Response(200, json={"id": "evt1"})

    async def token() -> str:
        return "tok"

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    client = GoogleCalendarClient(token, http)
    spec = CalendarEventSpec(uuid.uuid4(), "t", "d", "a@x.com", datetime(2026, 12, 20, 3, tzinfo=UTC), False)

    event_id = await client.insert_event(spec)
    await client.patch_event(event_id, spec)
    await client.delete_event(event_id)

    assert [c.method for c in calls] == ["POST", "PATCH", "DELETE"]
    assert all(c.url.params["sendUpdates"] == "all" for c in calls)
    assert all(c.headers["Authorization"] == "Bearer tok" for c in calls)
    assert calls[1].url.path.endswith("/events/evt1")


def test_payload_hash_changes_only_with_what_the_assignee_sees() -> None:
    base = dict(
        item_id=uuid.uuid4(), meeting_id=uuid.uuid4(), meeting_title="M", meeting_url="u", description="d",
        assignee_email="A@x.com", assignee_name="A", organizer_email="o@x.com", organizer_name="O",
        due_date=None,
    )
    first = TaskDelivery(**base)

    assert first.payload_hash == TaskDelivery(**{**base, "assignee_email": "a@x.com", "organizer_name": "Z"}).payload_hash
    assert first.payload_hash != TaskDelivery(**{**base, "description": "e"}).payload_hash
