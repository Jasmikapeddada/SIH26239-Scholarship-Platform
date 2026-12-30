"""Pydantic request/response schemas for schemes and scheme configuration (Phase 4).

Mirrors ``docs/design/03-api-contract.md`` §4, §6 and §11.4 and the tables in
``docs/design/02-database-design.md`` §5. Deep rule/DSL validation is delegated to the
reusable validators in ``app.seed.scheme_config`` so the admin API and the seed loader
enforce exactly the same configuration contract.
"""

from __future__ import annotations

import uuid
from datetime import date as DateType
from datetime import datetime
from decimal import Decimal
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field

STRICT = ConfigDict(extra="forbid", str_strip_whitespace=True)

T = TypeVar("T")

SchemeStatusLiteral = Literal["active", "research_pending", "inactive"]
VersionStatusLiteral = Literal["draft", "active", "retired"]
RuleSetLiteral = Literal["eligibility", "renewal"]
RuleSeverityLiteral = Literal["mandatory", "conditional", "informational", "not_evaluated", "exception"]
RuleFailureResultLiteral = Literal["fail", "manual_review", "missing_information", "not_applicable"]
AppTypeLiteral = Literal["fresh", "renewal"]
DocAppTypeLiteral = Literal["fresh", "renewal", "both"]
RequirementTypeLiteral = Literal["mandatory", "conditional", "informational"]
FormInputTypeLiteral = Literal[
    "text",
    "textarea",
    "number",
    "date",
    "select",
    "radio",
    "checkbox",
    "multiselect",
    "institution_select",
    "program_select",
]
CalcKindLiteral = Literal[
    "per_month_fixed", "per_year_fixed", "reference_only", "percent_tier", "fee_cap_reference"
]


class Paginated(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


# ---------------------------------------------------------------------------------------
# Scheme catalogue
# ---------------------------------------------------------------------------------------


class SchemeCreate(BaseModel):
    model_config = STRICT

    code: str = Field(min_length=3, max_length=60, pattern=r"^[A-Z][A-Z0-9_]*$")
    name: str = Field(min_length=2, max_length=200)
    short_name: str = Field(min_length=1, max_length=40)
    description: str = Field(default="", max_length=4000)
    academic_level: str | None = Field(default=None, max_length=200)
    scheme_type: str | None = Field(default=None, max_length=32)
    ministry: str = Field(default="Ministry of Tribal Affairs", min_length=2, max_length=200)
    guideline_title: str | None = Field(default=None, max_length=500)
    guideline_date: DateType | None = None
    status: SchemeStatusLiteral = "research_pending"
    display_order: int = Field(default=0, ge=0, le=10_000)
    catalogue_note: str | None = Field(default=None, max_length=2000)


class SchemeUpdate(BaseModel):
    model_config = STRICT

    code: str | None = Field(default=None, min_length=3, max_length=60, pattern=r"^[A-Z][A-Z0-9_]*$")
    name: str | None = Field(default=None, min_length=2, max_length=200)
    short_name: str | None = Field(default=None, min_length=1, max_length=40)
    description: str | None = Field(default=None, max_length=4000)
    academic_level: str | None = Field(default=None, max_length=200)
    scheme_type: str | None = Field(default=None, max_length=32)
    ministry: str | None = Field(default=None, min_length=2, max_length=200)
    guideline_title: str | None = Field(default=None, max_length=500)
    guideline_date: DateType | None = None
    status: SchemeStatusLiteral | None = None
    display_order: int | None = Field(default=None, ge=0, le=10_000)
    catalogue_note: str | None = Field(default=None, max_length=2000)


class SchemeVersionSummary(BaseModel):
    id: uuid.UUID
    academic_year: str
    version_label: str
    status: str
    guideline_title: str | None = None
    guideline_date: DateType | None = None
    effective_from: DateType | None = None
    effective_to: DateType | None = None
    created_at: datetime
    activated_at: datetime | None = None
    retired_at: datetime | None = None


class SchemeOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    short_name: str
    description: str
    academic_level: str | None = None
    scheme_type: str | None = None
    ministry: str
    guideline_title: str | None = None
    guideline_date: DateType | None = None
    status: str
    display_order: int
    catalogue_note: str | None = None
    created_at: datetime
    updated_at: datetime
    versions: list[SchemeVersionSummary] = []


# ---------------------------------------------------------------------------------------
# Scheme versions
# ---------------------------------------------------------------------------------------


class SchemeVersionFields(BaseModel):
    model_config = STRICT

    guideline_title: str | None = Field(default=None, max_length=500)
    guideline_date: DateType | None = None
    guideline_url: str | None = Field(default=None, max_length=1000)
    source_notes: str | None = Field(default=None, max_length=8000)
    effective_from: DateType | None = None
    effective_to: DateType | None = None


class SchemeVersionCreate(SchemeVersionFields):
    academic_year: str = Field(pattern=r"^\d{4}-\d{2}$")
    version_label: str = Field(min_length=1, max_length=40)
    clone_from_version_id: uuid.UUID | None = None


class SchemeVersionUpdate(BaseModel):
    model_config = STRICT

    guideline_title: str | None = Field(default=None, max_length=500)
    guideline_date: DateType | None = None
    guideline_url: str | None = Field(default=None, max_length=1000)
    source_notes: str | None = Field(default=None, max_length=8000)
    effective_from: DateType | None = None
    effective_to: DateType | None = None


class SchemeVersionCounts(BaseModel):
    rules: int
    form_fields: int
    document_requirements: int
    benefit_components: int
    workflow_stages: int
    workflow_transitions: int


# ---------------------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------------------


class PolicySource(BaseModel):
    """One of several sources that disagree about a condition."""

    model_config = STRICT

    source: str = Field(min_length=1, max_length=300)
    position: str = Field(min_length=1, max_length=1000)
    reference: str | None = Field(default=None, max_length=1000)


class RuleFields(BaseModel):
    model_config = STRICT

    rule_set: RuleSetLiteral
    rule_code: str = Field(min_length=1, max_length=24)
    sequence: int = Field(default=0, ge=0)
    name: str = Field(min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=4000)
    field_key: str = Field(min_length=1, max_length=200)
    operator: str = Field(min_length=1, max_length=40)
    expected_value: Any = None
    severity: RuleSeverityLiteral
    failure_result: RuleFailureResultLiteral | None = None
    applies_when: dict[str, Any] | None = None
    pass_message: str | None = Field(default=None, max_length=4000)
    fail_message: str | None = Field(default=None, max_length=4000)
    missing_message: str | None = Field(default=None, max_length=4000)
    source_reference: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=4000)
    policy_sources: list[PolicySource] | None = Field(default=None, max_length=10)


