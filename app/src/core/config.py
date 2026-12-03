from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal[
    "development",
    "test",
    "staging",
    "production",
]


class Settings(BaseSettings):
    # =========================================================================
    # Application
    # =========================================================================

    environment: Environment = "development"

    debug: bool = Field(default=False, validation_alias="CINNAMON_DEBUG")

    service_name: str = "cinnamon"

    host: str = "0.0.0.0"  # noqa: S104 - service must listen on the container interface

    port: int = Field(
        default=8000,
        ge=1,
        le=65535,
    )

    # =========================================================================
    # Gemma / vLLM
    # =========================================================================

    llm_model: str = "google/gemma-4-26B-A4B-it"

    llm_base_url: str = "http://localhost:8100/v1"

    llm_api_key: SecretStr | None = None

    # Operational limit, not necessarily the model's theoretical maximum.
    llm_context_limit: int = Field(
        default=64_000,
        ge=4_096,
    )

    llm_output_limit: int = Field(
        default=4_096,
        ge=128,
    )

    llm_safety_margin: int = Field(
        default=2_048,
        ge=0,
    )

    llm_temperature: float = Field(
        default=0.2,
        ge=0,
        le=2,
    )

    llm_top_p: float = Field(
        default=0.9,
        gt=0,
        le=1,
    )

    llm_timeout_seconds: float = Field(
        default=120,
        gt=0,
        le=600,
    )

    # =========================================================================
    # Whisper
    # =========================================================================

    whisper_model: str = "large-v3-turbo"

    whisper_device: Literal[
        "auto",
        "cpu",
        "cuda",
    ] = "auto"

    whisper_compute_type: str = "float16"

    whisper_language: str | None = None

    whisper_beam_size: int = Field(
        default=5,
        ge=1,
        le=20,
    )

    whisper_word_timestamps: bool = True

    # =========================================================================
    # Audio
    # =========================================================================

    audio_sample_rate: int = Field(
        default=16_000,
        ge=8_000,
        le=96_000,
    )

    audio_channels: Literal[1, 2] = 1

    max_audio_upload_mb: int = Field(
        default=200,
        ge=1,
        le=2_000,
    )

    # =========================================================================
    # Speech service
    # =========================================================================

    # Set on the API: speech requests are forwarded to this service (the GPU
    # VM). Unset: speech models run in this process.
    speech_url: str | None = None

    speech_timeout_seconds: float = Field(
        default=300,
        gt=0,
        le=3_600,
    )

    # =========================================================================
    # Search
    # =========================================================================

    web_search_enabled: bool = True

    web_search_api_key: SecretStr | None = None

    web_search_max_results: int = Field(
        default=8,
        ge=1,
        le=20,
    )

    web_search_timeout_seconds: float = Field(
        default=15,
        gt=0,
        le=60,
    )

    # =========================================================================
    # Node.js backend
    # =========================================================================

    node_api_url: str = "http://localhost:3000"

    internal_api_key: SecretStr | None = None

    # HS256 secret for realtime WebSocket tokens (at least 32 characters).
    realtime_token_secret: SecretStr | None = None

    # =========================================================================
    # GCP
    # =========================================================================

    gcp_project_id: str | None = None

    gcp_region: str = "europe-west1"

    gcp_storage_bucket: str | None = None

    # =========================================================================
    # Runtime
    # =========================================================================

    log_level: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = "INFO"

    request_timeout_seconds: float = Field(
        default=30,
        gt=0,
        le=300,
    )

    # Speaker detection

    speaker_model: str = "pyannote/speaker-diarization-community-1"

    speaker_device: Literal[
        "auto",
        "cpu",
        "cuda",
    ] = "auto"

    huggingface_token: SecretStr | None = None

    # =========================================================================
    # Embeddings
    # =========================================================================

    embedding_model: str = "BAAI/bge-m3"

    embedding_device: Literal[
        "auto",
        "cpu",
        "cuda",
    ] = "auto"

    embedding_batch_size: int = Field(
        default=32,
        ge=1,
        le=256,
    )

    embedding_dimension: int = Field(
        default=1024,
        gt=0,
    )

    embedding_normalize: bool = True

    # =========================================================================
    # Vector database
    # =========================================================================

    vector_database_url: SecretStr = SecretStr(
        "postgresql://postgres:postgres@localhost:5432/cinnamon"
    )

    vector_pool_min_size: int = Field(
        default=2,
        ge=1,
        le=20,
    )

    vector_pool_max_size: int = Field(
        default=10,
        ge=1,
        le=100,
    )

    vector_command_timeout_seconds: float = Field(
        default=30.0,
        gt=0,
        le=300,
    )

    # =========================================================================
    # RAG
    # =========================================================================

    rag_default_min_score: float = Field(
        default=0.25,
        ge=-1,
        le=1,
    )

    rag_context_tokens: int = Field(
        default=12_000,
        ge=1_000,
        le=48_000,
    )

    rag_max_source_tokens: int = Field(
        default=2_500,
        ge=100,
        le=8_000,
    )

    rag_answer_tokens: int = Field(
        default=1_800,
        ge=128,
        le=8_192,
    )

    # Maximum model turns per run. Each turn may call one tool.
    agent_max_steps: int = Field(default=6, ge=1, le=12)

    agent_max_tokens: int = Field(default=1_024, ge=128, le=4_096)

    agent_temperature: float = Field(default=0.1, ge=0, le=1)

    # Tool results longer than this are cut before they reach the model.
    agent_tool_result_chars: int = Field(default=12_000, ge=1_000, le=50_000)

    agent_proposal_ttl_hours: int = Field(default=72, ge=1, le=720)

    # =========================================================================
    # Jobs (PostgreSQL queue)
    # =========================================================================

    # Defaults to vector_database_url when unset.
    jobs_database_url: SecretStr | None = None

    jobs_result_bucket: str | None = None

    jobs_result_directory: Path | None = None

    # Jobs processed at the same time by one worker. GPU work: keep it low.
    jobs_concurrency: int = Field(
        default=1,
        ge=1,
        le=16,
    )

    # Fallback poll when no NOTIFY arrives.
    jobs_poll_seconds: float = Field(
        default=15,
        ge=1,
        le=300,
    )

    jobs_max_attempts: int = Field(
        default=5,
        ge=1,
        le=50,
    )

    jobs_retry_base_seconds: int = Field(
        default=30,
        ge=1,
        le=3_600,
    )

    jobs_retry_max_seconds: int = Field(
        default=900,
        ge=1,
        le=86_400,
    )

    jobs_lease_seconds: int = Field(
        default=300,
        ge=60,
        le=21_600,
    )

    jobs_lease_refresh_seconds: int = Field(
        default=60,
        ge=10,
        le=600,
    )

    # On shutdown, running jobs get this long before they are released.
    jobs_shutdown_seconds: float = Field(
        default=30,
        ge=0,
        le=600,
    )

    # =========================================================================
    # Migrations
    # =========================================================================

    # Defaults to the repository's migrations/ directory.
    migrations_dir: Path | None = None

    # =========================================================================
    # Pydantic Settings
    # =========================================================================

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        hide_input_in_errors=True,
        extra="ignore",
    )

    # =========================================================================
    # Validation
    # =========================================================================

    @field_validator("internal_api_key")
    @classmethod
    def validate_internal_api_key(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None

        secret = value.get_secret_value()

        if len(secret) < 32 or any(not 33 <= ord(character) <= 126 for character in secret):
            raise ValueError(
                "internal_api_key must contain at least 32 printable ASCII characters "
                "without whitespace."
            )

        return value

    @field_validator(
        "llm_base_url",
        "node_api_url",
        "speech_url",
        mode="before",
    )
    @classmethod
    def remove_trailing_slash(
        cls,
        value: str | None,
    ) -> str | None:
        return value.rstrip("/") if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_llm_budget(self) -> Settings:
        reserved = self.llm_output_limit + self.llm_safety_margin

        if reserved >= self.llm_context_limit:
            raise ValueError(
                "llm_output_limit + llm_safety_margin must be smaller than llm_context_limit."
            )

        return self

    @model_validator(mode="after")
    def validate_production(self) -> Settings:
        if self.environment != "production":
            return self

        if self.debug:
            raise ValueError("debug must be false in production.")

        if self.internal_api_key is None:
            raise ValueError("internal_api_key is required in production.")

        if not self.gcp_project_id:
            raise ValueError("gcp_project_id is required in production.")

        if self.jobs_result_directory is not None:
            raise ValueError("Local job result storage is only allowed in development and test.")

        return self

    @model_validator(mode="after")
    def validate_jobs(
        self,
    ) -> Settings:
        if self.jobs_lease_refresh_seconds * 2 > self.jobs_lease_seconds:
            raise ValueError(
                "jobs_lease_seconds must be at least twice jobs_lease_refresh_seconds."
            )

        return self

    @model_validator(mode="after")
    def validate_vector_pool(
        self,
    ) -> Settings:
        if self.vector_pool_min_size > self.vector_pool_max_size:
            raise ValueError("vector_pool_min_size cannot exceed vector_pool_max_size.")

        return self

    @model_validator(mode="after")
    def validate_rag_budget(
        self,
    ) -> Settings:
        reserved = self.rag_context_tokens + self.rag_answer_tokens + self.llm_safety_margin

        if reserved >= self.llm_context_limit:
            raise ValueError(
                "RAG context + answer + safety margin must fit inside llm_context_limit."
            )

        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
