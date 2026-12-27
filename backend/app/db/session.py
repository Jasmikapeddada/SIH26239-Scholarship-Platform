"""Database engine helpers.

Models, sessions and migrations arrive with Phase 3. Phase 2 only needs a safe
readiness probe.
"""

import logging
from functools import lru_cache

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

logger = logging.getLogger("app.db")


@lru_cache(maxsize=8)
def _engine_for(url: str) -> Engine:
    connect_args: dict[str, object] = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(url, pool_pre_ping=True, future=True, connect_args=connect_args)


def check_database(url: str) -> bool:
    """Return True when a simple ``SELECT 1`` succeeds. Never logs the URL."""

    try:
        with _engine_for(url).connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception as exc:  # pragma: no cover - depends on environment
        logger.warning("Database readiness check failed: %s", type(exc).__name__)
        return False
