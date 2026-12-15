"""Dense transcript retrieval and a bounded query embedding cache."""

import hashlib
import json
import math
from collections import OrderedDict

import structlog
from redis.exceptions import RedisError
from sqlalchemy import Select, func, literal, select

from app.clients.ai_service_client import AIServiceClient
from app.core.ephemeral_store import EphemeralStore
from app.models.meeting import MeetingModel
from app.models.transcript_chunk import EMBEDDING_DIMENSIONS, TranscriptChunkModel

logger = structlog.get_logger(__name__)
CACHE: OrderedDict[str, tuple[float, ...]] = OrderedDict()
CACHE_SIZE = 512
CACHE_TTL = 86400


def _valid_vector(value: object) -> bool:
    return (
        isinstance(value, (list, tuple))
        and len(value) == EMBEDDING_DIMENSIONS
        and all(isinstance(element, (int, float)) and math.isfinite(element) for element in value)
        and any(value)
    )


async def query_embedding(
    ai: AIServiceClient, store: EphemeralStore, query: str
) -> tuple[float, ...] | None:
    """Return a query embedding with process and Redis caches."""
    key = "search:embedding:v1:" + hashlib.sha256(query.encode()).hexdigest()
    if key in CACHE:
        CACHE.move_to_end(key)
        return CACHE[key]
    try:
        cached = json.loads(await store.get(key) or "null")
    except (RedisError, OSError, ValueError):
        cached = None
    if not _valid_vector(cached):
        vectors = await ai.embed([query], kind="query")
        if not vectors or not _valid_vector(vectors[0]):
            return None
        cached = vectors[0]
        try:
            await store.put(key, json.dumps(cached), CACHE_TTL)
        except (RedisError, OSError) as exc:
            logger.debug("search_embedding_cache_unavailable", error=type(exc).__name__)
    CACHE[key] = tuple(cached)
    if len(CACHE) > CACHE_SIZE:
        CACHE.popitem(last=False)
    return CACHE[key]


def semantic_query(scope: Select, vector: tuple[float, ...]) -> Select:
    """Select the nearest current transcript chunks in the same authorized scope."""
    visible = scope.subquery()
    chunk = TranscriptChunkModel
    distance = chunk.embedding.cosine_distance(list(vector))
    return (
        select(
            literal("moments").label("kind"),
            chunk.id.label("result_id"),
            visible.c.id.label("meeting_id"),
            func.left(chunk.text, 600).label("text"),
            chunk.start_time,
            (1 - distance).label("score"),
            visible.c.title.label("meeting_title"),
            visible.c.project_id,
            visible.c.project_name,
            visible.c.created_at,
            visible.c.participated,
        )
        .join(visible, chunk.meeting_id == visible.c.id)
        .join(MeetingModel, MeetingModel.id == visible.c.id)
        .where(
            chunk.transcript_revision == MeetingModel.transcript_revision,
            MeetingModel.index_status == "ready",
        )
        .order_by(distance)
        .limit(30)
    )
