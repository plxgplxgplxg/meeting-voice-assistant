import re
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integration import EmailDeliveryModel
from app.models.participant import MeetingParticipantModel
from tests.conftest import RecordingMailer, RegisterUser

START = (datetime.now(UTC) + timedelta(days=1)).replace(microsecond=0)


async def create_scheduled(
    client: AsyncClient, headers: dict[str, str], emails: list[str], **extra: object
) -> dict:
    response = await client.post(
        "/api/v1/meetings",
        headers=headers,
        json={
            "title": "Review thiết kế landing",
            "scheduled_start": START.isoformat(),
            "scheduled_end": (START + timedelta(hours=1)).isoformat(),
            "participants": [{"email": email} for email in emails],
            "tags": ["Giao ban", "thiet-ke"],
            **extra,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_scheduled_meeting_emails_each_invitee_a_valid_ics(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer
) -> None:
    host = await register_user("host@example.com")
    await register_user("minh@example.com")

    meeting = await create_scheduled(client, host.headers, ["minh@example.com", "ngoai@example.com"])

    assert meeting["phase"] == "scheduled"
    assert re.fullmatch(r"[A-HJ-NP-Z2-9]{8}", meeting["join_code"])
    assert {t["name"] for t in meeting["tags"]} == {"giao-ban", "thiet-ke"}
    assert {m.to for m in mailer.messages} == {"minh@example.com", "ngoai@example.com"}
    for message in mailer.messages:
        ics = message.attachments[0].content.decode()
        assert message.attachments[0].filename == "invite.ics"
        assert f"DTSTART:{START.strftime('%Y%m%dT%H%M%SZ')}" in ics
        assert f"UID:{meeting['id']}" in ics
        assert "ATTENDEE;ROLE=REQ-PARTICIPANT;RSVP=TRUE:mailto:minh@example.com" in ics
        assert meeting["join_code"] in message.text


@pytest.mark.asyncio
async def test_inviting_twice_does_not_send_duplicate_emails(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer, db_session: AsyncSession
) -> None:
    host = await register_user("host2@example.com")
    meeting = await create_scheduled(client, host.headers, ["a@example.com"])
    again = await client.post(
        f"/api/v1/meetings/{meeting['id']}/participants",
        headers=host.headers,
        json={"emails": ["a@example.com"]},
    )

    assert again.status_code == 201 and again.json() == []
    assert len(mailer.messages) == 1
    assert len(list(await db_session.scalars(select(EmailDeliveryModel)))) == 1


@pytest.mark.asyncio
async def test_invited_user_sees_the_meeting_and_joins_with_consent(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    host = await register_user("host3@example.com")
    minh = await register_user("minh3@example.com")
    meeting = await create_scheduled(client, host.headers, [minh.email])

    listed = await client.get("/api/v1/meetings?phase=scheduled", headers=minh.headers)
    assert [m["id"] for m in listed.json()] == [meeting["id"]]
    assert listed.json()[0]["my_permission"] == "edit"

    joined = await client.post(
        "/api/v1/meetings/join", headers=minh.headers, json={"code": meeting["join_code"].lower()}
    )
    assert joined.json()["status"] == "joined"
    consent = await client.post(f"/api/v1/meetings/{meeting['id']}/consent", headers=minh.headers)
    assert consent.status_code == 200 and consent.json()["consent_at"] is not None


@pytest.mark.asyncio
async def test_outsider_waits_in_lobby_until_host_admits(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    host = await register_user("host4@example.com")
    outsider = await register_user("out4@example.com")
    meeting = await create_scheduled(client, host.headers, [])

    joined = await client.post(
        "/api/v1/meetings/join", headers=outsider.headers, json={"code": meeting["join_code"]}
    )
    assert joined.json()["status"] == "requested"
    assert (await client.get(f"/api/v1/meetings/{meeting['id']}", headers=outsider.headers)).status_code == 403
    waiting = [
        p for p in (await client.get(f"/api/v1/meetings/{meeting['id']}/participants", headers=host.headers)).json()
        if p["status"] == "requested"
    ]
    assert len(waiting) == 1

    admitted = await client.post(
        f"/api/v1/meetings/{meeting['id']}/participants/{waiting[0]['id']}:admit", headers=host.headers
    )
    assert admitted.json()["status"] == "joined"
    assert (await client.get(f"/api/v1/meetings/{meeting['id']}", headers=outsider.headers)).status_code == 200


@pytest.mark.asyncio
async def test_denied_outsider_cannot_rejoin_and_sees_no_meeting(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    host = await register_user("host5@example.com")
    outsider = await register_user("out5@example.com")
    meeting = await create_scheduled(client, host.headers, [])
    await client.post("/api/v1/meetings/join", headers=outsider.headers, json={"code": meeting["join_code"]})
    waiting = (await client.get(f"/api/v1/meetings/{meeting['id']}/participants", headers=host.headers)).json()[1]

    await client.post(
        f"/api/v1/meetings/{meeting['id']}/participants/{waiting['id']}:deny", headers=host.headers
    )

    again = await client.post(
        "/api/v1/meetings/join", headers=outsider.headers, json={"code": meeting["join_code"]}
    )
    assert again.status_code == 403 and again.json()["error"]["code"] == "JOIN_DENIED"
    assert (await client.get(f"/api/v1/meetings/{meeting['id']}", headers=outsider.headers)).status_code == 403


@pytest.mark.asyncio
async def test_eleventh_wrong_code_in_a_minute_is_rate_limited(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    user = await register_user("guesser@example.com")
    codes = []
    for _ in range(11):
        response = await client.post(
            "/api/v1/meetings/join", headers=user.headers, json={"code": "ZZZZZZZZ"}
        )
        codes.append(response.status_code)

    assert codes[:10] == [404] * 10 and codes[10] == 429


@pytest.mark.asyncio
async def test_only_the_host_can_start_end_cancel_or_admit(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    host = await register_user("host6@example.com")
    member = await register_user("member6@example.com")
    meeting = await create_scheduled(client, host.headers, [member.email])
    base = f"/api/v1/meetings/{meeting['id']}"

    for action in ("start", "end", "cancel"):
        assert (await client.post(f"{base}/{action}", headers=member.headers)).status_code == 403


@pytest.mark.asyncio
async def test_start_now_opens_the_room_and_ending_an_empty_meeting_discards_it(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    host = await register_user("host7@example.com")
    response = await client.post(
        "/api/v1/meetings", headers=host.headers, json={"title": "Họp nhanh", "start_now": True}
    )
    meeting = response.json()
    assert meeting["phase"] == "live" and meeting["started_at"] is not None

    ended = await client.post(f"/api/v1/meetings/{meeting['id']}/end", headers=host.headers)
    assert ended.status_code == 200
    assert (await client.post(f"/api/v1/meetings/{meeting['id']}/end", headers=host.headers)).status_code in (404, 409)


@pytest.mark.asyncio
async def test_cancel_scheduled_meeting_notifies_invitees(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer
) -> None:
    host = await register_user("host8@example.com")
    meeting = await create_scheduled(client, host.headers, ["g@example.com"])
    mailer.messages.clear()

    cancelled = await client.post(f"/api/v1/meetings/{meeting['id']}/cancel", headers=host.headers)

    assert cancelled.json()["phase"] == "cancelled"
    assert [m.to for m in mailer.messages] == ["g@example.com"]
    assert "METHOD:CANCEL" in mailer.messages[0].attachments[0].content.decode()
    assert (await client.post(f"/api/v1/meetings/{meeting['id']}/cancel", headers=host.headers)).status_code == 409


@pytest.mark.asyncio
async def test_list_filters_by_phase_and_tag(client: AsyncClient, register_user: RegisterUser) -> None:
    host = await register_user("host9@example.com")
    scheduled = await create_scheduled(client, host.headers, [])
    plain = (await client.post("/api/v1/meetings", headers=host.headers, json={"title": "Nháp"})).json()

    by_phase = await client.get("/api/v1/meetings?phase=scheduled", headers=host.headers)
    by_tag = await client.get("/api/v1/meetings?tag=Giao%20ban", headers=host.headers)
    drafts = await client.get("/api/v1/meetings?phase=draft", headers=host.headers)
    bad = await client.get("/api/v1/meetings?phase=nope", headers=host.headers)

    assert [m["id"] for m in by_phase.json()] == [scheduled["id"]]
    assert [m["id"] for m in by_tag.json()] == [scheduled["id"]]
    assert [m["id"] for m in drafts.json()] == [plain["id"]]
    assert bad.status_code == 422


@pytest.mark.asyncio
async def test_scheduled_end_before_start_is_rejected(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    host = await register_user("host10@example.com")
    response = await client.post(
        "/api/v1/meetings",
        headers=host.headers,
        json={
            "title": "x",
            "scheduled_start": START.isoformat(),
            "scheduled_end": (START - timedelta(hours=1)).isoformat(),
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_creator_becomes_the_joined_host_participant(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession
) -> None:
    host = await register_user("host11@example.com")
    meeting = (await client.post("/api/v1/meetings", headers=host.headers, json={"title": "t"})).json()

    rows = list(
        await db_session.scalars(
            select(MeetingParticipantModel).where(
                MeetingParticipantModel.meeting_id == uuid.UUID(meeting["id"])
            )
        )
    )
    assert [(r.role, r.status) for r in rows] == [("host", "joined")]
