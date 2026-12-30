"""Pydantic request/response schemas for authentication (docs/design/03-api-contract.md §3)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

STRICT = ConfigDict(extra="forbid", str_strip_whitespace=True)


def _normalize_email(value: object) -> str:
    """Validate and lowercase an email address.

    ``test_environment=True`` allows the reserved ``.test`` / ``.example`` domains used
    for fictional demo accounts; deliverability is never checked.
    """

    if not isinstance(value, str):
        raise ValueError("value is not a valid email address")
    try:
        validated = validate_email(
            value.strip(),
            check_deliverability=False,
            test_environment=True,
            globally_deliverable=False,
            allow_smtputf8=False,
            allow_display_name=False,
            allow_domain_literal=False,
        )
    except EmailNotValidError as exc:
        raise ValueError(str(exc)) from exc
    return validated.normalized.lower()


EmailAddress = Annotated[str, BeforeValidator(_normalize_email)]


class RegisterRequest(BaseModel):
    model_config = STRICT

    email: EmailAddress
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    mobile: str | None = Field(default=None, min_length=5, max_length=32)


class LoginRequest(BaseModel):
    model_config = STRICT

    email: EmailAddress
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    model_config = STRICT

    email: EmailAddress


class ResetPasswordRequest(BaseModel):
    model_config = STRICT

    token: str = Field(min_length=20, max_length=256)
    new_password: str = Field(min_length=10, max_length=128)


class ChangePasswordRequest(BaseModel):
    model_config = STRICT

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


class UserSummary(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    mobile: str | None
    roles: list[str]
    status: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserSummary


class MessageResponse(BaseModel):
    message: str


class ForgotPasswordResponse(MessageResponse):
    dev_token: str | None = None


class StudentProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    student_code: str
    dob: date | None = None
    gender: str | None = None
    domicile_state_code: str | None = None
    domicile_district: str | None = None
    category: str | None = None
    tribe_name: str | None = None
    is_pvtg: bool | None = None
    guardian_status: str | None = None
    father_name: str | None = None
    mother_name: str | None = None
    guardian_name: str | None = None
    father_annual_income: Decimal | None = None
    mother_annual_income: Decimal | None = None
    guardian_annual_income: Decimal | None = None
    income_certificate_ref: str | None = None
    disability_status: bool = False
    disability_percent: Decimal | None = None
    bank_account_masked: str | None = None
    bank_ifsc: str | None = None
    bank_account_type: str | None = None
    bank_account_active: bool | None = None
    bank_aadhaar_linked: bool | None = None
    bank_mobile_linked: bool | None = None
    updated_at: datetime | None = None


class OfficerProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    designation: str | None = None
    official_ref: str | None = None
    phone: str | None = None


class MeResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    mobile: str | None
    status: str
    roles: list[str]
    permissions: list[str]
    must_change_password: bool
    student_profile: StudentProfileOut | None = None
    officer_profile: OfficerProfileOut | None = None