class RuleCreate(RuleFields):
    pass


class RuleUpdate(BaseModel):
    model_config = STRICT

    rule_set: RuleSetLiteral | None = None
    rule_code: str | None = Field(default=None, min_length=1, max_length=24)
    sequence: int | None = Field(default=None, ge=0)
    name: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=4000)
    field_key: str | None = Field(default=None, min_length=1, max_length=200)
    operator: str | None = Field(default=None, min_length=1, max_length=40)
    expected_value: Any = None
    severity: RuleSeverityLiteral | None = None
    failure_result: RuleFailureResultLiteral | None = None
    applies_when: dict[str, Any] | None = None
    pass_message: str | None = Field(default=None, max_length=4000)
    fail_message: str | None = Field(default=None, max_length=4000)
    missing_message: str | None = Field(default=None, max_length=4000)
    source_reference: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=4000)
    policy_sources: list[PolicySource] | None = Field(default=None, max_length=10)
    is_active: bool | None = None


class RuleOut(RuleFields):
    id: uuid.UUID
    scheme_version_id: uuid.UUID
    is_active: bool


# ---------------------------------------------------------------------------------------
# Form fields
# ---------------------------------------------------------------------------------------


class FormFieldFields(BaseModel):
    model_config = STRICT

    application_type: AppTypeLiteral
    field_key: str = Field(min_length=1, max_length=200)
    section: str = Field(min_length=1, max_length=60)
    label: str = Field(min_length=1, max_length=500)
    input_type: FormInputTypeLiteral
    required: bool = False
    options: list[dict[str, Any]] | None = None
    validation: dict[str, Any] | None = None
    help_text: str | None = Field(default=None, max_length=2000)
    sequence: int = Field(default=0, ge=0)


class FormFieldCreate(FormFieldFields):
    pass


class FormFieldUpdate(BaseModel):
    model_config = STRICT

    application_type: AppTypeLiteral | None = None
    field_key: str | None = Field(default=None, min_length=1, max_length=200)
    section: str | None = Field(default=None, min_length=1, max_length=60)
    label: str | None = Field(default=None, min_length=1, max_length=500)
    input_type: FormInputTypeLiteral | None = None
    required: bool | None = None
    options: list[dict[str, Any]] | None = None
    validation: dict[str, Any] | None = None
    help_text: str | None = Field(default=None, max_length=2000)
    sequence: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class FormFieldOut(FormFieldFields):
    id: uuid.UUID
    scheme_version_id: uuid.UUID
    is_active: bool


