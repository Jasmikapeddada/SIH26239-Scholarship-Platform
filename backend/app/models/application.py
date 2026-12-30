"""Applications, submission snapshots, history, corrections, evaluations and notifications."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import (
    ACTIVE_APPLICATION_STATUSES,
    AIStatus,
    ApplicationStatus,
    AppType,
    CorrectionItemType,
    CorrectionSource,
    CorrectionStatus,
    NotificationType,
)
from app.db.base import Base, CreatedAtColumn, TimestampColumn, bigint_pk_type, json_type, utcnow


def _in(column: str, values: list[str]) -> str:
    return f"{column} IN ({', '.join(repr(value) for value in values)})"


_BLOCKING = _in("status", sorted(status.value for status in ACTIVE_APPLICATION_STATUSES))


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        # One live application per student, scheme, year and type. Rejected and withdrawn
        # applications do not block a new one.
        Index(
            "uq_applications_one_live",
            "student_user_id",
            "scheme_id",
            "academic_year",
            "application_type",
            unique=True,
            sqlite_where=text(_BLOCKING),
            postgresql_where=text(_BLOCKING),
        ),
        Index("ix_applications_queue", "status", "current_stage_key", "is_unassigned"),
        Index("ix_applications_student_created", "student_user_id", "created_at"),
        Index("ix_applications_scheme_year_status", "scheme_id", "academic_year", "status"),
        CheckConstraint(_in("status", [v.value for v in ApplicationStatus]), name="status_valid"),
        CheckConstraint(_in("ai_status", [v.value for v in AIStatus]), name="ai_status_valid"),
        CheckConstraint(_in("application_type", [v.value for v in AppType]), name="type_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_no: Mapped[str | None] = mapped_column(String(32), unique=True)
    student_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schemes.id", ondelete="RESTRICT"), nullable=False
    )
    scheme_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("scheme_versions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    academic_year: Mapped[str] = mapped_column(String(9), nullable=False)
    application_type: Mapped[str] = mapped_column(String(10), nullable=False)
    institution_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="RESTRICT"), index=True
    )
    prior_application_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("applications.id", ondelete="RESTRICT")
    )
    # Renewals of an award made outside this platform; officers verify the reference.
    prior_award_reference: Mapped[str | None] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default=ApplicationStatus.DRAFT.value, server_default="DRAFT"
    )
    current_stage_key: Mapped[str | None] = mapped_column(String(32))
    ai_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=AIStatus.NOT_STARTED.value, server_default="NOT_STARTED"
    )
    is_unassigned: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    unassigned_reason: Mapped[str | None] = mapped_column(Text)
    form_data: Mapped[dict] = mapped_column(json_type(), nullable=False, default=dict, server_default="{}")
    revision_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    row_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    submitted_at: Mapped[datetime | None] = mapped_column(TimestampColumn)
    last_status_changed_at: Mapped[datetime | None] = mapped_column(TimestampColumn)
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow
    )


class ApplicationCounter(Base):
    """Last issued application number per scheme and year (locked while a number is taken)."""

    __tablename__ = "application_counters"

    scheme_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schemes.id", ondelete="RESTRICT"), primary_key=True
    )
    academic_year: Mapped[str] = mapped_column(String(9), primary_key=True)
    last_value: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class ApplicationRevision(Base):
    """What the student submitted. Rows are never updated."""

    __tablename__ = "application_revisions"
    __table_args__ = (UniqueConstraint("application_id", "revision_no", name="uq_application_revisions_no"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("applications.id", ondelete="RESTRICT"), nullable=False
    )
    revision_no: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(24), nullable=False)
    submitted_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    submitted_at: Mapped[datetime] = mapped_column(TimestampColumn, nullable=False, default=utcnow)
    form_data_snapshot: Mapped[dict] = mapped_column(json_type(), nullable=False)
    profile_snapshot: Mapped[dict] = mapped_column(json_type(), nullable=False)
    documents_snapshot: Mapped[list] = mapped_column(json_type(), nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)


class StatusHistory(Base):
    """Append-only application timeline."""

    __tablename__ = "status_history"
    __table_args__ = (Index("ix_status_history_application", "application_id", "created_at"),)

    id: Mapped[int] = mapped_column(bigint_pk_type(), primary_key=True, autoincrement=True)
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("applications.id", ondelete="RESTRICT"), nullable=False
    )
    from_status: Mapped[str | None] = mapped_column(String(24))
    to_status: Mapped[str] = mapped_column(String(24), nullable=False)
    from_stage_key: Mapped[str | None] = mapped_column(String(32))
    to_stage_key: Mapped[str | None] = mapped_column(String(32))
    action: Mapped[str | None] = mapped_column(String(40))
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="RESTRICT"))
    actor_role: Mapped[str | None] = mapped_column(String(40))
    remarks: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict] = mapped_column(
        "metadata", json_type(), nullable=False, default=dict, server_default="{}"
    )
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)


class RuleEvaluation(Base):
    """A stored eligibility result, with the hash of the rules that produced it."""

    __tablename__ = "rule_evaluations"
    __table_args__ = (Index("ix_rule_evaluations_application", "application_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Null for a check made before an application exists.
    application_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("applications.id", ondelete="RESTRICT")
    )
    student_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    scheme_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("scheme_versions.id", ondelete="RESTRICT"), nullable=False
    )
    application_type: Mapped[str] = mapped_column(String(10), nullable=False)
    revision_no: Mapped[int | None] = mapped_column(Integer)
    overall: Mapped[str] = mapped_column(String(32), nullable=False)
    results: Mapped[list] = mapped_column(json_type(), nullable=False)
    rules_hash: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)


class CorrectionRequest(Base):
    """Officer request for changes. Written by the officer workflow (Phase 9)."""

    __tablename__ = "correction_requests"
    __table_args__ = (
        Index(
            "uq_correction_requests_one_open",
            "application_id",
            unique=True,
            sqlite_where=text("status = 'open'"),
            postgresql_where=text("status = 'open'"),
        ),
        CheckConstraint(_in("source", [v.value for v in CorrectionSource]), name="source_valid"),
        CheckConstraint(_in("status", [v.value for v in CorrectionStatus]), name="status_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("applications.id", ondelete="RESTRICT"), nullable=False
    )
    requested_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT")
    )
    requested_by_role: Mapped[str | None] = mapped_column(String(40))
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    return_stage_key: Mapped[str] = mapped_column(String(32), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=CorrectionStatus.OPEN.value, server_default="open"
    )
    resolved_by_revision_no: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(TimestampColumn)
    cancelled_at: Mapped[datetime | None] = mapped_column(TimestampColumn)


class CorrectionItem(Base):
    __tablename__ = "correction_items"
    __table_args__ = (
        CheckConstraint(_in("item_type", [v.value for v in CorrectionItemType]), name="item_type_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    correction_request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("correction_requests.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    item_type: Mapped[str] = mapped_column(String(16), nullable=False)
    field_key: Mapped[str | None] = mapped_column(Text)
    slot_key: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user", "user_id", "read_at", "created_at"),
        UniqueConstraint("user_id", "dedupe_key", name="uq_notifications_dedupe"),
        CheckConstraint(_in("type", [v.value for v in NotificationType]), name="type_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str | None] = mapped_column(String(40))
    entity_id: Mapped[str | None] = mapped_column(Text)
    dedupe_key: Mapped[str | None] = mapped_column(String(120))
    read_at: Mapped[datetime | None] = mapped_column(TimestampColumn)
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)


__all__ = [
    "Application",
    "ApplicationCounter",
    "ApplicationRevision",
    "CorrectionItem",
    "CorrectionRequest",
    "Notification",
    "RuleEvaluation",
    "StatusHistory",
]
