"""Automatic demo accounts: published passwords in development, never in production."""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password, verify_password
from app.db.session import get_engine
from app.models import Base, User
from app.seed import __main__ as cli
from app.seed.demo_accounts import DEMO_ADMIN_PASSWORD, DEMO_PASSWORD, admin_credentials, demo_password

SECRET = "k3Yq9-Zw7Lr2-Xb8Nt5-Pd4Vh6-Jm1Cs0-Qf"


@pytest.fixture
def make_settings(tmp_path):
    url = f"sqlite+pysqlite:///{tmp_path / 'demo.db'}"
    Base.metadata.create_all(get_engine(url))

    def make(**values) -> Settings:
        base = {"database_url": url, "seed_admin_email": "", "seed_admin_password": "", "seed_demo_password": ""}
        return Settings(_env_file=None, **{**base, "env": "development", "jwt_secret": SECRET, **values})

    return make


def passwords(settings: Settings) -> dict[str, str]:
    with Session(get_engine(settings.database_url)) as db:
        return {str(u.email): u.password_hash for u in db.scalars(select(User)).all()}


def test_blank_env_values_give_the_published_accounts(make_settings):
    settings = make_settings(seed_admin_email="admin@example.test")  # as in a copied .env.example
    assert cli.startup(settings) == 0
    users = passwords(settings)
    assert len(users) == 7
    assert verify_password(users["admin@example.test"], DEMO_ADMIN_PASSWORD)
    for email in ("student@example.test", "state.officer@example.test", "district.officer@example.test"):
        assert verify_password(users[email], DEMO_PASSWORD)
    assert cli.startup(settings) == 0
    assert passwords(settings) == users


def test_existing_accounts_and_chosen_passwords_are_kept(make_settings):
    chosen = make_settings(seed_admin_password="Synthetic-Chief-Pass-1!", seed_admin_email="admin@example.test",
                           seed_demo_password="Synthetic-Demo-Pass-1!")
    cli.startup(chosen)
    before = passwords(chosen)
    assert verify_password(before["student@example.test"], "Synthetic-Demo-Pass-1!")
    cli.startup(make_settings())
    assert passwords(chosen) == before


def test_a_weak_password_does_not_stop_the_site(make_settings):
    settings = make_settings(seed_demo_password="weak")
    assert cli.startup(settings) == 0
    assert passwords(settings) == {}


def test_production_creates_nothing_and_refuses_published_passwords(make_settings):
    production = make_settings(env="production")
    assert admin_credentials(production) is None
    assert demo_password(production) is None
    assert demo_password(make_settings(env="production", seed_demo_password="Synthetic-Demo-Pass-1!")) is None
    assert cli.startup(production) == 0
    assert passwords(production) == {}

    cli.startup(make_settings())
    assert cli.startup(production) == 1

    with Session(get_engine(production.database_url)) as db:
        for user in db.scalars(select(User)).all():
            user.password_hash = hash_password("Synthetic-New-Pass-77!")
        db.commit()
    assert cli.startup(production) == 0


def test_the_test_environment_gets_no_published_accounts(make_settings):
    settings = make_settings(env="test")
    assert admin_credentials(settings) is None
    assert demo_password(settings) is None
    assert cli.startup(settings) == 0
    assert passwords(settings) == {}
