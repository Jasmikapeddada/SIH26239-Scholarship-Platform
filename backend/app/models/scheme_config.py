"""Versioned scheme configuration tables (docs/design/02-database-design.md §5)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import (
    AppType,
    BenefitCalcKind,
    FormFieldInputType,
    RequirementType,
    RuleFailureResult,
    RuleSet,
    RuleSeverity,
    VersionStatus,
    WithdrawalPolicy,
)
from app.db.base import Base, CreatedAtColumn, json_type, utcnow


def _in_check(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


VERSION_STATUSES = tuple(status.value for status in VersionStatus)
RULE_SETS = tuple(value.value for value in RuleSet)
RULE_SEVERITIES = tuple(value.value for value in RuleSeverity)
RULE_FAILURE_RESULTS = tuple(value.value for value in RuleFailureResult)
APPLICATION_TYPES = (AppType.FRESH.value, AppType.RENEWAL.value)
DOCUMENT_APPLICATION_TYPES = (*APPLICATION_TYPES, "both")
REQUIREMENT_TYPES = tuple(value.value for value in RequirementType)
FORM_INPUT_TYPES = tuple(value.value for value in FormFieldInputType)
CALC_KINDS = tuple(value.value for value in BenefitCalcKind)

DEFAULT_ACCEPTED_FORMATS = ["pdf", "jpg", "jpeg", "png"]


class SchemeVersion(Base):
    __tablename__ = "scheme_versions"
    __table_args__ = (
        UniqueConstraint("scheme_id", "academic_year", "version_label", name="uq_scheme_versions_label"),
        Index(
            "uq_scheme_versions_one_active",
            "scheme_id",
            "academic_year",
            unique=True,
            sqlite_where=text("status = 'active'"),
            postgresql_where=text("status = 'active'"),
        ),
        CheckConstraint(_in_check("status", VERSION_STATUSES), name="version_status_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schemes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    academic_year: Mapped[str] = mapped_column(String(9), nullable=False)
    version_label: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=VersionStatus.DRAFT.value, server_default="draft"
    )
    guideline_title: Mapped[str | None] = mapped_column(Text)
    guideline_date: Mapped[date | None] = mapped_column(Date)
    guideline_url: Mapped[str | None] = mapped_column(Text)
    source_notes: Mapped[str | None] = mapped_column(Text)
    effective_from: Mapped[date | None] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)
    activated_at: Mapped[datetime | None] = mapped_column(CreatedAtColumn)
    retired_at: Mapped[datetime | None] = mapped_column(CreatedAtColumn)

    rules: Mapped[list[SchemeRule]] = relationship(
        back_populates="version", cascade="all, delete-orphan", passive_deletes=True
    )
    form_fields: Mapped[list[FormField]] = relationship(
        back_populates="version", cascade="all, delete-orphan", passive_deletes=True
    )
    document_requirements: Mapped[list[DocumentRequirement]] = relationship(
        back_populates="version", cascade="all, delete-orphan", passive_deletes=True
    )
    benefit_components: Mapped[list[BenefitComponent]] = relationship(
        back_populates="version", cascade="all, delete-orphan", passive_deletes=True
    )
    workflow: Mapped[WorkflowDefinition | None] = relationship(
        back_populates="version", cascade="all, delete-orphan", passive_deletes=True, uselist=False
    )


class SchemeRule(Base):
    __tablename__ = "scheme_rules"
    __table_args__ = (
        UniqueConstraint("scheme_version_id", "rule_set", "rule_code", name="uq_scheme_rules_code"),
        CheckConstraint(_in_check("rule_set", RULE_SETS), name="rule_set_valid"),
        CheckConstraint(_in_check("severity", RULE_SEVERITIES), name="rule_severity_valid"),
        CheckConstraint(
            "failure_result IS NULL OR " + _in_check("failure_result", RULE_FAILURE_RESULTS),
            name="rule_failure_result_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("scheme_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rule_set: Mapped[str] = mapped_column(String(16), nullable=False)
    rule_code: Mapped[str] = mapped_column(String(24), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    field_key: Mapped[str] = mapped_column(Text, nullable=False)
    operator: Mapped[str] = mapped_column(String(40), nullable=False)
    expected_value: Mapped[object | None] = mapped_column(json_type())
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    failure_result: Mapped[str | None] = mapped_column(String(24))
    applies_when: Mapped[dict | None] = mapped_column(json_type())
    pass_message: Mapped[str | None] = mapped_column(Text)
    fail_message: Mapped[str | None] = mapped_column(Text)
    missing_message: Mapped[str | None] = mapped_column(Text)
    source_reference: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    # Sources that disagree about this condition: [{source, position, reference}].
    policy_sources: Mapped[list | None] = mapped_column(json_type())
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    version: Mapped[SchemeVersion] = relationship(back_populates="rules")


class FormField(Base):
    __tablename__ = "form_fields"
    __table_args__ = (
        UniqueConstraint("scheme_version_id", "application_type", "field_key", name="uq_form_fields_key"),
        CheckConstraint(_in_check("application_type", APPLICATION_TYPES), name="form_application_type_valid"),
        CheckConstraint(_in_check("input_type", FORM_INPUT_TYPES), name="form_input_type_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("scheme_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    application_type: Mapped[str] = mapped_column(String(10), nullable=False)
    field_key: Mapped[str] = mapped_column(Text, nullable=False)
    section: Mapped[str] = mapped_column(String(60), nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    input_type: Mapped[str] = mapped_column(String(24), nullable=False)
    required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    options: Mapped[list | None] = mapped_column(json_type())
    validation: Mapped[dict | None] = mapped_column(json_type())
    help_text: Mapped[str | None] = mapped_column(Text)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    version: Mapped[SchemeVersion] = relationship(back_populates="form_fields")


class DocumentRequirement(Base):
    __tablename__ = "document_requirements"
    __table_args__ = (
        UniqueConstraint("scheme_version_id", "application_type", "slot_key", name="uq_document_requirements_slot"),
        CheckConstraint(
            _in_check("application_type", DOCUMENT_APPLICATION_TYPES), name="doc_application_type_valid"
        ),
        CheckConstraint(_in_check("requirement_type", REQUIREMENT_TYPES), name="doc_requirement_type_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("scheme_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    application_type: Mapped[str] = mapped_column(String(10), nullable=False)
    slot_key: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    requirement_type: Mapped[str] = mapped_column(String(16), nullable=False)
    condition: Mapped[dict | None] = mapped_column(json_type())
    accepted_formats: Mapped[list] = mapped_column(
        json_type(), nullable=False, default=lambda: list(DEFAULT_ACCEPTED_FORMATS),
        server_default='["pdf", "jpg", "jpeg", "png"]',
    )
    max_size_mb: Mapped[int | None] = mapped_column(Integer)
    expected_document_type: Mapped[str | None] = mapped_column(String(40))
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    ai_validation_policy: Mapped[dict | None] = mapped_column(json_type())
    # At renewal, reuse the file of the approved earlier application.
    carry_forward: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    source_reference: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    version: Mapped[SchemeVersion] = relationship(back_populates="document_requirements")


class BenefitComponent(Base):
    __tablename__ = "benefit_components"
    __table_args__ = (
        UniqueConstraint("scheme_version_id", "component_key", name="uq_benefit_components_key"),
        CheckConstraint(_in_check("calc_kind", CALC_KINDS), name="benefit_calc_kind_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("scheme_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    component_key: Mapped[str] = mapped_column(String(60), nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    calc_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    applies_to: Mapped[dict | None] = mapped_column(json_type())
    rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    months: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    params: Mapped[dict | None] = mapped_column(json_type())
    is_additive: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    reference_note: Mapped[str | None] = mapped_column(Text)
    source_reference: Mapped[str | None] = mapped_column(Text)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    version: Mapped[SchemeVersion] = relationship(back_populates="benefit_components")


class WorkflowDefinition(Base):
    __tablename__ = "workflow_definitions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("scheme_versions.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    version_label: Mapped[str] = mapped_column(String(40), nullable=False, default="v1", server_default="v1")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active", server_default="active")
    notes: Mapped[str | None] = mapped_column(Text)
    student_withdrawal: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=WithdrawalPolicy.NOT_ALLOWED.value,
        server_default=WithdrawalPolicy.NOT_ALLOWED.value,
    )
    created_at: Mapped[datetime] = mapped_column(CreatedAtColumn, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow
    )

    version: Mapped[SchemeVersion] = relationship(back_populates="workflow")
    stages: Mapped[list[WorkflowStage]] = relationship(
        back_populates="workflow", cascade="all, delete-orphan", passive_deletes=True
    )
    transitions: Mapped[list[WorkflowTransition]] = relationship(
        back_populates="workflow", cascade="all, delete-orphan", passive_deletes=True
    )


class WorkflowStage(Base):
    __tablename__ = "workflow_stages"
    __table_args__ = (
        UniqueConstraint("workflow_definition_id", "stage_key", name="uq_workflow_stages_stage"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    workflow_definition_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("workflow_definitions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    stage_key: Mapped[str] = mapped_column(String(32), nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    is_review_stage: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    is_terminal: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    description: Mapped[str | None] = mapped_column(Text)

    workflow: Mapped[WorkflowDefinition] = relationship(back_populates="stages")


class WorkflowTransition(Base):
    __tablename__ = "workflow_transitions"
    __table_args__ = (
        UniqueConstraint(
            "workflow_definition_id", "from_stage_key", "action_key", name="uq_workflow_transitions_action"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    workflow_definition_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("workflow_definitions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_stage_key: Mapped[str] = mapped_column(String(32), nullable=False)
    action_key: Mapped[str] = mapped_column(String(32), nullable=False)
    to_stage_key: Mapped[str] = mapped_column(String(32), nullable=False)
    allowed_role_codes: Mapped[list] = mapped_column(json_type(), nullable=False)
    requires_reason: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    requires_remarks: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    requires_correction_items: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    condition: Mapped[dict | None] = mapped_column(json_type())
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    workflow: Mapped[WorkflowDefinition] = relationship(back_populates="transitions")
