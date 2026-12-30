"""Declarative base, shared column types and naming conventions."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, BigInteger, DateTime, Integer, MetaData, String
from sqlalchemy.dialects.postgresql import CITEXT, JSONB
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeEngine

# Naming convention keeps Alembic constraint names stable across environments.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


# Portable column types: PostgreSQL in real deployments, SQLite for fast unit tests.
def json_type() -> TypeEngine:
    return JSON().with_variant(JSONB(), "postgresql")


def email_type() -> TypeEngine:
    """Case-insensitive text in PostgreSQL (citext); plain VARCHAR in SQLite tests."""

    return CITEXT().with_variant(String(320), "sqlite")


def bigint_pk_type() -> TypeEngine:
    return BigInteger().with_variant(Integer, "sqlite")


def utcnow() -> datetime:
    return datetime.now(UTC)


TimestampColumn = DateTime(timezone=True)
CreatedAtColumn = DateTime(timezone=True)
