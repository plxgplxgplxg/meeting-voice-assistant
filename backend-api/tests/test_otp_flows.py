import re

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.ephemeral_store import InMemoryEphemeralStore
from app.core.errors import ValidationFailedError
from app.models.user import UserModel
from app.services.otp.otp_service import OtpService
from app.services.otp.purposes import OtpPurpose
from tests.conftest import RecordingMailer, RegisterUser, RequestOtp

PASSWORD = "Password123!"


def code_of(mailer: RecordingMailer) -> str:
    match = re.search(r"\b(\d{6})\b", mailer.sent[-1][2])
    assert match
    return match.group(1)


@pytest.fixture
def otp(mailer: RecordingMailer) -> OtpService:
    return OtpService(InMemoryEphemeralStore(), mailer)


@pytest.mark.asyncio
async def test_code_is_single_use_and_bound_to_purpose_and_subject(otp: OtpService, mailer: RecordingMailer) -> None:
    await otp.issue("u1", OtpPurpose.PASSWORD_CHANGE, "a@example.com", payload="x")
    code = code_of(mailer)
    with pytest.raises(ValidationFailedError):
        await otp.verify("u1", OtpPurpose.ACCOUNT_DELETION, code)
    with pytest.raises(ValidationFailedError):
        await otp.verify("u2", OtpPurpose.PASSWORD_CHANGE, code)
    assert await otp.verify("u1", OtpPurpose.PASSWORD_CHANGE, code) == "x"
    with pytest.raises(ValidationFailedError) as reused:
        await otp.verify("u1", OtpPurpose.PASSWORD_CHANGE, code)
    assert reused.value.code == "OTP_INVALID"


@pytest.mark.asyncio
async def test_fixed_code_replaces_random_code_when_configured(
    otp: OtpService, mailer: RecordingMailer, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "otp_fixed_code", "123456")
    await otp.issue("u1", OtpPurpose.PASSWORD_CHANGE, "a@example.com")
    assert code_of(mailer) == "123456"
    await otp.verify("u1", OtpPurpose.PASSWORD_CHANGE, "123456")


@pytest.mark.asyncio
async def test_resend_cooldown_and_attempt_lock(otp: OtpService, mailer: RecordingMailer) -> None:
    await otp.issue("u1", OtpPurpose.EMAIL_VERIFICATION, "a@example.com")
    with pytest.raises(ValidationFailedError) as cooling:
        await otp.issue("u1", OtpPurpose.EMAIL_VERIFICATION, "a@example.com")
    assert cooling.value.code == "OTP_RESEND_COOLDOWN" and cooling.value.status_code == 429
    assert len(mailer.sent) == 1

    code = code_of(mailer)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(settings.otp_max_attempts):
        with pytest.raises(ValidationFailedError):
            await otp.verify("u1", OtpPurpose.EMAIL_VERIFICATION, wrong)
    with pytest.raises(ValidationFailedError) as locked:
        await otp.verify("u1", OtpPurpose.EMAIL_VERIFICATION, code)
    assert locked.value.code == "OTP_TOO_MANY_ATTEMPTS"


@pytest.mark.asyncio
async def test_confirmation_token_works_once(otp: OtpService) -> None:
    token = await otp.issue_confirmation("a@example.com", OtpPurpose.PASSWORD_RESET)
    with pytest.raises(ValidationFailedError):
        await otp.consume_confirmation("a@example.com", OtpPurpose.PASSWORD_RESET, "wrong-token-value-123456")
    token = await otp.issue_confirmation("a@example.com", OtpPurpose.PASSWORD_RESET)
    await otp.consume_confirmation("a@example.com", OtpPurpose.PASSWORD_RESET, token)
    with pytest.raises(ValidationFailedError):
        await otp.consume_confirmation("a@example.com", OtpPurpose.PASSWORD_RESET, token)


@pytest.mark.asyncio
async def test_registration_sends_a_code_and_verifying_unlocks_gated_features(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer
) -> None:
    account = await register_user("fresh@example.com", verified=False)
    assert len(mailer.sent) == 1 and mailer.sent[0][0] == "fresh@example.com"
    me = (await client.get("/api/v1/auth/me", headers=account.headers)).json()
    assert me["email_verified"] is False

    gated = await client.post("/api/v1/payments/checkout", headers=account.headers, json={"plan_slug": "pro"})
    assert gated.status_code == 403 and gated.json()["error"]["code"] == "EMAIL_NOT_VERIFIED"

    wrong = await client.post("/api/v1/auth/email/verify", headers=account.headers, json={"code": "000000"})
    assert wrong.status_code == 400 and wrong.json()["error"]["code"] == "OTP_INVALID"
    ok = await client.post("/api/v1/auth/email/verify", headers=account.headers, json={"code": code_of(mailer)})
    assert ok.status_code == 200 and ok.json()["email_verified"] is True

    again = await client.post("/api/v1/auth/email/verify/send", headers=account.headers)
    assert again.status_code == 409 and again.json()["error"]["code"] == "EMAIL_ALREADY_VERIFIED"


