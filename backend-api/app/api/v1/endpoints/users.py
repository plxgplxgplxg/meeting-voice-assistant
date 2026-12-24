from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from fastapi.responses import Response

from app.api.auth_cookies import deliver_tokens
from app.api.deps import (
    AccountSecurityServiceDep,
    AuthServiceDep,
    CurrentUser,
    DbSession,
    Storage,
    UserServiceDep,
)
from app.api.rate_limit import limit_password_reset
from app.core.errors import NotFoundError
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
from app.services.avatar_service import MAX_AVATAR_BYTES, avatar_key, save_avatar
from app.services.device_info import device_from_request
from app.services.otp.purposes import OtpPurpose

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("/me/avatar", response_model=UserResponse)
async def upload_avatar(
    current_user: CurrentUser, db: DbSession, storage: Storage, file: UploadFile = File(...)
) -> UserResponse:
    """Store the current user's validated profile image in private object storage."""
    old_key = avatar_key(current_user)
    current_user.avatar_url = await save_avatar(current_user, storage, await file.read(MAX_AVATAR_BYTES + 1))
    new_key = avatar_key(current_user)
    try:
        await db.commit()
    except Exception:
        if new_key:
            await storage.delete(new_key)
        raise
    if old_key:
        await storage.delete(old_key)
    return UserResponse.model_validate(current_user)


@router.get("/me/avatar")
async def get_avatar(current_user: CurrentUser, storage: Storage) -> Response:
    """Serve the signed-in user's private profile image."""
    key = avatar_key(current_user)
    if not key or not await storage.exists(key):
        raise NotFoundError("Avatar not found.")
    return Response(
        await storage.read_bytes(key), media_type="image/png", headers={"Cache-Control": "private, no-store"}
    )


@router.delete("/me/avatar", response_model=UserResponse)
async def delete_avatar(current_user: CurrentUser, db: DbSession, storage: Storage) -> UserResponse:
    """Remove the profile image and restore the initials fallback."""
    key = avatar_key(current_user)
    current_user.avatar_url = None
    await db.commit()
    if key:
        await storage.delete(key)
    return UserResponse.model_validate(current_user)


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
    response: Response,
    current_user: CurrentUser,
    security: AccountSecurityServiceDep,
    auth: AuthServiceDep,
) -> dict[str, str | TokenResponse]:
    """Change the password (old password plus emailed code), sign every device out, return fresh tokens."""
    await security.change_password(current_user, payload)
    tokens = await auth.issue_tokens(current_user, device=device_from_request(request))
    return {"message": "Password changed successfully.", "tokens": deliver_tokens(response, tokens)}


@router.post("/me/set-password")
async def set_my_password(
    payload: SetPasswordRequest,
    request: Request,
    response: Response,
    current_user: CurrentUser,
    security: AccountSecurityServiceDep,
    auth: AuthServiceDep,
) -> dict[str, str | TokenResponse]:
    """Create a password (emailed code required) for a Google account, then sign in again on this device."""
    await security.set_password(current_user, payload.new_password, payload.code)
    tokens = await auth.issue_tokens(current_user, device=device_from_request(request))
    return {"message": "Password set successfully.", "tokens": deliver_tokens(response, tokens)}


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


@router.post(
    "/me/email/change/send", response_model=OtpSendResponse, dependencies=[Depends(limit_password_reset)]
)
async def send_email_change_code(
    payload: ChangeEmailRequest, current_user: CurrentUser, security: AccountSecurityServiceDep
) -> OtpSendResponse:
    """Email a code to the new address; the email only changes after the code is confirmed."""
    issued = await security.request_email_change(current_user, payload.new_email, payload.current_password)
    return OtpSendResponse(expires_in=issued.expires_in, retry_after=issued.retry_after)


@router.post(
    "/me/email/change/confirm", response_model=UserResponse, dependencies=[Depends(limit_password_reset)]
)
async def confirm_email_change(
    payload: OtpCodeRequest, current_user: CurrentUser, security: AccountSecurityServiceDep
) -> UserResponse:
    """Switch the account email using the code sent to the new address."""
    await security.confirm_email_change(current_user, payload.code)
    return UserResponse.model_validate(current_user)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_account(
    payload: DeleteAccountRequest,
    current_user: CurrentUser,
    security: AccountSecurityServiceDep,
    db: DbSession,
    storage: Storage,
) -> None:
    """Close the account after the emailed code and the password (or email for Google-only accounts)."""
    key = avatar_key(current_user)
    await security.delete_account(current_user, payload)
    await db.commit()
    if key:
        await storage.delete(key)
