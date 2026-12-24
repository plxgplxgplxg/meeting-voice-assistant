import uuid
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.config import settings
from app.core.errors import ConflictError, InvalidStateError, NotFoundError, PermissionDeniedError
from app.domain.enums import (
    LiveSessionStatus,
    MeetingStatus,
    ParticipantRole,
    ParticipantStatus,
    TurnEndReason,
    TurnRequestStatus,
)
from app.models.live import LiveSessionModel
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.turn import RecordingTurnModel, TurnRequestModel
from app.services.processing.outbox import OutboxService
from app.services.room.room_events import RoomEvents


class TurnService:
    """Who records which part of a meeting.

    All turns of a meeting share the single live session: a turn only says who may stream audio
    and which audio interval is theirs. A partial unique index guarantees at most one open turn.
    """

    def __init__(self, session: AsyncSession, room_events: RoomEvents | None = None) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            room_events: Room event writer; defaults to one on ``session``.
        """
        self.session = session
        self.room_events = room_events or RoomEvents(session)

    async def current(self, meeting_id: uuid.UUID) -> RecordingTurnModel | None:
        """The open turn of a meeting, if someone is recording."""
        return await self.session.scalar(
            select(RecordingTurnModel).where(
                RecordingTurnModel.meeting_id == meeting_id, RecordingTurnModel.ended_at.is_(None)
            )
        )

    async def list_turns(self, meeting_id: uuid.UUID) -> list[RecordingTurnModel]:
        """All turns of a meeting in recording order."""
        rows = await self.session.scalars(
            select(RecordingTurnModel)
            .where(RecordingTurnModel.meeting_id == meeting_id)
            .order_by(RecordingTurnModel.started_at, RecordingTurnModel.audio_offset_start)
        )
        return list(rows)

    async def pending_requests(self, meeting_id: uuid.UUID) -> list[TurnRequestModel]:
        """Participants currently asking for the next turn, oldest first."""
        rows = await self.session.scalars(
            select(TurnRequestModel)
            .where(
                TurnRequestModel.meeting_id == meeting_id,
                TurnRequestModel.status == TurnRequestStatus.PENDING,
            )
            .order_by(TurnRequestModel.created_at)
        )
        return list(rows)

    async def open_turn(
        self, meeting: MeetingModel, user_id: uuid.UUID, label: str
    ) -> RecordingTurnModel:
        """Start recording as ``user_id`` when nobody is recording.

        Args:
            meeting: Live meeting.
            user_id: Participant who will record; must be an admitted non-viewer who agreed to recording.
            label: Short name of the part, for example ``Thiết kế``.

        Returns:
            The new open turn.

        Raises:
            InvalidStateError: If the meeting is not live.
            ConflictError: ``TURN_ALREADY_OPEN`` if someone else records.
            PermissionDeniedError: If the user may not record in this meeting, or
                ``RECORDING_CONSENT_REQUIRED`` if they have not agreed to be recorded.
        """
        self._require_live(meeting)
        await self._require_recorder(meeting.id, user_id)
        live = await self._live(meeting.id)
        turn = await self._insert_turn(meeting, user_id, label, live.audio_seconds)
        await self._grant_request(meeting.id, user_id)
        await self._announce_change(meeting, turn, user_id)
        return turn

    async def request_turn(self, meeting: MeetingModel, user_id: uuid.UUID) -> TurnRequestModel:
        """Ask for the next turn; asking twice returns the same pending request."""
        self._require_live(meeting)
        await self._require_recorder(meeting.id, user_id)
        existing = await self.session.scalar(
            select(TurnRequestModel).where(
                TurnRequestModel.meeting_id == meeting.id,
                TurnRequestModel.user_id == user_id,
                TurnRequestModel.status == TurnRequestStatus.PENDING,
            )
        )
        if existing is not None:
            return existing
        request = TurnRequestModel(meeting_id=meeting.id, user_id=user_id)
        self.session.add(request)
        await self.session.flush()
        await self.room_events.append(meeting.id, "turn.requested", user_id, {"user_id": str(user_id)})
        return request

    async def cancel_request(self, meeting: MeetingModel, user_id: uuid.UUID) -> None:
        """Withdraw the user's pending request, if any."""
        request = await self.session.scalar(
            select(TurnRequestModel).where(
                TurnRequestModel.meeting_id == meeting.id,
                TurnRequestModel.user_id == user_id,
                TurnRequestModel.status == TurnRequestStatus.PENDING,
            )
        )
        if request is None:
            return
        request.status = TurnRequestStatus.CANCELLED
        request.resolved_at = utc_now()
        await self.room_events.append(
            meeting.id, "turn.request_cancelled", user_id, {"user_id": str(user_id)}
        )

    async def pass_turn(
        self,
        meeting: MeetingModel,
        actor_id: uuid.UUID,
        actor_is_host: bool,
        to_user_id: uuid.UUID,
        label: str | None,
    ) -> tuple[RecordingTurnModel, uuid.UUID | None]:
        """Hand the recording to another participant in one transaction.

        Args:
            meeting: Live meeting.
            actor_id: User asking for the hand-over.
            actor_is_host: Whether the actor holds MANAGE on the meeting.
            to_user_id: Participant who records next.
            label: Name of the new part; defaults to the previous label.

        Returns:
            The new open turn and the user whose socket must be closed (the previous recorder).

        Raises:
            PermissionDeniedError: If the actor neither records nor hosts, or the next recorder may
                not record or has not agreed to be recorded.
            InvalidStateError: If nobody is recording or the meeting is not live.
        """
        self._require_live(meeting)
        current = await self.current(meeting.id)
        if current is None:
            raise InvalidStateError("Nobody is recording.", code="NO_OPEN_TURN")
        if current.recorder_user_id != actor_id and not actor_is_host:
            raise PermissionDeniedError(
                "Only the recorder or the host can pass the turn.", code="NOT_YOUR_TURN"
            )
        await self._require_recorder(meeting.id, to_user_id)
        live = await self._live(meeting.id)
        previous_user = current.recorder_user_id
        self._close(current, live.audio_seconds, TurnEndReason.PASSED)
        await self.session.flush()
        turn = await self._insert_turn(meeting, to_user_id, label or current.label, live.audio_seconds)
        await self._grant_request(meeting.id, to_user_id)
        await self._announce_change(meeting, turn, actor_id)
        await OutboxService(self.session).enqueue("room_cards_tick", [str(meeting.id)])
        return turn, previous_user

    async def stop_turn(
        self, meeting: MeetingModel, actor_id: uuid.UUID, actor_is_host: bool
    ) -> tuple[RecordingTurnModel, uuid.UUID | None]:
        """Stop the open turn; the host may stop someone else's, which counts as a revocation.

        Returns:
            The closed turn and the recorder whose socket must be closed.

        Raises:
            InvalidStateError: If nobody is recording.
            PermissionDeniedError: If the actor is neither the recorder nor the host.
        """
        current = await self.current(meeting.id)
        if current is None:
            raise InvalidStateError("Nobody is recording.", code="NO_OPEN_TURN")
        is_recorder = current.recorder_user_id == actor_id
        if not is_recorder and not actor_is_host:
            raise PermissionDeniedError(
                "Only the recorder or the host can stop the turn.", code="NOT_YOUR_TURN"
            )
        live = await self._live(meeting.id)
        reason = TurnEndReason.STOPPED if is_recorder else TurnEndReason.REVOKED
        self._close(current, live.audio_seconds, reason)
        await self.session.flush()
        await self.room_events.append(
            meeting.id, "turn.stopped", actor_id, {"turn_id": str(current.id), "reason": reason.value}
        )
        await OutboxService(self.session).enqueue("room_cards_tick", [str(meeting.id)])
        return current, current.recorder_user_id

    async def close_open(self, meeting: MeetingModel, reason: TurnEndReason) -> RecordingTurnModel | None:
        """Close the open turn if there is one, with the current audio position as its end."""
        current = await self.current(meeting.id)
        if current is None:
            return None
        live = await self.session.scalar(
            select(LiveSessionModel).where(LiveSessionModel.meeting_id == meeting.id)
        )
        self._close(current, live.audio_seconds if live else current.audio_offset_start, reason)
        await self.session.flush()
        await self.room_events.append(
            meeting.id, "turn.stopped", None, {"turn_id": str(current.id), "reason": reason.value}
        )
        return current

    async def reap_idle(self, now: datetime | None = None) -> int:
        """Close turns whose recorder has been disconnected longer than the idle timeout.

        Args:
            now: Current time; defaults to the clock.

        Returns:
            Number of turns closed.
        """
        cutoff = (now or utc_now()) - timedelta(seconds=settings.turn_idle_timeout_seconds)
        rows = await self.session.execute(
            select(RecordingTurnModel, LiveSessionModel, MeetingModel)
            .join(LiveSessionModel, LiveSessionModel.meeting_id == RecordingTurnModel.meeting_id)
            .join(MeetingModel, MeetingModel.id == RecordingTurnModel.meeting_id)
            .where(
                RecordingTurnModel.ended_at.is_(None),
                LiveSessionModel.status == LiveSessionStatus.INTERRUPTED,
                LiveSessionModel.last_seen_at < cutoff,
            )
        )
        closed = 0
        for turn, live, meeting in rows.all():
            self._close(turn, live.audio_seconds, TurnEndReason.TIMEOUT)
            await self.room_events.append(
                meeting.id, "turn.stopped", None, {"turn_id": str(turn.id), "reason": "timeout"}
            )
            closed += 1
        await self.session.flush()
        return closed

    @staticmethod
    def _close(turn: RecordingTurnModel, audio_seconds: float, reason: TurnEndReason) -> None:
        turn.ended_at = utc_now()
        turn.audio_offset_end = max(audio_seconds, turn.audio_offset_start)
        turn.ended_reason = reason.value

    @staticmethod
    def _require_live(meeting: MeetingModel) -> None:
        if meeting.status != MeetingStatus.RECORDING:
            raise InvalidStateError("The meeting is not live.", code="MEETING_NOT_LIVE")

    async def _live(self, meeting_id: uuid.UUID) -> LiveSessionModel:
        live = await self.session.scalar(
            select(LiveSessionModel).where(LiveSessionModel.meeting_id == meeting_id)
        )
        if live is None:
            raise NotFoundError("This meeting has no live recording.", code="LIVE_SESSION_NOT_FOUND")
        return live

    async def _require_recorder(self, meeting_id: uuid.UUID, user_id: uuid.UUID) -> None:
        participant = await self.session.scalar(
            select(MeetingParticipantModel).where(
                MeetingParticipantModel.meeting_id == meeting_id,
                MeetingParticipantModel.user_id == user_id,
            )
        )
        if (
            participant is None
            or participant.status not in (ParticipantStatus.JOINED, ParticipantStatus.INVITED)
            or participant.role == ParticipantRole.VIEWER
        ):
            raise PermissionDeniedError("This person cannot record in the meeting.", code="CANNOT_RECORD")
        if participant.consent_at is None:
            raise PermissionDeniedError(
                "The recorder has not agreed to be recorded yet.", code="RECORDING_CONSENT_REQUIRED"
            )

    async def _insert_turn(
        self, meeting: MeetingModel, user_id: uuid.UUID, label: str, offset: float
    ) -> RecordingTurnModel:
        turn = RecordingTurnModel(
            meeting_id=meeting.id,
            recorder_user_id=user_id,
            label=label.strip()[:120],
            started_at=utc_now(),
            audio_offset_start=offset,
        )
        try:
            async with self.session.begin_nested():
                self.session.add(turn)
                await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError("Someone is already recording.", code="TURN_ALREADY_OPEN") from exc
        return turn

    async def _grant_request(self, meeting_id: uuid.UUID, user_id: uuid.UUID) -> None:
        request = await self.session.scalar(
            select(TurnRequestModel).where(
                TurnRequestModel.meeting_id == meeting_id,
                TurnRequestModel.user_id == user_id,
                TurnRequestModel.status == TurnRequestStatus.PENDING,
            )
        )
        if request is not None:
            request.status = TurnRequestStatus.GRANTED
            request.resolved_at = utc_now()

    async def _announce_change(
        self, meeting: MeetingModel, turn: RecordingTurnModel, actor_id: uuid.UUID
    ) -> None:
        await self.room_events.append(
            meeting.id,
            "turn.changed",
            actor_id,
            {
                "turn_id": str(turn.id),
                "recorder_user_id": str(turn.recorder_user_id),
                "label": turn.label,
                "audio_offset_start": turn.audio_offset_start,
            },
        )
