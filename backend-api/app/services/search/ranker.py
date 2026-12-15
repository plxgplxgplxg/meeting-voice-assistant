"""Fuse lexical and semantic ranks with request-specific boosts."""

import math
import uuid
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from app.services.workspace_search.ranking import reciprocal_rank_fusion


def rank(
    lists: Sequence[Sequence[Mapping[str, Any]]],
    now: datetime,
    project_id: uuid.UUID | None,
    limit: int,
) -> list[dict[str, Any]]:
    """Rank unique results in one group using reciprocal rank and contextual boosts."""
    hits = {str(row["result_id"]): row for rows in lists for row in rows}
    fused = reciprocal_rank_fusion([[str(row["result_id"]) for row in rows] for rows in lists])
    results = []
    for key, rank_score in fused:
        hit = hits[key]
        days = max(0.0, (now - hit["created_at"]).total_seconds() / 86400)
        boost = 0.1 * math.exp(-days / 30)
        if project_id is not None and hit["project_id"] == project_id:
            boost += 0.15
        if hit["participated"]:
            boost += 0.10
        results.append({**hit, "score": rank_score * 60 + boost})
    results.sort(key=lambda row: (-row["score"], str(row["result_id"])))
    return results[:limit]
