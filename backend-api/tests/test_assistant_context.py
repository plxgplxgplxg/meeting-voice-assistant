import uuid
from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import MagicMock

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent import AgentMessageModel
from app.models.user import UserModel
from app.services.assistant_service import AssistantService, PreparedTurn
from app.services.chat_service import ChatService
from app.services.redaction import MASK
from tests.agent_helpers import seed_meeting
from tests.conftest import (
    FakeAgentClient,
    FakeAIClient,
    FakeRetriever,
    MakeMeeting,
    RegisterUser,
    UpgradeToPro,
)


def turn_url(meeting_id: uuid.UUID) -> str:
    return f"/api/v1/meetings/{meeting_id}/assistant/turns"


async def pro_world(register_user, make_meeting, db_session, upgrade_to_pro):
    owner = await register_user("owner@example.com")
    await upgrade_to_pro(owner.id)
    meeting, segments = await seed_meeting(db_session, make_meeting, owner.id)
    return owner, meeting, segments


async def send(client: AsyncClient, owner, meeting, body: dict[str, Any]):
    return await client.post(turn_url(meeting.id), headers=owner.headers, json={"message": "sửa đoạn này", **body})


@pytest.mark.asyncio
async def test_ui_context_is_resolved_to_segments_of_this_meeting_before_the_agent_sees_it(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting,
    db_session: AsyncSession, upgrade_to_pro: UpgradeToPro, fake_agent: FakeAgentClient,
) -> None:
    owner, meeting, segments = await pro_world(register_user, make_meeting, db_session, upgrade_to_pro)
    other_meeting, other_segments = await seed_meeting(db_session, make_meeting, owner.id)

    response = await send(client, owner, meeting, {"ui_context": {
        "playing_segment_id": str(segments[1].id),
        "playing_time": 12.5,
        "selected_segment_ids": [str(segments[2].id), str(other_segments[0].id), str(uuid.uuid4())],
        "visible_range": [0, 40],
        "active_tab": "transcript",
    }})

    assert response.status_code == 200, response.text
    context = fake_agent.payloads[0]["ui_context"]
    assert context["playing_segment"]["segment_id"] == str(segments[1].id)
    assert context["playing_segment"]["speaker_label"] == "Speaker 1"
    assert [s["segment_id"] for s in context["selected_segments"]] == [str(segments[2].id)]
    assert context["visible_range"] == [0, 40] and context["active_tab"] == "transcript"
    assert str(other_segments[0].id) not in str(context)


@pytest.mark.asyncio
async def test_playing_time_resolves_to_the_segment_being_spoken_when_no_id_is_sent(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting,
    db_session: AsyncSession, upgrade_to_pro: UpgradeToPro, fake_agent: FakeAgentClient,
) -> None:
    owner, meeting, segments = await pro_world(register_user, make_meeting, db_session, upgrade_to_pro)

    await send(client, owner, meeting, {"ui_context": {"playing_time": 25.0}})

    assert fake_agent.payloads[0]["ui_context"]["playing_segment"]["segment_id"] == str(segments[2].id)


@pytest.mark.asyncio
async def test_a_turn_without_ui_context_sends_none_and_bad_context_is_rejected(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting,
    db_session: AsyncSession, upgrade_to_pro: UpgradeToPro, fake_agent: FakeAgentClient,
) -> None:
    owner, meeting, segments = await pro_world(register_user, make_meeting, db_session, upgrade_to_pro)

    await send(client, owner, meeting, {})
    too_many = await send(client, owner, meeting, {"ui_context": {"selected_segment_ids": [str(uuid.uuid4())] * 51}})
    bad_tab = await send(client, owner, meeting, {"ui_context": {"active_tab": "settings"}})
    negative = await send(client, owner, meeting, {"ui_context": {"playing_time": -1}})

    assert fake_agent.payloads[0]["ui_context"] is None
    assert [r.status_code for r in (too_many, bad_tab, negative)] == [422, 422, 422]
    assert len(fake_agent.payloads) == 1


