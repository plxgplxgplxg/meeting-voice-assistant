"""Permission-scoped search orchestration."""

import uuid
from dataclasses import asdict
from time import perf_counter

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.ai_service_client import AIServiceClient
from app.core.clock import agent_now
from app.core.config import settings
from app.core.ephemeral_store import EphemeralStore
from app.core.errors import AIUnavailableError, ValidationFailedError
from app.models.project import ProjectMemberModel, ProjectModel
from app.schemas.search import SearchResponse
from app.services.access_policy import MeetingAccessPolicy
from app.services.search.lexical import candidates, lexical_query
from app.services.search.query_parser import parse
from app.services.search.ranker import rank
from app.services.search.semantic import query_embedding, semantic_query

logger = structlog.get_logger(__name__)


def parse_scope(scope: str) -> tuple[uuid.UUID | None, uuid.UUID | None]:
    """Resolve a search scope into optional project and meeting IDs."""
    if scope == "all":
        return None, None
    kind, _, value = scope.partition(":")
    try:
        identifier = uuid.UUID(value)
    except ValueError as exc:
        raise ValidationFailedError("Invalid search scope.", code="SEARCH_SCOPE_INVALID") from exc
    if kind == "project":
        return identifier, None
    if kind == "meeting":
        return None, identifier
    raise ValidationFailedError("Invalid search scope.", code="SEARCH_SCOPE_INVALID")


class SearchService:
    """Retrieve and rank matches visible to a signed-in user."""

    def __init__(
        self,
        db: AsyncSession,
        policy: MeetingAccessPolicy,
        ai: AIServiceClient,
        store: EphemeralStore,
    ) -> None:
        self.db, self.policy, self.ai, self.store = db, policy, ai, store

    async def search(
        self, user_id: uuid.UUID, query: str, scope: str, mode: str, limit: int
    ) -> SearchResponse:
        """Return lexical matches and optionally fuse them with semantic moments."""
        started = perf_counter()
        project, meeting = parse_scope(scope)
        projects = dict(
            (
                await self.db.execute(
                    select(ProjectModel.id, ProjectModel.name)
                    .join(ProjectMemberModel)
                    .where(
                        ProjectMemberModel.user_id == user_id,
                        ProjectModel.deleted_at.is_(None),
                    ),
                )
            )
            .all()
        )
        now = agent_now()
        parsed = parse(query, now, projects=projects)
        visible = candidates(self.policy, user_id, parsed, project, meeting)
        lexical = []
        dense = []
        lexical_start = perf_counter()
        if parsed.text or parsed.has_filters:
            lexical = (await self.db.execute(lexical_query(visible, parsed.text, 20))).mappings().all()
        lexical_ms = (perf_counter() - lexical_start) * 1000
        semantic_start = perf_counter()
        if parsed.text and mode == "hybrid" and settings.search_hybrid_enabled:
            try:
                vector = await query_embedding(self.ai, self.store, parsed.text)
            except AIUnavailableError:
                logger.warning("search_embedding_unavailable")
                vector = None
            if vector:
                dense = (await self.db.execute(semantic_query(visible, vector))).mappings().all()
                dense = [row for row in dense if row["score"] > 0]
        groups = {
            kind: rank(
                [[row for row in lexical if row["kind"] == kind], dense if kind == "moments" else []],
                now,
                project,
                limit,
            )
            for kind in ("meetings", "moments", "tasks")
        }
        return SearchResponse.model_validate(
            {
                "parsed": asdict(parsed),
                "groups": groups,
                "took_ms": {
                    "lexical": lexical_ms,
                    "semantic": (perf_counter() - semantic_start) * 1000,
                    "total": (perf_counter() - started) * 1000,
                },
            }
        )
