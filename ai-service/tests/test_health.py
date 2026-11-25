import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import ai_settings
from app.main import app


@pytest.mark.asyncio
async def test_health_reports_degraded_with_reasons_when_providers_are_missing() -> None:
    """Missing provider credentials are surfaced instead of reporting a false healthy state."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health")
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "degraded"
    assert "ASR provider not configured" in body["reasons"]
    assert "LLM provider not configured" in body["reasons"]


@pytest.mark.asyncio
async def test_health_is_healthy_when_everything_is_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_settings, "gladia_api_key", "key")
    monkeypatch.setattr(ai_settings, "gemini_api_key", "key")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        body = (await client.get("/health")).json()
    assert body == {
        "status": "healthy",
        "service": "ai-service",
        "reasons": [],
        "llm_model": "gemini-3.6-flash",
        "agent_llm_model": "gemini-3.6-flash",
    }


class LoadedEmbedder:
    is_loaded = True


@pytest.fixture
def app_state():
    snapshot = dict(app.state._state)
    app.state.embedder = LoadedEmbedder()
    app.state.embedder_error = None
    app.state.agent_runner = object()
    app.state.agent_error = None
    yield app.state
    app.state._state.clear()
    app.state._state.update(snapshot)


@pytest.mark.asyncio
async def test_liveness_never_depends_on_resources() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "ai-service"}


@pytest.mark.asyncio
async def test_ready_when_the_model_and_agent_exist(app_state) -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "service": "ai-service", "reasons": []}


@pytest.mark.asyncio
async def test_not_ready_while_the_embedding_model_is_loading(app_state) -> None:
    app_state.embedder = type("Loading", (), {"is_loaded": False})()
    app_state.embedder_error = "Embedding model 'x' is unavailable"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["reasons"] == ["Embedding model 'x' is unavailable"]


@pytest.mark.asyncio
async def test_not_ready_without_an_agent_runner(app_state) -> None:
    app_state.agent_runner = None
    app_state.agent_error = "LLM provider not configured: gemini"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["reasons"] == ["LLM provider not configured: gemini"]


@pytest.mark.asyncio
async def test_fake_embeddings_need_no_loaded_model(app_state, monkeypatch) -> None:
    monkeypatch.setattr(ai_settings, "audio_pipeline_engine", "mock")
    app_state.embedder = object()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health/ready")

    assert response.status_code == 200
