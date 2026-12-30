"""Institution registry and officer assignment models."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import (
    AssignmentStatus,
    InstitutionCodeType,
    InstitutionStatus,
    InstitutionType,
    ManagementType,
    RoleCode,
    SchemeEligibilityStatus,
    ScopeType,
)
from app.db.base import Base, CreatedAtColumn, TimestampColumn, utcnow


def _check_values(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(value) for value in values)})"


class Institution(Base):
    __tablename__ = "institutions"
    __table_args__ = (
        UniqueConstraint("code_type", "code", name="uq_institutions_code_type_code"),
        CheckConstraint(
            _check_values("code_type", tuple(v.value for v in InstitutionCodeType)),
            name="code_type_valid",
        ),
        CheckConstraint(
            _check_values("institution_type", tuple(v.value for v in InstitutionType)),
            name="institution_type_valid",
        ),
        CheckConstraint(
            _check_values("management_type", tuple(v.value for v in ManagementType)),
            name="management_type_valid",
        ),
        CheckConstraint(
            _check_values("status", tuple(v.value for v in InstitutionStatus)),
            name="status_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    code_type: Mapped[str] = mapped_column(String(20), nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    institution_type: Mapped[str] = mapped_column(String(24), nullable=False)
    management_type: Mapped[str] = mapped_column(String(24), nullable=False)
    state_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("states.code", ondelete="RESTRICT"), nullable=False
    )
    district: Mapped[str] = mapped_column(Text, nullable=False)
    address: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=InstitutionStatus.ACTIVE.value, server_default="active"
    )
    source_url: Mapped[str | None] = mapped_column(Text)
    retrieved_on: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow
    )


class InstitutionSchemeEligibility(Base):
    __tablename__ = "institution_scheme_eligibility"
    __table_args__ = (
        UniqueConstraint(
            "institution_id", "scheme_id", "academic_year", name="uq_institution_scheme_year"
        ),
        CheckConstraint(
            _check_values(
                "eligibility_status", tuple(v.value for v in SchemeEligibilityStatus)
            ),
            name="eligibility_status_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    institution_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schemes.id", ondelete="RESTRICT"), nullable=False
    )
    academic_year: Mapped[str] = mapped_column(String(9), nullable=False)
    recognition_authority: Mapped[str | None] = mapped_column(Text)
    recognition_reference: Mapped[str | None] = mapped_column(Text)
    recognition_valid_from: Mapped[date | None] = mapped_column(Date)
    recognition_valid_to: Mapped[date | None] = mapped_column(Date)
    eligibility_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pending_verification", server_default="pending_verification"
    )
    # Kind of recognition, in the scheme's own vocabulary (rules PM004 and NF008).
    recognition_status: Mapped[str | None] = mapped_column(String(60))
    verified_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT")
    )
    verified_at: Mapped[datetime | None] = mapped_column(TimestampColumn)
    source_url: Mapped[str | None] = mapped_column(Text)
    retrieved_on: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow
    )


class Program(Base):
    __tablename__ = "programs"
    __table_args__ = (
        Index(
            "uq_programs_institution_course_year",
            "institution_id",
            "course_code",
            "academic_year",
            unique=True,
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    institution_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    course_name: Mapped[str] = mapped_column(Text, nullable=False)
    course_code: Mapped[str | None] = mapped_column(Text)
    course_level: Mapped[str] = mapped_column(String(40), nullable=False)
    course_group: Mapped[str | None] = mapped_column(String(40))
    regulator: Mapped[str | None] = mapped_column(Text)
    approval_reference: Mapped[str | None] = mapped_column(Text)
    approval_valid_from: Mapped[date | None] = mapped_column(Date)
    approval_valid_to: Mapped[date | None] = mapped_column(Date)
    academic_year: Mapped[str] = mapped_column(String(9), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    retrieved_on: Mapped[date | None] = mapped_column(Date)
    verification_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pending_verification", server_default="pending_verification"
    )
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow
    )


class StateEmpanelment(Base):
    __tablename__ = "state_empanelments"
    __table_args__ = (
        Index(
            "ix_state_empanelments_institution_state_year",
            "institution_id",
            "domicile_state_code",
            "academic_year",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    institution_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False
    )
    program_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("programs.id", ondelete="RESTRICT")
    )
    domicile_state_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("states.code", ondelete="RESTRICT"), nullable=False
    )
    empanelment_order_number: Mapped[str | None] = mapped_column(Text)
    valid_from: Mapped[date | None] = mapped_column(Date)
    valid_to: Mapped[date | None] = mapped_column(Date)
    academic_year: Mapped[str] = mapped_column(String(9), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    retrieved_on: Mapped[date | None] = mapped_column(Date)
    verification_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pending_verification", server_default="pending_verification"
    )
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow
    )


class OfficerAssignment(Base):
    __tablename__ = "officer_assignments"
    __table_args__ = (
        CheckConstraint(
            _check_values("scope_type", tuple(v.value for v in ScopeType)), name="scope_type_valid"
        ),
        CheckConstraint(
            _check_values("status", tuple(v.value for v in AssignmentStatus)), name="status_valid"
        ),
        CheckConstraint(
            _check_values(
                "role_code",
                tuple(
                    v.value
                    for v in RoleCode
                    if v not in (RoleCode.STUDENT, RoleCode.ADMIN)
                ),
            ),
            name="role_code_valid",
        ),
        CheckConstraint(
            "scope_type <> 'institution' OR institution_id IS NOT NULL",
            name="institution_scope_requires_institution",
        ),
        CheckConstraint(
            "scope_type <> 'state' OR state_code IS NOT NULL",
            name="state_scope_requires_state",
        ),
        CheckConstraint(
            "(scope_type <> 'district' OR (state_code IS NOT NULL AND district IS NOT NULL))",
            name="district_scope_requires_state_and_district",
        ),
        CheckConstraint(
            "scope_type NOT IN ('ministry', 'committee') OR "
            "(institution_id IS NULL AND state_code IS NULL AND district IS NULL)",
            name="ministry_committee_scope_no_geography",
        ),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="validity_range"),
        Index("ix_officer_assignments_user_status", "user_id", "status"),
        Index("ix_officer_assignments_scheme_scope", "scheme_id", "scope_type", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    role_code: Mapped[str] = mapped_column(String(40), nullable=False)
    scheme_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("schemes.id", ondelete="RESTRICT")
    )
    scope_type: Mapped[str] = mapped_column(String(16), nullable=False)
    institution_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="RESTRICT")
    )
    state_code: Mapped[str | None] = mapped_column(
        String(5), ForeignKey("states.code", ondelete="RESTRICT")
    )
    district: Mapped[str | None] = mapped_column(Text)
    appointment_reference: Mapped[str] = mapped_column(Text, nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_to: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=AssignmentStatus.ACTIVE.value, server_default="active"
    )
    revoked_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT")
    )
    revoked_at: Mapped[datetime | None] = mapped_column(TimestampColumn)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT")
    )
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow
    )


__all__ = [
    "Boolean",
    "Institution",
    "InstitutionSchemeEligibility",
    "OfficerAssignment",
    "Program",
    "StateEmpanelment",
]
