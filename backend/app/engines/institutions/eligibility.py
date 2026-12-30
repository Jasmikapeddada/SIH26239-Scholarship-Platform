"""Institution eligibility evaluator (docs/design/04-rules-engine-design.md §10).

Institution checks are intentionally separate from student eligibility rules and use
registry values only. Directory listings are not proof of approval; missing registry
data is ``pending`` (never an automatic rejection or automatic eligibility).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

STATUS_VERIFIED = "verified"
STATUS_PENDING = "pending"
STATUS_NOT_VERIFIED = "not_verified"


@dataclass(frozen=True)
class CheckDefinition:
    check_key: str
    label: str
    registry_field: str
    source_reference: str


POST_MATRIC_CHECKS: tuple[CheckDefinition, ...] = (
    CheckDefinition(
        "institution_identity",
        "Institution identity (AISHE/UDISE code and name match)",
        "institution_identity_verified",
        "02_Post_Matric/08_Institution_Eligibility README/checklist",
    ),
    CheckDefinition(
        "institution_type",
        "Institution type is eligible for the scheme",
        "institution_type_eligible",
        "02_Post_Matric/08_Institution_Eligibility",
    ),
    CheckDefinition(
        "recognition",
        "Institution recognition is current",
        "recognition_verified",
        "02_Post_Matric/08_Institution_Eligibility",
    ),
    CheckDefinition(
        "course_identity",
        "Course identity and duration match records",
        "course_identity_verified",
        "02_Post_Matric/08_Institution_Eligibility",
    ),
    CheckDefinition(
        "course_approval",
        "Course is approved/recognised by the competent authority",
        "course_approved",
        "02_Post_Matric/08_Institution_Eligibility",
    ),
    CheckDefinition(
        "state_empanelment",
        "Institution is empanelled by the State/UT where required (listing alone is not sufficient)",
        "state_empanelled",
        "02_Post_Matric/08_Institution_Eligibility",
    ),
)

NFST_CHECKS: tuple[CheckDefinition, ...] = (
    CheckDefinition(
        "institution_identity",
        "Institution identity (AISHE code and name match)",
        "aishe_code_verified",
        "05_NFST/08_Institution_Eligibility",
    ),
    CheckDefinition(
        "recognition",
        (
            "Institution recognised by UGC (2(f)/12(B)), deemed university under Section 3, "
            "government-funded or Institute of National Importance"
        ),
        "ugc_recognition_verified",
        "05_NFST/08_Institution_Eligibility",
    ),
    CheckDefinition(
        "programme_full_time",
        "Programme is regular full-time",
        "programme_full_time",
        "05_NFST/08_Institution_Eligibility",
    ),
    CheckDefinition(
        "portal_mapping",
        "Institution/programme is mapped on the National Tribal Fellowship Portal",
        "portal_mapped",
        "05_NFST/08_Institution_Eligibility",
    ),
    CheckDefinition(
        "scheme_course",
        "Course is eligible under the scheme",
        "scheme_course_eligible",
        "05_NFST/08_Institution_Eligibility",
    ),
)

SCHEME_CHECKS: dict[str, tuple[CheckDefinition, ...]] = {
    "MOTA_POST_MATRIC_ST": POST_MATRIC_CHECKS,
    "MOTA_NFST_ST": NFST_CHECKS,
}


@dataclass
class InstitutionCheckResult:
    check_key: str
    label: str
    status: str
    detail: str
    source_reference: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "check_key": self.check_key,
            "label": self.label,
            "status": self.status,
            "detail": self.detail,
            "source_reference": self.source_reference,
        }


@dataclass
class InstitutionEligibilityResult:
    scheme_code: str
    outcome: str  # verified | pending | not_verified | unsupported_scheme
    checks: list[InstitutionCheckResult] = field(default_factory=list)
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "scheme_code": self.scheme_code,
            "outcome": self.outcome,
            "checks": [check.to_dict() for check in self.checks],
            "note": self.note,
        }


def _interpret(value: Any) -> tuple[str, str]:
    if value is True:
        return STATUS_VERIFIED, "Registry confirms this check."
    if value is False:
        return STATUS_NOT_VERIFIED, "Registry record contradicts this check."
    if isinstance(value, Mapping):
        status = str(value.get("status") or "").strip().lower()
        detail = str(value.get("detail") or "").strip()
        if status in {STATUS_VERIFIED, "true", "yes"} or value.get("verified") is True:
            return STATUS_VERIFIED, detail or "Registry confirms this check."
        if status in {STATUS_NOT_VERIFIED, "false", "no"} or value.get("verified") is False:
            return STATUS_NOT_VERIFIED, detail or "Registry record contradicts this check."
        return STATUS_PENDING, detail or "Registry record is pending verification."
    if value is None:
        return STATUS_PENDING, "No registry entry; listing alone is not proof of eligibility."
    return STATUS_PENDING, "Registry value is not conclusive."


def evaluate_institution_eligibility(
    scheme_code: str, registry_record: Mapping[str, Any] | None
) -> InstitutionEligibilityResult:
    """Evaluate institution eligibility for a scheme from a registry snapshot.

    ``registry_record`` maps registry/check fields to booleans, ``{"status","detail"}``
    mappings or ``None``. An absent record yields ``pending`` for every check (never an
    automatic rejection).
    """

    checks_definition = SCHEME_CHECKS.get(scheme_code)
    if checks_definition is None:
        return InstitutionEligibilityResult(
            scheme_code=scheme_code,
            outcome="unsupported_scheme",
            note="No institution-eligibility check list is defined for this scheme.",
        )

    record = registry_record or {}
    results: list[InstitutionCheckResult] = []
    for definition in checks_definition:
        value = record.get(definition.registry_field)
        if value is None and definition.check_key in record:
            value = record.get(definition.check_key)
        status, detail = _interpret(value)
        results.append(
            InstitutionCheckResult(
                check_key=definition.check_key,
                label=definition.label,
                status=status,
                detail=detail,
                source_reference=definition.source_reference,
            )
        )

    if any(check.status == STATUS_NOT_VERIFIED for check in results):
        outcome = STATUS_NOT_VERIFIED
    elif any(check.status == STATUS_PENDING for check in results):
        outcome = STATUS_PENDING
    else:
        outcome = STATUS_VERIFIED
    note = None
    if registry_record is None:
        note = "No institution registry record available; evaluated as pending, not rejected."
    elif outcome == STATUS_PENDING:
        note = "Some checks are pending; manual verification is required."
    return InstitutionEligibilityResult(scheme_code=scheme_code, outcome=outcome, checks=results, note=note)
