import json
import os
import uuid

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from pydantic import SecretStr

from app.agent.backend_client import BackendToolError, HttpBackendToolClient
from app.agent.fake import FakeAgentChatModel
from app.agent.graph import build_graph
from app.agent.llm import build_chat_model
from app.agent.runner import AgentTurnRunner
from app.agent.tools import ALL_TOOLS
from app.core.config import ai_settings
from app.core.errors import ProviderNotConfiguredError
from app.main import app
from app.routers.agent import get_agent_runner, get_backend_client_factory
from tests.agent_fakes import FakeBackend, ScriptedChatModel, tool_call_message

TOKEN = {"X-Service-Token": "test-service-token"}
BODY = {
    "thread_id": "thread-12345678",
    "conversation_id": str(uuid.uuid4()),
    "meeting_id": str(uuid.uuid4()),
    "message": "Tóm tắt cuộc họp",
    "delegated_token": "d" * 40,
    "base_revision": 2,
}


@pytest.fixture
def client_factory():
    def _make() -> AsyncClient:
        return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")

    yield _make
    app.dependency_overrides.clear()
    for name in ("agent_runner", "agent_error"):
        if hasattr(app.state, name):
            delattr(app.state, name)


def sse_events(text: str) -> list[tuple[str, dict]]:
    events = []
    for frame in text.strip().split("\n\n"):
        event_line, data_line = frame.splitlines()[:2]
        events.append((event_line.removeprefix("event: "), json.loads(data_line.removeprefix("data: "))))
    return events


@pytest.mark.asyncio
async def test_agent_turn_requires_the_service_token(client_factory) -> None:
    async with client_factory() as client:
        missing = await client.post("/agent/turn", json=BODY)
        wrong = await client.post("/agent/turn", headers={"X-Service-Token": "nope"}, json=BODY)
    assert (missing.status_code, wrong.status_code) == (401, 401)


@pytest.mark.asyncio
async def test_agent_turn_is_unavailable_without_a_configured_llm(client_factory) -> None:
    app.state.agent_runner = None
    app.state.agent_error = "LLM provider not configured: gemini"
    async with client_factory() as client:
        response = await client.post("/agent/turn", headers=TOKEN, json=BODY)
    assert response.status_code == 503
    assert response.json()["error"] == {
        "code": "PROVIDER_NOT_CONFIGURED",
        "message": "LLM provider not configured: gemini",
        "path": "/agent/turn",
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "override",
    [
        {"thread_id": "../etc"}, {"meeting_id": "not-a-uuid"}, {"message": ""}, {"delegated_token": "short"},
        {"base_revision": -1}, {"scope": "workspace"}, {"scope": "meeting", "meeting_id": None},
        {"scope": "everything"},
    ],
)
async def test_agent_turn_validates_its_input(client_factory, override) -> None:
    model = ScriptedChatModel(replies=[AIMessage(content="x")], seen=[])
    app.dependency_overrides[get_agent_runner] = lambda: AgentTurnRunner(
        build_graph(model, ALL_TOOLS, InMemorySaver()), 8
    )
    async with client_factory() as client:
        response = await client.post("/agent/turn", headers=TOKEN, json={**BODY, **override})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_agent_turn_streams_sse_events_and_hands_the_token_only_to_the_backend_client(
    client_factory,
) -> None:
    backend = FakeBackend()
    tokens_given: list[str] = []
    model = ScriptedChatModel(
        replies=[tool_call_message(("get_meeting_overview", {})), AIMessage(content="Họp về kiến trúc.")],
        seen=[],
    )
    runner = AgentTurnRunner(build_graph(model, ALL_TOOLS, InMemorySaver()), recursion_limit=8)

    def factory(delegated_token: str):
        tokens_given.append(delegated_token)
        return backend

    app.dependency_overrides[get_agent_runner] = lambda: runner
    app.dependency_overrides[get_backend_client_factory] = lambda: factory
    async with client_factory() as client:
        response = await client.post("/agent/turn", headers=TOKEN, json=BODY)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = sse_events(response.text)
    assert [e for e, _ in events][:2] == ["tool_start", "tool_end"] and events[-1][0] == "done"
    assert tokens_given == [BODY["delegated_token"]]
    assert BODY["delegated_token"] not in response.text
    assert BODY["delegated_token"] not in json.dumps([[str(m.content) for m in turn] for turn in model.seen])


