from fastapi import APIRouter, Depends, Request, status

from app.api.deps import AccountSecurityServiceDep, AuthServiceDep, CurrentUser, UserServiceDep
from app.api.rate_limit import limit_password_reset
from app.schemas.account import (
    ChangeEmailRequest,
    DeleteAccountPreview,
    DeleteAccountRequest,
    OtpCodeRequest,
    OtpSendResponse,
    SendAccountOtpRequest,
    SetPasswordRequest,
)
from app.schemas.auth import TokenResponse
from app.schemas.user import ChangePasswordRequest, UserResponse, UserUpdateRequest
from app.services.device_info import device_from_request
from app.services.otp.purposes import OtpPurpose

router = APIRouter(prefix="/users", tags=["Users"])


@router.patch("/me", response_model=UserResponse)
async def update_my_profile(
    payload: UserUpdateRequest,
    current_user: CurrentUser,
    service: UserServiceDep,
) -> UserResponse:
    """Update profile attributes for currently authenticated user."""
    updated = await service.update_profile(current_user, payload)
    return UserResponse.model_validate(updated)


@router.post("/me/change-password")
async def change_my_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: CurrentUser,
    security: AccountSecurityServiceDep,
    auth: AuthServiceDep,
) -> dict[str, str | TokenResponse]:
    """Change the password (old password plus emailed code), sign every device out, return fresh tokens."""
    await security.change_password(current_user, payload)
    tokens = await auth.issue_tokens(current_user, device=device_from_request(request))
    return {"message": "Password changed successfully.", "tokens": tokens}


@router.post("/me/set-password")
async def set_my_password(
    payload: SetPasswordRequest,
    request: Request,
    current_user: CurrentUser,
    security: AccountSecurityServiceDep,
    auth: AuthServiceDep,
) -> dict[str, str | TokenResponse]:
    """Create a password (emailed code required) for a Google account, then sign in again on this device."""
    await security.set_password(current_user, payload.new_password, payload.code)
    tokens = await auth.issue_tokens(current_user, device=device_from_request(request))
    return {"message": "Password set successfully.", "tokens": tokens}


@router.get("/me/delete-preview", response_model=DeleteAccountPreview)
async def preview_account_deletion(current_user: CurrentUser, users: UserServiceDep) -> DeleteAccountPreview:
    """Explain what closing the account affects and whether it is allowed now."""
    return await users.preview_delete(current_user)


@router.post("/me/otp/send", response_model=OtpSendResponse, dependencies=[Depends(limit_password_reset)])
async def send_account_otp(
    payload: SendAccountOtpRequest, current_user: CurrentUser, security: AccountSecurityServiceDep
) -> OtpSendResponse:
    """Email a code for a sensitive action (password change or account deletion)."""
    issued = await security.send_code(current_user, OtpPurpose(payload.purpose))
    return OtpSendResponse(expires_in=issued.expires_in, retry_after=issued.retry_after)


@router.post("/me/email/change/send", response_model=OtpSendResponse, dependencies=[Depends(limit_password_reset)])
async def send_email_change_code(
    payload: ChangeEmailRequest, current_user: CurrentUser, security: AccountSecurityServiceDep
) -> OtpSendResponse:
    """Email a code to the new address; the email only changes after the code is confirmed."""
    issued = await security.request_email_change(current_user, payload.new_email, payload.current_password)
    return OtpSendResponse(expires_in=issued.expires_in, retry_after=issued.retry_after)


@router.post("/me/email/change/confirm", response_model=UserResponse, dependencies=[Depends(limit_password_reset)])
async def confirm_email_change(
    payload: OtpCodeRequest, current_user: CurrentUser, security: AccountSecurityServiceDep
) -> UserResponse:
    """Switch the account email using the code sent to the new address."""
    await security.confirm_email_change(current_user, payload.code)
    return UserResponse.model_validate(current_user)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_account(
    payload: DeleteAccountRequest, current_user: CurrentUser, security: AccountSecurityServiceDep
) -> None:
    """Close the account after the emailed code and the password (or email for Google-only accounts)."""
    await security.delete_account(current_user, payload)
