from typing import Literal, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_AI_SERVICE_TOKEN = "development-only-ai-service-token"
MIN_PRODUCTION_SECRET_LENGTH = 32

DEFAULT_GEMINI_MODEL = "gemini-3.6-flash"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
RETIRED_MODEL_PREFIXES = ("gemini-2.0",)


class AISettings(BaseSettings):
    """AI Service configuration settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Meeting AI & Audio Service"
    environment: str = "development"
    debug: bool = Field(default=True, validation_alias="APP_DEBUG")

    # Shared secret the backend sends as X-Service-Token
    ai_service_token: str = DEV_AI_SERVICE_TOKEN

    # Root directory that audio storage keys are resolved under
    storage_root: str = "/tmp/meeting_storage"
    minio_endpoint: str = "minio:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "meeting-files"
    minio_secure: bool = False

    # Audio Pipeline Configuration
    audio_pipeline_engine: str = "gladia"  # 'gladia', or 'mock' (development only)
    gladia_api_key: str = ""
    gladia_base_url: str = "https://api.gladia.io"
    gladia_max_wait_seconds: int = 1800
    # Fragments of one speaker closer than this are stored as a single transcript turn (0 disables).
    transcript_merge_gap_seconds: float = Field(default=1.0, ge=0)
    transcript_merge_max_turn_seconds: float = Field(default=30.0, gt=0)
    transcript_merge_max_turn_chars: int = Field(default=500, gt=0)
    transcript_merge_soft_turn_seconds: float = Field(default=15.0, gt=0)

    # LLM & Generation Configuration
    llm_provider: str = "openai"  # 'openai' or 'gemini'
    gemini_api_key: str = ""
    openai_api_key: str = ""
    # Empty values fall back to the provider default (see ``effective_llm_model``).
    llm_model: str = ""
    agent_llm_model: str = ""
    llm_timeout_seconds: float = Field(default=120.0, gt=0)
    # Transcripts longer than this are summarized in parts and merged (map-reduce).
    summary_max_input_chars: int = Field(default=60000, ge=2000)
    # Sent to Gemini and to OpenAI reasoning models (gpt-5*, gpt-6*, o*). Empty disables it for
    # Gemini and means the lowest supported effort for OpenAI. The agent always uses the lowest.
    llm_reasoning_effort: Literal["", "none", "minimal", "low", "medium", "high"] = "low"

    # Agent
    backend_api_url: str = "http://backend-api:8000"
    # ai-service-private conversation state (LangGraph checkpoints) in its own schema. Never business data.
    agent_checkpoint_db_url: str = ""
    agent_recursion_limit: int = 24

    # Embedding & Vector Database
    # 'auto' uses OpenAI except in mock mode, where it uses deterministic fake vectors.
    embedding_engine: Literal["auto", "openai", "fake"] = "auto"
    embedding_model_name: str = "text-embedding-3-small"
    embedding_dimensions: Literal[384] = 384
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/meeting_intelligence"
    redis_url: str = "redis://localhost:6379/0"

    # Local streaming ASR used for draft transcripts (live recording and upload previews).
    # 'auto' picks sherpa when the model files below exist, the fake engine in mock mode, else none.
    live_asr_engine: Literal["auto", "sherpa", "fake", "off"] = "auto"
    live_asr_encoder: str = ""
    live_asr_decoder: str = ""
    live_asr_joiner: str = ""
    live_asr_tokens: str = ""
    live_asr_num_threads: int = Field(default=2, ge=1, le=16)
    live_asr_decoding_method: Literal["greedy_search", "modified_beam_search"] = "greedy_search"
    live_asr_max_sessions: int = Field(default=4, ge=1, le=64)
    # Seconds of trailing silence that close a sentence, and the longest sentence before a forced cut.
    live_asr_endpoint_silence_seconds: float = Field(default=0.8, gt=0)
    live_asr_max_utterance_seconds: float = Field(default=15.0, gt=1)

    # Legacy / Local fallback configurations
    whisper_model_size: str = "base"
    compute_type: str = "int8"
    huggingface_token: str = ""

    @property
    def llm_api_key(self) -> str:
        """API key of the selected LLM provider."""
        return self.gemini_api_key if self.llm_provider.lower() == "gemini" else self.openai_api_key

    @property
    def effective_llm_model(self) -> str:
        """Chat model for summaries and RAG answers: ``LLM_MODEL`` or the provider default."""
        if self.llm_model.strip():
            return self.llm_model.strip()
        return DEFAULT_GEMINI_MODEL if self.llm_provider.lower() == "gemini" else DEFAULT_OPENAI_MODEL

    @property
    def effective_agent_model(self) -> str:
        """Chat model of the agent: ``AGENT_LLM_MODEL`` or the summary/RAG model."""
        return self.agent_llm_model.strip() or self.effective_llm_model

    @property
    def llm_base_url(self) -> str | None:
        """OpenAI-compatible base URL for Gemini, or None to use OpenAI's default."""
        if self.llm_provider.lower() == "gemini":
            return "https://generativelanguage.googleapis.com/v1beta/openai/"
        return None

    @property
    def is_production(self) -> bool:
        """Whether the process runs with production safeguards enabled."""
        return self.environment.lower() == "production"

    @property
    def use_mock_engine(self) -> bool:
        """Whether fake ASR and LLM adapters are selected (development only)."""
        return self.audio_pipeline_engine == "mock"

    @property
    def effective_embedding_engine(self) -> Literal["openai", "fake"]:
        """Embedding adapter in use: fake for mock mode, OpenAI otherwise."""
        if self.embedding_engine == "auto":
            return "fake" if self.use_mock_engine else "openai"
        return self.embedding_engine

    @model_validator(mode="after")
    def reject_retired_models(self) -> Self:
        """Refuse to start with a model family the provider has already shut down.

        Returns:
            The validated settings instance.

        Raises:
            ValueError: If the summary/RAG or agent model uses a retired prefix.
        """
        for name, model in (
            ("LLM_MODEL", self.effective_llm_model),
            ("AGENT_LLM_MODEL", self.effective_agent_model),
        ):
            if model.lower().startswith(RETIRED_MODEL_PREFIXES):
                raise ValueError(
                    f"{name}='{model}' has been shut down by its provider. "
                    f"Set {name} to a current model such as '{DEFAULT_GEMINI_MODEL}'."
                )
        return self

    @model_validator(mode="after")
    def validate_production_settings(self) -> Self:
        """Refuse to start in production with the default token or a development-only engine.

        Returns:
            The validated settings instance.

        Raises:
            ValueError: If production is configured insecurely.
        """
        if not self.is_production:
            return self
        if (
            self.ai_service_token == DEV_AI_SERVICE_TOKEN
            or len(self.ai_service_token) < MIN_PRODUCTION_SECRET_LENGTH
        ):
            raise ValueError(
                "Refusing to start in production: AI_SERVICE_TOKEN must be a non-default "
                f"value of at least {MIN_PRODUCTION_SECRET_LENGTH} characters."
            )
        if self.use_mock_engine:
            raise ValueError("Refusing to start in production with AUDIO_PIPELINE_ENGINE=mock.")
        if self.minio_access_key == "minioadmin" or self.minio_secret_key == "minioadmin":
            raise ValueError("Refusing to start in production with default MinIO credentials.")
        if self.effective_embedding_engine == "fake":
            raise ValueError("Refusing to start in production with EMBEDDING_ENGINE=fake.")
        return self


ai_settings = AISettings()
