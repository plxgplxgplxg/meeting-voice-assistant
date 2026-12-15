"""Outgoing email."""

import asyncio
import re
import smtplib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol

import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class Attachment:
    """A file attached to an outgoing email."""

    filename: str
    content: bytes
    mime_type: str = "application/octet-stream"


@dataclass(frozen=True)
class OutgoingEmail:
    """A full email: plain text, optional HTML alternative and attachments.

    ``kind`` labels the purpose (invite, task, recap...) and only influences the file name of the
    development mailbox.
    """

    to: str
    subject: str
    text: str
    html: str | None = None
    attachments: list[Attachment] = field(default_factory=list)
    kind: str = "message"


class Mailer(Protocol):
    """Sends emails; ``send`` is the plain-text shortcut used by account flows."""

    async def send(self, to: str, subject: str, body: str) -> None:
        """Deliver one plain-text message."""

    async def send_message(self, message: OutgoingEmail) -> None:
        """Deliver one full message with optional HTML and attachments."""


def build_mime(message: OutgoingEmail, sender: str) -> EmailMessage:
    """Build the RFC 5322 message for an outgoing email.

    Args:
        message: Content to send.
        sender: Value of the From header.

    Returns:
        A MIME message with text, optional HTML alternative and attachments.
    """
    mime = EmailMessage()
    mime["From"] = sender
    mime["To"] = message.to
    mime["Subject"] = message.subject
    mime.set_content(message.text)
    if message.html:
        mime.add_alternative(message.html, subtype="html")
    for attachment in message.attachments:
        maintype, _, subtype = attachment.mime_type.partition("/")
        mime.add_attachment(
            attachment.content,
            maintype=maintype or "application",
            subtype=subtype or "octet-stream",
            filename=attachment.filename,
        )
    return mime


class SmtpMailer:
    """Mailer over SMTP; the blocking client runs in a worker thread."""

    async def send(self, to: str, subject: str, body: str) -> None:
        """Send a plain-text message through the configured SMTP server.

        Raises:
            OSError: If the server cannot be reached; callers decide whether to surface it.
        """
        await self.send_message(OutgoingEmail(to=to, subject=subject, text=body))

    async def send_message(self, message: OutgoingEmail) -> None:
        """Send a full message through the configured SMTP server.

        Raises:
            OSError: If the server cannot be reached.
        """
        await asyncio.to_thread(self._deliver, build_mime(message, settings.smtp_from))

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

    async def send_message(self, message: OutgoingEmail) -> None:
        """Log the message without its attachments."""
        logger.info(
            "mail_not_sent_no_smtp_host",
            to=message.to,
            subject=message.subject,
            body=message.text,
            attachments=[a.filename for a in message.attachments],
        )


class FileMailer:
    """Mailer for end-to-end tests: writes each message as an ``.eml`` file in a directory."""

    def __init__(self, directory: Path | str | None = None) -> None:
        """Initialize the mailer.

        Args:
            directory: Mailbox directory; defaults to ``MAIL_OUTBOX_DIR``.
        """
        self.directory = Path(directory or settings.mail_outbox_dir)

    async def send(self, to: str, subject: str, body: str) -> None:
        """Write a plain-text message to the mailbox."""
        await self.send_message(OutgoingEmail(to=to, subject=subject, text=body))

    async def send_message(self, message: OutgoingEmail) -> None:
        """Write the message as ``{timestamp}-{to}-{kind}.eml``."""
        await asyncio.to_thread(self._write, message)

    def _write(self, message: OutgoingEmail) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
        safe_to = re.sub(r"[^A-Za-z0-9@._-]", "_", message.to)
        path = self.directory / f"{stamp}-{safe_to}-{message.kind}.eml"
        mime = build_mime(message, settings.smtp_from)
        mime["X-MVA-Kind"] = message.kind
        path.write_bytes(bytes(mime))


def build_mailer() -> Mailer:
    """Pick the mail backend from ``MAIL_BACKEND``; ``auto`` prefers SMTP, then logging.

    Raises:
        RuntimeError: In production without an SMTP host, so a missing setting is not discovered by users.
    """
    backend = settings.mail_backend
    if backend == "file":
        return FileMailer()
    if backend == "log":
        return LogMailer()
    if backend == "smtp" or settings.smtp_host:
        return SmtpMailer()
    if settings.is_production:
        raise RuntimeError("SMTP_HOST must be set in production to send password reset codes.")
    return LogMailer()
