import uuid
import warnings
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core import database
from app.core.config import settings
from app.core.errors import AuthenticationError, ConflictError, DomainError
from app.core.security import (
    create_access_token,
    create_agent_token,
    decode_agent_token,
    decode_jwt_token,
)
from app.models.refresh_token import RefreshTokenModel
from app.models.user import UserModel
from tests.conftest import RegisterUser


async def refresh(client: AsyncClient, token: str):
    client.cookies.clear()
    return await client.post("/api/v1/auth/refresh", headers={"Cookie": f"refresh_token={token}"})


@pytest.mark.asyncio
async def test_password_change_invalidates_old_tokens_and_returns_new_ones(
    client: AsyncClient, register_user: RegisterUser, request_otp
) -> None:
    """After a password change the previous access and refresh tokens stop working."""
    user = await register_user("u@example.com")
    code = await request_otp(user.headers, "password_change")

    change = await client.post(
        "/api/v1/users/me/change-password",
        headers=user.headers,
        json={"old_password": "Password123!", "new_password": "NewPassword456!", "code": code},
    )
    assert change.status_code == 200, change.text

    old_access = await client.get("/api/v1/auth/me", headers=user.headers)
    assert old_access.status_code == 401
    assert (await refresh(client, user.refresh_token)).status_code == 401

    new_headers = {"Authorization": f"Bearer {change.json()['tokens']['access_token']}"}
    assert (await client.get("/api/v1/auth/me", headers=new_headers)).status_code == 200


@pytest.mark.asyncio
async def test_refresh_token_is_single_use_and_reuse_revokes_the_family(
    client: AsyncClient, register_user: RegisterUser, db_session: AsyncSession
) -> None:
    """Rotating works once; replaying the old token kills every token in the family."""
    user = await register_user("u@example.com")

    first = await refresh(client, user.refresh_token)
    assert first.status_code == 200
    rotated = first.cookies["refresh_token"]

    replay = await refresh(client, user.refresh_token)
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"

    after_revocation = await refresh(client, rotated)
    assert after_revocation.status_code == 401

    rows = (await db_session.scalars(select(RefreshTokenModel))).all()
    assert len({r.family_id for r in rows}) == 1
    assert all(r.revoked_at is not None for r in rows)


@pytest.mark.asyncio
@pytest.mark.parametrize("production", [False, True])
async def test_refresh_token_only_travels_in_a_protected_cookie(
    client: AsyncClient, register_user: RegisterUser, monkeypatch: pytest.MonkeyPatch, production: bool
) -> None:
    """Scripts never see the refresh token; production cookies also require HTTPS."""
    user = await register_user("u@example.com")
    if production:
        monkeypatch.setattr(settings, "environment", "production")

    signed_in = await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": "Password123!"}
    )

    assert "refresh_token" not in signed_in.json()
    attributes = {part.strip().lower() for part in signed_in.headers["set-cookie"].split(";")[1:]}
    assert {
        "httponly",
        "samesite=strict",
        "path=/api/v1/auth",
        f"max-age={settings.refresh_token_expire_days * 86400}",
    } <= attributes
    assert ("secure" in attributes) is production


