import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SessionResponse(BaseModel):
    """A signed-in device of the current user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    device_name: str | None
    browser: str | None
    os: str | None
    ip_address: str | None
    login_method: str
    created_at: datetime
    last_active_at: datetime
    is_current: bool = False


class LoginHistoryResponse(BaseModel):
    """One sign-in attempt."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: str
    failure_reason: str | None
    method: str
    device_name: str | None
    browser: str | None
    os: str | None
    ip_address: str | None
    created_at: datetime


class RevokeResult(BaseModel):
    """How many sessions a bulk sign-out ended."""

    revoked: int


class AuthProvidersResponse(BaseModel):
    """Sign-in methods the deployment offers."""

    google: bool


class GoogleAuthorizeResponse(BaseModel):
    """Where to send the browser to start Google sign-in."""

    url: str


class GoogleExchangeRequest(BaseModel):
    """One-time code handed to the frontend after Google sign-in."""

    code: str = Field(min_length=16, max_length=128)


class ForgotPasswordRequest(BaseModel):
    """Start a password reset."""

    email: EmailStr


class VerifyResetOtpRequest(BaseModel):
    """Check the emailed reset code (step two of the reset)."""

    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class ResetTokenResponse(BaseModel):
    """Proof that the reset code was verified."""

    reset_token: str
    expires_in: int


class ResetWithTokenRequest(BaseModel):
    """Set the new password after the code was verified (step three of the reset)."""

    email: EmailStr
    reset_token: str = Field(min_length=16, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


class OtpSendResponse(BaseModel):
    """A code was sent."""

    expires_in: int
    retry_after: int


class OtpCodeRequest(BaseModel):
    """A six-digit code typed by the user."""

    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class SendAccountOtpRequest(BaseModel):
    """Ask for a code before a sensitive account action."""

    purpose: Literal["password_change", "account_deletion"]


class ChangeEmailRequest(BaseModel):
    """Start changing the account email; the code goes to the new address."""

    new_email: EmailStr
    current_password: str | None = Field(default=None, max_length=128)


class ResetPasswordRequest(BaseModel):
    """Finish a password reset with the code sent by email."""

    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    new_password: str = Field(min_length=6, max_length=128)


class SetPasswordRequest(BaseModel):
    """Create a password for an account that signed up through Google."""

    new_password: str = Field(min_length=6, max_length=128)
    code: str = Field(
        min_length=6, max_length=6, pattern=r"^\d{6}$", description="Code emailed for password_change."
    )


class DeleteAccountRequest(BaseModel):
    """Confirmation for closing the account: the password, or the email for Google-only accounts."""

    password: str | None = Field(default=None, max_length=128)
    confirm_email: EmailStr | None = None
    code: str = Field(
        min_length=6, max_length=6, pattern=r"^\d{6}$", description="Code emailed for account_deletion."
    )


class DeleteAccountPreview(BaseModel):
    """What closing the account affects."""

    owned_projects: int
    owned_projects_with_members: int
    has_password: bool
    can_delete: bool