@pytest.mark.asyncio
async def test_agent_turn_forwards_ui_context_to_the_model_as_untrusted_context(client_factory) -> None:
    model = ScriptedChatModel(replies=[AIMessage(content="Đã rõ.")], seen=[])
    runner = AgentTurnRunner(build_graph(model, ALL_TOOLS, InMemorySaver()), recursion_limit=8)
    ui_context = {
        "playing_segment": {
            "segment_id": "55555555-5555-5555-5555-555555555555", "speaker_label": "SPEAKER_00",
            "start_time": 10.0, "end_time": 20.0, "text": "đoạn đang phát", "redacted": False,
        },
        "selected_segments": [], "active_tab": "transcript",
    }
    app.dependency_overrides[get_agent_runner] = lambda: runner
    app.dependency_overrides[get_backend_client_factory] = lambda: (lambda token: FakeBackend())
    async with client_factory() as client:
        response = await client.post("/agent/turn", headers=TOKEN, json={**BODY, "ui_context": ui_context})

    assert response.status_code == 200
    system = str(model.seen[0][0].content)
    assert "ĐANG PHÁT: id=55555555" in system and "Tab đang mở: transcript" in system


@pytest.mark.asyncio
async def test_http_backend_client_sends_both_credentials_and_maps_errors() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path.endswith("/summary"):
            return httpx.Response(402, json={"error": {"code": "PLAN_FEATURE_REQUIRED", "message": "Upgrade."}})
        if request.url.path.endswith("/overview"):
            return httpx.Response(502, text="bad gateway")
        return httpx.Response(200, json=[])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        backend = HttpBackendToolClient("http://backend:8000", "svc-token", "delegated", http)
        await backend.read_segments("m1", 5.0, None, "Speaker 1", 20)
        await backend.find_text("m1", "Gemany", True)
        with pytest.raises(BackendToolError) as refused:
            await backend.get_summary("m1")
        with pytest.raises(BackendToolError) as broken:
            await backend.overview("m1")

    segments, find = seen[0], seen[1]
    assert segments.url.path == "/internal/agent/v1/meetings/m1/segments"
    assert dict(segments.url.params) == {"from_time": "5.0", "speaker": "Speaker 1", "limit": "20"}
    assert segments.headers["X-Service-Token"] == "svc-token"
    assert segments.headers["Authorization"] == "Bearer delegated"
    assert json.loads(find.content) == {"pattern": "Gemany", "case_sensitive": True}
    assert (refused.value.status, refused.value.code) == (402, "PLAN_FEATURE_REQUIRED")
    assert (broken.value.status, broken.value.code) == (502, "BACKEND_ERROR")


def test_chat_model_selection(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ProviderNotConfiguredError):
        build_chat_model()

    monkeypatch.setattr(ai_settings, "gemini_api_key", "key")
    gemini = build_chat_model()
    assert isinstance(gemini, ChatGoogleGenerativeAI)
    assert gemini.model == "gemini-3.6-flash"
    assert isinstance(gemini.google_api_key, SecretStr)

    monkeypatch.setattr(ai_settings, "llm_provider", "openai")
    monkeypatch.setattr(ai_settings, "openai_api_key", "key")
    openai = build_chat_model()
    assert isinstance(openai, ChatOpenAI)
    assert openai.model_name == "gpt-4o-mini"

    monkeypatch.setattr(ai_settings, "audio_pipeline_engine", "mock")
    assert isinstance(build_chat_model(), FakeAgentChatModel)
    monkeypatch.setattr(ai_settings, "environment", "production")
    assert not isinstance(build_chat_model(), FakeAgentChatModel)


def test_agent_model_follows_agent_llm_model_then_llm_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_settings, "gemini_api_key", "key")
    monkeypatch.setattr(ai_settings, "llm_model", "gemini-3.5-flash")
    assert build_chat_model().model == "gemini-3.5-flash"

    monkeypatch.setattr(ai_settings, "agent_llm_model", "gemini-2.5-flash-lite")
    assert build_chat_model().model == "gemini-2.5-flash-lite"


