import uuid
from dataclasses import dataclass, field
from datetime import datetime

import structlog
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import (
    InvalidStateError,
    PermissionDeniedError,
    ValidationFailedError,
)
from app.domain.enums import (
    MeetingPhase,
    MeetingStatus,
    ParticipantRole,
    ProjectRole,
    TurnEndReason,
)
from app.models.audio_file import AudioFileModel
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.project import ProjectMeetingModel, ProjectMemberModel
from app.models.user import UserModel
from app.services.invitations.calendar_scheduler import CalendarScheduler
from app.services.invitations.invite_mailer import InviteMailer
from app.services.join_codes import generate_join_code
from app.services.live.session_service import LiveSessionService
from app.services.live.turn_service import TurnService
from app.services.participant_service import ParticipantService
from app.services.room.room_events import RoomEvents
from app.services.tag_service import TagService

logger = structlog.get_logger(__name__)
JOIN_CODE_ATTEMPTS = 8


@dataclass
class CreateMeetingCommand:
    """Everything the host decides when creating a meeting.

    Attributes:
        title: Meeting title.
        project_id: Project to file the meeting under.
        scheduled_start: Planned start; empty for an unscheduled meeting.
        scheduled_end: Planned end.
        location: Place or video link.
        description: Free text shown to invitees.
        participants: ``(email, role)`` pairs to invite.
        tags: Tag labels to attach.
        send_invites: Email invitations when the meeting is scheduled.
        start_now: Open the room immediately.
        follows_meeting_id: Meeting this one continues.
        agenda: Agenda lines created with the meeting.
    """

    title: str
    project_id: uuid.UUID | None = None
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    location: str | None = None
    description: str | None = None
    participants: list[tuple[str, ParticipantRole]] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    send_invites: bool = True
    start_now: bool = False
    follows_meeting_id: uuid.UUID | None = None
    agenda: list[str] = field(default_factory=list)


