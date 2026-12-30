"""Request and response schemas for profiles, applications and notifications (Phase 5)."""

from __future__ import annotations

import re
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.schemas.schemes import STRICT, FormFieldOut, SchemeRef

AADHAAR_LIKE = re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")


def reject_aadhaar(value: str | None) -> str | None:
    if value and AADHAAR_LIKE.search(value):
        raise ValueError("Do not enter an Aadhaar number. This prototype never stores one.")
    return value


SafeText = Annotated[str, AfterValidator(reject_aadhaar)]
Income = Annotated[Decimal, Field(ge=0, le=Decimal("9999999999"), decimal_places=2)]


def _past(value: date | None) -> date | None:
    if value is not None and not date(1900, 1, 1) <= value < date.today():
        raise ValueError("Enter a date in the past.")
    return value


class ProfileUpdate(BaseModel):
    model_config = STRICT

    full_name: SafeText | None = Field(default=None, min_length=2, max_length=120)
    dob: Annotated[date | None, AfterValidator(_past)] = None
    gender: Literal["female", "male", "other", "prefer_not_to_say"] | None = None
    domicile_state_code: str | None = Field(default=None, max_length=5)
    domicile_district: SafeText | None = Field(default=None, min_length=2, max_length=120)
    category: Literal["ST", "SC", "OBC", "GENERAL", "OTHER"] | None = None
    tribe_name: SafeText | None = Field(default=None, min_length=2, max_length=120)
    is_pvtg: bool | None = None
    guardian_status: Literal["both_parents", "one_parent_alive", "orphan_supported_by_guardian"] | None = None
    father_name: SafeText | None = Field(default=None, max_length=120)
    mother_name: SafeText | None = Field(default=None, max_length=120)
    guardian_name: SafeText | None = Field(default=None, max_length=120)
    father_annual_income: Income | None = None
    mother_annual_income: Income | None = None
    guardian_annual_income: Income | None = None
    disability_status: bool | None = None
    disability_percent: Annotated[Decimal, Field(ge=0, le=100, decimal_places=2)] | None = None
    # Only the last four digits are ever accepted.
    bank_account_last4: str | None = Field(default=None, pattern=r"^\d{4}$")
    bank_ifsc: str | None = Field(default=None, pattern=r"^[A-Z]{4}0[A-Z0-9]{6}$")
    bank_account_type: Literal["scheduled_bank_account", "other"] | None = None
    bank_account_active: bool | None = None
    bank_aadhaar_linked: bool | None = None
    bank_mobile_linked: bool | None = None


class MissingItem(BaseModel):
    field: str
    issue: str


class ProfileResponse(BaseModel):
    profile: dict[str, Any]
    missing_fields: list[MissingItem]
    completeness_percent: int


class EvaluationResult(BaseModel):
    rule_code: str
    name: str | None
    outcome: str
    checked_by: Literal["student", "documents", "officer", "review"] | None
    message: str
    field_key: str
    source_reference: str | None


class EvaluationOut(BaseModel):
    summary: Literal["conditions_not_met", "information_needed", "officer_review", "no_problem_found"]
    evaluated_at: str
    results: list[EvaluationResult]
    disclaimer: str


class PrecheckRequest(BaseModel):
    model_config = STRICT

    scheme_code: str = Field(max_length=60)
    academic_year: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}$")
    application_type: Literal["fresh", "renewal"] = "fresh"


    # Include the answers of one of the student's own applications.
    application_id: uuid.UUID | None = None


class ApplicationCreate(BaseModel):
    model_config = STRICT

    scheme_code: str = Field(max_length=60)
    academic_year: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}$")
    application_type: Literal["fresh", "renewal"] = "fresh"


class ApplicationUpdate(BaseModel):
    model_config = STRICT

    row_version: int = Field(ge=0)
    form_data: dict[str, Any] = Field(default_factory=dict, max_length=100)
    institution_id: uuid.UUID | None = None
    prior_award_reference: SafeText | None = Field(
        default=None, min_length=3, max_length=60, pattern=r"^[A-Za-z0-9/ ._-]+$"
    )


class ApplicationSubmit(BaseModel):
    model_config = STRICT

    row_version: int = Field(ge=0)
    declaration_accepted: bool


class ApplicationWithdraw(BaseModel):
    model_config = STRICT

    row_version: int = Field(ge=0)
    reason: SafeText | None = Field(default=None, max_length=500)


class InstitutionRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    management_type: str
    state_code: str
    district: str


class ApplicationSummary(BaseModel):
    id: uuid.UUID
    application_no: str | None
    scheme: SchemeRef
    academic_year: str
    application_type: str
    status: str
    current_stage_label: str | None
    ai_status: str
    submitted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class DocumentFile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_no: int
    filename: str
    mime_type: str
    size_bytes: int
    uploaded_at: datetime
    carried_forward: bool


class DocumentSlot(BaseModel):
    slot_key: str
    label: str
    description: str | None
    requirement_type: str
    needed: Literal["yes", "no", "maybe", "optional"]
    accepted_formats: list[str]
    max_size_mb: int
    is_identity: bool
    file: DocumentFile | None
    earlier_files: list[DocumentFile]
    # Labels of other documents that hold exactly the same file.
    same_file_as: list[str]


class DocumentList(BaseModel):
    items: list[DocumentSlot]


class BenefitLineOut(BaseModel):
    label: str
    status: str
    rate: float | None
    months: float | None
    amount: float | None
    note: str | None


class BenefitEstimate(BaseModel):
    simulated_total: float
    lines: list[BenefitLineOut]


class TimelineItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    from_status: str | None
    to_status: str
    from_stage_key: str | None
    to_stage_key: str | None
    action: str | None
    actor_role: str | None
    remarks: str | None
    reason: str | None
    created_at: datetime


class TimelineResponse(BaseModel):
    items: list[TimelineItem]


class ApplicationDetail(ApplicationSummary):
    row_version: int
    revision_no: int
    version_label: str
    form_data: dict[str, Any]
    form_fields: list[FormFieldOut]
    institution: InstitutionRef | None
    prior_application_no: str | None
    prior_award_reference: str | None
    student: dict[str, Any]
    missing: list[MissingItem]
    documents: list[DocumentSlot]
    evaluation: EvaluationOut
    benefit_estimate: BenefitEstimate
    timeline: list[TimelineItem]
    can_edit: bool
    can_withdraw: bool
    disclaimer: str


class DashboardResponse(BaseModel):
    student_code: str
    full_name: str
    profile_completeness: int
    active_applications_count: int
    corrections_pending_count: int
    unread_notifications: int
    applications: list[ApplicationSummary]


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: str
    title: str
    body: str
    entity_type: str | None
    entity_id: str | None
    read_at: datetime | None
    created_at: datetime


class NotificationPage(BaseModel):
    items: list[NotificationOut]
    total: int
    page: int
    page_size: int
    pages: int
    unread: int