@pytest.mark.asyncio
async def test_refresh_without_the_cookie_is_rejected(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """The old request body is no longer accepted in place of the cookie."""
    user = await register_user("u@example.com")
    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": user.refresh_token})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_TOKEN"


@pytest.mark.asyncio
async def test_logout_ends_the_session_after_the_access_token_expired(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """The cookie alone identifies the session, and the browser is told to drop it."""
    user = await register_user("u@example.com")
    claims = decode_jwt_token(user.headers["Authorization"].removeprefix("Bearer "))
    expired = forge({**claims, "exp": datetime.now(UTC) - timedelta(seconds=5)})

    response = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {expired}", "Cookie": f"refresh_token={user.refresh_token}"},
    )

    assert response.status_code == 204
    cleared = response.headers["set-cookie"].lower()
    assert "max-age=0" in cleared and "path=/api/v1/auth" in cleared
    assert (await refresh(client, user.refresh_token)).status_code == 401
    assert (await client.get("/api/v1/auth/me", headers=user.headers)).status_code == 401


@pytest.mark.asyncio
async def test_token_types_are_not_interchangeable(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """A refresh token cannot authenticate requests and an access token cannot refresh."""
    user = await register_user("u@example.com")

    as_bearer = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {user.refresh_token}"}
    )
    assert as_bearer.status_code == 401

    access = user.headers["Authorization"].removeprefix("Bearer ")
    assert (await refresh(client, access)).status_code == 401


@pytest.mark.asyncio
async def test_invalid_token_error_does_not_leak_parser_details(client: AsyncClient) -> None:
    """A malformed JWT yields a generic message."""
    response = await client.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer not.a.jwt"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid or expired token."


@pytest.mark.asyncio
async def test_db_dependency_commits_only_when_error_requests_it(test_engine) -> None:
    """DomainError(commit_changes=True) persists side effects, other errors roll back."""
    factory = async_sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    async with factory() as setup:
        user = UserModel(email="dep@example.com", full_name="Dep", password_hash="x")
        setup.add(user)
        await setup.commit()
        user_id = user.id

    original = database.async_session_factory
    database.async_session_factory = factory
    try:

        async def fail_after_insert(jti: str, error: Exception) -> None:
            generator = database.get_db_session()
            session = await generator.__anext__()
            session.add(
                RefreshTokenModel(
                    jti=jti, family_id="f", user_id=user_id, expires_at=datetime(2030, 1, 1)
                )
            )
            await session.flush()
            with pytest.raises(type(error)):
                await generator.athrow(error)

        await fail_after_insert("kept", DomainError("keep", commit_changes=True))
        await fail_after_insert("discarded", ConflictError("discard"))
    finally:
        database.async_session_factory = original

    async with factory() as session:
        jtis = [row.jti for row in (await session.scalars(select(RefreshTokenModel))).all()]
    assert jtis == ["kept"]


def forge(claims: dict, key: str | None = None, algorithm: str = "HS256") -> str:
    """Sign arbitrary claims, defaulting to the application's real secret."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", jwt.warnings.InsecureKeyLengthWarning)
        return jwt.encode(claims, key or settings.secret_key, algorithm=algorithm)


def valid_claims(**overrides: object) -> dict:
    now = datetime.now(UTC)
    claims = {"sub": str(uuid.uuid4()), "type": "access", "iat": now, "exp": now + timedelta(minutes=5)}
    claims.update(overrides)
    return claims


def test_a_well_formed_token_decodes() -> None:
    claims = decode_jwt_token(forge(valid_claims()))
    assert claims["type"] == "access"


@pytest.mark.parametrize(
    "token",
    [
        pytest.param(forge(valid_claims(), key="x" * 40), id="wrong-signing-key"),
        pytest.param(forge(valid_claims(exp=datetime.now(UTC) - timedelta(seconds=5))), id="expired"),
        pytest.param(
            jwt.encode(valid_claims(), key=None, algorithm="none"), id="unsigned-alg-none"
        ),
        pytest.param(
            forge({k: v for k, v in valid_claims().items() if k != "exp"}), id="missing-exp"
        ),
        pytest.param(
            forge({k: v for k, v in valid_claims().items() if k != "sub"}), id="missing-sub"
        ),
        pytest.param(
            forge({k: v for k, v in valid_claims().items() if k != "type"}), id="missing-type"
        ),
        pytest.param(forge(valid_claims(), algorithm="HS512"), id="unexpected-algorithm"),
        pytest.param(forge(valid_claims(aud="agent")), id="agent-audience-as-access-token"),
        pytest.param("not-a-jwt", id="garbage"),
    ],
)
def test_invalid_tokens_are_rejected_without_leaking_the_parser_error(token: str) -> None:
    """TC-SEC-06: signature, algorithm, expiry and required-claim checks all fail closed."""
    with pytest.raises(AuthenticationError) as exc:
        decode_jwt_token(token)
    assert exc.value.code == "INVALID_TOKEN"
    assert exc.value.message == "Invalid or expired token."


def test_agent_tokens_need_the_agent_audience_and_type() -> None:
    meeting_id, conversation_id = uuid.uuid4(), uuid.uuid4()
    token = create_agent_token(uuid.uuid4(), meeting_id, conversation_id, token_version=3)
    claims = decode_agent_token(token)
    assert claims["aud"] == "agent" and claims["scope"] == f"meeting:{meeting_id}"

    wrong_type = forge(valid_claims(aud="agent", type="access"))
    no_audience = forge(valid_claims(type="agent"))
    other_audience = forge(valid_claims(type="agent", aud="someone-else"))
    for bad in (wrong_type, no_audience, other_audience, create_access_token({"sub": "u"})):
        with pytest.raises(AuthenticationError):
            decode_agent_token(bad)
