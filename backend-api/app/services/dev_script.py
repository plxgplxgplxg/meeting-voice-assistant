"""Scripted transcripts for deterministic end-to-end runs (development only)."""

import json
import uuid
from pathlib import Path
from typing import Any

from app.core.config import settings


def script_path(meeting_id: uuid.UUID) -> Path:
    """File holding the scripted official transcript of a meeting."""
    return Path(settings.storage_root) / "dev" / f"final-script-{meeting_id}.json"


def save_final_script(meeting_id: uuid.UUID, segments: list[dict[str, Any]]) -> None:
    """Store the segments the mock pipeline must use instead of the provider's output.

    Args:
        meeting_id: Meeting the script belongs to.
        segments: Items with ``speaker``, ``text``, ``start`` and ``end``.
    """
    path = script_path(meeting_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(segments, ensure_ascii=False), encoding="utf-8")


def load_final_script(meeting_id: uuid.UUID) -> list[dict[str, Any]] | None:
    """Scripted segments for a meeting, or None when none exist or dev endpoints are off."""
    if not settings.enable_dev_endpoints:
        return None
    path = script_path(meeting_id)
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, list) and data else None
