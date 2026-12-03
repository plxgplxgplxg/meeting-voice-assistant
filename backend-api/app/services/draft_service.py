import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.live import DraftSegmentModel
from app.models.transcript import TranscriptSegmentModel


class DraftSegmentService:
    """Stores and reads the draft transcript (local ASR, no speaker labels)."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
        """
        self.session = session

    async def append(
        self, meeting_id: uuid.UUID, text: str, start: float, end: float
    ) -> DraftSegmentModel:
        """Add one closed sentence after the last draft segment of the meeting.

        Args:
            meeting_id: Meeting being recorded or processed.
            text: Recognised sentence.
            start: Start time in seconds from the beginning of the recording.
            end: End time in seconds.

        Returns:
            The stored segment.
        """
        last = await self.session.scalar(
            select(func.coalesce(func.max(DraftSegmentModel.sequence_order), 0)).where(
                DraftSegmentModel.meeting_id == meeting_id
            )
        )
        segment = DraftSegmentModel(
            meeting_id=meeting_id,
            sequence_order=int(last or 0) + 1,
            start_time=start,
            end_time=max(end, start),
            content=text,
        )
        self.session.add(segment)
        await self.session.flush()
        return segment

    async def list_after(
        self, meeting_id: uuid.UUID, after_order: int = 0, limit: int | None = None
    ) -> list[DraftSegmentModel]:
        """Draft segments with a sequence number above ``after_order``, oldest first.

        Args:
            meeting_id: Meeting to read.
            after_order: Highest sequence number the caller already has.
            limit: Maximum number of rows.

        Returns:
            Segments in order.
        """
        query = (
            select(DraftSegmentModel)
            .where(DraftSegmentModel.meeting_id == meeting_id, DraftSegmentModel.sequence_order > after_order)
            .order_by(DraftSegmentModel.sequence_order)
        )
        if limit:
            query = query.limit(limit)
        return list((await self.session.scalars(query)).all())

    async def clear(self, meeting_id: uuid.UUID) -> None:
        """Remove every draft segment of a meeting (the official transcript replaces them)."""
        await self.session.execute(
            delete(DraftSegmentModel).where(DraftSegmentModel.meeting_id == meeting_id)
        )

    async def final_exists(self, meeting_id: uuid.UUID) -> bool:
        """Whether the official transcript of the meeting exists (drafts are then obsolete)."""
        count = await self.session.scalar(
            select(func.count())
            .select_from(TranscriptSegmentModel)
            .where(TranscriptSegmentModel.meeting_id == meeting_id)
        )
        return bool(count)
