"""Scheme catalogue (identity fields only in Phase 3; configuration arrives in Phase 4)."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import SchemeStatus
from app.db.base import Base, CreatedAtColumn, utcnow

SCHEME_STATUSES = tuple(status.value for status in SchemeStatus)


class Scheme(Base):
    __tablename__ = "schemes"
    __table_args__ = (
        CheckConstraint(
            "status IN (" + ", ".join(f"'{value}'" for value in SCHEME_STATUSES) + ")",
            name="scheme_status_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    short_name: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    academic_level: Mapped[str | None] = mapped_column(Text)
    scheme_type: Mapped[str | None] = mapped_column(String(32))
    ministry: Mapped[str] = mapped_column(
        Text, nullable=False, default="Ministry of Tribal Affairs", server_default="Ministry of Tribal Affairs"
    )
    guideline_title: Mapped[str | None] = mapped_column(Text)
    guideline_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    catalogue_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow
    )
