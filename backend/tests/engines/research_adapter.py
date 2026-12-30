"""Test-only adapter from the preserved research test cases to canonical evaluation contexts.

The research package under ``01_Scheme_Data/`` uses its own field names (and, for
Post-Matric, legacy terse keys). The platform evaluates canonical contexts documented in
``docs/design/04-rules-engine-design.md`` and ADR-023. This module keeps the mapping in
one place so every scheme test states its assumptions explicitly:

* research field -> canonical path mapping (with documented baseline defaults where a
  legacy case omits fields that the canonical rules need);
* document slot renaming for Pre-Matric renewal (``previous_application_record`` ->
  ``previous_application_reference``) and NFST baselines (``nsp_otr`` supplied because the
  research test cases predate NFDOC011);
* Post-Matric legacy terse inputs -> canonical facts.

Baseline defaults are synthetic fixtures only; they never soften a rule. Cases whose
legacy expectation disagrees with the research rule metadata (for example a rule whose
``failure_result`` is ``manual_review`` while the legacy test expected ``ineligible``)
are asserted against the canonical outcome and flagged in the test files.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
RESEARCH_ROOT = REPO_ROOT / "01_Scheme_Data"
PRE_MATRIC_DIR = RESEARCH_ROOT / "01_Pre_Matric"
POST_MATRIC_DIR = RESEARCH_ROOT / "02_Post_Matric"
NFST_DIR = RESEARCH_ROOT / "05_NFST"

PRE_MATRIC_ACADEMIC_YEAR = "2025-26"
POST_MATRIC_ACADEMIC_YEAR = "2025-26"
NFST_ACADEMIC_YEAR = "2026-27"
NFST_TENURE_REFERENCE = date(2026, 4, 1)

# NFST research totals include the UGC-reference contingency amount. The benefit engine
# follows ADR-021 (reference-only components are displayed but excluded from
# simulated_total), so tests subtract this amount to compare against research totals.
NFST_JRF_CONTINGENCY_REFERENCE = {"hss": 10000, "sci": 12000}


def load_bundle(name: str) -> dict[str, Any]:
    from app.seed.scheme_config import CONFIG_DIR

    path = CONFIG_DIR / f"{name}.json"
    if not path.exists():
        raise KeyError(f"Unknown config bundle '{name}'")
    return json.loads(path.read_text(encoding="utf-8"))


def load_dataset(scheme_dir: Path, filename: str) -> list[dict[str, Any]]:
    """Load a research test-case file (either ``{test_cases: [...]}`` or a bare list)."""

    payload = json.loads((scheme_dir / "07_Test_Cases" / filename).read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return payload
    return list(payload["test_cases"])


def rule_outcomes(result: Any) -> dict[str, str]:
    return {item["rule_code"]: item["outcome"] for item in result.results}


def outcome_of(result: Any, rule_code: str) -> str:
    return rule_outcomes(result)[rule_code]


def state_of(completeness: Any, slot_key: str) -> str:
    for slot in completeness.slots:
        if slot.slot_key == slot_key:
            return slot.state
    raise KeyError(slot_key)


def slot_of(completeness: Any, slot_key: str) -> Any:
    for slot in completeness.slots:
        if slot.slot_key == slot_key:
            return slot
    raise KeyError(slot_key)


# ---------------------------------------------------------------------------------------
# Pre-Matric
# ---------------------------------------------------------------------------------------

PRE_SCHOOL_TYPES = {
    "government": "government_school",
    "government_recognised": "government_recognised_school",
    "school_recognised_by_central_or_state_board": "school_recognised_by_central_or_state_board",
    "unrecognised": "unrecognised",
}
PRE_RESULTS = {"passed": "pass", "failed": "fail", "repeated": "repeated"}
PRE_RENEWAL_BASELINE_DOCS = {
    "aadhaar_details": "previously_verified",
    "photograph": "previously_verified",
    "domicile_certificate": "previously_verified",
    "st_certificate": "previously_verified",
}


def _pre_application_type(case: dict[str, Any]) -> str:
    return str(case.get("application_type") or "fresh")


def _pre_guardian_status(student: dict[str, Any]) -> str:
    status = student.get("parents_status")
    if status == "orphan":
        return "orphan_supported_by_guardian"
    if status == "one_parent_alive":
        return "one_parent_alive"
    # Research cases omit parents_status when both parents are the norm (including the
    # minimal incomplete-application fixtures).
    return "both_parents"


def pre_matric_raw_documents(case: dict[str, Any]) -> dict[str, Any]:
    docs = dict(case.get("documents") or {})
    if "previous_application_record" in docs:
        docs["previous_application_reference"] = docs.pop("previous_application_record")
    if _pre_application_type(case) == "renewal":
        for key, value in PRE_RENEWAL_BASELINE_DOCS.items():
            docs.setdefault(key, value)
    return docs


def pre_matric_rule_documents(case: dict[str, Any]) -> dict[str, Any]:
    """Documents baseline used for rule evaluation (complete set unless a case overrides)."""

    docs = pre_matric_raw_documents(case)
    student = case.get("student") or {}
    renewal = _pre_application_type(case) == "renewal"
    if student.get("parents_status") != "orphan":
        docs.setdefault("income_certificate", "valid_for_class_x" if renewal else "valid")
    if renewal:
        docs.setdefault("previous_application_reference", "available")
        docs.setdefault("class_ix_result", "available")
    return docs


def pre_matric_context(
    case: dict[str, Any], *, documents: dict[str, Any] | None = None
) -> dict[str, Any]:
    student = case.get("student") or {}
    renewal = _pre_application_type(case) == "renewal"
    docs = pre_matric_raw_documents(case) if documents is None else dict(documents)

    profile: dict[str, Any] = {}
    form: dict[str, Any] = {}
    institution: dict[str, Any] = {}
    application: dict[str, Any] = {}

    if "category" in student:
        profile["category"] = student["category"]
    if "domicile_state" in student:
        profile["domicile_state"] = student["domicile_state"]
    if "tribe_notification_valid_for_domicile" in student:
        profile["tribe_listed_for_domicile"] = bool(student["tribe_notification_valid_for_domicile"])

    guardian_status = _pre_guardian_status(student)
    if guardian_status is not None:
        profile["guardian_status"] = guardian_status
    income = student.get("family_annual_gross_income")
    if income is not None and guardian_status == "both_parents":
        # Research supplies gross family income. The adapter attributes it to the father
        # and records zero for the mother so the sum rule (PM006) reconciles exactly.
        profile["father_annual_income"] = income
        profile["mother_annual_income"] = 0
    elif income is not None and guardian_status == "one_parent_alive":
        profile["father_annual_income"] = income
    profile.setdefault("bank_account_type", "scheduled_bank_account")
    profile.setdefault("bank_linkage_status", "linked")

    if "class" in student:
        form["class_level"] = student["class"]
    # Minimal incomplete-application fixtures omit accommodation; day scholar is the
    # documented default rate for benefit simulation when no hostel claim is made.
    form["accommodation_type"] = student.get("accommodation_type", "day_scholar")
    if "receiving_another_scholarship" in student:
        form["other_scholarship"] = bool(student["receiving_another_scholarship"])
    if "previous_award_for_same_class" in student:
        form["previous_award_for_same_class"] = bool(student["previous_award_for_same_class"])
    if "disability_allowance_claimed" in student:
        form["disability_allowance_claimed"] = bool(student["disability_allowance_claimed"])
    if "studying_outside_domicile_state" in student:
        form["studying_outside_domicile_state"] = bool(student["studying_outside_domicile_state"])
    conduct = student.get("conduct_and_attendance_verified")
    form.setdefault("other_scholarship", False)
    form.setdefault("previous_award_for_same_class", False)
    form.setdefault("previous_award_for_class_x", False)
    form.setdefault("disability_allowance_claimed", False)
    form.setdefault("studying_outside_domicile_state", False)
    form.setdefault("good_conduct_status", True if conduct is None else bool(conduct))
    form.setdefault("regular_attendance_confirmed", True if conduct is None else bool(conduct))
    if renewal:
        if "previous_class" in student:
            form["previous_class"] = student["previous_class"]
        if "previous_class_result" in student:
            raw_result = str(student["previous_class_result"])
            form["previous_class_result"] = PRE_RESULTS.get(raw_result, raw_result)
        form.setdefault("information_changed", False)

    if "school_type" in student:
        raw_school = str(student["school_type"])
        institution["recognition_status"] = PRE_SCHOOL_TYPES.get(raw_school, raw_school)

    if "domicile_state" in student:
        # The domicile State/UT processes the application even when the student studies
        # in another State (research case PM_ELG_006).
        application["processing_state"] = student["domicile_state"]
    application["academic_year"] = PRE_MATRIC_ACADEMIC_YEAR
    if renewal:
        application.setdefault("central_scheme_conditions", "verified")
        application.setdefault("institute_nodal_officer_status", "verified")
        application.setdefault("state_or_district_officer_status", "not_yet_processed")

    context: dict[str, Any] = {"form": form, "profile": profile, "application": application}
    if institution:
        context["institution"] = institution
    if docs:
        context["documents"] = docs
    return context


# ---------------------------------------------------------------------------------------
# NFST
# ---------------------------------------------------------------------------------------

NFST_BASELINE_DOCS = {"nsp_otr": "available"}


def full_years(start: date, end: date) -> int:
    return end.year - start.year - ((end.month, end.day) < (start.month, start.day))


def nfst_documents(case: dict[str, Any]) -> dict[str, Any]:
    docs = dict(case.get("documents") or {})
    for key, value in NFST_BASELINE_DOCS.items():
        docs.setdefault(key, value)
    return docs


def nfst_rule_documents(case: dict[str, Any]) -> dict[str, Any]:
    docs = nfst_documents(case)
    docs.setdefault("qualifying_marksheet", docs.get("test_certificate", "valid"))
    return docs


def nfst_context(case: dict[str, Any], *, documents: dict[str, Any] | None = None) -> dict[str, Any]:
    student = case.get("student") or {}
    docs = nfst_documents(case) if documents is None else dict(documents)

    profile: dict[str, Any] = {}
    form: dict[str, Any] = {}
    institution: dict[str, Any] = {}
    application: dict[str, Any] = {"academic_year": NFST_ACADEMIC_YEAR}

    if "category" in student:
        profile["category"] = student["category"]
    if "tribe_listed" in student:
        profile["tribe_listed_for_domicile"] = bool(student["tribe_listed"])
    if student.get("date_of_birth"):
        profile["dob"] = student["date_of_birth"]
    disability = student.get("disability_percentage")
    if disability is not None:
        profile["disability_status"] = True
        profile["disability_percent"] = disability
    elif "disability_percentage" in student:
        profile["disability_status"] = False
    else:
        profile["disability_status"] = False
    profile.setdefault("bank_aadhaar_linked", True)

    if "pg_percentage" in student:
        form["pg_percentage"] = student["pg_percentage"]
    if "qualifying_test" in student:
        form["qualifying_exam"] = student["qualifying_test"]
    if "course" in student:
        form["course_level"] = student["course"]
    if "study_mode" in student:
        form["study_mode"] = student["study_mode"]
    if "stream" in student:
        form["stream"] = student["stream"]
    if "admission_date" in student:
        form["admission_date"] = student["admission_date"]
        if student["admission_date"]:
            admitted = date.fromisoformat(str(student["admission_date"]))
            form["years_since_admission"] = full_years(admitted, NFST_TENURE_REFERENCE)
    if "receiving_other_fellowship" in student:
        form["receiving_other_fellowship"] = bool(student["receiving_other_fellowship"])
    form["award_stage"] = student.get("award_stage", case.get("award_stage", "JRF"))
    form.setdefault("aadhaar_consent", True)
    form.setdefault("nsp_otr_done", True)
    form.setdefault("pg_marks_reported_as_cgpa", False)
    form.setdefault("pvtg_claimed", False)
    form.setdefault("disability_claimed", False)
    if disability is not None:
        form["disability_claimed"] = True

    if "institution_type" in student:
        institution["recognition_status"] = student["institution_type"]

    context: dict[str, Any] = {"form": form, "profile": profile, "application": application}
    if institution:
        context["institution"] = institution
    if docs:
        context["documents"] = docs
    return context


# ---------------------------------------------------------------------------------------
# Post-Matric (legacy terse test cases)
# ---------------------------------------------------------------------------------------

POST_MATRIC_DOC_SLOTS = (
    "aadhaar_details",
    "domicile_certificate",
    "previous_qualification_certificates",
    "last_qualified_marksheet",
    "st_certificate",
    "income_certificate",
    "disability_certificate",
    "photograph",
    "bank_details",
)
LEGACY_DOC_NAMES = {
    "ST certificate": "st_certificate",
    "Income certificate": "income_certificate",
    "Disability certificate": "disability_certificate",
    "Previous qualification certificates": "previous_qualification_certificates",
    "Last qualified marks": "last_qualified_marksheet",
    "Bank details": "bank_details",
    # Accept canonical slot keys directly as well.
    **{slot: slot for slot in POST_MATRIC_DOC_SLOTS},
}


def post_matric_legacy_documents(case: dict[str, Any]) -> dict[str, Any]:
    docs: dict[str, Any] = {slot: "available" for slot in POST_MATRIC_DOC_SLOTS}
    for name in case.get("missing") or []:
        if name not in LEGACY_DOC_NAMES:
            raise KeyError(f"Unmapped legacy Post-Matric document '{name}'")
        docs[LEGACY_DOC_NAMES[name]] = "missing"
    return docs


def post_matric_legacy_context(
    case: dict[str, Any], *, documents: dict[str, Any] | None = None
) -> dict[str, Any]:
    data = case.get("input") or {}
    docs = post_matric_legacy_documents(case) if documents is None else dict(documents)

    profile: dict[str, Any] = {
        "category": "ST" if data.get("st", True) else "OBC",
        "tribe_listed_for_domicile": True,
        "bank_account_active": True,
        "bank_aadhaar_linked": True,
        "bank_mobile_linked": True,
    }
    form: dict[str, Any] = {
        "passed_class_x_or_higher": bool(data.get("passed", True)),
        "other_scholarship": bool(data.get("otherScholarship", False)),
        "top_class_transition": bool(data.get("topClass", False)),
        "course_group": str(data.get("group") or "I"),
        "accommodation_type": "hosteller",
        "disability_allowance_claimed": bool(
            data.get("disability_allowance_claimed", case.get("claimingAllowance", False))
        ),
        "institution_management": "private" if data.get("privateInstitution") else "government",
    }
    form["completed_course_in_other_stream"] = False
    institution: dict[str, Any] = {
        "eligibility_status": "verified_eligible",
        "empanelment_compliant": True,
    }
    if data.get("privateInstitution"):
        institution["empanelment_compliant"] = bool(data.get("empanelled", True))

    if data.get("orphanGuardian"):
        profile["guardian_status"] = "orphan_supported_by_guardian"
    else:
        profile["guardian_status"] = "both_parents"
        income = data.get("income", 180000)
        profile["father_annual_income"] = income if income is not None else 180000
        profile["mother_annual_income"] = 0

    application: dict[str, Any] = {
        "academic_year": POST_MATRIC_ACADEMIC_YEAR,
    }
    if data.get("domicile") is not None:
        application["domicile_state"] = data["domicile"]
        application["processing_state"] = data["domicile"]
    if data.get("studyState") is not None:
        application["study_state"] = data["studyState"]

    context: dict[str, Any] = {
        "form": form,
        "profile": profile,
        "institution": institution,
        "application": application,
    }
    if docs:
        context["documents"] = docs
    return context
