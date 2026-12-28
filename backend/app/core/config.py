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

    # Auth (Phase 3)
    jwt_secret: str = DEFAULT_DEV_JWT_SECRET
    access_token_ttl_min: int = Field(default=20, ge=1, le=240)
    refresh_token_ttl_days: int = Field(default=7, ge=1, le=90)
    password_reset_ttl_min: int = Field(default=30, ge=5, le=240)
    # Refresh cookie is Secure by default (derived from ENV=production); local HTTP
    # development can set COOKIE_SECURE=false explicitly.
    cookie_secure: bool | None = None

    # Rate limiting (in-memory per process; see docs/design/09-security-design.md §9)
    rate_limit_enabled: bool = True
    rl_login_ip_per_min: int = Field(default=10, ge=1)
    rl_login_email_per_min: int = Field(default=5, ge=1)
    rl_register_per_hour: int = Field(default=5, ge=1)
    rl_forgot_per_15min: int = Field(default=3, ge=1)
    rl_reset_per_min: int = Field(default=5, ge=1)
    rl_refresh_per_min: int = Field(default=60, ge=1)

    # Seeding (CLI only; never used by request handlers)
    seed_admin_email: str | None = None
    seed_admin_password: str | None = None
    seed_demo_password: str | None = None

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

    @property
    def refresh_cookie_secure(self) -> bool:
        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.is_production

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
