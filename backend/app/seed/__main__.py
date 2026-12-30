"""CLI: ``python -m app.seed`` (run Alembic migrations first).

Environment variables:
- SEED_ADMIN_EMAIL + SEED_ADMIN_PASSWORD: create/ensure the administrator account.
- SEED_DEMO_PASSWORD: create fictional demo institution, officers and student (dev only).
"""

from __future__ import annotations

import logging
import sys

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import get_engine
from app.seed.seed_data import (
    ensure_admin,
    ensure_demo_institutions,
    ensure_demo_officers,
    ensure_demo_student,
    seed_reference,
)

logger = logging.getLogger("app.seed")


def main() -> int:
    configure_logging()
    settings = get_settings()
    engine = get_engine(settings.database_url)
    with Session(engine, expire_on_commit=False) as db:
        result = seed_reference(db)
        if settings.seed_admin_email and settings.seed_admin_password:
            admin = ensure_admin(
                db, email=settings.seed_admin_email, password=settings.seed_admin_password
            )
            result.created_users.append(str(admin.email))
        else:
            logger.warning(
                "SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD not both set; admin account not created."
            )
        if settings.seed_demo_password:
            if settings.env == "production":
                logger.warning("SEED_DEMO_PASSWORD ignored in production.")
            else:
                ensure_demo_institutions(db)
                officers = ensure_demo_officers(db, password=settings.seed_demo_password)
                student = ensure_demo_student(
                    db,
                    email="student@example.test",
                    password=settings.seed_demo_password,
                )
                result.created_users.extend(user.email for user in officers)
                result.created_users.append(str(student.email))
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
