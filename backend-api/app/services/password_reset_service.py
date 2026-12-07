"""Password reset by a six-digit code sent to the account email."""

import hashlib
import hmac
import json
import secrets

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.ephemeral_store import EphemeralStore
from app.core.errors import ValidationFailedError
from app.models.user import UserModel
from app.services.mailer import Mailer
from app.services.user_service import UserService

CODE_TTL_SECONDS = 600
RESEND_COOLDOWN_SECONDS = 60
MAX_ATTEMPTS = 5
CODE_KEY = "pwreset-code:"
COOLDOWN_KEY = "pwreset-cooldown:"
ATTEMPT_KEY = "pwreset-attempts:"


def _digest(email: str, code: str) -> str:
    return hmac.new(settings.secret_key.encode(), f"{email}:{code}".encode(), hashlib.sha256).hexdigest()


class PasswordResetService:
    """Issues and verifies password reset codes without revealing whether an email has an account."""

    def __init__(
        self, session: AsyncSession, store: EphemeralStore, mailer: Mailer, users: UserService
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            store: Shared store for codes, attempt counters and the resend cooldown.
            mailer: Delivers the code.
            users: Applies the new password and ends sessions.
        """
        self.session = session
        self.store = store
        self.mailer = mailer
        self.users = users

    async def request_code(self, email: str) -> None:
        """Email a reset code when the address belongs to an active account that can sign in.

        The outcome is identical for unknown addresses and while the resend cooldown is active, so the
        endpoint cannot be used to discover registered emails.

        Args:
            email: Address entered by the person resetting.
        """
        address = email.lower()
        if not await self.store.put_if_absent(f"{COOLDOWN_KEY}{address}", "1", RESEND_COOLDOWN_SECONDS):
            return
        user = await self._find(address)
        if user is None:
            return
        code = f"{secrets.randbelow(10**6):06d}"
        await self.store.put(
            f"{CODE_KEY}{address}", json.dumps({"digest": _digest(address, code)}), CODE_TTL_SECONDS
        )
        await self.store.delete(f"{ATTEMPT_KEY}{address}")
        await self.mailer.send(
            address,
            "Mã đặt lại mật khẩu",
            f"Mã đặt lại mật khẩu của bạn là {code}. Mã có hiệu lực {CODE_TTL_SECONDS // 60} phút. "
            "Nếu bạn không yêu cầu, hãy bỏ qua email này.",
        )

    async def reset(self, email: str, code: str, new_password: str) -> None:
        """Check the code and set the new password.

        Args:
            email: Address the code was sent to.
            code: Six-digit code from the email.
            new_password: The password to set.

        Raises:
            ValidationFailedError: If the code is wrong, expired, or too many attempts were made.
        """
        address = email.lower()
        invalid = ValidationFailedError(
            "The code is invalid or expired.", code="RESET_CODE_INVALID", status_code=400
        )
        if await self.store.increment(f"{ATTEMPT_KEY}{address}", CODE_TTL_SECONDS) > MAX_ATTEMPTS:
            await self.store.delete(f"{CODE_KEY}{address}")
            raise invalid
        raw = await self.store.get(f"{CODE_KEY}{address}")
        user = await self._find(address)
        if (
            raw is None
            or user is None
            or not hmac.compare_digest(json.loads(raw)["digest"], _digest(address, code))
        ):
            raise invalid
        await self.store.delete(f"{CODE_KEY}{address}")
        await self.users.reset_password(user, new_password)

    async def _find(self, address: str) -> UserModel | None:
        user = await self.session.scalar(select(UserModel).where(func.lower(UserModel.email) == address))
        return user if user is not None and user.is_active else None
