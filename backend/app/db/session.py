"""Database engine helpers and the request-scoped session dependency."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from functools import lru_cache

from fastapi import Request
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

logger = logging.getLogger("app.db")


@lru_cache(maxsize=8)
def _engine_for(url: str) -> Engine:
    connect_args: dict[str, object] = {}
    kwargs: dict[str, object] = {"pool_pre_ping": True, "future": True}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if ":memory:" in url:
            kwargs["poolclass"] = StaticPool
    kwargs["connect_args"] = connect_args
    return create_engine(url, **kwargs)


def get_engine(url: str) -> Engine:
    return _engine_for(url)


def build_session_factory(url: str) -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(url), autoflush=False, expire_on_commit=False)


def check_database(url: str) -> bool:
    """Return True when a simple ``SELECT 1`` succeeds. Never logs the URL."""

    try:
        with _engine_for(url).connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception as exc:  # pragma: no cover - depends on environment
        logger.warning("Database readiness check failed: %s", type(exc).__name__)
        return False


def get_db(request: Request) -> Iterator[Session]:
    session_factory: sessionmaker[Session] = request.app.state.session_factory
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
