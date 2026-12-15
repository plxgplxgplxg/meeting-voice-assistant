import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass

from app.core.config import settings
from app.core.ephemeral_store import EphemeralStore
from app.core.errors import ValidationFailedError
from app.services.mailer import Mailer
from app.services.otp.mail import compose_otp_mail
from app.services.otp.purposes import OtpPurpose

CODE_LENGTH = 6


@dataclass(frozen=True, slots=True)
class OtpIssue:
    """Result of sending a code.

    Attributes:
        expires_in: Seconds the code stays valid.
        retry_after: Seconds before another code can be requested.
    """

    expires_in: int
    retry_after: int


def _digest(*parts: str) -> str:
    return hmac.new(settings.secret_key.encode(), ":".join(parts).encode(), hashlib.sha256).hexdigest()


class OtpService:
    """Issues and checks one-time email codes for every account flow.

    A code belongs to one ``subject`` (a user id, or an email for flows before sign-in) and one
    purpose. Codes are stored as HMAC digests, expire on their own, are single use, and lock after
    too many wrong attempts. A verified code can be exchanged for a confirmation token for flows
    that need a second step.
    """

    def __init__(self, store: EphemeralStore, mailer: Mailer) -> None:
        """Initialize the service.

        Args:
            store: Shared expiring store holding digests, counters and cooldowns.
            mailer: Delivers the code.
        """
        self.store = store
        self.mailer = mailer

    async def issue(self, subject: str, purpose: OtpPurpose, to_email: str, payload: str = "") -> OtpIssue:
        """Create a code and email it.

        Args:
            subject: Whom the code is for (user id or normalized email).
            purpose: What the code authorizes.
            to_email: Address the code is sent to.
            payload: Data bound to the code and returned by :meth:`verify` (for example a pending email).

        Returns:
            Lifetime and resend delay.

        Raises:
            ValidationFailedError: With status 429 and code ``OTP_RESEND_COOLDOWN``
                while a code was just sent.
        """
        if not await self.store.put_if_absent(
            self._key("cooldown", purpose, subject), "1", settings.otp_resend_cooldown_seconds
        ):
            raise ValidationFailedError(
                f"Please wait {settings.otp_resend_cooldown_seconds} seconds before requesting another code.",
                code="OTP_RESEND_COOLDOWN",
                status_code=429,
            )
        code = settings.otp_fixed_code or f"{secrets.randbelow(10**CODE_LENGTH):0{CODE_LENGTH}d}"
        await self.store.put(
            self._key("code", purpose, subject),
            json.dumps({"digest": _digest(purpose, subject, code), "payload": payload}),
            settings.otp_ttl_seconds,
        )
        await self.store.delete(self._key("attempts", purpose, subject))
        subject_line, body = compose_otp_mail(purpose, code, settings.otp_ttl_seconds)
        await self.mailer.send(to_email, subject_line, body)
        return OtpIssue(settings.otp_ttl_seconds, settings.otp_resend_cooldown_seconds)

    async def verify(self, subject: str, purpose: OtpPurpose, code: str) -> str:
        """Check a code and consume it.

        Args:
            subject: Whom the code was issued to.
            purpose: What the code authorizes.
            code: Digits typed by the person.

        Returns:
            The payload bound when the code was issued.

        Raises:
            ValidationFailedError: ``OTP_INVALID`` when wrong or expired (status 400),
                or ``OTP_TOO_MANY_ATTEMPTS`` (status 429) after too many wrong tries.
        """
        attempts_key = self._key("attempts", purpose, subject)
        if await self.store.increment(attempts_key, settings.otp_ttl_seconds) > settings.otp_max_attempts:
            await self.store.delete(self._key("code", purpose, subject))
            raise ValidationFailedError(
                "Too many wrong codes. Request a new code.", code="OTP_TOO_MANY_ATTEMPTS", status_code=429
            )
        raw = await self.store.get(self._key("code", purpose, subject))
        stored = json.loads(raw) if raw else None
        if stored is None or not hmac.compare_digest(stored["digest"], _digest(purpose, subject, code)):
            raise ValidationFailedError(
                "The code is invalid or expired.", code="OTP_INVALID", status_code=400
            )
        await self.store.delete(self._key("code", purpose, subject))
        await self.store.delete(attempts_key)
        return str(stored["payload"])

    async def issue_confirmation(self, subject: str, purpose: OtpPurpose) -> str:
        """Create a single-use token proving a code was verified, for a follow-up request.

        Args:
            subject: Whom the code was verified for.
            purpose: What the code authorizes.

        Returns:
            URL-safe token; only its digest is stored.
        """
        token = secrets.token_urlsafe(32)
        await self.store.put(
            self._key("confirm", purpose, subject),
            _digest("confirm", token),
            settings.otp_confirmation_ttl_seconds,
        )
        return token

    async def consume_confirmation(self, subject: str, purpose: OtpPurpose, token: str) -> None:
        """Use a confirmation token once.

        Args:
            subject: Whom the token was issued to.
            purpose: What it authorizes.
            token: Token returned by :meth:`issue_confirmation`.

        Raises:
            ValidationFailedError: ``OTP_CONFIRMATION_INVALID`` when missing, wrong, or already used.
        """
        key = self._key("confirm", purpose, subject)
        stored = await self.store.get(key)
        if stored is None or not hmac.compare_digest(stored, _digest("confirm", token)):
            raise ValidationFailedError(
                "The confirmation is invalid or expired.", code="OTP_CONFIRMATION_INVALID", status_code=400
            )
        await self.store.delete(key)

    @staticmethod
    def _key(kind: str, purpose: OtpPurpose, subject: str) -> str:
        return f"otp-{kind}:{purpose}:{subject}"
