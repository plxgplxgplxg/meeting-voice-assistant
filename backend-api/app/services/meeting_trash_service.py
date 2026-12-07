import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta

import structlog
from sqlalchemy import select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.models.agent import MeetingArtifactModel
from app.models.audio_file import AudioFileModel
from app.models.meeting import MeetingModel
from app.models.user import UserModel
from app.services.storage_service import StorageService

logger = structlog.get_logger(__name__)

TRASH_RETENTION = timedelta(days=30)


class MeetingTrashService:
    """Move meetings to the trash, restore them and delete them for good.

    Only the creator manages a meeting, so only the creator sees it in the trash. A trashed
    meeting is hidden everywhere else and is removed for good after ``TRASH_RETENTION``.
    """

    def __init__(self, session: AsyncSession, storage: StorageService) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            storage: Object storage that holds the recordings and generated files.
        """
        self.session = session
        self.storage = storage

    async def trash(self, user: UserModel, meeting_ids: Sequence[uuid.UUID]) -> int:
        """Move the caller's meetings to the trash.

        Args:
            user: The signed-in user.
            meeting_ids: Meetings to move; ones the user did not create are skipped.

        Returns:
            Number of meetings moved.
        """
        now = utc_now()
        meetings = await self._owned(user, meeting_ids, in_trash=False)
        for meeting in meetings:
            meeting.is_deleted = True
            meeting.deleted_at = now
        await self.session.flush()
        return len(meetings)

    async def list_deleted(self, user: UserModel) -> list[MeetingModel]:
        """List the caller's trashed meetings that can still be restored, newest first.

        Args:
            user: The signed-in user.

        Returns:
            Trashed meetings inside the retention period.
        """
        result = await self.session.scalars(
            select(MeetingModel)
            .where(
                MeetingModel.created_by == user.id,
                MeetingModel.is_deleted.is_(True),
                MeetingModel.deleted_at > utc_now() - TRASH_RETENTION,
            )
            .order_by(MeetingModel.deleted_at.desc())
        )
        return list(result.all())

    async def restore(self, user: UserModel, meeting_ids: Sequence[uuid.UUID]) -> int:
        """Bring trashed meetings back.

        Args:
            user: The signed-in user.
            meeting_ids: Meetings to restore; ones not in the user's trash are skipped.

        Returns:
            Number of meetings restored.
        """
        meetings = await self._owned(user, meeting_ids, in_trash=True)
        for meeting in meetings:
            meeting.is_deleted = False
            meeting.deleted_at = None
        await self.session.flush()
        return len(meetings)

    async def purge(self, user: UserModel, meeting_ids: Sequence[uuid.UUID]) -> int:
        """Delete trashed meetings for good, with their recordings and generated files.

        Args:
            user: The signed-in user.
            meeting_ids: Meetings to delete; ones not in the user's trash are skipped.

        Returns:
            Number of meetings deleted.
        """
        meetings = await self._owned(user, meeting_ids, in_trash=True)
        return await self._remove(meetings)

    async def purge_expired(self, now: datetime | None = None) -> int:
        """Delete every meeting whose trash retention ended, for all users.

        Args:
            now: Current time, injectable for tests.

        Returns:
            Number of meetings deleted.
        """
        cutoff = (now or utc_now()) - TRASH_RETENTION
        result = await self.session.scalars(
            select(MeetingModel).where(
                MeetingModel.is_deleted.is_(True), MeetingModel.deleted_at <= cutoff
            )
        )
        return await self._remove(list(result.all()))

    async def _owned(
        self, user: UserModel, meeting_ids: Sequence[uuid.UUID], *, in_trash: bool
    ) -> list[MeetingModel]:
        result = await self.session.scalars(
            select(MeetingModel).where(
                MeetingModel.id.in_(set(meeting_ids)),
                MeetingModel.created_by == user.id,
                MeetingModel.is_deleted.is_(in_trash),
                MeetingModel.deleted_at.is_not(None) if in_trash else true(),
            )
        )
        return list(result.all())

    async def _remove(self, meetings: Sequence[MeetingModel]) -> int:
        if not meetings:
            return 0
        ids = [meeting.id for meeting in meetings]
        audio = await self.session.scalars(
            select(AudioFileModel.storage_key).where(AudioFileModel.meeting_id.in_(ids))
        )
        artifacts = await self.session.scalars(
            select(MeetingArtifactModel.storage_key).where(MeetingArtifactModel.meeting_id.in_(ids))
        )
        keys = [*audio.all(), *artifacts.all()]
        for meeting in meetings:
            await self.session.delete(meeting)
        await self.session.flush()
        for key in keys:
            try:
                await self.storage.delete(key)
            except Exception:  # noqa: BLE001 - an orphaned object must not undo the deletion
                logger.warning("trash_storage_delete_failed", key=key)
        return len(meetings)
