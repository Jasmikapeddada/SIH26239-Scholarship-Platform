"""CLI: ``python -m app.seed`` (run Alembic migrations first).

Environment variables:
- SEED_ADMIN_EMAIL + SEED_ADMIN_PASSWORD: create/ensure the administrator account.
- SEED_DEMO_PASSWORD: create fictional demo institution, officers and student (never in production).

In development a blank password means the published one in ``demo_accounts.py``.
Existing accounts always keep their password.

``--startup`` is what the API container runs before it starts: it seeds in development, and in
production it only checks that no demo account still has a published password.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.db.session import get_engine
from app.seed.demo_accounts import (
    DEMO_STUDENT_EMAIL,
    accounts_with_published_password,
    admin_credentials,
    demo_password,
)
from app.seed.seed_data import (
    ensure_admin,
    ensure_demo_institutions,
    ensure_demo_officers,
    ensure_demo_student,
    seed_reference,
)

logger = logging.getLogger("app.seed")


def seed(settings: Settings) -> None:
    engine = get_engine(settings.database_url)
    with Session(engine, expire_on_commit=False) as db:
        result = seed_reference(db)
        admin_login = admin_credentials(settings)
        if admin_login:
            admin = ensure_admin(db, email=admin_login[0], password=admin_login[1])
            result.created_users.append(str(admin.email))
        else:
            logger.warning(
                "SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD not both set; admin account not created."
            )
        password = demo_password(settings)
        if password:
            ensure_demo_institutions(db)
            officers = ensure_demo_officers(db, password=password)
            student = ensure_demo_student(db, email=DEMO_STUDENT_EMAIL, password=password)
            result.created_users.extend(user.email for user in officers)
            result.created_users.append(str(student.email))
        elif settings.seed_demo_password:
            logger.warning("SEED_DEMO_PASSWORD ignored in production.")
        db.commit()
    logger.info(
        "Seed complete: %s states, %s roles, %s permissions, %s schemes, %s integrations, "
        "%s scheme_versions, users_ensured=%s",
        result.states,
        result.roles,
        result.permissions,
        result.schemes,
        result.integrations,
        result.scheme_versions,
        sorted(set(result.created_users)),
    )


def startup(settings: Settings) -> int:
    if settings.env == "production":
        with Session(get_engine(settings.database_url)) as db:
            unsafe = accounts_with_published_password(db)
        if unsafe:
            logger.error(
                "Refusing to start in production: these demo accounts still have a published password: %s",
                ", ".join(unsafe),
            )
            return 1
    elif settings.env == "development":
        try:
            seed(settings)
        except Exception:
            # The site must still open, for example when a password in .env is too weak.
            logger.exception("Automatic seeding failed. Fix the cause, then run: python -m app.seed")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.seed")
    parser.add_argument("--startup", action="store_true", help="used by the API container when it starts")
    args = parser.parse_args(argv)
    configure_logging()
    settings = get_settings()
    if args.startup:
        return startup(settings)
    seed(settings)
    return 0


if __name__ == "__main__":
    sys.exit(main())
