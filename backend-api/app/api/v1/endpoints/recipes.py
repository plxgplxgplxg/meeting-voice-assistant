from typing import Literal

from fastapi import APIRouter

from app.api.deps import CurrentUser
from app.services.assistant.recipes import RECIPES, Recipe

router = APIRouter(prefix="/agent", tags=["Assistant recipes"])


@router.get("/recipes", response_model=list[Recipe])
async def list_recipes(
    _user: CurrentUser, scope: Literal["live", "one", "many"] | None = None
) -> list[Recipe]:
    """List the available bilingual recipe shortcuts."""
    return [recipe for recipe in RECIPES if scope is None or recipe.scope == scope]
