import pytest
from pydantic import ValidationError

from app.core.config import DEFAULT_DEV_JWT_SECRET, Settings

STRONG_SECRET = "q7Rk2vN9xLw4Tz8bHs3Yd6Jm1Pc5Fg0Ua"


def test_production_rejects_default_secret():
    with pytest.raises(ValidationError):
        Settings(env="production", jwt_secret=DEFAULT_DEV_JWT_SECRET)


def test_production_rejects_short_secret():
    with pytest.raises(ValidationError):
        Settings(env="production", jwt_secret="short")


def test_production_accepts_strong_secret():
    settings = Settings(env="production", jwt_secret=STRONG_SECRET)
    assert settings.is_production


def test_cors_origins_parsing():
    settings = Settings(env="test", cors_origins="http://a.test, http://b.test ,")
    assert settings.cors_origins_list == ["http://a.test", "http://b.test"]


@pytest.mark.parametrize(
    "secret",
    ["change-me-to-a-long-random-secret-at-least-32-characters", "x" * 40, " " * 40],
)
def test_production_rejects_sample_or_trivial_secrets(secret):
    with pytest.raises(ValidationError):
        Settings(env="production", jwt_secret=secret)


def test_refresh_cookie_is_secure_in_production_and_cannot_be_downgraded():
    # Compose passes an empty string when COOKIE_SECURE is not set.
    settings = Settings(env="production", jwt_secret=STRONG_SECRET, cookie_secure="")
    assert settings.refresh_cookie_secure is True
    with pytest.raises(ValidationError):
        Settings(env="production", jwt_secret=STRONG_SECRET, cookie_secure=False)
    assert Settings(env="development", cookie_secure="").refresh_cookie_secure is False


def test_trusted_proxies_must_be_addresses():
    assert len(Settings(env="test", trusted_proxies="172.28.0.10, 10.0.0.0/8").trusted_proxy_networks) == 2
    with pytest.raises(ValidationError):
        Settings(env="test", trusted_proxies="nginx")
