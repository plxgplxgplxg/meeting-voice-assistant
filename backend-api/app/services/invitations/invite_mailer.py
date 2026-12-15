"""Compose and send meeting invitation, cancellation and update emails."""

from datetime import timedelta
from zoneinfo import ZoneInfo

import structlog

from app.core.config import settings
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.user import UserModel
from app.services.email_ledger import EmailLedger
from app.services.invitations.ics import IcsEvent, build_ics
from app.services.mailer import Attachment, OutgoingEmail

logger = structlog.get_logger(__name__)
DISPLAY_ZONE = ZoneInfo("Asia/Ho_Chi_Minh")


def meeting_url(meeting: MeetingModel) -> str:
    """Link to a meeting page in the web app."""
    return f"{settings.frontend_url.rstrip('/')}/meetings/{meeting.id}"


def join_url(meeting: MeetingModel) -> str:
    """Link that opens the join screen with the code prefilled."""
    return f"{settings.frontend_url.rstrip('/')}/join/{meeting.join_code}"


def compose_invite(
    meeting: MeetingModel, host: UserModel, to_email: str, attendees: list[str], cancelled: bool = False
) -> OutgoingEmail:
    """Build the invitation (or cancellation) email with its ``.ics`` attachment.

    Args:
        meeting: Scheduled meeting; ``scheduled_start`` must be set.
        host: Host shown as organizer.
        to_email: Recipient.
        attendees: All invited addresses written in the calendar file.
        cancelled: True to produce the cancellation instead of the invitation.

    Returns:
        The email, ready for ``Mailer.send_message``.
    """
    start = meeting.scheduled_start
    if start is None:
        return OutgoingEmail(
            to=to_email,
            subject=f"Lời mời họp: {meeting.title}",
            text=f'{host.full_name} mời bạn vào phòng "{meeting.title}".\n{join_url(meeting)}',
            kind="invite",
        )
    end = meeting.scheduled_end or start + timedelta(hours=1)
    when = start.astimezone(DISPLAY_ZONE).strftime("%H:%M %d/%m/%Y")
    event = IcsEvent(
        uid=str(meeting.id),
        title=meeting.title,
        start=start,
        end=end,
        location=meeting.location,
        description=meeting.description,
        organizer_email=host.email,
        attendees=attendees,
        method="CANCEL" if cancelled else "REQUEST",
        sequence=1 if cancelled else 0,
    )
    attachment = Attachment("invite.ics", build_ics(event), "text/calendar")
    if cancelled:
        subject = f"Đã hủy: {meeting.title}"
        text = f"Cuộc họp \"{meeting.title}\" lúc {when} đã bị {host.full_name} hủy."
        kind = "cancel"
    else:
        subject = f"Lời mời họp: {meeting.title}"
        text = (
            f"{host.full_name} mời bạn dự cuộc họp \"{meeting.title}\".\n"
            f"Thời gian: {when} (giờ Việt Nam)\n"
            f"Mã vào phòng: {meeting.join_code}\n"
            f"Vào phòng: {join_url(meeting)}\n"
            f"Chi tiết: {meeting_url(meeting)}"
        )
        kind = "invite"
    return OutgoingEmail(to=to_email, subject=subject, text=text, attachments=[attachment], kind=kind)


class InviteMailer:
    """Sends invitation and cancellation emails once per meeting and recipient."""

    def __init__(self, ledger: EmailLedger) -> None:
        """Initialize the mailer.

        Args:
            ledger: Idempotent sender.
        """
        self.ledger = ledger

    async def send_invites(
        self,
        meeting: MeetingModel,
        host: UserModel,
        recipients: list[MeetingParticipantModel],
        all_attendees: list[str],
    ) -> int:
        """Email each recipient an invitation; failures are logged, never raised.

        Args:
            meeting: Scheduled meeting.
            host: Organizer.
            recipients: Participants to notify (the host is skipped).
            all_attendees: Every address written into the calendar file.

        Returns:
            Number of emails sent.
        """
        return await self._send_all(meeting, host, recipients, all_attendees, cancelled=False)

    async def send_cancellations(
        self,
        meeting: MeetingModel,
        host: UserModel,
        recipients: list[MeetingParticipantModel],
    ) -> int:
        """Email each recipient that the meeting was cancelled.

        Returns:
            Number of emails sent.
        """
        return await self._send_all(meeting, host, recipients, [], cancelled=True)

    async def _send_all(
        self,
        meeting: MeetingModel,
        host: UserModel,
        recipients: list[MeetingParticipantModel],
        attendees: list[str],
        cancelled: bool,
    ) -> int:
        if cancelled and meeting.scheduled_start is None:
            return 0
        sent = 0
        for participant in recipients:
            if participant.email == host.email.lower():
                continue
            message = compose_invite(meeting, host, participant.email, attendees, cancelled)
            key = f"{message.kind}:{meeting.id}:{participant.email}"
            try:
                sent += int(await self.ledger.send_once(key, message, meeting.id))
            except OSError:
                logger.warning("invite_email_failed", meeting_id=str(meeting.id))
        return sent
