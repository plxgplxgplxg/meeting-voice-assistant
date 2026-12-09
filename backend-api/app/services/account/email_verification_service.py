from app.core.clock import utc_now
from app.core.errors import ConflictError
from app.models.user import UserModel
from app.services.otp.otp_service import OtpIssue, OtpService
from app.services.otp.purposes import OtpPurpose


class EmailVerificationService:
    """Confirms that a user controls the email address of their account."""

    def __init__(self, otp: OtpService) -> None:
        """Initialize the service.

        Args:
            otp: One-time code service.
        """
        self.otp = otp

    async def send(self, user: UserModel) -> OtpIssue:
        """Email a verification code.

        Args:
            user: Signed-in user.

        Returns:
            Code lifetime and resend delay.

        Raises:
            ConflictError: ``EMAIL_ALREADY_VERIFIED`` when there is nothing to verify.
        """
        if user.email_verified:
            raise ConflictError("The email is already verified.", code="EMAIL_ALREADY_VERIFIED")
        return await self.otp.issue(str(user.id), OtpPurpose.EMAIL_VERIFICATION, user.email)

    async def verify(self, user: UserModel, code: str) -> None:
        """Mark the email verified when the code matches.

        Args:
            user: Signed-in user.
            code: Six-digit code from the email.

        Raises:
            ValidationFailedError: If the code is wrong, expired, or locked.
        """
        await self.otp.verify(str(user.id), OtpPurpose.EMAIL_VERIFICATION, code)
        user.email_verified_at = utc_now()
