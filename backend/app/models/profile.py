"""Student and officer profile models."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, ForeignKey, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAtColumn, utcnow

if TYPE_CHECKING:
    from app.models.auth import User


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True
    )
    student_code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False)
    dob: Mapped[date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(String(20))
    domicile_state_code: Mapped[str | None] = mapped_column(
        String(5), ForeignKey("states.code", ondelete="RESTRICT")
    )
    domicile_district: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(20))
    tribe_name: Mapped[str | None] = mapped_column(Text)
    is_pvtg: Mapped[bool | None] = mapped_column(Boolean)
    guardian_status: Mapped[str | None] = mapped_column(String(24))
    father_name: Mapped[str | None] = mapped_column(Text)
    mother_name: Mapped[str | None] = mapped_column(Text)
    guardian_name: Mapped[str | None] = mapped_column(Text)
    father_annual_income: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    mother_annual_income: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    guardian_annual_income: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    income_certificate_ref: Mapped[str | None] = mapped_column(Text)
    disability_status: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    disability_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    bank_account_masked: Mapped[str | None] = mapped_column(String(32))
    bank_ifsc: Mapped[str | None] = mapped_column(String(16))
    bank_account_type: Mapped[str | None] = mapped_column(String(32))
    bank_account_active: Mapped[bool | None] = mapped_column(Boolean)
    bank_aadhaar_linked: Mapped[bool | None] = mapped_column(Boolean)
    bank_mobile_linked: Mapped[bool | None] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="student_profile")


class OfficerProfile(Base):
    __tablename__ = "officer_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True
    )
    designation: Mapped[str | None] = mapped_column(String(120))
    official_ref: Mapped[str | None] = mapped_column(String(60))
    phone: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="officer_profile")


__all__ = ["OfficerProfile", "StudentProfile"]