class MeetingLifecycleService:
    """Create, schedule, start, end and cancel meetings."""

    def __init__(
        self,
        session: AsyncSession,
        participants: ParticipantService,
        live: LiveSessionService,
        turns: TurnService,
        tags: TagService,
        invites: InviteMailer,
        room_events: RoomEvents,
        calendar: CalendarScheduler | None = None,
    ) -> None:
        """Initialize the service with its collaborators.

        Args:
            session: Active SQLAlchemy session.
            participants: Participant and lobby logic.
            live: Live recording sessions.
            turns: Recording turns.
            tags: Tag service.
            invites: Invitation email sender.
            room_events: Room event writer.
        """
        self.session = session
        self.participants = participants
        self.live = live
        self.turns = turns
        self.tags = tags
        self.invites = invites
        self.room_events = room_events
        self.calendar = calendar

    async def create(self, user: UserModel, command: CreateMeetingCommand) -> MeetingModel:
        """Create a meeting, its host participant, invitations and tags.

        Args:
            user: Host creating the meeting.
            command: Requested properties.

        Returns:
            The created meeting, already recording when ``start_now`` is set.

        Raises:
            ValidationFailedError: If the end is not after the start.
            PermissionDeniedError: If the user cannot edit the chosen project.
        """
        self._validate_schedule(command.scheduled_start, command.scheduled_end)
        if command.project_id is not None:
            await self._require_project_editor(command.project_id, user.id)
        meeting = MeetingModel(
            title=command.title.strip(),
            status=MeetingStatus.DRAFT,
            created_by=user.id,
            host_id=user.id,
            scheduled_start=command.scheduled_start,
            scheduled_end=command.scheduled_end,
            location=command.location,
            description=command.description,
            follows_meeting_id=command.follows_meeting_id,
        )
        await self._assign_join_code(meeting)
        if command.project_id is not None:
            self.session.add(
                ProjectMeetingModel(
                    project_id=command.project_id, meeting_id=meeting.id, added_by=user.id
                )
            )
        await self.participants.add_host(meeting, user)
        invited = []
        by_role: dict[ParticipantRole, list[str]] = {}
        for email, role in command.participants:
            by_role.setdefault(role, []).append(email)
        for role, emails in by_role.items():
            invited.extend(await self.participants.invite(meeting, user, emails, role))
        if command.tags:
            tags = await self.tags.ensure(user.id, command.tags, command.project_id)
            await self.tags.set_for_meeting(meeting, tags)
        await self._add_agenda(meeting, command.agenda)
        if command.start_now:
            await self.start(meeting, user)
        elif command.scheduled_start is not None and command.send_invites and invited:
            await self.notify_invitees(meeting, user, invited)
        await self.session.flush()
        return meeting

    async def notify_invitees(
        self, meeting: MeetingModel, host: UserModel, invited: list[MeetingParticipantModel]
    ) -> None:
        """Send an invitation through Calendar or through the email and ICS fallback."""
        participants = await self.participants.list_for(meeting.id)
        attendees = [row.email for row in participants if row.status not in {"left", "declined"}]
        if self.calendar and await self.calendar.invite(
            meeting, host.id, [email for email in attendees if email != host.email]
        ):
            return
        await self.invites.send_invites(meeting, host, invited, attendees)

    async def start(self, meeting: MeetingModel, user: UserModel) -> MeetingModel:
        """Open the room: the meeting becomes live and anyone admitted can record in turns.

        Raises:
            InvalidStateError: If the meeting is not a draft or scheduled meeting.
        """
        if meeting.phase not in (MeetingPhase.DRAFT, MeetingPhase.SCHEDULED):
            raise InvalidStateError("This meeting cannot be started.", code="INVALID_MEETING_STATE")
        await self.live.start_for(meeting, user)
        await self.room_events.append(meeting.id, "meeting.started", user.id, {})
        return meeting

    async def end(
        self, meeting: MeetingModel, user: UserModel
    ) -> tuple[AudioFileModel | None, bool]:
        """End a live meeting: close the open turn and start official processing.

        Returns:
            ``(audio_file, discarded)`` as in ``LiveSessionService.finalize``.

        Raises:
            InvalidStateError: If the meeting is not live.
        """
        if meeting.status != MeetingStatus.RECORDING:
            raise InvalidStateError("This meeting is not live.", code="MEETING_NOT_LIVE")
        await self.turns.close_open(meeting, TurnEndReason.MEETING_ENDED)
        audio, discarded = await self.live.finalize(meeting)
        meeting.ended_at = utc_now()
        await self.room_events.append(meeting.id, "meeting.ended", user.id, {"discarded": discarded})
        return audio, discarded

    async def cancel(self, meeting: MeetingModel, user: UserModel) -> MeetingModel:
        """Cancel a scheduled meeting and tell the invitees.

        Raises:
            InvalidStateError: If the meeting is not scheduled.
        """
        if meeting.phase != MeetingPhase.SCHEDULED:
            raise InvalidStateError(
                "Only a scheduled meeting can be cancelled.", code="INVALID_MEETING_STATE"
            )
        meeting.cancelled_at = utc_now()
        recipients = await self.participants.list_for(meeting.id)
        if not self.calendar or not await self.calendar.cancel(meeting, user.id):
            await self.invites.send_cancellations(meeting, user, recipients)
        await self.session.flush()
        return meeting

    async def ensure_join_code(self, meeting: MeetingModel) -> str:
        """Return the meeting's join code, creating one for meetings that predate codes."""
        if meeting.join_code is None:
            await self._assign_join_code(meeting)
        assert meeting.join_code is not None
        return meeting.join_code

    @staticmethod
    def _validate_schedule(start: datetime | None, end: datetime | None) -> None:
        if end is not None and start is None:
            raise ValidationFailedError("An end time needs a start time.", code="SCHEDULE_INVALID")
        if start is not None and end is not None and end <= start:
            raise ValidationFailedError("The end must be after the start.", code="SCHEDULE_INVALID")

    async def _assign_join_code(self, meeting: MeetingModel) -> None:
        for _ in range(JOIN_CODE_ATTEMPTS):
            meeting.join_code = generate_join_code()
            try:
                async with self.session.begin_nested():
                    self.session.add(meeting)
                    await self.session.flush()
                return
            except IntegrityError:
                meeting.join_code = None
        raise InvalidStateError("Could not allocate a join code.", code="JOIN_CODE_EXHAUSTED")

    async def _require_project_editor(self, project_id: uuid.UUID, user_id: uuid.UUID) -> None:
        role = await self.session.scalar(
            select(ProjectMemberModel.role).where(
                ProjectMemberModel.project_id == project_id, ProjectMemberModel.user_id == user_id
            )
        )
        if role not in (ProjectRole.OWNER, ProjectRole.EDITOR):
            raise PermissionDeniedError(
                "You cannot add meetings to this project.", code="PROJECT_FORBIDDEN"
            )

    async def _add_agenda(self, meeting: MeetingModel, titles: list[str]) -> None:
        from app.models.room import AgendaItemModel

        for position, title in enumerate(t.strip() for t in titles if t.strip()):
            self.session.add(
                AgendaItemModel(meeting_id=meeting.id, position=position, title=title[:300])
            )
        await self.session.flush()
