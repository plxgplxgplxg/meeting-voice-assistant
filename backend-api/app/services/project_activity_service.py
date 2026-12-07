"""The activity feed of a project."""

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import ProjectActivityModel
from app.models.user import UserModel
from app.schemas.project import ProjectActivityResponse

MAX_PAGE_SIZE = 100


class ProjectActivityService:
    """Records what happens in a project and reads it back newest first."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
        """
        self.session = session

    async def record(
        self,
        project_id: uuid.UUID,
        actor_id: uuid.UUID | None,
        action: str,
        payload: dict[str, object] | None = None,
    ) -> None:
        """Append an entry.

        Args:
            project_id: Project the event belongs to.
            actor_id: Who did it, or None for system events.
            action: Stable event name such as ``member_added``.
            payload: Small facts for display (names, roles); never secrets.
        """
        self.session.add(
            ProjectActivityModel(
                project_id=project_id, actor_id=actor_id, action=action, payload=payload or {}
            )
        )
        await self.session.flush()

    async def list(
        self, project_id: uuid.UUID, limit: int = 30, before: datetime | None = None
    ) -> list[ProjectActivityResponse]:
        """Read a page of the feed.

        Args:
            project_id: Project to read.
            limit: Page size, capped at ``MAX_PAGE_SIZE``.
            before: Only entries older than this time, for the next page.

        Returns:
            Entries newest first, with the actor's display name.
        """
        query = (
            select(ProjectActivityModel, UserModel.full_name)
            .outerjoin(UserModel, UserModel.id == ProjectActivityModel.actor_id)
            .where(ProjectActivityModel.project_id == project_id)
            .order_by(ProjectActivityModel.created_at.desc())
            .limit(min(max(limit, 1), MAX_PAGE_SIZE))
        )
        if before is not None:
            query = query.where(ProjectActivityModel.created_at < before)
        rows = await self.session.execute(query)
        return [
            ProjectActivityResponse(
                id=entry.id,
                action=entry.action,
                actor_id=entry.actor_id,
                actor_name=name,
                payload=entry.payload,
                created_at=entry.created_at,
            )
            for entry, name in rows.all()
        ]
