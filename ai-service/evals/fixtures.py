"""Loading of the transcript fixtures built by ``scripts/agent_eval/build_fixtures.py``."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

DEFAULT_ROOT = Path(__file__).resolve().parents[2] / "data" / "fixtures" / "haveasip117"


@dataclass(frozen=True)
class Fixture:
    """One transcript fixture.

    Attributes:
        name: Fixture name such as ``typo``.
        segments: Segment dicts (``index``, ``speaker``, ``start``, ``end``, ``text``) in transcript order.
        summary: ``executive_summary`` and ``key_points`` the seeded meeting starts with.
        extras: Everything else the builder stored (``typo_map``, ``must_mask``, ``pii``, ``action_items``...).
    """

    name: str
    segments: tuple[dict[str, Any], ...]
    summary: dict[str, Any]
    extras: dict[str, Any] = field(default_factory=dict)

    @property
    def typo_map(self) -> dict[int, dict[str, str]]:
        """Injected typos keyed by segment index."""
        return {int(k): v for k, v in self.extras.get("typo_map", {}).items()}

    def golden_text(self, index: int) -> str:
        """The correct text of a segment: the pre-typo text when a typo was injected."""
        entry = self.typo_map.get(index)
        return entry["golden"] if entry else str(self.segments[index]["text"])

    def indexes(self, key: str) -> set[int]:
        """Resolve one target expression to segment indexes.

        Args:
            key: ``typo_map``, ``must_mask``, ``may_mask``, ``assigner``, ``presenter``, ``speaker:X``,
                ``range:A-B`` (seconds), or ``a@b`` for the intersection of two expressions.

        Returns:
            Segment indexes.

        Raises:
            KeyError: If the expression is unknown.
        """
        parts = [self._single(part) for part in key.split("@")]
        result = parts[0]
        for other in parts[1:]:
            result = result & other
        return result

    def _single(self, key: str) -> set[int]:
        if key == "typo_map":
            return set(self.typo_map)
        if key in ("must_mask", "may_mask", "assigner", "presenter"):
            return {int(i) for i in self.extras[key]}
        if key.startswith("speaker:"):
            label = key.split(":", 1)[1]
            return {int(s["index"]) for s in self.segments if s["speaker"] == label}
        match = re.fullmatch(r"range:(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)", key)
        if match:
            low, high = float(match.group(1)), float(match.group(2))
            return {int(s["index"]) for s in self.segments if s["start"] < high and s["end"] > low}
        raise KeyError(key)

    def resolve(self, targets: Any) -> set[int]:
        """Resolve a mixed list of indexes and expressions, or a single expression."""
        items = [targets] if isinstance(targets, (int, str)) else list(targets)
        result: set[int] = set()
        for item in items:
            result |= {item} if isinstance(item, int) else self.indexes(item)
        return result


def fixtures_root() -> Path:
    """Directory holding the fixture JSON files (``MVA_FIXTURES`` overrides the default)."""
    return Path(os.environ.get("MVA_FIXTURES", DEFAULT_ROOT))


def load_fixture(name: str, root: Path | None = None) -> Fixture:
    """Load a fixture by name.

    Args:
        name: One of the fixture names listed in ``evals.model.FIXTURES``.
        root: Directory with the JSON files; defaults to :func:`fixtures_root`.

    Returns:
        The parsed fixture.

    Raises:
        FileNotFoundError: If the fixture has not been built.
    """
    path = (root or fixtures_root()) / f"{name}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    extras = {k: v for k, v in data.items() if k not in ("segments", "summary")}
    return Fixture(name, tuple(data["segments"]), data.get("summary", {}), extras)
