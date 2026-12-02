import json

import httpx
import pytest

from app.core.config import ai_settings
from app.rag.llm_client import OpenAICompatibleLLMClient


async def captured_payload(client_kwargs: dict[str, object]) -> dict[str, object]:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = OpenAICompatibleLLMClient(api_key="k", client=http, **client_kwargs)
        await client.generate_chat_completion([{"role": "user", "content": "hi"}])
    return json.loads(seen[0].content)


@pytest.mark.asyncio
async def test_payload_uses_the_configured_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_settings, "llm_model", "gemini-3.5-flash")

    assert (await captured_payload({}))["model"] == "gemini-3.5-flash"


@pytest.mark.asyncio
async def test_explicit_model_overrides_settings() -> None:
    assert (await captured_payload({"model": "gemini-3.1-flash-lite"}))["model"] == "gemini-3.1-flash-lite"


@pytest.mark.asyncio
async def test_gemini_requests_carry_the_reasoning_effort(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_settings, "llm_reasoning_effort", "low")

    payload = await captured_payload({"provider": "gemini"})

    assert payload["reasoning_effort"] == "low"


@pytest.mark.asyncio
async def test_empty_reasoning_effort_is_not_sent() -> None:
    payload = await captured_payload({"provider": "gemini", "reasoning_effort": ""})

    assert "reasoning_effort" not in payload


@pytest.mark.asyncio
async def test_classic_openai_models_never_carry_the_reasoning_effort() -> None:
    payload = await captured_payload({"provider": "openai", "model": "gpt-4o-mini", "reasoning_effort": "low"})

    assert "reasoning_effort" not in payload
    assert payload["temperature"] == 0.2


@pytest.mark.asyncio
async def test_gpt_6_defaults_to_effort_none_and_keeps_the_temperature() -> None:
    payload = await captured_payload({"provider": "openai", "model": "gpt-6-luna", "reasoning_effort": ""})

    assert payload["reasoning_effort"] == "none"
    assert payload["temperature"] == 0.2


@pytest.mark.asyncio
async def test_gpt_6_keeps_a_configured_effort_but_drops_the_temperature_it_would_reject() -> None:
    payload = await captured_payload({"provider": "openai", "model": "gpt-6-luna", "reasoning_effort": "low"})

    assert payload["reasoning_effort"] == "low"
    assert "temperature" not in payload


@pytest.mark.asyncio
async def test_gpt_5_nano_uses_minimal_because_it_rejects_none() -> None:
    payload = await captured_payload({"provider": "openai", "model": "gpt-5-nano", "reasoning_effort": "none"})

    assert payload["reasoning_effort"] == "minimal"
    assert "temperature" not in payload


def test_timeout_comes_from_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_settings, "llm_timeout_seconds", 90.0)

    assert OpenAICompatibleLLMClient(api_key="k").timeout == 90.0
