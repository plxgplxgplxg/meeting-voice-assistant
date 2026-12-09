import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.agent_helpers import parse_sse, seed_meeting
from tests.conftest import FakeAgentClient, MakeMeeting, RegisterUser, UpgradeToPro

BASE = "/api/v1/assistant/conversations"


async def echo(payload: dict[str, Any]) -> AsyncIterator[dict[str, Any]]:
    yield {"type": "token", "data": {"text": f"Trả lời: {payload['message']}"}}
    yield {"type": "done", "data": {}}


async def world(register_user, make_meeting, db_session, upgrade_to_pro, email="owner@example.com"):
    owner = await register_user(email)
    await upgrade_to_pro(owner.id)
    meeting, _ = await seed_meeting(db_session, make_meeting, owner.id)
    return owner, meeting


@pytest.mark.asyncio
async def test_new_chat_keeps_threads_apart_and_history_names_the_meeting(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting,
    db_session: AsyncSession, upgrade_to_pro: UpgradeToPro, fake_agent: FakeAgentClient,
) -> None:
    owner, meeting = await world(register_user, make_meeting, db_session, upgrade_to_pro)
    fake_agent.script = echo

    first = (await client.post(BASE, headers=owner.headers, json={"scope": "meeting", "meeting_id": str(meeting.id)})).json()
    second = (await client.post(BASE, headers=owner.headers, json={"scope": "meeting", "meeting_id": str(meeting.id)})).json()
    assert first["id"] != second["id"] and first["meeting"]["title"] == meeting.title

    for conversation, text in ((first, "Câu hỏi một"), (second, "Câu hỏi hai")):
        response = await client.post(f"{BASE}/{conversation['id']}/turns", headers=owner.headers, json={"message": text})
        assert response.status_code == 200 and [e for e, _ in parse_sse(response)] == ["token", "done"]

    assert {p["conversation_id"] for p in fake_agent.payloads} == {first["id"], second["id"]}
    assert len({p["thread_id"] for p in fake_agent.payloads}) == 2
    assert all(p["scope"] == "meeting" and p["meeting_id"] == str(meeting.id) for p in fake_agent.payloads)

    messages = (await client.get(f"{BASE}/{first['id']}/messages", headers=owner.headers)).json()
    assert [m["content"] for m in messages] == ["Câu hỏi một", "Trả lời: Câu hỏi một"]

    history = (await client.get(BASE, headers=owner.headers, params={"meeting_id": str(meeting.id)})).json()
    assert [h["title"] for h in history] == ["Câu hỏi hai", "Câu hỏi một"]
    assert all(h["meeting"]["id"] == str(meeting.id) and h["message_count"] == 2 for h in history)

    found = (await client.get(BASE, headers=owner.headers, params={"q": "hai"})).json()
    assert [h["title"] for h in found] == ["Câu hỏi hai"]


@pytest.mark.asyncio
async def test_meeting_endpoint_continues_a_chosen_thread_else_the_latest(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting,
    db_session: AsyncSession, upgrade_to_pro: UpgradeToPro, fake_agent: FakeAgentClient,
) -> None:
    owner, meeting = await world(register_user, make_meeting, db_session, upgrade_to_pro)
    fake_agent.script = echo
    url = f"/api/v1/meetings/{meeting.id}/assistant/turns"
    await client.post(url, headers=owner.headers, json={"message": "a"})
    other = (await client.post(BASE, headers=owner.headers, json={"scope": "meeting", "meeting_id": str(meeting.id)})).json()
    await client.post(url, headers=owner.headers, json={"message": "b", "conversation_id": other["id"]})
    await client.post(url, headers=owner.headers, json={"message": "c"})

    ids = [p["conversation_id"] for p in fake_agent.payloads]
    assert ids[0] != ids[1] and ids[2] == ids[1]


@pytest.mark.asyncio
async def test_threads_are_private_renamable_and_deletable(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting,
    db_session: AsyncSession, upgrade_to_pro: UpgradeToPro, fake_agent: FakeAgentClient,
) -> None:
    owner, meeting = await world(register_user, make_meeting, db_session, upgrade_to_pro)
    stranger = await register_user("stranger@example.com")
    fake_agent.script = echo
    conversation = (await client.post(BASE, headers=owner.headers, json={"scope": "meeting", "meeting_id": str(meeting.id)})).json()
    await client.post(f"{BASE}/{conversation['id']}/turns", headers=owner.headers, json={"message": "hello"})

    assert (await client.get(f"{BASE}/{conversation['id']}/messages", headers=stranger.headers)).status_code == 404
    assert (await client.post(f"{BASE}/{conversation['id']}/turns", headers=stranger.headers, json={"message": "x"})).status_code == 404

    renamed = await client.patch(f"{BASE}/{conversation['id']}", headers=owner.headers, json={"title": "  Chốt giá  "})
    assert renamed.json()["title"] == "Chốt giá"

    assert (await client.delete(f"{BASE}/{conversation['id']}", headers=owner.headers)).status_code == 204
    assert (await client.get(BASE, headers=owner.headers)).json() == []
    assert (await client.get(f"{BASE}/{conversation['id']}/messages", headers=owner.headers)).status_code == 404


@pytest.mark.asyncio
async def test_cannot_open_a_thread_on_a_meeting_the_user_cannot_see(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting,
    db_session: AsyncSession, upgrade_to_pro: UpgradeToPro,
) -> None:
    _, meeting = await world(register_user, make_meeting, db_session, upgrade_to_pro)
    stranger = await register_user("stranger@example.com")
    denied = await client.post(BASE, headers=stranger.headers, json={"scope": "meeting", "meeting_id": str(meeting.id)})
    assert denied.status_code == 403
    invalid = await client.post(BASE, headers=stranger.headers, json={"scope": "meeting"})
    assert invalid.status_code == 422 or invalid.json()["error"]["code"] == "CONVERSATION_SCOPE_INVALID"


@pytest.mark.asyncio
async def test_workspace_turn_uses_a_workspace_token_and_stores_cards(
    client: AsyncClient, register_user: RegisterUser, fake_agent: FakeAgentClient
) -> None:
    from app.core.security import decode_agent_token

    user = await register_user("ws@example.com")
    conversation = (await client.post(BASE, headers=user.headers, json={"scope": "workspace"})).json()
    assert conversation["meeting"] is None

    async def script(payload: dict[str, Any]) -> AsyncIterator[dict[str, Any]]:
        yield {"type": "token", "data": {"text": "Có 1 bản ghi [M1]"}}
        yield {"type": "card", "data": {"type": "meeting", "label": "M1", "meeting_id": str(uuid.uuid4()), "title": "Họp"}}
        yield {"type": "done", "data": {}}

    fake_agent.script = script
    response = await client.post(f"{BASE}/{conversation['id']}/turns", headers=user.headers, json={"message": "bản ghi nào"})
    assert [e for e, _ in parse_sse(response)] == ["token", "card", "done"]

    (payload,) = fake_agent.payloads
    assert payload["scope"] == "workspace" and payload["meeting_id"] is None and payload["now"]
    claims = decode_agent_token(payload["delegated_token"])
    assert claims["scope"] == "workspace"

    messages = (await client.get(f"{BASE}/{conversation['id']}/messages", headers=user.headers)).json()
    assert messages[-1]["blocks"][0]["label"] == "M1"
