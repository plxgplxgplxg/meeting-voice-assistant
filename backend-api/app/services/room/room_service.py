import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import ConflictError, NotFoundError, PermissionDeniedError
from app.models.live import DraftSegmentModel
from app.models.meeting import MeetingModel
from app.models.room import (
    AgendaItemModel,
    MeetingMessageModel,
    MeetingNoteModel,
    TranscriptHighlightModel,
)
from app.models.transcript import TranscriptSegmentModel
from app.models.user import UserModel
from app.schemas.room import AgendaItemIn
from app.services.redaction import visible_text
from app.services.room.room_events import RoomEvents

MESSAGE_PAGE = 50
QUOTE_LIMIT = 500


class NoteVersionConflictError(ConflictError):
    """The shared note changed since the client loaded it; carries the current note."""

    default_code = "NOTE_VERSION_CONFLICT"

    def __init__(self, current: MeetingNoteModel) -> None:
        """Initialize the error.

        Args:
            current: The note as it is stored now.
        """
        super().__init__("Someone else edited the note.", code=self.default_code)
        self.current = current
        self.extra = {"current": {"content": current.content, "version": current.version}}


class RoomService:
    """Chat, shared note, agenda and highlights of a meeting room."""

    def __init__(self, session: AsyncSession, room_events: RoomEvents | None = None) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            room_events: Room event writer; defaults to one on ``session``.
        """
        self.session = session
        self.room_events = room_events or RoomEvents(session)

    async def post_message(
        self, meeting: MeetingModel, author: UserModel, body: str, quote_segment_order: int | None
    ) -> MeetingMessageModel:
        """Add a chat message, optionally quoting a transcript line.

        Args:
            meeting: Meeting whose room receives the message.
            author: Sender.
            body: Message text.
            quote_segment_order: Order of the quoted line (draft while live, official afterwards).

        Returns:
            The stored message.
        """
        quote = await self._line_text(meeting, quote_segment_order)
        message = MeetingMessageModel(
            meeting_id=meeting.id,
            author_id=author.id,
            body=body.strip(),
            quote_segment_order=quote_segment_order if quote else None,
            quote_text=quote[:QUOTE_LIMIT] if quote else None,
        )
        self.session.add(message)
        await self.session.flush()
        await self.room_events.append(
            meeting.id, "chat.message", author.id, {"id": str(message.id)}
        )
        return message

    async def list_messages(
        self, meeting_id: uuid.UUID, before_id: uuid.UUID | None = None, limit: int = MESSAGE_PAGE
    ) -> list[MeetingMessageModel]:
        """Messages in chronological order, newest page first when paging backwards.

        Args:
            meeting_id: Room to read.
            before_id: Return only messages older than this one.
            limit: Page size.

        Returns:
            Up to ``limit`` messages, oldest first, excluding deleted ones.
        """
        query = select(MeetingMessageModel).where(
            MeetingMessageModel.meeting_id == meeting_id, MeetingMessageModel.deleted_at.is_(None)
        )
        if before_id is not None:
            anchor = await self.session.get(MeetingMessageModel, before_id)
            if anchor is not None:
                query = query.where(MeetingMessageModel.created_at < anchor.created_at)
        rows = await self.session.scalars(
            query.order_by(MeetingMessageModel.created_at.desc()).limit(limit)
        )
        return list(reversed(list(rows)))

    async def current_quotes(
        self, meeting: MeetingModel, messages: list[MeetingMessageModel]
    ) -> dict[int, str | None]:
        """Resolve displayed quotes against the latest transcript and its redactions."""
        orders = {row.quote_segment_order for row in messages if row.quote_segment_order is not None}
        if not orders:
            return {}
        official = meeting.transcript_revision > 0
        model = TranscriptSegmentModel if official else DraftSegmentModel
        lines = await self.session.scalars(
            select(model).where(model.meeting_id == meeting.id, model.sequence_order.in_(orders))
        )
        quotes = dict.fromkeys(orders, None)
        for line in lines:
            value = (
                visible_text(line.content, line.redacted_spans)
                if isinstance(line, TranscriptSegmentModel)
                else line.content
            )
            quotes[line.sequence_order] = value[:QUOTE_LIMIT]
        return quotes

    async def delete_message(
        self, meeting: MeetingModel, message_id: uuid.UUID, user: UserModel, is_host: bool
    ) -> None:
        """Soft-delete a message; only its author or the host may.

        Raises:
            NotFoundError: If the message does not exist in this meeting.
            PermissionDeniedError: If the caller is neither author nor host.
        """
        message = await self.session.scalar(
            select(MeetingMessageModel).where(
                MeetingMessageModel.id == message_id,
                MeetingMessageModel.meeting_id == meeting.id,
                MeetingMessageModel.deleted_at.is_(None),
            )
        )
        if message is None:
            raise NotFoundError("Message not found.", code="MESSAGE_NOT_FOUND")
        if user.id not in (message.author_id, message.asked_by) and not is_host:
            raise PermissionDeniedError("You cannot delete this message.", code="MESSAGE_FORBIDDEN")
        message.deleted_at = utc_now()
        await self.room_events.append(
            meeting.id, "chat.deleted", user.id, {"message_id": str(message.id)}
        )

    async def share_ai_message(
        self, meeting: MeetingModel, asked_by: UserModel, body: str
    ) -> MeetingMessageModel:
        """Post an assistant answer into the room chat on behalf of the person who asked.

        Args:
            meeting: Room to post to.
            asked_by: User who asked and chose to share.
            body: Answer text, already filtered for citations the room may not see.

        Returns:
            The stored message of kind ``ai``.
        """
        message = MeetingMessageModel(
            meeting_id=meeting.id, kind="ai", asked_by=asked_by.id, body=body.strip()
        )
        self.session.add(message)
        await self.session.flush()
        await self.room_events.append(
            meeting.id,
            "chat.message",
            asked_by.id,
            {"id": str(message.id)},
        )
        return message

    async def get_note(self, meeting_id: uuid.UUID) -> MeetingNoteModel | None:
        """The shared note, or None before the first edit."""
        return await self.session.get(MeetingNoteModel, meeting_id)

    async def put_note(
        self, meeting: MeetingModel, user: UserModel, content: str, version: int
    ) -> MeetingNoteModel:
        """Replace the note if the client edited the latest version.

        Args:
            meeting: Meeting owning the note.
            user: Editor.
            content: New text.
            version: Version the client started from (0 before the first save).

        Returns:
            The saved note with its new version.

        Raises:
            NoteVersionConflictError: If the stored version differs from ``version``.
        """
        await self.session.get(MeetingModel, meeting.id, with_for_update=True)
        note = await self.session.get(MeetingNoteModel, meeting.id, with_for_update=True)
        if note is None:
            if version != 0:
                raise NoteVersionConflictError(MeetingNoteModel(meeting_id=meeting.id, content="", version=0))
            note = MeetingNoteModel(meeting_id=meeting.id, content="", version=0)
            self.session.add(note)
        elif note.version != version:
            raise NoteVersionConflictError(note)
        note.content = content
        note.version += 1
        note.updated_by = user.id
        note.updated_at = utc_now()
        await self.session.flush()
        await self.room_events.append(
            meeting.id, "note.updated", user.id, {"version": note.version}
        )
        return note

    async def list_agenda(self, meeting_id: uuid.UUID) -> list[AgendaItemModel]:
        """Agenda lines in order."""
        rows = await self.session.scalars(
            select(AgendaItemModel)
            .where(AgendaItemModel.meeting_id == meeting_id)
            .order_by(AgendaItemModel.position)
        )
        return list(rows)

    async def replace_agenda(
        self, meeting: MeetingModel, user: UserModel, items: list[AgendaItemIn]
    ) -> list[AgendaItemModel]:
        """Replace the whole agenda with the given lines."""
        for existing in await self.list_agenda(meeting.id):
            await self.session.delete(existing)
        await self.session.flush()
        created = [
            AgendaItemModel(
                meeting_id=meeting.id,
                position=position,
                title=item.title.strip(),
                state=item.state,
                owner_user_id=item.owner_user_id,
                source=item.source,
            )
            for position, item in enumerate(items)
        ]
        self.session.add_all(created)
        await self.session.flush()
        await self.room_events.append(
            meeting.id, "agenda.updated", user.id, {"count": len(created)}
        )
        return created

    async def add_highlight(
        self, meeting: MeetingModel, user: UserModel, segment_order: int, kind: str, body: str | None
    ) -> TranscriptHighlightModel:
        """Mark or comment on a transcript line.

        Raises:
            NotFoundError: If the line does not exist.
        """
        if await self._line_text(meeting, segment_order) is None:
            raise NotFoundError("Transcript line not found.", code="SEGMENT_NOT_FOUND")
        highlight = TranscriptHighlightModel(
            meeting_id=meeting.id,
            segment_order=segment_order,
            revision=meeting.transcript_revision,
            kind=kind,
            body=body,
            author_id=user.id,
        )
        self.session.add(highlight)
        await self.session.flush()
        await self.room_events.append(
            meeting.id,
            "highlight.created",
            user.id,
            {"id": str(highlight.id), "segment_order": segment_order, "kind": kind},
        )
        return highlight

    async def list_highlights(self, meeting_id: uuid.UUID) -> list[TranscriptHighlightModel]:
        """All highlights of a meeting."""
        rows = await self.session.scalars(
            select(TranscriptHighlightModel)
            .where(TranscriptHighlightModel.meeting_id == meeting_id)
            .order_by(TranscriptHighlightModel.created_at)
        )
        return list(rows)

    async def _line_text(self, meeting: MeetingModel, order: int | None) -> str | None:
        """Text of a transcript line: official when it exists, otherwise the live draft."""
        if order is None:
            return None
        official = await self.session.scalar(
            select(TranscriptSegmentModel).where(
                TranscriptSegmentModel.meeting_id == meeting.id,
                TranscriptSegmentModel.sequence_order == order,
            )
        )
        if official is not None:
            return visible_text(official.content, official.redacted_spans)
        return await self.session.scalar(
            select(DraftSegmentModel.content).where(
                DraftSegmentModel.meeting_id == meeting.id,
                DraftSegmentModel.sequence_order == order,
            )
        )
