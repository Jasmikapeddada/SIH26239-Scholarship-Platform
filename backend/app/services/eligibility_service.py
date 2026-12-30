"""Builds the evaluation context for a student and explains the result to them.

The engine result is stored unchanged for officers. Students get a plain version that says
who has to act on each condition: themselves, or an officer.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.public_text import public_text
from app.engines.rules.aggregate import CONTRIBUTING_SEVERITIES
from app.engines.rules.engine import RuleSetResult, evaluate_rule_set
from app.models import InstitutionSchemeEligibility, SchemeRule, SchemeVersion, StateEmpanelment
from app.services.profile_service import profile_facts

ELIGIBILITY_DISCLAIMER = (
    "Preliminary check based on the information you entered. Not a government decision. "
    "Authorised officers make every decision."
)

# Facts that only an officer can supply. They have no value until the officer workflow runs.
OFFICER_FACTS = frozenset(
    {
        "derived.tribe_listed_for_domicile",
        "application.central_scheme_conditions",
        "application.institute_nodal_officer_status",
        "application.state_or_district_officer_status",
        "application.false_statement_detected",
        "application.continuing_eligibility_verified",
    }
)


def rule_set_for(application_type: str) -> str:
    return "renewal" if application_type == "renewal" else "eligibility"


def rules_for(db: Session, version_id: uuid.UUID, application_type: str) -> list[SchemeRule]:
    return list(
        db.scalars(
            select(SchemeRule).where(
                SchemeRule.scheme_version_id == version_id,
                SchemeRule.rule_set == rule_set_for(application_type),
                SchemeRule.is_active.is_(True),
            )
        ).all()
    )


def institution_facts(
    db: Session,
    institution_id: uuid.UUID | None,
    *,
    scheme_id: uuid.UUID,
    academic_year: str,
    domicile_state_code: str | None,
) -> dict[str, Any]:
    """Registry facts. Anything not verified stays absent, so an officer has to check it."""

    if institution_id is None:
        return {}
    facts: dict[str, Any] = {}
    record = db.scalars(
        select(InstitutionSchemeEligibility).where(
            InstitutionSchemeEligibility.institution_id == institution_id,
            InstitutionSchemeEligibility.scheme_id == scheme_id,
            InstitutionSchemeEligibility.academic_year == academic_year,
        )
    ).first()
    if record is not None and record.eligibility_status == "verified_eligible":
        facts["eligibility_status"] = record.eligibility_status
        facts["recognition_status"] = record.recognition_status
    if domicile_state_code:
        today = date.today()
        rows = db.scalars(
            select(StateEmpanelment).where(
                StateEmpanelment.institution_id == institution_id,
                StateEmpanelment.domicile_state_code == domicile_state_code,
                StateEmpanelment.academic_year == academic_year,
                StateEmpanelment.verification_status == "verified_eligible",
            )
        ).all()
        if any((row.valid_from or today) <= today <= (row.valid_to or today) for row in rows):
            facts["empanelment_compliant"] = True
    return facts


def build_context(
    db: Session,
    *,
    profile: Mapping[str, Any],
    form_data: Mapping[str, Any],
    institution_id: uuid.UUID | None,
    version: SchemeVersion,
    application_type: str,
) -> dict[str, Any]:
    facts = profile_facts(profile)
    return {
        "profile": facts,
        "form": {key.removeprefix("form."): value for key, value in form_data.items()},
        "institution": institution_facts(
            db,
            institution_id,
            scheme_id=version.scheme_id,
            academic_year=version.academic_year,
            domicile_state_code=facts["domicile_state_code"],
        ),
        "documents": {},
        "application": {
            "application_type": application_type,
            "academic_year": version.academic_year,
            # Applications are always routed to the home State/UT.
            "processing_state": facts["domicile_state_code"],
        },
    }


def evaluate(
    db: Session, version: SchemeVersion, application_type: str, context: Mapping[str, Any]
) -> RuleSetResult:
    return evaluate_rule_set(
        rule_set_for(application_type),
        rules_for(db, version.id, application_type),
        context,
        scheme_version_id=str(version.id),
    )


def _explain(item: Mapping[str, Any], institution_chosen: bool) -> tuple[str, str | None, str]:
    """Return (outcome, who acts next, message) in the student's terms."""

    outcome, field = str(item["outcome"]), str(item["field_key"])
    if item.get("applicability_unknown"):
        # The engine is cautious here, but the gap is an unanswered question.
        return "MISSING_INFORMATION", "student", "Complete your profile and form so this can be checked."
    if outcome == "MISSING_INFORMATION":
        if field.startswith("documents."):
            return "MANUAL_REVIEW", "documents", "Checked from the document you provide."
        if field in OFFICER_FACTS or (field.startswith("institution.") and institution_chosen):
            return "MANUAL_REVIEW", "officer", "An officer checks this from official records."
        if field.startswith("institution."):
            return outcome, "student", "Choose your institution."
        return outcome, "student", "Complete your profile and form so this can be checked."
    message = public_text(str(item["message"])) or ""
    if outcome == "MANUAL_REVIEW":
        return outcome, "review", message
    return outcome, None, message


def student_view(result: RuleSetResult, *, institution_chosen: bool) -> dict[str, Any]:
    rows = []
    counting: set[tuple[str, str | None]] = set()
    for item in result.results:
        outcome, who, message = _explain(item, institution_chosen)
        if item["severity"] in CONTRIBUTING_SEVERITIES:
            counting.add((outcome, who))
        rows.append(
            {
                "rule_code": item["rule_code"],
                "name": public_text(item["name"]),
                "outcome": outcome,
                "checked_by": who,
                "message": message,
                "field_key": item["field_key"],
                "source_reference": public_text(item["source_reference"]),
            }
        )
    if any(outcome == "FAIL" for outcome, _ in counting):
        summary = "conditions_not_met"
    elif ("MISSING_INFORMATION", "student") in counting:
        summary = "information_needed"
    elif ("MANUAL_REVIEW", "review") in counting:
        summary = "officer_review"
    else:
        summary = "no_problem_found"
    return {
        "summary": summary,
        "evaluated_at": result.evaluated_at,
        "results": rows,
        "disclaimer": ELIGIBILITY_DISCLAIMER,
    }
