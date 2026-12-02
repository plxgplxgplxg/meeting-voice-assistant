import pytest
from pydantic import ValidationError

from app.core.config import AISettings


def make_settings(**overrides: object) -> AISettings:
    return AISettings(_env_file=None, **overrides)


def test_model_defaults_follow_the_provider() -> None:
    assert make_settings().effective_llm_model == "gpt-4o-mini"
    assert make_settings(llm_provider="gemini").effective_llm_model == "gemini-3.6-flash"


def test_llm_model_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_MODEL", "gemini-3.5-flash")
    monkeypatch.setenv("AGENT_LLM_MODEL", "gemini-2.5-flash-lite")
    settings = AISettings(_env_file=None)

    assert settings.effective_llm_model == "gemini-3.5-flash"
    assert settings.effective_agent_model == "gemini-2.5-flash-lite"


def test_agent_model_falls_back_to_the_main_model() -> None:
    assert make_settings(llm_model="gemini-3.5-flash").effective_agent_model == "gemini-3.5-flash"


@pytest.mark.parametrize("field", ["llm_model", "agent_llm_model"])
def test_models_shut_down_by_the_provider_are_refused(field: str) -> None:
    with pytest.raises(ValidationError, match="shut down"):
        make_settings(**{field: "gemini-2.0-flash"})


def test_retired_model_check_is_case_insensitive() -> None:
    with pytest.raises(ValidationError, match="shut down"):
        make_settings(llm_model="Gemini-2.0-Flash-001")


def test_mock_engine_selects_fake_embeddings_unless_overridden() -> None:
    assert make_settings().effective_embedding_engine == "openai"
    assert make_settings(audio_pipeline_engine="mock").effective_embedding_engine == "fake"
    assert (
        make_settings(audio_pipeline_engine="mock", embedding_engine="openai").effective_embedding_engine
        == "openai"
    )
    assert make_settings(embedding_engine="fake").effective_embedding_engine == "fake"


def test_fake_embeddings_are_refused_in_production() -> None:
    production = {
        "environment": "production",
        "ai_service_token": "t" * 32,
        "minio_access_key": "a" * 20,
        "minio_secret_key": "b" * 32,
    }

    with pytest.raises(ValidationError, match="EMBEDDING_ENGINE=fake"):
        make_settings(embedding_engine="fake", **production)
    assert make_settings(**production).effective_embedding_engine == "openai"


def test_settings_read_the_repository_root_env_file_and_let_the_local_one_win(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service_dir = tmp_path / "ai-service"
    service_dir.mkdir()
    (tmp_path / ".env").write_text("LLM_MODEL=from-root\nAGENT_LLM_MODEL=from-root\n")
    (service_dir / ".env").write_text("AGENT_LLM_MODEL=from-service\n")
    for name in ("LLM_MODEL", "AGENT_LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(service_dir)

    settings = AISettings()

    assert settings.effective_llm_model == "from-root"
    assert settings.effective_agent_model == "from-service"