# ---------------------------------------------------------------------------------------
# Document requirements
# ---------------------------------------------------------------------------------------

DEFAULT_ACCEPTED_FORMATS = ["pdf", "jpg", "jpeg", "png"]


class DocumentRequirementFields(BaseModel):
    model_config = STRICT

    application_type: DocAppTypeLiteral
    slot_key: str = Field(min_length=1, max_length=120)
    label: str = Field(min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=4000)
    requirement_type: RequirementTypeLiteral
    condition: dict[str, Any] | None = None
    accepted_formats: list[str] = Field(default_factory=lambda: list(DEFAULT_ACCEPTED_FORMATS))
    max_size_mb: int | None = Field(default=None, gt=0, le=200)
    expected_document_type: str | None = Field(default=None, max_length=40)
    sequence: int = Field(default=0, ge=0)
    carry_forward: bool = False
    ai_validation_policy: dict[str, Any] | None = None
    source_reference: str | None = Field(default=None, max_length=1000)


class DocumentRequirementCreate(DocumentRequirementFields):
    pass


class DocumentRequirementUpdate(BaseModel):
    model_config = STRICT

    application_type: DocAppTypeLiteral | None = None
    slot_key: str | None = Field(default=None, min_length=1, max_length=120)
    label: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = Field(default=None, max_length=4000)
    requirement_type: RequirementTypeLiteral | None = None
    condition: dict[str, Any] | None = None
    accepted_formats: list[str] | None = None
    max_size_mb: int | None = Field(default=None, gt=0, le=200)
    expected_document_type: str | None = Field(default=None, max_length=40)
    sequence: int | None = Field(default=None, ge=0)
    carry_forward: bool | None = None
    ai_validation_policy: dict[str, Any] | None = None
    source_reference: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None


class DocumentRequirementOut(DocumentRequirementFields):
    id: uuid.UUID
    scheme_version_id: uuid.UUID
    is_active: bool


# ---------------------------------------------------------------------------------------
# Benefit components
# ---------------------------------------------------------------------------------------


class BenefitComponentFields(BaseModel):
    model_config = STRICT

    component_key: str = Field(min_length=1, max_length=60)
    label: str = Field(min_length=1, max_length=500)
    calc_kind: CalcKindLiteral
    applies_to: dict[str, Any] | None = None
    rate: Decimal | None = None
    months: Decimal | None = None
    params: dict[str, Any] | None = None
    is_additive: bool = True
    reference_note: str | None = Field(default=None, max_length=2000)
    source_reference: str | None = Field(default=None, max_length=1000)
    sequence: int = Field(default=0, ge=0)


class BenefitComponentCreate(BenefitComponentFields):
    pass


class BenefitComponentUpdate(BaseModel):
    model_config = STRICT

    component_key: str | None = Field(default=None, min_length=1, max_length=60)
    label: str | None = Field(default=None, min_length=1, max_length=500)
    calc_kind: CalcKindLiteral | None = None
    applies_to: dict[str, Any] | None = None
    rate: Decimal | None = None
    months: Decimal | None = None
    params: dict[str, Any] | None = None
    is_additive: bool | None = None
    reference_note: str | None = Field(default=None, max_length=2000)
    source_reference: str | None = Field(default=None, max_length=1000)
    sequence: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class BenefitComponentOut(BenefitComponentFields):
    id: uuid.UUID
    scheme_version_id: uuid.UUID
    is_active: bool


# ---------------------------------------------------------------------------------------
# Workflow definition
# ---------------------------------------------------------------------------------------


class WorkflowStageIn(BaseModel):
    model_config = STRICT

    stage_key: str = Field(min_length=1, max_length=32)
    label: str = Field(min_length=1, max_length=200)
    sequence: int = Field(default=0, ge=0)
    is_review_stage: bool = True
    is_terminal: bool = False
    description: str | None = Field(default=None, max_length=2000)


class WorkflowTransitionIn(BaseModel):
    model_config = STRICT

    from_stage_key: str = Field(min_length=1, max_length=32)
    action_key: str = Field(min_length=1, max_length=32)
    to_stage_key: str = Field(min_length=1, max_length=32)
    allowed_role_codes: list[str] = Field(default_factory=list)
    requires_reason: bool = False
    requires_remarks: bool = False
    requires_correction_items: bool = False
    condition: dict[str, Any] | None = None
    sequence: int = Field(default=0, ge=0)


