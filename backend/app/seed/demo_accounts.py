"""Published sign-in details of the fictional demo accounts.

The project owner chose to publish these, so every team member can sign in right after
``docker compose up``. They are public: they are used in development only, and the API
refuses to start in production while a demo account still has one of them.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import verify_password
from app.models import User

DEMO_ADMIN_EMAIL = "admin@example.test"
DEMO_ADMIN_PASSWORD = "Team14@MoTA1"
DEMO_STUDENT_EMAIL = "student@example.test"
DEMO_PASSWORD = "Team14@MoTA2"


def admin_credentials(settings: Settings) -> tuple[str, str] | None:
    """The administrator to create: the one from the environment, else the demo one in development."""
    email, password = (settings.seed_admin_email or "").strip(), settings.seed_admin_password
    if email and password:
        return email, password
    return (DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD) if settings.env == "development" else None


def demo_password(settings: Settings) -> str | None:
    """The password of the demo officers and student. There are no demo accounts in production."""
    if settings.env == "production":
        return None
    return settings.seed_demo_password or (DEMO_PASSWORD if settings.env == "development" else None)


def accounts_with_published_password(db: Session) -> list[str]:
    users = db.scalars(select(User).where(User.email.like("%@example.test")).order_by(User.email)).all()
    published = (DEMO_ADMIN_PASSWORD, DEMO_PASSWORD)
    return [str(u.email) for u in users if any(verify_password(u.password_hash, p) for p in published)]