@pytest.mark.asyncio
async def test_resend_verification_is_rate_limited_by_cooldown(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer
) -> None:
    account = await register_user("resend@example.com", verified=False)
    response = await client.post("/api/v1/auth/email/verify/send", headers=account.headers)
    assert response.status_code == 429 and response.json()["error"]["code"] == "OTP_RESEND_COOLDOWN"


@pytest.mark.asyncio
async def test_three_step_password_reset(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer
) -> None:
    account = await register_user("steps@example.com")
    assert (await client.post("/api/v1/auth/password/forgot/send-otp", json={"email": account.email})).status_code == 202
    code = code_of(mailer)

    wrong = await client.post("/api/v1/auth/password/forgot/verify-otp", json={"email": account.email, "code": "000000"})
    assert wrong.status_code == 400
    verified = await client.post("/api/v1/auth/password/forgot/verify-otp", json={"email": account.email, "code": code})
    assert verified.status_code == 200
    token = verified.json()["reset_token"]

    forged = await client.post(
        "/api/v1/auth/password/forgot/reset",
        json={"email": account.email, "reset_token": "x" * 40, "new_password": "BrandNew123!"},
    )
    assert forged.status_code == 400
    done = await client.post(
        "/api/v1/auth/password/forgot/reset",
        json={"email": account.email, "reset_token": token, "new_password": "BrandNew123!"},
    )
    assert done.status_code == 200
    replay = await client.post(
        "/api/v1/auth/password/forgot/reset",
        json={"email": account.email, "reset_token": token, "new_password": "Other12345!"},
    )
    assert replay.status_code == 400
    login = await client.post("/api/v1/auth/login", json={"email": account.email, "password": "BrandNew123!"})
    assert login.status_code == 200
    assert (await client.get("/api/v1/auth/me", headers=account.headers)).status_code == 401


@pytest.mark.asyncio
async def test_password_change_needs_old_password_and_code(
    client: AsyncClient, register_user: RegisterUser, request_otp: RequestOtp
) -> None:
    account = await register_user("change-otp@example.com")
    code = await request_otp(account.headers, "password_change")
    bad_old = await client.post(
        "/api/v1/users/me/change-password", headers=account.headers,
        json={"old_password": "wrong-password", "new_password": "NewPassword456!", "code": code},
    )
    assert bad_old.json()["error"]["code"] == "INVALID_CURRENT_PASSWORD"
    bad_code = await client.post(
        "/api/v1/users/me/change-password", headers=account.headers,
        json={"old_password": PASSWORD, "new_password": "NewPassword456!", "code": "000000"},
    )
    assert bad_code.json()["error"]["code"] == "OTP_INVALID"
    ok = await client.post(
        "/api/v1/users/me/change-password", headers=account.headers,
        json={"old_password": PASSWORD, "new_password": "NewPassword456!", "code": code},
    )
    assert ok.status_code == 200


@pytest.mark.asyncio
async def test_email_change_confirms_through_the_new_address(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer, db_session: AsyncSession
) -> None:
    account = await register_user("old@example.com")
    await register_user("taken@example.com")

    taken = await client.post(
        "/api/v1/users/me/email/change/send", headers=account.headers,
        json={"new_email": "taken@example.com", "current_password": PASSWORD},
    )
    assert taken.status_code == 409
    bad_password = await client.post(
        "/api/v1/users/me/email/change/send", headers=account.headers,
        json={"new_email": "new@example.com", "current_password": "nope-nope"},
    )
    assert bad_password.status_code == 400

    sent = await client.post(
        "/api/v1/users/me/email/change/send", headers=account.headers,
        json={"new_email": "New@Example.com", "current_password": PASSWORD},
    )
    assert sent.status_code == 200 and mailer.sent[-1][0] == "new@example.com"
    code = code_of(mailer)

    confirmed = await client.post("/api/v1/users/me/email/change/confirm", headers=account.headers, json={"code": code})
    assert confirmed.status_code == 200 and confirmed.json()["email"] == "new@example.com"
    assert mailer.sent[-1][0] == "old@example.com"
    user = await db_session.get(UserModel, account.id)
    await db_session.refresh(user)
    assert user.email == "new@example.com" and user.email_verified
    login = await client.post("/api/v1/auth/login", json={"email": "new@example.com", "password": PASSWORD})
    assert login.status_code == 200


@pytest.mark.asyncio
async def test_account_deletion_without_a_valid_code_is_refused(
    client: AsyncClient, register_user: RegisterUser, request_otp: RequestOtp
) -> None:
    account = await register_user("keep@example.com")
    no_code = await client.request("DELETE", "/api/v1/users/me", json={"password": PASSWORD}, headers=account.headers)
    assert no_code.status_code == 422
    wrong = await client.request(
        "DELETE", "/api/v1/users/me", json={"password": PASSWORD, "code": "123456"}, headers=account.headers
    )
    assert wrong.status_code == 400
    assert (await client.get("/api/v1/auth/me", headers=account.headers)).status_code == 200
    code = await request_otp(account.headers, "account_deletion")
    assert (
        await client.request("DELETE", "/api/v1/users/me", json={"password": PASSWORD, "code": code}, headers=account.headers)
    ).status_code == 204
