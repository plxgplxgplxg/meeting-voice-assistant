import pytest

from app.core.reasoning import (
    accepts_temperature,
    openai_reasoning_effort,
    supported_reasoning_efforts,
)


@pytest.mark.parametrize("model", ["gpt-4o-mini", "gpt-4.1", "gemini-3.6-flash", "", "text-embedding-3-small"])
def test_classic_chat_models_get_no_reasoning_effort(model: str) -> None:
    assert supported_reasoning_efforts(model) is None
    assert openai_reasoning_effort(model, "low") is None
    assert openai_reasoning_effort(model, "", needs_tools=True) is None


@pytest.mark.parametrize(
    ("model", "lowest"),
    [
        ("gpt-6-luna", "none"),
        ("GPT-6-Sol", "none"),
        ("gpt-5.4-nano", "none"),
        ("gpt-5", "minimal"),
        ("gpt-5-mini", "minimal"),
        ("gpt-5-nano", "minimal"),
        ("o3", "low"),
        ("o4-mini", "low"),
    ],
)
def test_empty_configuration_means_the_lowest_effort_the_family_supports(model: str, lowest: str) -> None:
    assert openai_reasoning_effort(model, "") == lowest


def test_a_supported_configured_effort_is_kept_for_plain_requests() -> None:
    assert openai_reasoning_effort("gpt-6-luna", "medium") == "medium"
    assert openai_reasoning_effort("gpt-5-nano", "low") == "low"


def test_an_effort_the_model_rejects_falls_back_to_its_lowest() -> None:
    """gpt-5-nano answers HTTP 400 to ``none``, so it must be replaced by ``minimal``."""
    assert openai_reasoning_effort("gpt-5-nano", "none") == "minimal"
    assert openai_reasoning_effort("o3", "minimal") == "low"


def test_tool_requests_always_use_the_lowest_effort() -> None:
    assert openai_reasoning_effort("gpt-6-luna", "high", needs_tools=True) == "none"
    assert openai_reasoning_effort("gpt-5-nano", "high", needs_tools=True) == "minimal"


def test_temperature_is_only_allowed_for_classic_models_and_effort_none() -> None:
    assert accepts_temperature(None) is True
    assert accepts_temperature("none") is True
    assert accepts_temperature("minimal") is False
    assert accepts_temperature("low") is False
