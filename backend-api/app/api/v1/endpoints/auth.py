import uuid

import structlog
from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.responses import RedirectResponse

from app.api.auth_cookies import RefreshCookie, clear_refresh_cookie, deliver_tokens
from app.api.deps import (
    AuthServiceDep,
    BearerCredentials,
    CurrentSessionId,
    CurrentUser,
    DbSession,
    EmailVerificationServiceDep,
    Ephemeral,
    PasswordResetServiceDep,
    SessionServiceDep,
    get_google_client,
)
from app.api.rate_limit import limit_login, limit_password_reset, limit_refresh, limit_registration
from app.core.config import settings
from app.core.errors import DomainError
from app.schemas.account import (
    AuthProvidersResponse,
    ForgotPasswordRequest,
    GoogleAuthorizeResponse,
    GoogleExchangeRequest,
    LoginHistoryResponse,
    OtpCodeRequest,
    OtpSendResponse,
    ResetPasswordRequest,
    ResetTokenResponse,
    ResetWithTokenRequest,
    RevokeResult,
    SessionResponse,
    VerifyResetOtpRequest,
)
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
)
from app.schemas.user import UserResponse
from app.services.device_info import device_from_request
from app.services.google_oauth_service import GoogleClient, GoogleOAuthService, google_enabled

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_registration)],
)
async def register_user(
    payload: UserRegisterRequest,
    request: Request,
    response: Response,
    service: AuthServiceDep,
    db: DbSession,
    verification: EmailVerificationServiceDep,
) -> dict:
    """Register a new user account with default Free quota and email it a verification code."""
    user, tokens = await service.register(payload, device_from_request(request))
    await db.commit()
    code_sent = True
    try:
        await verification.send(user)
    except Exception:
        logger.exception("registration_otp_not_sent", user_id=str(user.id))
        code_sent = False
    return {
        "user": UserResponse.model_validate(user),
        "tokens": deliver_tokens(response, tokens),
        "email_verification_required": True,
        "verification_code_sent": code_sent,
    }


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(limit_login)])
async def login_user(
    payload: UserLoginRequest,
    request: Request,
    response: Response,
    service: AuthServiceDep,
    db: DbSession,
) -> TokenResponse:
    """Authenticate credentials and obtain JWT tokens."""
    _, tokens = await service.login(payload, device_from_request(request))
    await db.commit()
    return deliver_tokens(response, tokens)


@router.post("/refresh", response_model=TokenResponse, dependencies=[Depends(limit_refresh)])
async def refresh_token(
    response: Response, service: AuthServiceDep, refresh_cookie: RefreshCookie = None
) -> TokenResponse:
    """Obtain a new access token with the refresh token in the HttpOnly cookie, which is rotated."""
    return deliver_tokens(response, await service.refresh_token(refresh_cookie))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    credentials: BearerCredentials,
    service: AuthServiceDep,
    refresh_cookie: RefreshCookie = None,
) -> None:
    """Sign the current device out: its refresh token and access token stop working at once.

    Works with an expired access token too, because scripts cannot remove the HttpOnly cookie.
    """
    await service.logout(credentials.credentials if credentials else None, refresh_cookie)
    clear_refresh_cookie(response)


@router.get("/me", response_model=UserResponse)
async def get_current_authenticated_user(current_user: CurrentUser) -> UserResponse:
    """Retrieve profile of currently authenticated user."""
    return UserResponse.model_validate(current_user)


@router.get("/sessions", response_model=list[SessionResponse])
async def list_my_sessions(
    current_user: CurrentUser, session_id: CurrentSessionId, sessions: SessionServiceDep
) -> list[SessionResponse]:
    """List the devices signed in to the account, flagging the current one."""
    rows = await sessions.list_active(current_user.id, session_id)
    return [
        SessionResponse.model_validate(row).model_copy(update={"is_current": current})
        for row, current in rows
    ]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_my_session(
    session_id: uuid.UUID, current_user: CurrentUser, sessions: SessionServiceDep
) -> None:
    """Sign one device out."""
    await sessions.revoke(current_user.id, session_id)


@router.delete("/sessions", response_model=RevokeResult)
async def revoke_other_sessions(
    current_user: CurrentUser, session_id: CurrentSessionId, sessions: SessionServiceDep
) -> RevokeResult:
    """Sign every device out except the current one."""
    return RevokeResult(revoked=await sessions.revoke_others(current_user.id, session_id))


@router.get("/login-history", response_model=list[LoginHistoryResponse])
async def my_login_history(
    current_user: CurrentUser, sessions: SessionServiceDep
) -> list[LoginHistoryResponse]:
    """The latest sign-in attempts of the account, successful and failed."""
    return [LoginHistoryResponse.model_validate(row) for row in await sessions.login_history(current_user.id)]


