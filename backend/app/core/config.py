"""Application configuration loaded from environment variables."""

import secrets
from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(48)


class Settings(BaseSettings):
    """Typed environment settings for the Krikbuzz Live backend.

    All secrets and connection strings must be supplied via environment
    variables or a local `.env` file (never hardcoded in source control).
    """

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Krikbuzz Live API"
    environment: str = "development"
    debug: bool = True
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database & Redis configuration (PostgreSQL-first; Redis optional locally with fallback)
    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/krikbuzz_live"
    )
    redis_url: str = ""

    # Security settings
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 1440

    # Optional seed admin account (configured via env only — never hardcoded)
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: str = ""
    bootstrap_admin_name: str = "Match Admin"

    # AI settings (modular provider)
    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    ai_timeout_seconds: float = 8.0

    # Moderation failure policy: "fallback" uses deterministic local safety rules when LLM is unavailable
    moderation_fallback_policy: str = "fallback"

    # Rate limit settings for chat
    chat_rate_limit_max: int = 5
    chat_rate_limit_window_seconds: int = 10

    # Demo simulator settings
    simulator_enabled: bool = True
    simulator_match_id: str = "demo"
    simulator_interval_seconds: float = 3.0

    @field_validator("cors_origins")
    @classmethod
    def strip_cors_origins(cls, value: str) -> str:
        return value.strip()

    @property
    def cors_origin_list(self) -> List[str]:
        """Return parsed, non-empty CORS origin strings."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def effective_jwt_secret(self) -> str:
        """Return configured JWT secret or an ephemeral dev-only key.

        In production, JWT_SECRET_KEY MUST be explicitly configured.
        """
        if self.jwt_secret_key and not self.jwt_secret_key.startswith("replace-with-"):
            return self.jwt_secret_key
        if self.environment.lower() == "production":
            raise RuntimeError("JWT_SECRET_KEY must be set in production environment.")
        return _EPHEMERAL_DEV_SECRET

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
