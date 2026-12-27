"""Application settings loaded from environment variables / .env file."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DEV_JWT_SECRET = "dev-only-change-me-please-32-chars-minimum"


class Settings(BaseSettings):
    """Runtime configuration. All values can be overridden via environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "SIH26239 Scholarship Platform API"
    version: str = "0.1.0"
    env: Literal["development", "test", "production"] = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = (
        "postgresql+psycopg://scholarship:scholarship_dev_password@localhost:5432/scholarship"
    )

    # Auth (used from Phase 3 onward)
    jwt_secret: str = DEFAULT_DEV_JWT_SECRET
    access_token_ttl_min: int = Field(default=20, ge=1, le=240)
    refresh_token_ttl_days: int = Field(default=7, ge=1, le=90)
    cookie_secure: bool = False

    # HTTP
    cors_origins: str = "http://localhost:5173,http://localhost:8080"
    docs_enabled: bool = True

    # Storage & uploads
    storage_root: str = "./data/storage"
    max_upload_mb: int = Field(default=10, ge=1, le=100)

    # AI worker (worker process arrives in a later phase)
    ai_worker_poll_seconds: float = Field(default=2.0, gt=0)
    ai_max_attempts: int = Field(default=3, ge=1, le=10)

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.env == "production" and (
            self.jwt_secret == DEFAULT_DEV_JWT_SECRET or len(self.jwt_secret) < 32
        ):
            raise ValueError(
                "JWT_SECRET must be set to a strong value (>= 32 characters) in production"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
