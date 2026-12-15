from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.api.deps import AccessPolicy, AIClient, CurrentUser, DbSession, Ephemeral
from app.schemas.search import SearchResponse
from app.services.search.service import SearchService

router = APIRouter(tags=["Search"])


def get_search(db: DbSession, policy: AccessPolicy, ai: AIClient, store: Ephemeral) -> SearchService:
    """Provide search with the request's transaction and visibility policy."""
    return SearchService(db, policy, ai, store)


@router.get("/search", response_model=SearchResponse)
async def search_workspace(
    user: CurrentUser,
    service: Annotated[SearchService, Depends(get_search)],
    q: Annotated[str, Query(max_length=300)] = "",
    scope: Annotated[str, Query(max_length=64)] = "all",
    mode: Literal["lexical", "hybrid"] = "hybrid",
    limit: Annotated[int, Query(ge=1, le=20)] = 10,
) -> SearchResponse:
    """Search meetings, transcript moments, and tasks visible to the caller."""
    return await service.search(user.id, q, scope, mode, limit)