@router.post(
    "/password/forgot/send-otp",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(limit_password_reset)],
)
@router.post(
    "/password/forgot",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(limit_password_reset)],
    deprecated=True,
)
async def forgot_password(payload: ForgotPasswordRequest, resets: PasswordResetServiceDep) -> dict[str, str]:
    """Email a reset code. The answer is the same whether or not the address has an account."""
    await resets.request_code(payload.email)
    return {"message": "If the email is registered, a reset code has been sent."}


@router.post(
    "/password/forgot/verify-otp",
    response_model=ResetTokenResponse,
    dependencies=[Depends(limit_password_reset)],
)
async def verify_reset_otp(
    payload: VerifyResetOtpRequest, resets: PasswordResetServiceDep
) -> ResetTokenResponse:
    """Check the emailed code and return a one-time token that authorizes the new password."""
    token, expires_in = await resets.verify_code(payload.email, payload.code)
    return ResetTokenResponse(reset_token=token, expires_in=expires_in)


@router.post("/password/forgot/reset", dependencies=[Depends(limit_password_reset)])
async def reset_password_with_token(
    payload: ResetWithTokenRequest, resets: PasswordResetServiceDep
) -> dict[str, str]:
    """Set the new password with the token from the verify step; every device is signed out."""
    await resets.reset_with_token(payload.email, payload.reset_token, payload.new_password)
    return {"message": "Password has been reset. Please sign in."}


@router.post("/password/reset", dependencies=[Depends(limit_password_reset)], deprecated=True)
async def reset_password(payload: ResetPasswordRequest, resets: PasswordResetServiceDep) -> dict[str, str]:
    """Set a new password with the emailed code in one step; every device is signed out."""
    await resets.reset(payload.email, payload.code, payload.new_password)
    return {"message": "Password has been reset. Please sign in."}


@router.post(
    "/email/verify/send", response_model=OtpSendResponse, dependencies=[Depends(limit_password_reset)]
)
async def send_email_verification(
    current_user: CurrentUser, verification: EmailVerificationServiceDep
) -> OtpSendResponse:
    """Email a code to confirm the account address."""
    issued = await verification.send(current_user)
    return OtpSendResponse(expires_in=issued.expires_in, retry_after=issued.retry_after)


@router.post("/email/verify", response_model=UserResponse, dependencies=[Depends(limit_password_reset)])
async def verify_email(
    payload: OtpCodeRequest, current_user: CurrentUser, verification: EmailVerificationServiceDep
) -> UserResponse:
    """Confirm the account address with the emailed code."""
    await verification.verify(current_user, payload.code)
    return UserResponse.model_validate(current_user)


@router.get("/providers", response_model=AuthProvidersResponse)
async def auth_providers() -> AuthProvidersResponse:
    """Which third-party sign-in methods this deployment offers."""
    return AuthProvidersResponse(google=google_enabled())


def _google_service(db: DbSession, store: Ephemeral, google: GoogleClient) -> GoogleOAuthService:
    return GoogleOAuthService(db, store, google)


@router.get("/google", response_model=GoogleAuthorizeResponse, dependencies=[Depends(limit_login)])
async def google_authorize(
    db: DbSession, store: Ephemeral, google: GoogleClient = Depends(get_google_client)
) -> GoogleAuthorizeResponse:
    """Create the Google consent URL; the frontend sends the browser there."""
    return GoogleAuthorizeResponse(url=await _google_service(db, store, google).authorization_url())


@router.get("/google/callback", include_in_schema=False)
async def google_callback(
    db: DbSession,
    store: Ephemeral,
    google: GoogleClient = Depends(get_google_client),
    code: str | None = Query(default=None, max_length=2048),
    state: str | None = Query(default=None, max_length=256),
    error: str | None = Query(default=None, max_length=256),
) -> RedirectResponse:
    """Finish Google sign-in and send the browser back to the web app with a one-time code in the fragment."""
    target = f"{settings.frontend_url.rstrip('/')}/auth/google/callback"
    if error or not code or not state:
        return RedirectResponse(f"{target}#error=google_denied", status_code=status.HTTP_302_FOUND)
    try:
        login_code = await _google_service(db, store, google).complete_callback(code, state)
    except DomainError as exc:
        return RedirectResponse(f"{target}#error={exc.code.lower()}", status_code=status.HTTP_302_FOUND)
    return RedirectResponse(f"{target}#code={login_code}", status_code=status.HTTP_302_FOUND)


@router.post("/google/exchange", response_model=TokenResponse, dependencies=[Depends(limit_login)])
async def google_exchange(
    payload: GoogleExchangeRequest,
    request: Request,
    response: Response,
    db: DbSession,
    store: Ephemeral,
    service: AuthServiceDep,
    google: GoogleClient = Depends(get_google_client),
) -> TokenResponse:
    """Trade the one-time code from the redirect for tokens; it works once within a minute."""
    user = await _google_service(db, store, google).redeem_login_code(payload.code)
    tokens = await service.issue_tokens(user, device=device_from_request(request), method="google")
    return deliver_tokens(response, tokens)
