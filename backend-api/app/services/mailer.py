"""Outgoing email."""

import asyncio
import smtplib
from email.message import EmailMessage
from typing import Protocol

import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


class Mailer(Protocol):
    """Sends a plain-text email."""

    async def send(self, to: str, subject: str, body: str) -> None:
        """Deliver one message."""


class SmtpMailer:
    """Mailer over SMTP; the blocking client runs in a worker thread."""

    async def send(self, to: str, subject: str, body: str) -> None:
        """Send through the configured SMTP server.

        Raises:
            OSError: If the server cannot be reached; callers decide whether to surface it.
        """
        message = EmailMessage()
        message["From"] = settings.smtp_from
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        await asyncio.to_thread(self._deliver, message)

    @staticmethod
    def _deliver(message: EmailMessage) -> None:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            if settings.smtp_starttls:
                smtp.starttls()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)


class LogMailer:
    """Development mailer: writes the message to the log instead of sending it."""

    async def send(self, to: str, subject: str, body: str) -> None:
        """Log the message so a developer can read the reset code."""
        logger.info("mail_not_sent_no_smtp_host", to=to, subject=subject, body=body)


def build_mailer() -> Mailer:
    """Pick SMTP when a host is configured, otherwise log in non-production environments.

    Raises:
        RuntimeError: In production without an SMTP host, so a missing setting is not discovered by users.
    """
    if settings.smtp_host:
        return SmtpMailer()
    if settings.is_production:
        raise RuntimeError("SMTP_HOST must be set in production to send password reset codes.")
    return LogMailer()
