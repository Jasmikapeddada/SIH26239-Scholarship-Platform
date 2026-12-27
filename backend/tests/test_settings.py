import pytest
from pydantic import ValidationError

from app.core.config import DEFAULT_DEV_JWT_SECRET, Settings


def test_production_rejects_default_secret():
    with pytest.raises(ValidationError):
        Settings(env="production", jwt_secret=DEFAULT_DEV_JWT_SECRET)


def test_production_rejects_short_secret():
    with pytest.raises(ValidationError):
        Settings(env="production", jwt_secret="short")


def test_production_accepts_strong_secret():
    settings = Settings(env="production", jwt_secret="x" * 40)
    assert settings.is_production


def test_cors_origins_parsing():
    settings = Settings(env="test", cors_origins="http://a.test, http://b.test ,")
    assert settings.cors_origins_list == ["http://a.test", "http://b.test"]
