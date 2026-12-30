"""Application settings loaded from environment variables / .env file."""

from functools import lru_cache
from ipaddress import IPv4Network, IPv6Network, ip_network
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DEV_JWT_SECRET = "dev-only-change-me-please-32-chars-minimum"
# Fragments that appear in the published sample secrets; never acceptable in production.
_SAMPLE_SECRET_MARKERS = ("change-me", "changeme", "dev-only")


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
    # Two tabs can present the same refresh cookie at the same moment. A token rotated less
    # than this many seconds ago is not treated as stolen while its session is still alive.
    refresh_reuse_grace_seconds: int = Field(default=10, ge=0, le=60)
    # Local convenience only: return the password-reset token in the API response because no
    # mail service is connected. Honoured in development and only for student accounts.
    dev_expose_reset_token: bool = False

    # Comma-separated addresses/networks of our own reverse proxies. X-Forwarded-For is
    # ignored unless the direct peer is listed here.
    trusted_proxies: str = ""

    # Rate limiting (in-memory per process; see docs/design/09-security-design.md §9)
    rate_limit_enabled: bool = True
    rl_login_ip_per_min: int = Field(default=10, ge=1)
    rl_login_email_per_min: int = Field(default=5, ge=1)
    rl_register_per_hour: int = Field(default=5, ge=1)
    rl_forgot_per_15min: int = Field(default=3, ge=1)
    rl_reset_per_min: int = Field(default=5, ge=1)
    rl_refresh_per_min: int = Field(default=60, ge=1)
    rl_upload_per_hour: int = Field(default=60, ge=1)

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
    def trusted_proxy_networks(self) -> list[IPv4Network | IPv6Network]:
        return [
            ip_network(item.strip(), strict=False)
            for item in self.trusted_proxies.split(",")
            if item.strip()
        ]

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @property
    def refresh_cookie_secure(self) -> bool:
        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.is_production

    @field_validator("cookie_secure", mode="before")
    @classmethod
    def _blank_cookie_secure_is_unset(cls, value: object) -> object:
        # Docker Compose passes an empty string when the variable is not set.
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("trusted_proxies")
    @classmethod
    def _trusted_proxies_are_networks(cls, value: str) -> str:
        for item in value.split(","):
            if item.strip():
                ip_network(item.strip(), strict=False)
        return value

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.env != "production":
            return self
        secret = self.jwt_secret.strip()
        if (
            len(secret) < 32
            or len(set(secret)) < 10
            or any(marker in secret.lower() for marker in _SAMPLE_SECRET_MARKERS)
        ):
            raise ValueError(
                "JWT_SECRET must be a long random value (>= 32 characters, not a sample value) in production"
            )
        if self.cookie_secure is False:
            raise ValueError("COOKIE_SECURE cannot be false in production; leave it unset or use true")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
