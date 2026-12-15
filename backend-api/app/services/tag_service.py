import re
import uuid
from collections.abc import Iterable, Sequence

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.models.meeting import MeetingModel
from app.models.project import ProjectMeetingModel, ProjectMemberModel, ProjectModel
from app.models.tag import MeetingTagModel, TagModel
from app.services.workspace_search.ranking import fold

MAX_TAGS_PER_MEETING = 10
_NON_SLUG = re.compile(r"[^a-z0-9]+")


def slugify(label: str) -> str:
    """Turn a human label into a tag slug: folded, lower-case, hyphen separated.

    Args:
        label: Text the user typed, with or without ``#``.

    Returns:
        The slug, for example ``Giao ban`` becomes ``giao-ban``.

    Raises:
        ValidationFailedError: If nothing usable remains.
    """
    slug = _NON_SLUG.sub("-", fold(label.lstrip("#"))).strip("-")[:60]
    if not slug:
        raise ValidationFailedError("A tag needs at least one letter or digit.", code="TAG_INVALID")
    return slug


class TagService:
    """Workspace and project tags attached to meetings."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
        """
        self.session = session

    async def ensure(
        self, owner_id: uuid.UUID, labels: Iterable[str], project_id: uuid.UUID | None = None
    ) -> list[TagModel]:
        """Find or create tags by label.

        Args:
            owner_id: User creating missing tags.
            labels: Labels as typed.
            project_id: Project owning the tags, or None for workspace tags.

        Returns:
            One tag per distinct slug, in input order.
        """
        tags: dict[str, TagModel] = {}
        for label in labels:
            slug = slugify(label)
            if slug in tags:
                continue
            tag = await self._find(slug, project_id, owner_id)
            if tag is None:
                tag = TagModel(
                    owner_scope="project" if project_id else "workspace",
                    project_id=project_id,
                    created_by=owner_id,
                    name=slug,
                    label=label.lstrip("#").strip()[:80] or slug,
                )
                try:
                    async with self.session.begin_nested():
                        self.session.add(tag)
                        await self.session.flush()
                except IntegrityError:
                    tag = await self._find(slug, project_id, owner_id)
                    if tag is None:
                        raise
            tags[slug] = tag
        return list(tags.values())

    async def set_for_meeting(
        self, meeting: MeetingModel, tags: Sequence[TagModel], source: str = "user"
    ) -> list[TagModel]:
        """Replace the tags of a meeting.

        Args:
            meeting: Meeting to tag.
            tags: Complete new tag set.
            source: ``user`` or ``ai``, remembered per link.

        Returns:
            The tags now attached.

        Raises:
            ValidationFailedError: If more than ``MAX_TAGS_PER_MEETING`` tags are given.
        """
        if len(tags) > MAX_TAGS_PER_MEETING:
            raise ValidationFailedError(
                f"A meeting can have at most {MAX_TAGS_PER_MEETING} tags.", code="TAG_LIMIT"
            )
        await self.session.execute(
            delete(MeetingTagModel).where(MeetingTagModel.meeting_id == meeting.id)
        )
        for tag in tags:
            self.session.add(MeetingTagModel(meeting_id=meeting.id, tag_id=tag.id, source=source))
        await self.session.flush()
        return list(tags)

    async def add_to_meeting(
        self, meeting: MeetingModel, tags: Sequence[TagModel], source: str = "user"
    ) -> None:
        """Attach tags without removing the existing ones."""
        existing = set(
            await self.session.scalars(
                select(MeetingTagModel.tag_id).where(MeetingTagModel.meeting_id == meeting.id)
            )
        )
        for tag in tags:
            if tag.id not in existing:
                self.session.add(MeetingTagModel(meeting_id=meeting.id, tag_id=tag.id, source=source))
        await self.session.flush()

    async def for_meetings(self, meeting_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, list[TagModel]]:
        """Tags of several meetings with one query."""
        if not meeting_ids:
            return {}
        rows = await self.session.execute(
            select(MeetingTagModel.meeting_id, TagModel)
            .join(TagModel, TagModel.id == MeetingTagModel.tag_id)
            .where(MeetingTagModel.meeting_id.in_(meeting_ids))
            .order_by(TagModel.name)
        )
        result: dict[uuid.UUID, list[TagModel]] = {}
        for meeting_id, tag in rows:
            result.setdefault(meeting_id, []).append(tag)
        return result

    async def list_visible(self, user_id: uuid.UUID, project_ids: Sequence[uuid.UUID]) -> list[TagModel]:
        """Workspace tags the user created plus tags of the given projects."""
        rows = await self.session.scalars(
            select(TagModel)
            .where(
                (TagModel.created_by == user_id) & TagModel.project_id.is_(None)
                | TagModel.project_id.in_(project_ids)
            )
            .order_by(TagModel.name)
        )
        return list(rows)

    async def get_owned(self, tag_id: uuid.UUID, user_id: uuid.UUID) -> TagModel:
        """Load a tag created by the user.

        Raises:
            NotFoundError: If the tag does not exist or belongs to someone else.
        """
        tag = await self.session.scalar(
            select(TagModel).where(TagModel.id == tag_id, TagModel.created_by == user_id)
        )
        if tag is None:
            raise NotFoundError("Tag not found.", code="TAG_NOT_FOUND")
        return tag

    async def project_ids(self, user_id: uuid.UUID) -> list[uuid.UUID]:
        """Return the user's active project memberships."""
        return list(
            await self.session.scalars(
                select(ProjectMemberModel.project_id)
                .join(ProjectModel)
                .where(
                    ProjectMemberModel.user_id == user_id,
                    ProjectModel.deleted_at.is_(None),
                )
            )
        )

    async def create(self, user_id: uuid.UUID, label: str, project_id: uuid.UUID | None) -> TagModel:
        """Create or reuse an authorized tag."""
        if project_id is not None:
            await self._require_project_edit(project_id, user_id)
        return (await self.ensure(user_id, [label], project_id))[0]

    async def rename(self, tag_id: uuid.UUID, user_id: uuid.UUID, label: str) -> TagModel:
        """Rename a tag owned by the caller."""
        tag = await self.get_owned(tag_id, user_id)
        if tag.project_id is not None:
            await self._require_project_edit(tag.project_id, user_id)
        slug = slugify(label)
        existing = await self._find(slug, tag.project_id, user_id)
        if existing is not None and existing.id != tag.id:
            raise ConflictError("A tag with that name exists.", code="TAG_ALREADY_EXISTS")
        tag.name, tag.label = slug, label.strip()
        await self.session.flush()
        return tag

    async def remove(self, tag_id: uuid.UUID, user_id: uuid.UUID) -> None:
        """Delete a tag owned by the caller and remove its links."""
        tag = await self.get_owned(tag_id, user_id)
        if tag.project_id is not None:
            await self._require_project_edit(tag.project_id, user_id)
        await self.session.execute(delete(MeetingTagModel).where(MeetingTagModel.tag_id == tag.id))
        await self.session.delete(tag)
        await self.session.flush()

    async def replace_visible(
        self,
        meeting: MeetingModel,
        user_id: uuid.UUID,
        tag_ids: list[uuid.UUID],
    ) -> list[TagModel]:
        """Attach only the caller's tags or tags from the meeting's project."""
        project_id = await self.session.scalar(
            select(ProjectMeetingModel.project_id).where(ProjectMeetingModel.meeting_id == meeting.id)
        )
        if project_id not in await self.project_ids(user_id):
            project_id = None
        visible = {
            tag.id: tag for tag in await self.list_visible(user_id, [project_id] if project_id else [])
        }
        visible.update(
            {tag.id: tag for tag in (await self.for_meetings([meeting.id])).get(meeting.id, [])}
        )
        if any(tag_id not in visible for tag_id in tag_ids):
            raise NotFoundError("Tag not found.", code="TAG_NOT_FOUND")
        return await self.set_for_meeting(
            meeting, [visible[tag_id] for tag_id in dict.fromkeys(tag_ids)]
        )

    async def _require_project_edit(self, project_id: uuid.UUID, user_id: uuid.UUID) -> None:
        role = await self.session.scalar(
            select(ProjectMemberModel.role)
            .join(ProjectModel)
            .where(
                ProjectModel.id == project_id,
                ProjectModel.deleted_at.is_(None),
                ProjectMemberModel.user_id == user_id,
            )
        )
        if role not in {"owner", "editor"}:
            raise NotFoundError("Project not found.", code="PROJECT_NOT_FOUND")

    async def _find(
        self, slug: str, project_id: uuid.UUID | None, owner_id: uuid.UUID
    ) -> TagModel | None:
        statement = select(TagModel).where(TagModel.name == slug, TagModel.project_id == project_id)
        if project_id is None:
            statement = statement.where(TagModel.created_by == owner_id)
        return await self.session.scalar(statement)
