from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

DEV_SECRET_KEY = "development-only-secret-key-change-before-deploy"
DEV_SEPAY_KEY = "development-only-sepay-key"
DEV_AI_SERVICE_TOKEN = "development-only-ai-service-token"
DEV_SEPAY_ACCOUNT_NUMBER = "0987654321"
DEV_SEPAY_ACCOUNT_NAME = "DEMO ACCOUNT HOLDER"
MIN_PRODUCTION_SECRET_LENGTH = 32


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Meeting Intelligence Backend API"
    environment: Literal["development", "test", "production"] = "development"
    debug: bool = Field(default=False, validation_alias="APP_DEBUG")
    sql_echo: bool = Field(default=False, validation_alias="SQL_ECHO")
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/meeting_intelligence"
    redis_url: str = "redis://localhost:6379/0"
    ai_service_url: str = "http://localhost:8001"
    ai_service_token: str = DEV_AI_SERVICE_TOKEN

    # Comma separated list in the environment, e.g. "https://a.com,https://b.com"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]

    # Security & Auth
    secret_key: str = DEV_SECRET_KEY
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    bcrypt_rounds: int = 12
    refresh_token_expire_days: int = 30
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: str = ""

    # Public address of the web app, used for redirects after Google sign-in and in emails.
    frontend_url: str = "http://localhost:3000"
    # Google sign-in (OAuth 2.0 authorization code flow with PKCE); disabled while the client id is empty.
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/v1/auth/google/callback"
    # Outgoing email for password reset codes; with no host the code is written to the log in development.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = "no-reply@localhost"
    smtp_starttls: bool = True
    # Mail backend: smtp, log or file (file writes .eml messages to mail_outbox_dir, used by E2E).
    mail_backend: Literal["auto", "smtp", "log", "file"] = "auto"
    mail_outbox_dir: str = ".local-run/mail"
    # Calendar delivery: google (real API) or fake (JSON events in fake_calendar_dir).
    calendar_provider: Literal["google", "fake"] = "google"
    fake_calendar_dir: str = ".local-run/fake-calendar"
    fake_calendar_fail: bool = False
    integration_token_key: str = ""
    google_calendar_redirect_uri: str = (
        "http://localhost:8000/api/v1/integrations/google-calendar/callback"
    )
    # Dev-only endpoints (/dev/*) that inject scripted utterances and read the fake mailbox.
    enable_dev_endpoints: bool = False
    recap_delay_seconds: int = Field(default=120, ge=0)
    room_card_min_interval_seconds: int = Field(default=120, ge=0)
    memory_card_threshold: float = Field(default=0.82, ge=0, le=1)
    search_hybrid_enabled: bool = True
    turn_idle_timeout_seconds: int = Field(default=90, ge=5)
    join_code_attempts_per_minute: int = Field(default=10, ge=1)
    # One-time email codes (verification, reset, password change, email change, account deletion).
    agent_clock_override: datetime | None = None
    otp_ttl_seconds: int = Field(default=600, ge=60)
    otp_resend_cooldown_seconds: int = Field(default=60, ge=1)
    otp_max_attempts: int = Field(default=5, ge=1)
    otp_confirmation_ttl_seconds: int = Field(default=600, ge=60)
    # Stand-in code while no email sender is wired up: every OTP is this value. Refused in production.
    otp_fixed_code: str = Field(default="", pattern=r"^(\d{6})?$")

    # Storage
    storage_root: str = "/tmp/meeting_storage"
    max_upload_mb: int = 500
    minio_endpoint: str = "minio:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "meeting-files"
    minio_secure: bool = False

    # Background processing
    transcription_poll_seconds: float = 5.0
    transcription_max_wait_seconds: int = 1800
    job_max_attempts: int = 3
    job_retry_base_seconds: float = 10.0
    # One task run must finish within the step timeout (enforced inside the event loop, which
    # records a retryable failure) and always within the hard limit (Celery kills the child).
    # The broker redelivers an unacknowledged task after the visibility timeout, so it must
    # exceed both limits and every retry countdown or a slow task would run twice.
    job_step_timeout_seconds: int = 300
    celery_task_time_limit_seconds: int = 360
    celery_visibility_timeout_seconds: int = 900
    celery_result_expires_seconds: int = 3600
    job_reaper_interval_seconds: float = 60.0
    job_reaper_grace_seconds: int = 60
    sse_keepalive_seconds: float = 15.0
    # Live recording (FR-REC-*): audio parts of this many seconds are stored; a session with no
    # client for live_abandon_minutes is finished on its own.
    live_part_seconds: float = Field(default=5.0, gt=0)
    live_abandon_minutes: int = Field(default=30, ge=1)
    live_max_frame_bytes: int = Field(default=65536, ge=1024)
    live_quota_check_seconds: float = Field(default=60.0, gt=0)
    live_reaper_interval_seconds: float = Field(default=60.0, gt=0)
    # Draft transcripts of uploaded files (FR-PROC-11); needs the local ASR in the AI service.
    draft_asr_for_uploads: bool = True
    draft_max_seconds: float = Field(default=240.0, gt=0)
    events_poll_seconds: float = Field(default=2.0, gt=0)
    db_pool_size: int = 10
    db_max_overflow: int = 10
    db_pool_timeout_seconds: int = 10
    db_pool_recycle_seconds: int = 1800

    # VietQR / SePay Configuration
    sepay_bank_code: str = "MBBank"
    sepay_account_number: str = DEV_SEPAY_ACCOUNT_NUMBER
    sepay_account_name: str = DEV_SEPAY_ACCOUNT_NAME
    sepay_webhook_api_key: str = DEV_SEPAY_KEY

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_cors_origins(cls, value: object) -> object:
        """Accept a comma separated string for the CORS origin list.

        Args:
            value: Raw value from the environment or constructor.

        Returns:
            A list of trimmed origins when a string was given, else the input.
        """
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("environment", mode="before")
    @classmethod
    def normalize_environment(cls, value: object) -> object:
        """Accept any casing and surrounding whitespace for the environment name.

        Args:
            value: Raw value from the environment or constructor.

        Returns:
            The lower-cased, trimmed name when a string was given, else the input.
        """
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @property
    def max_job_countdown_seconds(self) -> float:
        """Longest delay the pipeline ever asks Celery to wait before re-running a job."""
        backoff = self.job_retry_base_seconds * 2 ** (max(self.job_max_attempts, 1) - 1)
        return max(self.transcription_poll_seconds, backoff)

    @property
    def job_stale_after_seconds(self) -> float:
        """How long a job may go without a heartbeat before the reaper requeues it.

        A healthy job is touched at least once per countdown plus one hard-limited run.
        """
        return (
            self.max_job_countdown_seconds
            + self.celery_task_time_limit_seconds
            + self.job_reaper_grace_seconds
        )

    @model_validator(mode="after")
    def validate_job_timing(self) -> Self:
        """Reject timing values under which Celery would redeliver or kill tasks wrongly.

        Returns:
            The validated settings instance.

        Raises:
            ValueError: If the limits are not ordered
                step timeout < hard limit < visibility timeout, or a retry countdown
                is not shorter than the visibility timeout.
        """
        if not self.job_step_timeout_seconds < self.celery_task_time_limit_seconds:
            raise ValueError("JOB_STEP_TIMEOUT_SECONDS must be below CELERY_TASK_TIME_LIMIT_SECONDS.")
        if not self.celery_task_time_limit_seconds < self.celery_visibility_timeout_seconds:
            raise ValueError(
                "CELERY_TASK_TIME_LIMIT_SECONDS must be below CELERY_VISIBILITY_TIMEOUT_SECONDS."
            )
        if self.max_job_countdown_seconds >= self.celery_visibility_timeout_seconds:
            raise ValueError(
                "Job retry countdowns must be shorter than CELERY_VISIBILITY_TIMEOUT_SECONDS."
            )
        return self

    @property
    def is_production(self) -> bool:
        """Whether the process runs with production safeguards enabled."""
        return self.environment.lower() == "production"

    @model_validator(mode="after")
    def validate_production_secrets(self) -> Self:
        """Refuse to start in production with default or weak secrets.

        Returns:
            The validated settings instance.

        Raises:
            ValueError: If debug is on, a secret equals its development default or is
                too short, or the payout bank account is still a placeholder.
        """
        if not self.is_production:
            return self

        if self.agent_clock_override is not None:
            raise ValueError("Refusing to start in production with AGENT_CLOCK_OVERRIDE set.")
        if self.otp_fixed_code:
            raise ValueError("Refusing to start in production with OTP_FIXED_CODE set.")
        if self.enable_dev_endpoints:
            raise ValueError("Refusing to start in production with ENABLE_DEV_ENDPOINTS set.")
        if self.calendar_provider == "fake" or self.mail_backend in ("file", "log"):
            raise ValueError("Refusing to start in production with a fake calendar or file mailer.")
        if self.debug:
            raise ValueError("Refusing to start in production with APP_DEBUG enabled.")
        if self.sql_echo:
            raise ValueError("Refusing to start in production with SQL_ECHO enabled.")
        if self.minio_access_key == "minioadmin" or self.minio_secret_key == "minioadmin":
            raise ValueError("Refusing to start in production with default MinIO credentials.")

        secrets_to_check = {
            "SECRET_KEY": (self.secret_key, DEV_SECRET_KEY),
            "SEPAY_WEBHOOK_API_KEY": (self.sepay_webhook_api_key, DEV_SEPAY_KEY),
            "AI_SERVICE_TOKEN": (self.ai_service_token, DEV_AI_SERVICE_TOKEN),
        }
        problems = [
            name
            for name, (value, default) in secrets_to_check.items()
            if value == default or len(value) < MIN_PRODUCTION_SECRET_LENGTH
        ]
        if problems:
            raise ValueError(
                "Refusing to start in production: "
                f"{', '.join(problems)} must be set to a non-default value of at "
                f"least {MIN_PRODUCTION_SECRET_LENGTH} characters."
            )
        payout = {
            "SEPAY_ACCOUNT_NUMBER": (self.sepay_account_number, DEV_SEPAY_ACCOUNT_NUMBER),
            "SEPAY_ACCOUNT_NAME": (self.sepay_account_name, DEV_SEPAY_ACCOUNT_NAME),
        }
        unset_payout = [
            name
            for name, (value, default) in payout.items()
            if not value.strip() or value == default
        ]
        if unset_payout:
            raise ValueError(
                "Refusing to start in production: "
                f"{', '.join(unset_payout)} must be set to the real receiving account."
            )
        if "*" in self.cors_origins:
            raise ValueError("Refusing to start in production with wildcard CORS_ORIGINS.")
        return self


settings = Settings()
