import re

import pytest
from httpx import AsyncClient

from app.core.config import settings
from app.core.ephemeral_store import InMemoryEphemeralStore
from app.services.device_info import parse_user_agent
from app.services.google_oauth_service import GoogleProfile
from tests.conftest import FakeGoogle, RecordingMailer, RegisterUser, RequestOtp

CHROME_MAC = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
IPHONE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
)
PASSWORD = "Password123!"


async def login(client: AsyncClient, email: str, user_agent: str, password: str = PASSWORD) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers={"User-Agent": user_agent},
    )
    assert response.status_code == 200, response.text
    tokens = {**response.json(), "refresh_token": response.cookies["refresh_token"]}
    client.cookies.clear()
    return tokens


def bearer(tokens: dict[str, str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_user_agent_is_summarised() -> None:
    """Browser and system are named, and unknown agents get a neutral label."""
    mac = parse_user_agent(CHROME_MAC, "1.2.3.4")
    assert (mac.device_name, mac.browser, mac.os, mac.ip_address) == (
        "Chrome on macOS",
        "Chrome",
        "macOS",
        "1.2.3.4",
    )
    assert parse_user_agent(IPHONE).device_name == "Safari on iOS"
    assert parse_user_agent(None).device_name == "Unknown device"


@pytest.mark.asyncio
async def test_ephemeral_store_semantics(ephemeral: InMemoryEphemeralStore) -> None:
    """Values are read once with pop, absent-only writes do not overwrite, counters count."""
    await ephemeral.put("k", "v", 60)
    assert await ephemeral.pop("k") == "v"
    assert await ephemeral.pop("k") is None
    assert await ephemeral.put_if_absent("a", "1", 60) is True
    assert await ephemeral.put_if_absent("a", "2", 60) is False
    assert await ephemeral.get("a") == "1"
    assert [await ephemeral.increment("c", 60) for _ in range(3)] == [1, 2, 3]
    await ephemeral.put("gone", "x", 0)
    assert await ephemeral.get("gone") is None


@pytest.mark.asyncio
async def test_sessions_list_devices_and_flag_the_current_one(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """Each sign-in is a device; the list marks the one making the request."""
    account = await register_user("devices@example.com")
    phone = await login(client, account.email, IPHONE)
    sessions = (await client.get("/api/v1/auth/sessions", headers=bearer(phone))).json()
    assert len(sessions) == 2
    current = [s for s in sessions if s["is_current"]]
    assert len(current) == 1 and current[0]["device_name"] == "Safari on iOS"


@pytest.mark.asyncio
async def test_revoking_a_session_stops_its_tokens_at_once(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """The revoked device loses its access token immediately and cannot refresh."""
    account = await register_user("revoke@example.com")
    laptop = await login(client, account.email, CHROME_MAC)
    phone = await login(client, account.email, IPHONE)
    sessions = (await client.get("/api/v1/auth/sessions", headers=bearer(phone))).json()
    laptop_id = next(s["id"] for s in sessions if s["device_name"] == "Chrome on macOS")

    assert (
        await client.delete(f"/api/v1/auth/sessions/{laptop_id}", headers=bearer(phone))
    ).status_code == 204

    assert (await client.get("/api/v1/auth/me", headers=bearer(laptop))).json()["error"][
        "code"
    ] == "SESSION_REVOKED"
    refreshed = await client.post(
        "/api/v1/auth/refresh", headers={"Cookie": f"refresh_token={laptop['refresh_token']}"}
    )
    assert refreshed.status_code == 401
    assert (await client.get("/api/v1/auth/me", headers=bearer(phone))).status_code == 200


@pytest.mark.asyncio
async def test_a_user_cannot_revoke_someone_elses_session(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """Session ids of other accounts are reported as not found."""
    owner = await register_user("owner-sessions@example.com")
    stranger = await register_user("stranger-sessions@example.com")
    owner_session = (await client.get("/api/v1/auth/sessions", headers=owner.headers)).json()[0]["id"]
    response = await client.delete(f"/api/v1/auth/sessions/{owner_session}", headers=stranger.headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_logout_and_sign_out_other_devices(client: AsyncClient, register_user: RegisterUser) -> None:
    """Logout ends the current device; bulk sign-out keeps only the caller."""
    account = await register_user("logout@example.com")
    second = await login(client, account.email, CHROME_MAC)
    third = await login(client, account.email, IPHONE)

    result = await client.delete("/api/v1/auth/sessions", headers=bearer(third))
    assert result.json() == {"revoked": 2}
    assert (await client.get("/api/v1/auth/me", headers=account.headers)).status_code == 401
    assert (await client.get("/api/v1/auth/me", headers=bearer(second))).status_code == 401

    assert (await client.post("/api/v1/auth/logout", headers=bearer(third))).status_code == 204
    assert (await client.get("/api/v1/auth/me", headers=bearer(third))).status_code == 401


@pytest.mark.asyncio
async def test_login_history_records_success_and_failure(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """Wrong passwords are kept in the history of the account they targeted."""
    account = await register_user("history@example.com")
    bad = await client.post("/api/v1/auth/login", json={"email": account.email, "password": "wrong-password"})
    assert bad.status_code == 401
    history = (await client.get("/api/v1/auth/login-history", headers=account.headers)).json()
    assert {entry["status"] for entry in history} == {"success", "failed"}
    failed = next(entry for entry in history if entry["status"] == "failed")
    assert failed["failure_reason"] == "invalid_credentials"


@pytest.mark.asyncio
async def test_password_change_signs_other_devices_out(
    client: AsyncClient, register_user: RegisterUser, request_otp: RequestOtp
) -> None:
    """Changing the password keeps only the device that changed it."""
    account = await register_user("change@example.com")
    other = await login(client, account.email, CHROME_MAC)
    code = await request_otp(account.headers, "password_change")
    response = await client.post(
        "/api/v1/users/me/change-password",
        json={"old_password": PASSWORD, "new_password": "NewPassword456!", "code": code},
        headers=account.headers,
    )
    assert response.status_code == 200
    fresh = {"Authorization": f"Bearer {response.json()['tokens']['access_token']}"}
    assert (await client.get("/api/v1/auth/me", headers=bearer(other))).status_code == 401
    assert (await client.get("/api/v1/auth/me", headers=fresh)).status_code == 200
    assert len((await client.get("/api/v1/auth/sessions", headers=fresh)).json()) == 1


@pytest.mark.asyncio
async def test_password_reset_with_emailed_code(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer
) -> None:
    """The code from the email resets the password, works once, and ends every session."""
    account = await register_user("reset@example.com")
    unknown = await client.post("/api/v1/auth/password/forgot", json={"email": "nobody@example.com"})
    assert unknown.status_code == 202 and mailer.sent == []

    assert (
        await client.post("/api/v1/auth/password/forgot", json={"email": account.email})
    ).status_code == 202
    code = re.search(r"\b(\d{6})\b", mailer.sent[0][2]).group(1)  # type: ignore[union-attr]
    wrong = await client.post(
        "/api/v1/auth/password/reset",
        json={
            "email": account.email,
            "code": "000000" if code != "000000" else "111111",
            "new_password": "ResetPass789!",
        },
    )
    assert wrong.json()["error"]["code"] == "OTP_INVALID"

    done = await client.post(
        "/api/v1/auth/password/reset",
        json={"email": account.email, "code": code, "new_password": "ResetPass789!"},
    )
    assert done.status_code == 200
    again = await client.post(
        "/api/v1/auth/password/reset",
        json={"email": account.email, "code": code, "new_password": "Another123!"},
    )
    assert again.status_code == 400
    assert (await client.get("/api/v1/auth/me", headers=account.headers)).status_code == 401
    await login(client, account.email, CHROME_MAC, "ResetPass789!")


@pytest.mark.asyncio
async def test_password_reset_locks_after_too_many_wrong_codes(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer
) -> None:
    """Guessing the six digits is cut off after five attempts, even for the right code afterwards."""
    account = await register_user("lockout@example.com")
    await client.post("/api/v1/auth/password/forgot", json={"email": account.email})
    code = re.search(r"\b(\d{6})\b", mailer.sent[0][2]).group(1)  # type: ignore[union-attr]
    guess = "000000" if code != "000000" else "111111"
    for _ in range(5):
        await client.post(
            "/api/v1/auth/password/reset",
            json={"email": account.email, "code": guess, "new_password": "ResetPass789!"},
        )
    late = await client.post(
        "/api/v1/auth/password/reset",
        json={"email": account.email, "code": code, "new_password": "ResetPass789!"},
    )
    assert late.status_code == 429


@pytest.mark.asyncio
async def test_reset_code_is_not_resent_inside_the_cooldown(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer
) -> None:
    """A second request within a minute sends nothing and answers the same."""
    account = await register_user("cooldown@example.com")
    for _ in range(2):
        assert (
            await client.post("/api/v1/auth/password/forgot", json={"email": account.email})
        ).status_code == 202
    assert len(mailer.sent) == 1


@pytest.mark.asyncio
async def test_google_is_reported_disabled_without_a_client(client: AsyncClient) -> None:
    """With no client id the providers list is empty and the start URL is not available."""
    assert (await client.get("/api/v1/auth/providers")).json() == {"google": False}
    assert (await client.get("/api/v1/auth/google")).status_code == 404


@pytest.fixture
def google_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "google_client_id", "client-id")
    monkeypatch.setattr(settings, "google_client_secret", "client-secret")


async def finish_google(client: AsyncClient, google: FakeGoogle, profile: GoogleProfile) -> dict[str, str]:
    google.profile = profile
    url = (await client.get("/api/v1/auth/google")).json()["url"]
    state = re.search(r"state=([^&]+)", url).group(1)  # type: ignore[union-attr]
    callback = await client.get(
        f"/api/v1/auth/google/callback?code=abc&state={state}", follow_redirects=False
    )
    assert callback.status_code == 302
    location = callback.headers["location"]
    assert location.startswith(f"{settings.frontend_url}/auth/google/callback#code=")
    code = location.split("#code=")[1]
    exchanged = await client.post("/api/v1/auth/google/exchange", json={"code": code})
    assert exchanged.status_code == 200, exchanged.text
    assert (await client.post("/api/v1/auth/google/exchange", json={"code": code})).status_code == 401
    return exchanged.json()


@pytest.mark.usefixtures("google_enabled")
@pytest.mark.asyncio
async def test_google_sign_in_creates_a_passwordless_account(
    client: AsyncClient, google: FakeGoogle, request_otp: RequestOtp
) -> None:
    """A first Google sign-in creates the account, which then sets a password of its own."""
    assert (await client.get("/api/v1/auth/providers")).json() == {"google": True}
    tokens = await finish_google(
        client, google, GoogleProfile("sub-1", "new.person@example.com", "New Person", None)
    )
    me = (await client.get("/api/v1/auth/me", headers=bearer(tokens))).json()
    assert me["email"] == "new.person@example.com" and me["has_password"] is False
    assert google.seen and google.seen[0][1]

    password_login = await client.post(
        "/api/v1/auth/login", json={"email": me["email"], "password": PASSWORD}
    )
    assert password_login.status_code == 401

    changed = await client.post(
        "/api/v1/users/me/change-password",
        json={"old_password": "x", "new_password": PASSWORD, "code": "000000"},
        headers=bearer(tokens),
    )
    assert changed.json()["error"]["code"] == "INVALID_CURRENT_PASSWORD"
    code = await request_otp(bearer(tokens), "password_change")
    assert (
        await client.post(
            "/api/v1/users/me/set-password",
            json={"new_password": PASSWORD, "code": code},
            headers=bearer(tokens),
        )
    ).status_code == 200
    await login(client, me["email"], CHROME_MAC)


@pytest.mark.usefixtures("google_enabled")
@pytest.mark.asyncio
async def test_google_links_to_an_existing_account_by_verified_email(
    client: AsyncClient, register_user: RegisterUser, google: FakeGoogle
) -> None:
    """The same email signs in to the existing account instead of creating a second one."""
    account = await register_user("existing@example.com")
    tokens = await finish_google(
        client, google, GoogleProfile("sub-2", "Existing@Example.com", "Existing", None)
    )
    me = (await client.get("/api/v1/auth/me", headers=bearer(tokens))).json()
    assert me["id"] == str(account.id) and me["has_password"] is True


@pytest.mark.usefixtures("google_enabled")
@pytest.mark.asyncio
async def test_google_state_works_once_and_unknown_state_is_rejected(
    client: AsyncClient, google: FakeGoogle
) -> None:
    """A replayed or invented state sends the browser back with an error instead of signing in."""
    google.profile = GoogleProfile("sub-3", "state@example.com", "State", None)
    url = (await client.get("/api/v1/auth/google")).json()["url"]
    state = re.search(r"state=([^&]+)", url).group(1)  # type: ignore[union-attr]
    first = await client.get(f"/api/v1/auth/google/callback?code=abc&state={state}", follow_redirects=False)
    assert "#code=" in first.headers["location"]
    replay = await client.get(f"/api/v1/auth/google/callback?code=abc&state={state}", follow_redirects=False)
    assert replay.headers["location"].endswith("#error=google_state_invalid")
    denied = await client.get("/api/v1/auth/google/callback?error=access_denied", follow_redirects=False)
    assert denied.headers["location"].endswith("#error=google_denied")


@pytest.mark.asyncio
async def test_profile_fields_can_be_set_and_cleared(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """Phone and bio are editable; null clears them and omitted fields stay."""
    account = await register_user("profile@example.com")
    saved = await client.patch(
        "/api/v1/users/me",
        json={"phone_number": "+84 912 345 678", "bio": "Product manager"},
        headers=account.headers,
    )
    assert saved.json()["bio"] == "Product manager"
    cleared = await client.patch("/api/v1/users/me", json={"bio": None}, headers=account.headers)
    body = cleared.json()
    assert (
        body["bio"] is None
        and body["phone_number"] == "+84 912 345 678"
        and body["full_name"] == "Test Person"
    )
    invalid = await client.patch("/api/v1/users/me", json={"phone_number": "abc"}, headers=account.headers)
    assert invalid.status_code == 422


@pytest.mark.asyncio
async def test_account_deletion_requires_the_password_and_frees_the_email(
    client: AsyncClient, register_user: RegisterUser, request_otp: RequestOtp
) -> None:
    """Closing the account needs the password, ends sign-in and lets the email register again."""
    account = await register_user("closing@example.com")
    preview = (await client.get("/api/v1/users/me/delete-preview", headers=account.headers)).json()
    assert preview["can_delete"] is True and preview["has_password"] is True

    code = await request_otp(account.headers, "account_deletion")
    wrong = await client.request(
        "DELETE", "/api/v1/users/me", json={"password": "nope-nope", "code": code}, headers=account.headers
    )
    assert wrong.status_code == 400
    done = await client.request(
        "DELETE", "/api/v1/users/me", json={"password": PASSWORD, "code": code}, headers=account.headers
    )
    assert done.status_code == 204
    assert (await client.get("/api/v1/auth/me", headers=account.headers)).status_code == 401
    assert (
        await client.post("/api/v1/auth/login", json={"email": account.email, "password": PASSWORD})
    ).status_code == 401
    await register_user(account.email)
