from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import ConflictError, ValidationFailedError
from app.core.security import verify_password
from app.models.user import UserModel
from app.schemas.account import DeleteAccountRequest
from app.schemas.user import ChangePasswordRequest
from app.services.mailer import Mailer
from app.services.otp.otp_service import OtpIssue, OtpService
from app.services.otp.purposes import OtpPurpose
from app.services.user_service import UserService


class AccountSecurityService:
    """Sensitive account actions that need a one-time code from the account email.

    The code proves control of the mailbox on top of the signed-in session, so a stolen
    session alone cannot change the password or email, or close the account.
    """

    def __init__(self, session: AsyncSession, otp: OtpService, users: UserService, mailer: Mailer) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            otp: One-time code service.
            users: Performs the actual account changes.
            mailer: Notifies the previous address after an email change.
        """
        self.session = session
        self.otp = otp
        self.users = users
        self.mailer = mailer

    async def send_code(self, user: UserModel, purpose: OtpPurpose) -> OtpIssue:
        """Email a code for a sensitive action to the account address.

        Args:
            user: Signed-in user.
            purpose: ``password_change`` or ``account_deletion``.

        Returns:
            Code lifetime and resend delay.
        """
        return await self.otp.issue(str(user.id), purpose, user.email)

    async def change_password(self, user: UserModel, payload: ChangePasswordRequest) -> None:
        """Change the password after checking the old one and the emailed code.

        Raises:
            ValidationFailedError: If the old password or the code is wrong.
        """
        self._check_current_password(user, payload.old_password)
        await self.otp.verify(str(user.id), OtpPurpose.PASSWORD_CHANGE, payload.code)
        await self.users.change_password(user, payload)

    async def set_password(self, user: UserModel, new_password: str, code: str) -> None:
        """Create the first password of a Google account after checking the emailed code.

        Raises:
            ValidationFailedError: If the code is wrong.
            ConflictError: If the account already has a password.
        """
        if user.password_hash:
            raise ConflictError("This account already has a password.", code="PASSWORD_ALREADY_SET")
        await self.otp.verify(str(user.id), OtpPurpose.PASSWORD_CHANGE, code)
        await self.users.set_password(user, new_password)

    async def request_email_change(
        self, user: UserModel, new_email: str, current_password: str | None
    ) -> OtpIssue:
        """Send a code to the new address; the email only changes once it is confirmed.

        Args:
            user: Signed-in user.
            new_email: Address to switch to.
            current_password: Required for accounts that have a password.

        Raises:
            ValidationFailedError: If the password is wrong or the address is unchanged.
            ConflictError: ``EMAIL_ALREADY_REGISTERED`` when another account uses the address.
        """
        address = new_email.lower()
        if user.password_hash:
            self._check_current_password(user, current_password or "")
        if address == user.email.lower():
            raise ValidationFailedError(
                "This is already your email.", code="EMAIL_UNCHANGED", status_code=400
            )
        await self._assert_email_free(address)
        return await self.otp.issue(str(user.id), OtpPurpose.EMAIL_CHANGE, address, payload=address)

    async def confirm_email_change(self, user: UserModel, code: str) -> None:
        """Switch the email to the address the code was sent to.

        Raises:
            ValidationFailedError: If the code is wrong or expired.
            ConflictError: If the address was taken in the meantime.
        """
        address = await self.otp.verify(str(user.id), OtpPurpose.EMAIL_CHANGE, code)
        await self._assert_email_free(address)
        previous = user.email
        user.email = address
        user.email_verified_at = utc_now()
        await self.session.flush()
        await self.mailer.send(
            previous,
            "Email tài khoản đã được thay đổi",
            f"Email đăng nhập của tài khoản đã đổi sang {address}. "
            "Nếu không phải bạn thực hiện, hãy liên hệ hỗ trợ ngay.",
        )

    async def delete_account(self, user: UserModel, payload: DeleteAccountRequest) -> None:
        """Close the account after the usual confirmation and the emailed code.

        Raises:
            ValidationFailedError: If the code, password or email confirmation is wrong.
            ConflictError: If the user still owns a project shared with other people.
        """
        await self.users.check_delete_confirmation(user, payload)
        await self.otp.verify(str(user.id), OtpPurpose.ACCOUNT_DELETION, payload.code)
        await self.users.delete_account(user, payload)

    @staticmethod
    def _check_current_password(user: UserModel, password: str) -> None:
        if not user.password_hash or not verify_password(password, user.password_hash):
            raise ValidationFailedError(
                "Current password verification failed.", code="INVALID_CURRENT_PASSWORD", status_code=400
            )

    async def _assert_email_free(self, address: str) -> None:
        taken = await self.session.scalar(select(UserModel.id).where(func.lower(UserModel.email) == address))
        if taken is not None:
            raise ConflictError("This email is already registered.", code="EMAIL_ALREADY_REGISTERED")
