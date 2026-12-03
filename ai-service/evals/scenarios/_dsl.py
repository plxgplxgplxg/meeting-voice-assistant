"""Small helpers that keep the scenario definitions short."""

from __future__ import annotations

from typing import Any

from evals.model import GROUPS, Check, Scenario, Turn, Variant


def T(user: str, ui: dict[str, Any] | None = None, approve: bool = False, goal: str | None = None) -> Turn:
    """Build a turn."""
    return Turn(user=user, ui_context=ui, sim_goal=goal, approve=approve)


def V(user: str, *style: str) -> Variant:
    """Build a style variant."""
    return Variant(user=user, style=tuple(style))


def S(
    id: str,
    req: str,
    fixture: str,
    style: str,
    turns: str | Turn | list[str | Turn],
    checks: list[Check],
    calls_tool: bool,
    *,
    user: str = "PRO",
    variants: list[Variant] | None = None,
    note: str = "",
    setup: tuple[str, ...] = (),
    critical: bool = False,
    trials: int = 3,
) -> Scenario:
    """Build a scenario.

    Args:
        id: Scenario id; its prefix is the group.
        req: Space separated requirement ids.
        fixture: Transcript fixture name.
        style: Space separated style tags of the first user message.
        turns: One message, one Turn, or a list of them.
        checks: Expectations.
        calls_tool: Whether a correct agent calls at least one tool.
        user: Account key.
        variants: The same intent in other styles.
        note: Intent and the typical wrong behaviour.
        setup: Preparation steps.
        critical: Must pass in every trial.
        trials: Runs per scenario (reduced only for very expensive fixtures).

    Returns:
        The scenario.

    Raises:
        ValueError: If the group prefix is unknown.
    """
    group = id.split("-")[0]
    if group not in GROUPS:
        raise ValueError(f"unknown group in {id}")
    items = turns if isinstance(turns, list) else [turns]
    built = tuple(t if isinstance(t, Turn) else Turn(user=t) for t in items)
    return Scenario(
        id=id, group=group, req=tuple(req.split()), fixture=fixture, user=user,
        style=tuple(style.split()), turns=built, checks=tuple(checks), calls_tool=calls_tool,
        variants=tuple(variants or ()), note=note, setup=setup, critical=critical, trials=trials,
    )
