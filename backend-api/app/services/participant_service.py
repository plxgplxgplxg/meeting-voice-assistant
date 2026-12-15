import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.config import settings
from app.core.ephemeral_store import EphemeralStore
from app.core.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitedError,
    ValidationFailedError,
)
from app.domain.enums import ParticipantRole, ParticipantStatus, ProjectRole
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.project import ProjectMeetingModel, ProjectMemberModel
from app.models.user import UserModel
from app.services.join_codes import normalize_join_code
from app.services.room.room_events import RoomEvents

JOIN_WINDOW_SECONDS = 60
ONLINE_WINDOW_SECONDS = 45
ADMITTED_STATUSES = (ParticipantStatus.INVITED, ParticipantStatus.JOINED)


class ParticipantService:
    """Invitations, joining by code, the lobby and consent of one meeting.

    Authorization is the caller's responsibility: endpoints resolve the meeting through
    ``MeetingAccessPolicy`` before calling the mutating methods that need MANAGE.
    """

    def __init__(
        self, session: AsyncSession, store: EphemeralStore, room_events: RoomEvents | None = None
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            store: Expiring store holding the join-by-code attempt counters.
            room_events: Room event writer; defaults to one on ``session``.
        """
        self.session = session
        self.store = store
        self.room_events = room_events or RoomEvents(session)

    async def list_for(self, meeting_id: uuid.UUID) -> list[MeetingParticipantModel]:
        """Participants of a meeting, host first, then in order of arrival."""
        rows = await self.session.scalars(
            select(MeetingParticipantModel)
            .where(MeetingParticipantModel.meeting_id == meeting_id)
            .order_by(MeetingParticipantModel.created_at, MeetingParticipantModel.email)
        )
        return sorted(rows, key=lambda p: p.role != ParticipantRole.HOST)

    async def get(self, meeting_id: uuid.UUID, participant_id: uuid.UUID) -> MeetingParticipantModel:
        """Load one participant of a meeting.

        Raises:
            NotFoundError: If the participant does not belong to the meeting.
        """
        row = await self.session.scalar(
            select(MeetingParticipantModel).where(
                MeetingParticipantModel.id == participant_id,
                MeetingParticipantModel.meeting_id == meeting_id,
            )
        )
        if row is None:
            raise NotFoundError("Participant not found.", code="PARTICIPANT_NOT_FOUND")
        return row

    async def for_user(
        self, meeting_id: uuid.UUID, user_id: uuid.UUID
    ) -> MeetingParticipantModel | None:
        """The participant row of a user in a meeting, if any."""
        return await self.session.scalar(
            select(MeetingParticipantModel).where(
                MeetingParticipantModel.meeting_id == meeting_id,
                MeetingParticipantModel.user_id == user_id,
            )
        )

    async def add_host(self, meeting: MeetingModel, user: UserModel) -> MeetingParticipantModel:
        """Register the host as a joined participant (idempotent)."""
        existing = await self.for_user(meeting.id, user.id)
        if existing is not None:
            return existing
        host = MeetingParticipantModel(
            meeting_id=meeting.id,
            user_id=user.id,
            email=user.email.lower(),
            display_name=user.full_name,
            role=ParticipantRole.HOST,
            status=ParticipantStatus.JOINED,
            joined_at=utc_now(),
        )
        self.session.add(host)
        await self.session.flush()
        return host

    async def invite(
        self,
        meeting: MeetingModel,
        inviter: UserModel,
        emails: Sequence[str],
        role: ParticipantRole = ParticipantRole.MEMBER,
    ) -> list[MeetingParticipantModel]:
        """Invite people by email; existing accounts are linked straight away.

        Args:
            meeting: Meeting being prepared.
            inviter: User sending the invitations.
            emails: Addresses to invite; duplicates and already invited ones are skipped.
            role: Role the invitees receive (never host).

        Returns:
            The participants created by this call, in order.

        Raises:
            ValidationFailedError: If ``role`` is host.
        """
        if role == ParticipantRole.HOST:
            raise ValidationFailedError("A participant cannot be invited as host.", code="INVALID_ROLE")
        created: list[MeetingParticipantModel] = []
        seen: set[str] = set()
        for raw in emails:
            email = raw.strip().lower()
            if not email or email in seen:
                continue
            seen.add(email)
            if await self.session.scalar(
                select(MeetingParticipantModel.id).where(
                    MeetingParticipantModel.meeting_id == meeting.id,
                    MeetingParticipantModel.email == email,
                )
            ):
                continue
            account = await self.session.scalar(select(UserModel).where(func.lower(UserModel.email) == email))
            participant = MeetingParticipantModel(
                meeting_id=meeting.id,
                user_id=account.id if account else None,
                email=email,
                display_name=account.full_name if account else email.split("@")[0],
                role=role,
                status=ParticipantStatus.INVITED,
                invited_by=inviter.id,
            )
            self.session.add(participant)
            created.append(participant)
        await self.session.flush()
        return created

    async def join_by_code(self, user: UserModel, raw_code: str) -> tuple[MeetingModel, str]:
        """Enter a meeting with its join code.

        Members of the meeting's project and people invited by email are admitted at once.
        Everyone else waits in the lobby, unless the host switched the lobby off.

        Args:
            user: Authenticated user typing the code.
            raw_code: Code as typed; spaces, dashes and case are ignored.

        Returns:
            The meeting and the resulting status, ``joined`` or ``requested``.

        Raises:
            RateLimitedError: After too many attempts in a minute.
            NotFoundError: If no open meeting has the code.
            PermissionDeniedError: If the host denied this user earlier.
        """
        await self.count_attempt(user.id)
        code = normalize_join_code(raw_code)
        meeting = await self.session.scalar(
            select(MeetingModel).where(
                MeetingModel.join_code == code,
                MeetingModel.is_deleted.is_(False),
                MeetingModel.cancelled_at.is_(None),
            )
        ) if code else None
        if meeting is None:
            raise NotFoundError("No meeting matches this code.", code="JOIN_CODE_INVALID")

        participant = await self.for_user(meeting.id, user.id)
        if participant is None:
            by_email = await self.session.scalar(
                select(MeetingParticipantModel).where(
                    MeetingParticipantModel.meeting_id == meeting.id,
                    MeetingParticipantModel.email == user.email.lower(),
                )
            )
            if by_email is not None:
                by_email.user_id = user.id
                participant = by_email
        if participant is not None:
            return meeting, await self._resolve_existing(meeting, participant, user)

        in_project = await self._in_meeting_project(meeting.id, user.id)
        status = (
            ParticipantStatus.JOINED
            if in_project or not meeting.lobby_enabled
            else ParticipantStatus.REQUESTED
        )
        participant = MeetingParticipantModel(
            meeting_id=meeting.id,
            user_id=user.id,
            email=user.email.lower(),
            display_name=user.full_name,
            role=ParticipantRole.MEMBER,
            status=status,
            joined_at=utc_now() if status == ParticipantStatus.JOINED else None,
        )
        self.session.add(participant)
        await self.session.flush()
        await self._announce(meeting, participant, user.id)
        return meeting, status.value

    async def admit(
        self, meeting: MeetingModel, participant_id: uuid.UUID, host: UserModel
    ) -> MeetingParticipantModel:
        """Let a lobby participant in.

        Raises:
            NotFoundError: If the participant does not exist.
            ConflictError: If the participant is not waiting in the lobby.
        """
        participant = await self.get(meeting.id, participant_id)
        if participant.status != ParticipantStatus.REQUESTED:
            raise ConflictError("This person is not waiting to join.", code="NOT_REQUESTED")
        participant.status = ParticipantStatus.JOINED
        participant.joined_at = utc_now()
        await self._record(meeting, "participant.admitted", host.id, participant)
        return participant

    async def deny(
        self, meeting: MeetingModel, participant_id: uuid.UUID, host: UserModel
    ) -> MeetingParticipantModel:
        """Refuse a lobby participant; they cannot rejoin with the code afterwards.

        Raises:
            NotFoundError: If the participant does not exist.
            ConflictError: If the participant is not waiting in the lobby.
        """
        participant = await self.get(meeting.id, participant_id)
        if participant.status != ParticipantStatus.REQUESTED:
            raise ConflictError("This person is not waiting to join.", code="NOT_REQUESTED")
        participant.status = ParticipantStatus.DECLINED
        await self._record(meeting, "participant.denied", host.id, participant)
        return participant

    async def set_role(
        self, meeting: MeetingModel, participant_id: uuid.UUID, role: ParticipantRole
    ) -> MeetingParticipantModel:
        """Change a participant's role; the host's role never changes.

        Raises:
            ValidationFailedError: If the target or the new role is host.
        """
        participant = await self.get(meeting.id, participant_id)
        if participant.role == ParticipantRole.HOST or role == ParticipantRole.HOST:
            raise ValidationFailedError("The host role cannot be changed.", code="INVALID_ROLE")
        participant.role = role
        await self.session.flush()
        return participant

    async def remove(self, meeting: MeetingModel, participant_id: uuid.UUID) -> None:
        """Remove a participant; the host cannot be removed.

        Raises:
            ValidationFailedError: If the participant is the host.
        """
        participant = await self.get(meeting.id, participant_id)
        if participant.role == ParticipantRole.HOST:
            raise ValidationFailedError("The host cannot be removed.", code="INVALID_ROLE")
        await self.session.delete(participant)
        await self.session.flush()

    async def record_consent(
        self, meeting: MeetingModel, user: UserModel
    ) -> MeetingParticipantModel:
        """Record that a participant agreed to be recorded and mark them as joined.

        Raises:
            PermissionDeniedError: If the user is not an admitted participant.
        """
        participant = await self.for_user(meeting.id, user.id)
        if participant is None or participant.status not in (*ADMITTED_STATUSES, ParticipantStatus.LEFT):
            raise PermissionDeniedError(
                "You are not a participant of this meeting.", code="NOT_A_PARTICIPANT"
            )
        now = utc_now()
        participant.consent_at = participant.consent_at or now
        if participant.status != ParticipantStatus.JOINED:
            participant.status = ParticipantStatus.JOINED
            participant.joined_at = participant.joined_at or now
            await self.room_events.append(
                meeting.id, "participant.joined", user.id, {"participant_id": str(participant.id)}
            )
        await self.session.flush()
        return participant

    async def touch_presence(self, meeting_id: uuid.UUID, user_id: uuid.UUID) -> None:
        """Record that a participant's browser is connected to the room right now."""
        participant = await self.for_user(meeting_id, user_id)
        if participant is not None:
            participant.last_seen_at = utc_now()
            await self.session.flush()

    async def _resolve_existing(
        self, meeting: MeetingModel, participant: MeetingParticipantModel, user: UserModel
    ) -> str:
        if participant.status == ParticipantStatus.DECLINED:
            raise PermissionDeniedError("The host declined your request.", code="JOIN_DENIED")
        if participant.status in (ParticipantStatus.INVITED, ParticipantStatus.LEFT):
            participant.status = ParticipantStatus.JOINED
            participant.joined_at = participant.joined_at or utc_now()
            await self._announce(meeting, participant, user.id)
        await self.session.flush()
        return participant.status

    async def _record(
        self, meeting: MeetingModel, kind: str, actor_id: uuid.UUID, participant: MeetingParticipantModel
    ) -> None:
        await self.room_events.append(
            meeting.id,
            kind,
            actor_id,
            {"participant_id": str(participant.id), "user_id": _str(participant.user_id)},
        )

    async def _announce(
        self, meeting: MeetingModel, participant: MeetingParticipantModel, actor_id: uuid.UUID
    ) -> None:
        kind = (
            "participant.requested"
            if participant.status == ParticipantStatus.REQUESTED
            else "participant.joined"
        )
        await self.room_events.append(
            meeting.id,
            kind,
            actor_id,
            {"participant_id": str(participant.id), "display_name": participant.display_name},
        )

    async def count_attempt(self, user_id: uuid.UUID) -> None:
        attempts = await self.store.increment(f"joincode:{user_id}", JOIN_WINDOW_SECONDS)
        if attempts > settings.join_code_attempts_per_minute:
            raise RateLimitedError("Too many attempts. Try again in a minute.", code="JOIN_RATE_LIMITED")

    async def _in_meeting_project(self, meeting_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        return bool(
            await self.session.scalar(
                select(ProjectMemberModel.id)
                .join(ProjectMeetingModel, ProjectMeetingModel.project_id == ProjectMemberModel.project_id)
                .where(
                    ProjectMeetingModel.meeting_id == meeting_id,
                    ProjectMemberModel.user_id == user_id,
                    ProjectMemberModel.role.in_([ProjectRole.OWNER, ProjectRole.EDITOR, ProjectRole.VIEWER]),
                )
            )
        )


def _str(value: uuid.UUID | None) -> str | None:
    return str(value) if value else None
