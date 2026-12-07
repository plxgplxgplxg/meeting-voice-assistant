from fastapi import APIRouter, Request, status

from app.api.deps import AuthServiceDep, CurrentUser, DbSession, UserServiceDep
from app.schemas.account import DeleteAccountPreview, DeleteAccountRequest, SetPasswordRequest
from app.schemas.auth import TokenResponse
from app.schemas.user import ChangePasswordRequest, UserResponse, UserUpdateRequest
from app.services.device_info import device_from_request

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
    users: UserServiceDep,
    auth: AuthServiceDep,
) -> dict[str, str | TokenResponse]:
    """Change the password, sign every device out, and return a fresh token pair for this one."""
    await users.change_password(current_user, payload)
    tokens = await auth.issue_tokens(current_user, device=device_from_request(request))
    return {"message": "Password changed successfully.", "tokens": tokens}


@router.post("/me/set-password")
async def set_my_password(
    payload: SetPasswordRequest,
    request: Request,
    current_user: CurrentUser,
    users: UserServiceDep,
    auth: AuthServiceDep,
) -> dict[str, str | TokenResponse]:
    """Create a password for an account that signed up with Google, then sign in again on this device."""
    await users.set_password(current_user, payload.new_password)
    tokens = await auth.issue_tokens(current_user, device=device_from_request(request))
    return {"message": "Password set successfully.", "tokens": tokens}


@router.get("/me/delete-preview", response_model=DeleteAccountPreview)
async def preview_account_deletion(current_user: CurrentUser, users: UserServiceDep) -> DeleteAccountPreview:
    """Explain what closing the account affects and whether it is allowed now."""
    return await users.preview_delete(current_user)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_account(
    payload: DeleteAccountRequest, current_user: CurrentUser, users: UserServiceDep, db: DbSession
) -> None:
    """Close the account after confirming the password (or the email for Google-only accounts)."""
    await users.delete_account(current_user, payload)
