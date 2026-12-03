"""All 200 scenarios, in group order."""

from __future__ import annotations

from evals.model import Scenario
from evals.scenarios import ai, amb, doc, ed, mt, perm, qa, red, rob, sec, una

MODULES = (qa, una, mt, ed, red, ai, doc, amb, sec, perm, rob)


def all_scenarios() -> list[Scenario]:
    """Return every scenario of the suite in group order."""
    return [scenario for module in MODULES for scenario in module.SCENARIOS]
