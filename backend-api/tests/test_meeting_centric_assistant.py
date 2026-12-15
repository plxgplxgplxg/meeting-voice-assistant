"""Regression checks for private room answers and meeting-scoped assistant reads."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_agent_token
from app.models.agent import AgentConversationModel, AgentMessageModel
from app.models.live import DraftSegmentModel
from app.models.user import UserModel
from tests.conftest import RegisterUser
from tests.test_room_api import live_meeting


@pytest.mark.asyncio
async def test_live_mentions_match_whole_folded_names(
    client: AsyncClient, db_session: AsyncSession, register_user: RegisterUser
) -> None:
    """Room tools cite stable line orders and ignore non-matching names."""
    host = await register_user("room-tools@example.com")
    user = await db_session.get(UserModel, host.id)
    assert user is not None
    user.full_name = "Minh"
    await db_session.flush()
    meeting = await live_meeting(client, host, [])
    meeting_id = uuid.UUID(meeting["id"])
    for order, content in ((7, "Nhờ Mình xem lại hạn chót."), (8, "MinhAnh đã gửi.")):
        db_session.add(
            DraftSegmentModel(
                meeting_id=meeting_id,
                sequence_order=order,
                content=content,
                start_time=order,
                end_time=order + 1,
            )
        )
    thread = AgentConversationModel(user_id=host.id, meeting_id=meeting_id, scope="live_meeting")
    db_session.add(thread)
    await db_session.flush()
    token = create_agent_token(host.id, meeting_id, thread.id, user.token_version)
    headers = {"Authorization": f"Bearer {token}", "X-Service-Token": settings.ai_service_token}
    base = f"/internal/agent/v1/meetings/{meeting_id}"
    result = await client.post(base + "/mentions", headers=headers, json={})
    assert result.status_code == 200, result.text
    assert [line["segment_order"] for line in result.json()] == [7]
    result = await client.get(base + "/room-state", headers=headers)
    assert result.status_code == 200, result.text
    assert result.json()["caller_user_id"] == str(host.id)


@pytest.mark.asyncio
async def test_share_masks_answer_if_a_joined_member_cannot_read_the_source(
    client: AsyncClient, db_session: AsyncSession, register_user: RegisterUser
) -> None:
    """Sharing a private-room answer cannot expose a source closed to any attendee."""
    host = await register_user("share-host@example.com")
    guest = await register_user("share-guest@example.com")
    source = await live_meeting(client, host, [])
    meeting = await live_meeting(client, host, [guest.email])
    joined = await client.post(
        "/api/v1/meetings/join", headers=guest.headers, json={"code": meeting["join_code"]}
    )
    assert joined.json()["status"] == "joined"
    thread = AgentConversationModel(
        user_id=host.id, meeting_id=uuid.UUID(meeting["id"]), scope="live_meeting"
    )
    db_session.add(thread)
    await db_session.flush()
    answer = AgentMessageModel(
        conversation_id=thread.id,
        role="assistant",
        content="Dữ liệu bí mật từ buổi trước [S1000000001].",
        citations=[{"label": "S1000000001", "meeting_id": source["id"]}],
    )
    db_session.add(answer)
    await db_session.flush()
    url = f"/api/v1/meetings/{meeting['id']}/room/ai:share"
    shared = await client.post(url, headers=host.headers, json={"message_id": str(answer.id)})
    assert shared.status_code == 201, shared.text
    assert shared.json()["body"] == "(nguồn riêng tư)"


@pytest.mark.asyncio
async def test_workspace_reminder_only_queues_after_approval(
    client: AsyncClient, db_session: AsyncSession, register_user: RegisterUser, upgrade_to_pro
) -> None:
    """A reminder is private, leaves the outbox untouched until apply and cannot apply twice."""
    from sqlalchemy import func, select

    from app.models.outbox import OutboxEventModel

    owner = await register_user("reminder-owner@example.com")
    receiver = await register_user("reminder-receiver@example.com")
    await upgrade_to_pro(owner.id)
    meeting = await live_meeting(client, owner, [receiver.email])
    base = f"/api/v1/meetings/{meeting['id']}"
    task = await client.post(
        base + "/action-items",
        headers=owner.headers,
        json={
            "description": "Kiểm thử lịch",
            "assignee_user_id": str(receiver.id),
        },
    )
    assert task.status_code == 201, task.text

    thread = await client.post("/api/v1/conversations", headers=owner.headers, json={"scope": "workspace"})
    assert thread.status_code == 201, thread.text
    user = await db_session.get(UserModel, owner.id)
    assert user is not None
    token = create_agent_token(owner.id, None, uuid.UUID(thread.json()["id"]), user.token_version)
    headers = {"Authorization": f"Bearer {token}", "X-Service-Token": settings.ai_service_token}

    query = select(func.count()).select_from(OutboxEventModel)
    original = await db_session.scalar(query)
    proposal = await client.post(
        "/internal/agent/v1/workspace/reminders", headers=headers, json={"item_ids": [task.json()["id"]]}
    )
    assert proposal.status_code == 201, proposal.text
    assert proposal.json()["meeting_id"] is None
    assert await db_session.scalar(query) == original

    url = f"/api/v1/agent-actions/{proposal.json()['id']}:apply"
    assert (await client.post(url, headers=receiver.headers)).status_code == 404
    result = await client.post(url, headers=owner.headers)
    assert result.status_code == 200, result.text
    assert result.json()["result"] == {"queued": 1}
    assert await db_session.scalar(query) == original + 1
    assert (await client.post(url, headers=owner.headers)).status_code == 409
    assert await db_session.scalar(query) == original + 1


@pytest.mark.asyncio
async def test_turn_card_proposal_keeps_sources_until_approval(
    client: AsyncClient, db_session: AsyncSession, register_user: RegisterUser, upgrade_to_pro
) -> None:
    """A card can be retried without duplicating its proposal or prematurely inserting a task."""
    from sqlalchemy import func, select

    from app.models.agent import AgentRoomCardModel
    from app.models.summary import ActionItemModel
    from app.models.turn import RecordingTurnModel

    host = await register_user("recap-proposal@example.com")
    await upgrade_to_pro(host.id)
    meeting = await live_meeting(client, host, [])
    meeting_id = uuid.UUID(meeting["id"])
    turn = RecordingTurnModel(meeting_id=meeting_id, recorder_user_id=host.id)
    db_session.add(turn)
    await db_session.flush()
    card = AgentRoomCardModel(
        meeting_id=meeting_id,
        turn_id=turn.id,
        kind="turn_recap",
        payload={"commitments": [{"text": "Tôi sẽ gửi thiết kế", "segment_order": 7}]},
    )
    db_session.add(card)
    await db_session.flush()

    path = f"/api/v1/meetings/{meeting_id}/room/cards/{card.id}:propose-tasks"
    response = await client.post(path, headers=host.headers)
    assert response.status_code == 201, response.text
    proposal = response.json()
    repeat = await client.post(path, headers=host.headers)
    assert repeat.json()["id"] == proposal["id"]
    count = (
        select(func.count()).select_from(ActionItemModel).where(ActionItemModel.meeting_id == meeting_id)
    )
    assert await db_session.scalar(count) == 0

    applied = await client.post(f"/api/v1/agent-actions/{proposal['id']}:apply", headers=host.headers)
    assert applied.status_code == 200, applied.text
    task = await db_session.scalar(select(ActionItemModel).where(ActionItemModel.meeting_id == meeting_id))
    assert task is not None and task.assignee_user_id == host.id and task.source_segment_order == 7


@pytest.mark.asyncio
async def test_selected_meeting_fallback_reads_only_authorized_official_lines(
    client: AsyncClient, db_session: AsyncSession, register_user: RegisterUser, make_meeting
) -> None:
    """Explicit scope uses redacted transcript text if indexed retrieval has no match."""
    from app.models.transcript import TranscriptSegmentModel

    owner = await register_user("set-owner@example.com")
    outsider = await register_user("set-hidden@example.com")
    selected = await make_meeting(owner.id, title="Thiết kế", status="ready")
    other = await make_meeting(outsider.id, title="Cuộc họp riêng", status="ready")
    for meeting, content, spans in (
        (selected, "Điểm hẹn riêng tại Đà Nẵng", [[9, 13]]),
        (other, "Đà Nẵng là thông tin của họ", []),
    ):
        db_session.add(
            TranscriptSegmentModel(
                meeting_id=meeting.id,
                content=content,
                redacted_spans=spans,
                speaker_label="Hà",
                start_time=0,
                end_time=5,
                sequence_order=1,
            )
        )
    conversation = AgentConversationModel(
        user_id=owner.id, scope="meeting_set", meeting_ids=[str(selected.id)]
    )
    db_session.add(conversation)
    await db_session.flush()
    user = await db_session.get(UserModel, owner.id)
    assert user is not None
    token = create_agent_token(owner.id, None, conversation.id, user.token_version)
    response = await client.post(
        "/internal/agent/v1/workspace/transcripts/search",
        headers={"Authorization": f"Bearer {token}", "X-Service-Token": settings.ai_service_token},
        json={"query": "da nang", "meeting_ids": [str(other.id)]},
    )
    assert response.status_code == 200, response.text
    hits = response.json()["hits"]
    assert len(hits) == 1 and hits[0]["meeting_id"] == str(selected.id)
    assert "riêng" not in hits[0]["text"] and "[đã ẩn]" in hits[0]["text"]
