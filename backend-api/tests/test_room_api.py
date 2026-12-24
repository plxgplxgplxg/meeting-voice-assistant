import asyncio
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.participant import MeetingParticipantModel
from app.models.room import MeetingRoomEventModel
from app.services.room.room_events import RoomEvents
from tests.conftest import RegisterUser


async def live_meeting(
    client: AsyncClient, host, members: list[str], viewers: list[str] | None = None
) -> dict:
    response = await client.post(
        "/api/v1/meetings",
        headers=host.headers,
        json={
            "title": "Giao ban",
            "start_now": True,
            "participants": [{"email": e} for e in members]
            + [{"email": e, "role": "viewer"} for e in viewers or []],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


async def agree(client: AsyncClient, meeting_id: str, *people) -> None:
    """Record the recording consent of each person."""
    for person in people:
        response = await client.post(f"/api/v1/meetings/{meeting_id}/consent", headers=person.headers)
        assert response.status_code == 200, response.text


async def kinds(db: AsyncSession, meeting_id: str) -> list[str]:
    rows = await db.scalars(
        select(MeetingRoomEventModel.kind)
        .where(MeetingRoomEventModel.meeting_id == uuid.UUID(meeting_id))
        .order_by(MeetingRoomEventModel.id)
    )
    return list(rows)


@pytest.mark.asyncio
async def test_open_pass_and_stop_turns_keep_a_single_open_turn(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession
) -> None:
    ha = await register_user("ha@example.com")
    minh = await register_user("minh@example.com")
    meeting = await live_meeting(client, ha, [minh.email])
    base = f"/api/v1/meetings/{meeting['id']}"
    await agree(client, meeting["id"], ha, minh)

    first = await client.post(f"{base}/turns", headers=ha.headers, json={"label": "Thiết kế"})
    second = await client.post(f"{base}/turns", headers=minh.headers, json={"label": "Dev"})
    assert first.status_code == 201 and second.status_code == 409
    assert second.json()["error"]["code"] == "TURN_ALREADY_OPEN"

    await client.post(f"{base}/turns:request", headers=minh.headers)
    snapshot = (await client.get(f"{base}/room", headers=ha.headers)).json()
    assert [r["user_id"] for r in snapshot["pending_requests"]] == [str(minh.id)]

    passed = await client.post(
        f"{base}/turns:pass", headers=ha.headers, json={"to_user_id": str(minh.id), "label": "Phát triển"}
    )
    assert passed.status_code == 200 and passed.json()["recorder_user_id"] == str(minh.id)
    snapshot = (await client.get(f"{base}/room", headers=ha.headers)).json()
    assert snapshot["open_turn"]["label"] == "Phát triển" and snapshot["pending_requests"] == []
    assert [t["ended_reason"] for t in snapshot["turns"]] == ["passed", None]

    stopped = await client.post(f"{base}/turns:stop", headers=minh.headers)
    assert stopped.status_code == 200
    assert (await client.get(f"{base}/room", headers=ha.headers)).json()["open_turn"] is None
    assert [k for k in await kinds(db_session, meeting["id"]) if k.startswith("turn")] == [
        "turn.changed", "turn.requested", "turn.changed", "turn.stopped",
    ]


@pytest.mark.asyncio
async def test_member_cannot_pass_a_turn_they_do_not_hold_or_end_the_meeting(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    ha = await register_user("ha2@example.com")
    minh = await register_user("minh2@example.com")
    linh = await register_user("linh2@example.com")
    meeting = await live_meeting(client, ha, [minh.email, linh.email])
    base = f"/api/v1/meetings/{meeting['id']}"
    await agree(client, meeting["id"], ha, minh)
    await client.post(f"{base}/turns", headers=ha.headers, json={"label": "A"})

    stolen = await client.post(f"{base}/turns:pass", headers=minh.headers, json={"to_user_id": str(minh.id)})
    revoked = await client.post(f"{base}/turns:revoke", headers=minh.headers)
    ended = await client.post(f"{base}/end", headers=minh.headers)

    assert stolen.status_code == 403 and stolen.json()["error"]["code"] == "NOT_YOUR_TURN"
    assert revoked.status_code == 403 and ended.status_code == 403
    await client.post(f"{base}/turns:pass", headers=ha.headers, json={"to_user_id": str(minh.id)})
    host_revoke = await client.post(f"{base}/turns:revoke", headers=ha.headers)
    assert host_revoke.status_code == 200 and host_revoke.json()["ended_reason"] == "revoked"


@pytest.mark.asyncio
async def test_nobody_records_before_agreeing_to_be_recorded(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """Opening, asking for and receiving a turn all need consent, from the host as well."""
    ha = await register_user("ha5@example.com")
    minh = await register_user("minh5@example.com")
    meeting = await live_meeting(client, ha, [minh.email])
    base = f"/api/v1/meetings/{meeting['id']}"

    refused = [
        await client.post(f"{base}/turns", headers=ha.headers, json={"label": "A"}),
        await client.post(f"{base}/turns:request", headers=minh.headers),
    ]
    await agree(client, meeting["id"], ha)
    opened = await client.post(f"{base}/turns", headers=ha.headers, json={"label": "A"})
    refused.append(
        await client.post(f"{base}/turns:pass", headers=ha.headers, json={"to_user_id": str(minh.id)})
    )

    assert [r.status_code for r in refused] == [403, 403, 403]
    assert {r.json()["error"]["code"] for r in refused} == {"RECORDING_CONSENT_REQUIRED"}
    assert opened.status_code == 201
    still_open = (await client.get(f"{base}/room", headers=ha.headers)).json()["open_turn"]
    assert still_open["recorder_user_id"] == str(ha.id)


@pytest.mark.asyncio
async def test_viewer_cannot_record_chat_or_edit_notes(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    ha = await register_user("ha3@example.com")
    tuan = await register_user("tuan3@example.com")
    meeting = await live_meeting(client, ha, [], viewers=[tuan.email])
    base = f"/api/v1/meetings/{meeting['id']}"

    attempts = [
        await client.post(f"{base}/turns", headers=tuan.headers, json={"label": "x"}),
        await client.post(f"{base}/messages", headers=tuan.headers, json={"body": "hi"}),
        await client.put(f"{base}/notes", headers=tuan.headers, json={"content": "x", "version": 0}),
        await client.post(f"{base}/turns:request", headers=tuan.headers),
    ]

    assert [r.status_code for r in attempts] == [403, 403, 403, 403]
    assert (await client.get(f"{base}/room", headers=tuan.headers)).status_code == 200
    assert (await client.get(f"{base}/messages", headers=tuan.headers)).status_code == 200


@pytest.mark.asyncio
async def test_outsider_cannot_read_any_room_endpoint(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    ha = await register_user("ha4@example.com")
    outsider = await register_user("out4@example.com")
    meeting = await live_meeting(client, ha, [])
    base = f"/api/v1/meetings/{meeting['id']}"

    for path in ("", "/room", "/messages", "/notes", "/agenda", "/turns", "/events"):
        response = await client.get(f"{base}{path}", headers=outsider.headers)
        assert response.status_code in (403, 404), path


@pytest.mark.asyncio
async def test_chat_with_quote_deletion_rules_and_events(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession, monkeypatch
) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "enable_dev_endpoints", True)
    ha = await register_user("ha5@example.com")
    minh = await register_user("minh5@example.com")
    meeting = await live_meeting(client, ha, [minh.email])
    base = f"/api/v1/meetings/{meeting['id']}"
    await client.post(
        f"/api/v1/dev/meetings/{meeting['id']}/utterances",
        headers=ha.headers,
        json={"text": "Màu nút CTA dùng xanh đậm"},
    )

    sent = await client.post(
        f"{base}/messages", headers=minh.headers, json={"body": "Đồng ý", "quote_segment_order": 1}
    )
    assert sent.status_code == 201
    assert sent.json()["quote_text"] == "Màu nút CTA dùng xanh đậm" and sent.json()["author_name"]

    deleted = await client.delete(f"{base}/messages/{sent.json()['id']}", headers=ha.headers)
    assert deleted.status_code == 204
    assert (await client.get(f"{base}/messages", headers=ha.headers)).json() == []
    assert {"chat.message", "chat.deleted"} <= set(await kinds(db_session, meeting["id"]))


@pytest.mark.asyncio
async def test_note_version_conflict_returns_the_current_note(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    ha = await register_user("ha6@example.com")
    minh = await register_user("minh6@example.com")
    meeting = await live_meeting(client, ha, [minh.email])
    url = f"/api/v1/meetings/{meeting['id']}/notes"

    first = await client.put(url, headers=ha.headers, json={"content": "Bản của Hà", "version": 0})
    stale = await client.put(url, headers=minh.headers, json={"content": "Bản của Minh", "version": 0})

    assert first.json()["version"] == 1
    assert stale.status_code == 409
    error = stale.json()["error"]
    assert error["code"] == "NOTE_VERSION_CONFLICT"
    assert error["current"] == {"content": "Bản của Hà", "version": 1}
    retry = await client.put(url, headers=minh.headers, json={"content": "Bản của Minh", "version": 1})
    assert retry.json()["version"] == 2
    assert (await client.get(url, headers=ha.headers)).json()["content"] == "Bản của Minh"


@pytest.mark.asyncio
async def test_agenda_highlights_and_task_from_a_transcript_line(
    client: AsyncClient, register_user: RegisterUser, monkeypatch
) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "enable_dev_endpoints", True)
    ha = await register_user("ha7@example.com")
    minh = await register_user("minh7@example.com")
    meeting = await live_meeting(client, ha, [minh.email])
    base = f"/api/v1/meetings/{meeting['id']}"
    await client.post(
        f"/api/v1/dev/meetings/{meeting['id']}/utterances",
        headers=ha.headers,
        json={"text": "Minh sẽ gửi bản thiết kế trước thứ sáu"},
    )

    agenda = await client.put(
        f"{base}/agenda",
        headers=minh.headers,
        json={"items": [{"title": "Thiết kế", "state": "now"}, {"title": "Phát triển"}]},
    )
    assert [a["title"] for a in agenda.json()] == ["Thiết kế", "Phát triển"]
    highlight = await client.post(
        f"{base}/highlights", headers=minh.headers, json={"segment_order": 1, "kind": "highlight"}
    )
    missing = await client.post(f"{base}/highlights", headers=minh.headers, json={"segment_order": 99})
    task = await client.post(
        f"{base}/action-items",
        headers=ha.headers,
        json={
            "description": "Gửi bản thiết kế",
            "assignee_user_id": str(minh.id),
            "source_segment_order": 1,
        },
    )

    assert highlight.status_code == 201 and missing.status_code == 404
    assert task.status_code == 201
    body = task.json()
    assert body["source_segment_order"] == 1 and body["review_state"] == "approved"
    assert body["assignee_user_id"] == str(minh.id) and body["source"] == "user"
    snapshot = (await client.get(f"{base}/room", headers=ha.headers)).json()
    assert [a["title"] for a in snapshot["agenda"]] == ["Thiết kế", "Phát triển"]
    assert [h["segment_order"] for h in snapshot["highlights"]] == [1]


@pytest.mark.asyncio
async def test_assignee_must_belong_to_the_meeting(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    ha = await register_user("ha8@example.com")
    stranger = await register_user("stranger8@example.com")
    meeting = await live_meeting(client, ha, [])

    response = await client.post(
        f"/api/v1/meetings/{meeting['id']}/action-items",
        headers=ha.headers,
        json={"description": "x", "assignee_user_id": str(stranger.id)},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "ASSIGNEE_NOT_IN_MEETING"


@pytest.mark.asyncio
async def test_room_events_are_read_by_cursor_in_bounded_batches(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession
) -> None:
    ha = await register_user("ha9@example.com")
    meeting = await live_meeting(client, ha, [])
    meeting_id = uuid.UUID(meeting["id"])
    events = RoomEvents(db_session)
    for index in range(5):
        await events.append(meeting_id, "chat.message", ha.id, {"n": index})

    everything = await events.since(meeting_id, 0, limit=200)
    page = await events.since(meeting_id, everything[1].id, limit=2)

    assert [e.id for e in page] == [everything[2].id, everything[3].id]
    assert await events.latest_id(meeting_id) == everything[-1].id
    with pytest.raises(ValueError):
        await events.append(meeting_id, "unknown.kind")


@pytest.mark.asyncio
async def test_presence_marks_participants_online_for_45_seconds(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession
) -> None:
    from app.core.clock import utc_now
    from app.services.participant_service import ParticipantService

    ha = await register_user("ha10@example.com")
    meeting = await live_meeting(client, ha, [])
    base = f"/api/v1/meetings/{meeting['id']}"

    offline = (await client.get(f"{base}/participants", headers=ha.headers)).json()[0]["online"]
    await ParticipantService(db_session, None).touch_presence(uuid.UUID(meeting["id"]), ha.id)  # type: ignore[arg-type]
    online = (await client.get(f"{base}/participants", headers=ha.headers)).json()[0]["online"]
    row = await db_session.scalar(
        select(MeetingParticipantModel).where(MeetingParticipantModel.user_id == ha.id)
    )
    row.last_seen_at = utc_now().replace(year=2020)
    await db_session.flush()
    stale = (await client.get(f"{base}/participants", headers=ha.headers)).json()[0]["online"]

    assert (offline, online, stale) == (False, True, False)
    await asyncio.sleep(0)


@pytest.mark.asyncio
async def test_transcript_lines_and_meeting_detail_expose_the_turns(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession, monkeypatch
) -> None:
    from app.core.config import settings
    from app.models.transcript import TranscriptSegmentModel

    monkeypatch.setattr(settings, "enable_dev_endpoints", True)
    ha = await register_user("ha11@example.com")
    minh = await register_user("minh11@example.com")
    meeting = await live_meeting(client, ha, [minh.email])
    base = f"/api/v1/meetings/{meeting['id']}"
    utter = f"/api/v1/dev/meetings/{meeting['id']}/utterances"
    await agree(client, meeting["id"], ha, minh)
    first = (await client.post(f"{base}/turns", headers=ha.headers, json={"label": "Thiết kế"})).json()
    await client.post(utter, headers=ha.headers, json={"text": "Câu của Hà", "duration_seconds": 5})
    second = (
        await client.post(f"{base}/turns:pass", headers=ha.headers, json={"to_user_id": str(minh.id)})
    ).json()
    await client.post(utter, headers=minh.headers, json={"text": "Câu của Minh", "duration_seconds": 5})
    for order, start in enumerate((1.0, first["audio_offset_start"] + 6.0, 0.0)):
        db_session.add(
            TranscriptSegmentModel(
                meeting_id=uuid.UUID(meeting["id"]),
                speaker_label="A",
                speaker_id="A",
                start_time=start,
                end_time=start + 1,
                content=f"dòng {order}",
                sequence_order=order,
            )
        )
    await db_session.flush()

    detail = (await client.get(base, headers=ha.headers)).json()
    lines = (await client.get(f"{base}/transcript", headers=ha.headers)).json()

    assert [t["id"] for t in detail["turns"]] == [first["id"], second["id"]]
    owners = {line["sequence_order"]: line["turn_id"] for line in lines}
    assert owners[0] == first["id"] and owners[2] == first["id"]
    assert owners[1] == second["id"]
