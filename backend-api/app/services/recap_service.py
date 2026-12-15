"""Post-meeting recap email: summary, decisions and each recipient's own tasks."""

import uuid
from collections.abc import Sequence

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.config import settings
from app.domain.enums import ParticipantStatus, ReviewState
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.summary import ActionItemModel, SummaryModel
from app.models.user import UserModel
from app.services.delivery.templates import format_due
from app.services.email_ledger import EmailLedger
from app.services.mailer import OutgoingEmail
from app.services.processing.outbox import OutboxService

SEND_RECAP = "send_recap"
RECAP_STATUSES = (ParticipantStatus.INVITED, ParticipantStatus.JOINED, ParticipantStatus.LEFT)
logger = structlog.get_logger(__name__)


def compose_recap(
    meeting: MeetingModel,
    summary: SummaryModel,
    own_items: Sequence[ActionItemModel],
    to_email: str,
) -> OutgoingEmail:
    """Build the recap for one recipient.

    Only the tasks assigned to the recipient are listed, so nobody sees colleagues' tasks.

    Args:
        meeting: Finished meeting.
        summary: Its summary.
        own_items: Action items assigned to the recipient.
        to_email: Recipient address.

    Returns:
        The email.
    """
    lines = [f"Tóm tắt cuộc họp \"{meeting.title}\"", "", summary.executive_summary]
    decisions = [d.get("text", "") if isinstance(d, dict) else str(d) for d in summary.decisions]
    if decisions:
        lines += ["", "Quyết định:", *[f"- {d}" for d in decisions if d]]
    if own_items:
        lines += ["", "Việc của bạn:"]
        lines += [f"- {i.description} (hạn: {format_due(i.due_date)})" for i in own_items]
    lines += ["", f"Xem chi tiết: {settings.frontend_url.rstrip('/')}/meetings/{meeting.id}"]
    return OutgoingEmail(
        to=to_email, subject=f"Tóm tắt: {meeting.title}", text="\n".join(lines), kind="recap"
    )


class RecapService:
    """Schedules and sends the recap of a finished meeting."""

    def __init__(self, session: AsyncSession, ledger: EmailLedger, outbox: OutboxService) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            ledger: Idempotent email sender.
            outbox: Queues the delayed ``send_recap`` job.
        """
        self.session = session
        self.ledger = ledger
        self.outbox = outbox

    async def schedule(
        self, meeting: MeetingModel, delay_seconds: float | None = None, force: bool = False
    ) -> None:
        """Queue the recap to go out after ``RECAP_DELAY_SECONDS`` (or ``delay_seconds``).

        Args:
            meeting: Finished meeting.
            delay_seconds: Override of the configured delay.
            force: Resend even when this revision was already sent.
        """
        delay = settings.recap_delay_seconds if delay_seconds is None else delay_seconds
        await self.outbox.enqueue(
            SEND_RECAP,
            [str(meeting.id), meeting.transcript_revision, force],
            delay_seconds=delay,
        )

    async def send(self, meeting_id: uuid.UUID, revision: int, force: bool = False) -> int:
        """Email the recap to every participant who has not received it for this revision.

        A job for an outdated transcript revision does nothing, since a newer one was queued.

        Args:
            meeting_id: Meeting to recap.
            revision: Transcript revision the job was queued for.
            force: Send again even if this revision was already sent (manual resend).

        Returns:
            Number of emails sent now.
        """
        meeting = await self.session.get(MeetingModel, meeting_id)
        summary = await self.session.scalar(select(SummaryModel).where(SummaryModel.meeting_id == meeting_id))
        stale = meeting is None or meeting.is_deleted or meeting.transcript_revision != revision
        if meeting is None or summary is None or stale:
            return 0
        recipients = await self._recipients(meeting)
        items = list(
            await self.session.scalars(
                select(ActionItemModel).where(
                    ActionItemModel.meeting_id == meeting_id,
                    ActionItemModel.review_state != ReviewState.DISMISSED,
                )
            )
        )
        stamp = f":{utc_now().timestamp():.0f}" if force else ""
        sent = 0
        for email in recipients:
            own = [i for i in items if (i.assignee_email or "").lower() == email]
            key = f"recap:{meeting_id}:{revision}:{email}{stamp}"
            try:
                message = compose_recap(meeting, summary, own, email)
                if await self.ledger.send_once(key, message, meeting_id):
                    sent += 1
            except OSError:
                logger.warning("recap_send_failed", meeting_id=str(meeting_id))
        return sent

    async def _recipients(self, meeting: MeetingModel) -> list[str]:
        rows = await self.session.scalars(
            select(MeetingParticipantModel.email).where(
                MeetingParticipantModel.meeting_id == meeting.id,
                MeetingParticipantModel.status.in_(RECAP_STATUSES),
            )
        )
        emails = {e.lower() for e in rows}
        host = await self.session.get(UserModel, meeting.host_id or meeting.created_by)
        if host is not None:
            emails.add(host.email.lower())
        return sorted(emails)