def test_gemini_3_leaves_temperature_to_the_provider_but_older_models_keep_it_low(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ai_settings, "gemini_api_key", "key")
    assert build_chat_model().temperature is None

    monkeypatch.setattr(ai_settings, "agent_llm_model", "gemini-2.5-flash-lite")
    assert build_chat_model().temperature == 0.1


def test_gemini_reasoning_effort_comes_from_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_settings, "gemini_api_key", "key")
    monkeypatch.setattr(ai_settings, "llm_reasoning_effort", "medium")
    assert build_chat_model().reasoning_effort == "medium"

    monkeypatch.setattr(ai_settings, "llm_reasoning_effort", "none")
    assert build_chat_model().reasoning_effort is None


def test_gpt_6_agent_uses_effort_none_so_function_tools_are_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_settings, "llm_provider", "openai")
    monkeypatch.setattr(ai_settings, "openai_api_key", "key")
    monkeypatch.setattr(ai_settings, "agent_llm_model", "gpt-6-luna")
    monkeypatch.setattr(ai_settings, "llm_reasoning_effort", "high")

    model = build_chat_model()

    assert model.model_name == "gpt-6-luna"
    assert model.reasoning_effort == "none"
    assert model.temperature == 0.1


def test_gpt_5_nano_agent_uses_minimal_effort_and_no_temperature(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_settings, "llm_provider", "openai")
    monkeypatch.setattr(ai_settings, "openai_api_key", "key")
    monkeypatch.setattr(ai_settings, "agent_llm_model", "gpt-5-nano")

    model = build_chat_model()

    assert model.reasoning_effort == "minimal"
    assert model.temperature is None


def test_classic_openai_agent_model_is_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_settings, "llm_provider", "openai")
    monkeypatch.setattr(ai_settings, "openai_api_key", "key")
    monkeypatch.setattr(ai_settings, "agent_llm_model", "gpt-4o-mini")

    model = build_chat_model()

    assert model.reasoning_effort is None
    assert model.temperature == 0.1


def test_thought_signatures_survive_the_checkpoint_serializer() -> None:
    """Gemini 3 rejects the next tool round when these signatures are lost between turns."""
    key = "__gemini_function_call_thought_signatures__"
    message = AIMessage(
        content="",
        tool_calls=[{"name": "find_segments", "args": {"query": "ngan sach"}, "id": "call-1"}],
        additional_kwargs={key: {"call-1": b"\x00\x01binary-signature", "call-2": "base64-signature"}},
    )

    serde = JsonPlusSerializer()
    restored = serde.loads_typed(serde.dumps_typed(message))

    assert restored.additional_kwargs[key] == message.additional_kwargs[key]
    assert restored.tool_calls == message.tool_calls


@pytest.mark.skipif(not os.environ.get("AGENT_TEST_PG_URL"), reason="set AGENT_TEST_PG_URL for PostgreSQL checkpoints")
@pytest.mark.asyncio
async def test_postgres_checkpointer_persists_conversations_in_its_own_schema() -> None:
    import psycopg

    from app.agent.checkpoint import open_checkpointer
    from tests.agent_fakes import FakeBackend as Backend

    url = os.environ["AGENT_TEST_PG_URL"]
    thread = f"thread-{uuid.uuid4().hex[:12]}"

    async def run_turn(saver, message: str, model: ScriptedChatModel) -> None:
        runner = AgentTurnRunner(build_graph(model, ALL_TOOLS, saver), 8)
        from app.agent.runner import AgentTurnRequest

        req = AgentTurnRequest(thread, str(uuid.uuid4()), str(uuid.uuid4()), message, 0)
        async for _ in runner.run(req, Backend()):
            pass

    first = ScriptedChatModel(replies=[AIMessage(content="Một.")], seen=[])
    async with open_checkpointer(url) as saver:
        await run_turn(saver, "câu một", first)

    second = ScriptedChatModel(replies=[AIMessage(content="Hai.")], seen=[])
    async with open_checkpointer(url) as saver:
        await run_turn(saver, "câu hai", second)

    assert any("câu một" in str(m.content) for m in second.seen[0]), "history survived a new connection pool"
    async with await psycopg.AsyncConnection.connect(url, autocommit=True) as connection:
        rows = await (await connection.execute(
            "SELECT table_schema FROM information_schema.tables WHERE table_name = 'checkpoints'"
        )).fetchall()
    assert [r[0] for r in rows] == ["langgraph"]