@pytest.mark.asyncio
async def test_redacted_text_is_masked_in_the_ui_context(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting,
    db_session: AsyncSession, upgrade_to_pro: UpgradeToPro, fake_agent: FakeAgentClient,
) -> None:
    owner, meeting, segments = await pro_world(register_user, make_meeting, db_session, upgrade_to_pro)
    segments[0].redacted_spans = [[0, len(segments[0].content)]]
    await db_session.flush()

    await send(client, owner, meeting, {"ui_context": {"selected_segment_ids": [str(segments[0].id)]}})

    selected = fake_agent.payloads[0]["ui_context"]["selected_segments"][0]
    assert selected["text"] == MASK and selected["redacted"] is True


@pytest.mark.asyncio
async def test_stopping_a_turn_keeps_what_the_user_already_received_as_a_cancelled_message(
    register_user: RegisterUser, make_meeting: MakeMeeting, db_session: AsyncSession,
    upgrade_to_pro: UpgradeToPro, client: AsyncClient, fake_agent: FakeAgentClient,
) -> None:
    owner, meeting, _ = await pro_world(register_user, make_meeting, db_session, upgrade_to_pro)
    user = await db_session.get(UserModel, owner.id)
    conversation = await ChatService(db_session, FakeAIClient(), FakeRetriever()).get_or_create_session(
        meeting.id, owner.id
    )
    await db_session.commit()

    async def script(payload: dict[str, Any]) -> AsyncIterator[dict[str, Any]]:
        yield {"type": "tool_start", "data": {"name": "find_text", "args": {"pattern": "x"}}}
        yield {"type": "token", "data": {"text": "Mình đang "}}
        yield {"type": "token", "data": {"text": "xem lại"}}
        yield {"type": "done", "data": {}}

    fake_agent.script = script
    service = AssistantService(db_session, MagicMock(), fake_agent, MagicMock(), MagicMock())
    prepared = PreparedTurn(
        "xem lại", True, owner.id, conversation.id, conversation.langgraph_thread_id, 0, None
    )
    stream = service._run_agent(prepared, meeting, user)
    frames = [await anext(stream), await anext(stream)]
    assert [f.split("\n")[0] for f in frames] == ["event: tool_start", "event: token"]

    await stream.aclose()

    saved = (await db_session.scalars(select(AgentMessageModel).where(AgentMessageModel.role == "assistant"))).all()
    assert [(m.status, m.content) for m in saved] == [("cancelled", "Mình đang ")]
    assert saved[0].tool_calls[0]["name"] == "find_text"
    history = (await client.get(f"/api/v1/meetings/{meeting.id}/chat/messages", headers=owner.headers)).json()
    assert history[-1]["status"] == "cancelled"


@pytest.mark.asyncio
async def test_a_proposal_that_commits_a_moment_late_is_still_relayed_to_the_client(
    db_session: AsyncSession, fake_agent: FakeAgentClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import UTC, datetime
    from types import SimpleNamespace

    from app.services import assistant_service

    monkeypatch.setattr(assistant_service, "PROPOSAL_LOOKUP_DELAY_SECONDS", 0)
    action = SimpleNamespace(
        id=uuid.uuid4(), conversation_id=uuid.uuid4(), meeting_id=uuid.uuid4(), kind="transcript_ops",
        status="proposed", base_revision=0, payload={}, preview={}, result=None, change_set_id=None,
        created_at=datetime.now(UTC), decided_at=None,
    )
    answers = [None, None, action]

    class LateActions:
        async def get_in_conversation(self, action_id: uuid.UUID, conversation_id: uuid.UUID) -> Any:
            return answers.pop(0) if answers else None

    service = AssistantService(db_session, MagicMock(), fake_agent, LateActions(), MagicMock())  # type: ignore[arg-type]

    frame = await service._proposal_frame({"action_id": str(action.id)}, action.conversation_id)

    assert frame is not None and frame.startswith("event: proposal")
    assert answers == []
