"""Reasoning-effort rules of OpenAI reasoning models (gpt-5, gpt-6, o-series).

Reasoning models spend hidden "reasoning tokens" (billed as output) and reject some
parameters that classic chat models accept. These pure helpers decide which
``reasoning_effort`` to send and whether ``temperature`` may be sent with it.
"""

# Most specific prefix first. The first effort of each tuple is the lowest the family supports.
_EFFORTS_BY_PREFIX: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (("gpt-6", "gpt-5."), ("none", "low", "medium", "high")),
    (("gpt-5",), ("minimal", "low", "medium", "high")),
    (("o1", "o3", "o4"), ("low", "medium", "high")),
)


def supported_reasoning_efforts(model: str) -> tuple[str, ...] | None:
    """Return the reasoning efforts an OpenAI model accepts, lowest first.

    Args:
        model: OpenAI model name, for example ``gpt-6-luna`` or ``gpt-4o-mini``.

    Returns:
        The accepted efforts, or None when the model is not a reasoning model and must
        not receive ``reasoning_effort`` at all.
    """
    name = model.strip().lower()
    for prefixes, efforts in _EFFORTS_BY_PREFIX:
        if name.startswith(prefixes):
            return efforts
    return None


def openai_reasoning_effort(
    model: str, configured: str = "", *, needs_tools: bool = False
) -> str | None:
    """Choose the ``reasoning_effort`` to send to an OpenAI model.

    The lowest supported effort keeps latency and cost close to a classic chat model.
    It is mandatory when ``needs_tools`` is set, because Chat Completions rejects
    function tools on gpt-6 models unless the effort is ``none``.

    Args:
        model: OpenAI model name.
        configured: Value of ``LLM_REASONING_EFFORT``; empty or unsupported for the
            model means "use the lowest supported effort".
        needs_tools: Whether the request carries function tools (the agent).

    Returns:
        The effort to send, or None for models that are not reasoning models.
    """
    supported = supported_reasoning_efforts(model)
    if supported is None:
        return None
    if needs_tools or configured not in supported:
        return supported[0]
    return configured


def accepts_temperature(reasoning_effort: str | None) -> bool:
    """Tell whether ``temperature`` may be sent together with a reasoning effort.

    Args:
        reasoning_effort: Effort being sent, or None for a non-reasoning model.

    Returns:
        True for non-reasoning models and for effort ``none``; the other efforts only
        accept the provider default temperature.
    """
    return reasoning_effort is None or reasoning_effort == "none"
