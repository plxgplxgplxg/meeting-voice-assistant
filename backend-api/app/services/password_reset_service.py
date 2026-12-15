"""Password reset by a six-digit code sent to the account email."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import ValidationFailedError
from app.models.user import UserModel
from app.services.otp.otp_service import OtpService
from app.services.otp.purposes import OtpPurpose
from app.services.user_service import UserService


class PasswordResetService:
    """Resets a password in three steps without revealing whether an email has an account.

    Send a code, verify it for a reset token, then set the new password with that token. The one-step
    ``reset`` keeps the older contract for clients that send code and password together.
    """

    def __init__(self, session: AsyncSession, otp: OtpService, users: UserService) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            otp: One-time code service.
            users: Applies the new password and ends sessions.
        """
        self.session = session
        self.otp = otp
        self.users = users

    async def request_code(self, email: str) -> None:
        """Email a reset code when the address belongs to an active account that can sign in.

        The outcome is identical for unknown addresses and while the resend cooldown is active, so the
        endpoint cannot be used to discover registered emails.

        Args:
            email: Address entered by the person resetting.
        """
        address = email.lower()
        if await self._find(address) is None:
            return
        try:
            await self.otp.issue(address, OtpPurpose.PASSWORD_RESET, address)
        except ValidationFailedError as exc:
            if exc.code != "OTP_RESEND_COOLDOWN":
                raise

    async def verify_code(self, email: str, code: str) -> tuple[str, int]:
        """Check the code and return a token authorizing the new password.

        Args:
            email: Address the code was sent to.
            code: Six-digit code from the email.

        Returns:
            Tuple of reset token and its lifetime in seconds.

        Raises:
            ValidationFailedError: If the code is wrong, expired, or too many attempts were made.
        """
        address = email.lower()
        await self.otp.verify(address, OtpPurpose.PASSWORD_RESET, code)
        if await self._find(address) is None:
            raise ValidationFailedError(
                "The code is invalid or expired.", code="OTP_INVALID", status_code=400
            )
        token = await self.otp.issue_confirmation(address, OtpPurpose.PASSWORD_RESET)
        return token, settings.otp_confirmation_ttl_seconds

    async def reset_with_token(self, email: str, reset_token: str, new_password: str) -> None:
        """Set the new password with the token from :meth:`verify_code`.

        Raises:
            ValidationFailedError: If the token is missing, wrong, or already used.
        """
        address = email.lower()
        await self.otp.consume_confirmation(address, OtpPurpose.PASSWORD_RESET, reset_token)
        user = await self._find(address)
        if user is None:
            raise ValidationFailedError(
                "The confirmation is invalid or expired.", code="OTP_CONFIRMATION_INVALID", status_code=400
            )
        await self.users.reset_password(user, new_password)

    async def reset(self, email: str, code: str, new_password: str) -> None:
        """Verify the code and set the new password in one call (older contract).

        Raises:
            ValidationFailedError: If the code is wrong, expired, or too many attempts were made.
        """
        token, _ = await self.verify_code(email, code)
        await self.reset_with_token(email, token, new_password)

    async def _find(self, address: str) -> UserModel | None:
        user = await self.session.scalar(select(UserModel).where(func.lower(UserModel.email) == address))
        return user if user is not None and user.is_active else None