class WorkflowIn(BaseModel):
    model_config = STRICT

    version_label: str = Field(default="v1", min_length=1, max_length=40)
    status: str = Field(default="active", min_length=1, max_length=16)
    notes: str | None = Field(default=None, max_length=4000)
    student_withdrawal: Literal["not_allowed", "before_review"] = "not_allowed"
    stages: list[WorkflowStageIn]
    transitions: list[WorkflowTransitionIn]


class WorkflowStageOut(WorkflowStageIn):
    id: uuid.UUID


class WorkflowTransitionOut(WorkflowTransitionIn):
    id: uuid.UUID
    is_active: bool


class WorkflowOut(BaseModel):
    id: uuid.UUID
    scheme_version_id: uuid.UUID
    version_label: str
    status: str
    notes: str | None = None
    student_withdrawal: str = "not_allowed"
    stages: list[WorkflowStageOut]
    transitions: list[WorkflowTransitionOut]


class WorkflowStageSummary(BaseModel):
    stage_key: str
    label: str
    sequence: int


# ---------------------------------------------------------------------------------------
# Public catalogue and student discovery
# ---------------------------------------------------------------------------------------


class GuidelineRef(BaseModel):
    title: str | None = None
    date: DateType | None = None
    url: str | None = None


class SchemeRef(BaseModel):
    code: str
    name: str
    short_name: str


class PublicSchemeSummary(BaseModel):
    code: str
    name: str
    short_name: str
    description: str
    academic_level: str | None = None
    scheme_type: str | None = None
    ministry: str
    status: str
    display_order: int
    catalogue_note: str | None = None
    guideline_title: str | None = None
    guideline_date: DateType | None = None


class PublicRuleSummary(BaseModel):
    rule_code: str
    rule_set: str
    name: str
    description: str | None = None
    severity: str
    source_reference: str | None = None


class PublicBenefitSummary(BaseModel):
    component_key: str
    label: str
    calc_kind: str
    rate: Decimal | None = None
    months: Decimal | None = None
    reference_note: str | None = None
    source_reference: str | None = None


class PublicDocumentSummary(BaseModel):
    slot_key: str
    label: str
    description: str | None = None
    requirement_type: str
    accepted_formats: list[str]
    sequence: int


class PublicVersionSummary(BaseModel):
    id: uuid.UUID
    academic_year: str
    version_label: str
    guideline_title: str | None = None
    guideline_date: DateType | None = None
    guideline_url: str | None = None
    source_notes: str | None = None
    effective_from: DateType | None = None
    effective_to: DateType | None = None
    eligibility_summary: list[PublicRuleSummary]
    benefits_summary: list[PublicBenefitSummary]
    document_checklist: dict[str, list[PublicDocumentSummary]]
    workflow_summary: list[WorkflowStageSummary]


class PublicSchemeDetail(BaseModel):
    """Active scheme detail; research-pending/inactive entries return only the core fields."""

    code: str
    name: str
    status: str
    catalogue_note: str | None = None
    short_name: str | None = None
    description: str | None = None
    academic_level: str | None = None
    scheme_type: str | None = None
    ministry: str | None = None
    display_order: int | None = None
    active_versions: list[PublicVersionSummary] | None = None
    disclaimer: str | None = None


class PublicMetaResponse(BaseModel):
    academic_years: list[str]
    states: list[dict[str, str]]
    disclaimer: str


class SchemeConfigResponse(BaseModel):
    scheme_version_id: uuid.UUID
    scheme: SchemeRef
    academic_year: str
    application_type: str
    version_label: str
    guideline: GuidelineRef
    source_notes: str | None = None
    disclaimer: str
    form_fields: list[FormFieldOut]
    document_requirements: list[DocumentRequirementOut]
    benefit_components: list[BenefitComponentOut]
    workflow_summary: list[WorkflowStageSummary]


class DocumentChecklistResponse(BaseModel):
    scheme_version_id: uuid.UUID
    scheme: SchemeRef
    academic_year: str
    application_type: str
    version_label: str
    items: list[DocumentRequirementOut]
    disclaimer: str


class SchemeVersionOut(SchemeVersionFields):
    id: uuid.UUID
    scheme_id: uuid.UUID
    scheme_code: str
    academic_year: str
    version_label: str
    status: str
    created_by: uuid.UUID | None = None
    created_at: datetime
    activated_at: datetime | None = None
    retired_at: datetime | None = None
    counts: SchemeVersionCounts


class SchemeVersionDetail(SchemeVersionOut):
    rules: list[RuleOut]
    form_fields: list[FormFieldOut]
    document_requirements: list[DocumentRequirementOut]
    benefit_components: list[BenefitComponentOut]
    workflow: WorkflowOut | None = None
