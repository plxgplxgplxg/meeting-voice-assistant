from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from app.agent.fake import FakeAgentChatModel
from app.core.config import ai_settings
from app.core.errors import ProviderNotConfiguredError
from app.core.reasoning import accepts_temperature, openai_reasoning_effort

AGENT_TEMPERATURE = 0.1
GEMINI_REASONING_LEVELS = frozenset({"minimal", "low", "medium", "high"})


def build_chat_model() -> BaseChatModel:
    """Create the tool-calling chat model for the configured provider.

    Gemini uses its native client because Gemini 3 requires the ``thought_signature``
    of every tool call to be sent back on the next turn; the OpenAI-compatible
    client drops it and the second tool round fails with HTTP 400. OpenAI keeps
    ``ChatOpenAI``.

    Returns:
        The chat model, or a canned fake in development with the mock engine.

    Raises:
        ProviderNotConfiguredError: If the selected provider has no API key.
    """
    if ai_settings.use_mock_engine and not ai_settings.is_production:
        return FakeAgentChatModel()
    if not ai_settings.llm_api_key:
        raise ProviderNotConfiguredError(f"LLM provider not configured: {ai_settings.llm_provider}")
    if ai_settings.llm_provider.lower() == "gemini":
        return _build_gemini_model(ai_settings.effective_agent_model)
    return _build_openai_model(ai_settings.effective_agent_model)


def _build_gemini_model(model: str) -> BaseChatModel:
    """Create the native Gemini chat model.

    Temperature is left unset for Gemini 3 and later: Google advises against
    lowering it because it can cause loops and weaker reasoning.

    Args:
        model: Gemini model name.

    Returns:
        A ``ChatGoogleGenerativeAI`` bound to the configured API key.
    """
    options: dict[str, Any] = {
        "model": model,
        "api_key": SecretStr(ai_settings.llm_api_key),
        "timeout": ai_settings.llm_timeout_seconds,
        "max_retries": 1,
        "max_tokens": 4096,
    }
    if not model.lower().startswith("gemini-3"):
        options["temperature"] = AGENT_TEMPERATURE
    if ai_settings.llm_reasoning_effort in GEMINI_REASONING_LEVELS:
        options["reasoning_effort"] = ai_settings.llm_reasoning_effort
    return ChatGoogleGenerativeAI(**options)


def _build_openai_model(model: str) -> BaseChatModel:
    """Create the OpenAI chat model.

    Reasoning models (gpt-5, gpt-6, o-series) get the lowest supported
    ``reasoning_effort``: Chat Completions only allows function tools on gpt-6 models
    with effort ``none``. ``temperature`` is sent only where the model accepts it.

    Args:
        model: OpenAI model name.

    Returns:
        A streaming ``ChatOpenAI`` bound to the configured API key.
    """
    effort = openai_reasoning_effort(model, ai_settings.llm_reasoning_effort, needs_tools=True)
    options: dict[str, Any] = {
        "model": model,
        "api_key": SecretStr(ai_settings.llm_api_key),
        "base_url": ai_settings.llm_base_url,
        "streaming": True,
        "timeout": ai_settings.llm_timeout_seconds,
        "max_retries": 1,
        "max_tokens": 4096,
    }
    if effort:
        options["reasoning_effort"] = effort
    if accepts_temperature(effort):
        options["temperature"] = AGENT_TEMPERATURE
    return ChatOpenAI(**options)
