import pytest
from httpx import AsyncClient
from pydantic import ValidationError

from app.core.config import (
    DEV_AI_SERVICE_TOKEN,
    DEV_SECRET_KEY,
    DEV_SEPAY_ACCOUNT_NAME,
    DEV_SEPAY_ACCOUNT_NUMBER,
    DEV_SEPAY_KEY,
    Settings,
)

STRONG = "x" * 40


def production(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "environment": "production",
        "sepay_account_number": "1234567890123",
        "sepay_account_name": "CONG TY TNHH MVA",
        "secret_key": STRONG,
        "sepay_webhook_api_key": STRONG,
        "ai_service_token": STRONG,
        "minio_access_key": "test-access-key",
        "minio_secret_key": "test-secret-key",
        "cors_origins": "https://app.example.com",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_production_accepts_strong_secrets() -> None:
    settings = production()
    assert settings.is_production
    assert settings.cors_origins == ["https://app.example.com"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("secret_key", DEV_SECRET_KEY),
        ("sepay_webhook_api_key", DEV_SEPAY_KEY),
        ("ai_service_token", DEV_AI_SERVICE_TOKEN),
        ("secret_key", "short"),
    ],
)
def test_production_refuses_default_or_short_secrets(field: str, value: str) -> None:
    with pytest.raises(ValidationError) as exc:
        production(**{field: value})
    assert field.upper() in str(exc.value)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sepay_account_number", DEV_SEPAY_ACCOUNT_NUMBER),
        ("sepay_account_number", "  "),
        ("sepay_account_name", DEV_SEPAY_ACCOUNT_NAME),
        ("sepay_account_name", ""),
    ],
)
def test_production_refuses_placeholder_payout_account(field: str, value: str) -> None:
    """TC-SEC-02, UAT-BIL-03: a forgotten account must not turn into a demo QR code."""
    with pytest.raises(ValidationError) as exc:
        production(**{field: value})
    assert field.upper() in str(exc.value)


@pytest.mark.parametrize("flag", ["APP_DEBUG", "SQL_ECHO"])
def test_production_refuses_debug_and_sql_echo(flag: str) -> None:
    with pytest.raises(ValidationError):
        production(**{flag: True})


def test_debug_and_sql_echo_are_off_by_default() -> None:
    settings = Settings(_env_file=None)
    assert settings.debug is False
    assert settings.sql_echo is False


def test_environment_is_normalized_and_restricted() -> None:
    assert production(environment=" Production ").is_production
    assert Settings(_env_file=None, environment="test").environment == "test"
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="staging")


def test_production_refuses_wildcard_cors() -> None:
    with pytest.raises(ValidationError):
        production(cors_origins="*")


def test_development_keeps_defaults_and_parses_comma_separated_origins() -> None:
    settings = Settings(_env_file=None, cors_origins="http://a.test, http://b.test")
    assert settings.cors_origins == ["http://a.test", "http://b.test"]
    assert not settings.is_production


@pytest.mark.asyncio
async def test_error_envelope_carries_code_path_and_request_id(client: AsyncClient) -> None:
    response = await client.get(
        "/api/v1/auth/me", headers={"X-Request-ID": "req-123"}
    )
    assert response.status_code == 401
    assert response.json() == {
        "error": {
            "code": "AUTHENTICATION_REQUIRED",
            "message": "Authentication required.",
            "path": "/api/v1/auth/me",
            "request_id": "req-123",
        }
    }
    assert response.headers["X-Request-ID"] == "req-123"


@pytest.mark.asyncio
async def test_validation_errors_use_the_same_envelope(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/login", json={"email": "nope"})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_FAILED"
    assert "email" in error["message"]


def test_settings_read_the_repository_root_env_file_and_let_the_local_one_win(
    tmp_path, monkeypatch
) -> None:
    from app.core.config import Settings

    service_dir = tmp_path / "backend-api"
    service_dir.mkdir()
    (tmp_path / ".env").write_text("MAX_UPLOAD_MB=11\nTRANSCRIPTION_POLL_SECONDS=2\n")
    (service_dir / ".env").write_text("TRANSCRIPTION_POLL_SECONDS=3\n")
    for name in ("MAX_UPLOAD_MB", "TRANSCRIPTION_POLL_SECONDS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(service_dir)

    settings = Settings()

    assert settings.max_upload_mb == 11
    assert settings.transcription_poll_seconds == 3.0


def test_default_job_timing_is_consistent() -> None:
    settings = Settings(_env_file=None)

    assert settings.max_job_countdown_seconds == 40.0
    assert settings.job_stale_after_seconds == 460.0


@pytest.mark.parametrize(
    "overrides",
    [
        {"job_step_timeout_seconds": 400},
        {"celery_task_time_limit_seconds": 900},
        {"job_retry_base_seconds": 400.0},
        {"transcription_poll_seconds": 1000.0},
    ],
)
def test_job_timing_that_would_make_the_broker_redeliver_is_rejected(overrides: dict) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **overrides)
