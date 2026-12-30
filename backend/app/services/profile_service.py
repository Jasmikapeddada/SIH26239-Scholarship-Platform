"""Student profile: updates, the facts it gives the rules, and what a scheme still needs."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from sqlalchemy.orm import Session

from app.core.enums import GuardianStatus
from app.core.errors import AppError
from app.engines.rules.derived import DERIVED_DEPENDENCIES
from app.engines.rules.hashing import rule_attr
from app.models import State, StudentProfile, User
from app.schemas.applications import ProfileUpdate
from app.schemas.auth import StudentProfileOut
from app.services.audit import log_event
from app.services.auth_service import ClientMeta

FIELD_LABELS = {
    "dob": "Date of birth",
    "domicile_state_code": "Home State/UT",
    "domicile_district": "Home district",
    "category": "Category",
    "tribe_name": "Tribe",
    "guardian_status": "Parents or guardian",
    "father_annual_income": "Father's yearly income",
    "mother_annual_income": "Mother's yearly income",
    "bank_account_type": "Type of bank account",
    "bank_account_active": "Whether the bank account is active",
    "bank_aadhaar_linked": "Whether the account is linked with Aadhaar",
    "bank_mobile_linked": "Whether the account is linked with your mobile",
    "disability_percent": "Disability percentage",
}

# Needed for every scheme: they identify the student and decide which State handles the case.
BASE_FIELDS = ("dob", "domicile_state_code", "domicile_district", "category", "tribe_name")
_INCOMES = {"father_annual_income", "mother_annual_income"}


def get_profile(user: User) -> StudentProfile:
    if user.student_profile is None:
        raise AppError("NOT_FOUND", "Student profile not found.", 404)
    return user.student_profile


def profile_data(user: User) -> dict[str, Any]:
    """JSON-safe copy of the profile, as shown to the student and kept in submissions."""

    return {
        "full_name": user.full_name,
        **StudentProfileOut.model_validate(get_profile(user)).model_dump(mode="json"),
    }


def profile_facts(data: Mapping[str, Any]) -> dict[str, Any]:
    """``profile.*`` facts for the engines from ``profile_data`` or a stored snapshot."""

    facts = {key: data.get(key) for key in StudentProfileOut.model_fields}
    facts["domicile_state"] = facts["domicile_state_code"]
    links = (facts["bank_aadhaar_linked"], facts["bank_mobile_linked"])
    facts["bank_linkage_status"] = None if None in links else "linked" if all(links) else "not_linked"
    return facts


def _facts_in(expr: Any) -> set[str]:
    if isinstance(expr, Mapping):
        found = {str(expr["fact"])} if "fact" in expr else set()
        return found.union(*(_facts_in(value) for value in expr.values()))
    if isinstance(expr, list):
        return set().union(*(_facts_in(item) for item in expr))
    return set()


def missing_profile_fields(
    data: Mapping[str, Any], rules: Iterable[Any] = (), conditions: Iterable[Any] = ()
) -> list[str]:
    """Profile fields that are still empty and that this scheme's own rules read.

    A scheme without an income rule never asks for income.
    """

    facts: set[str] = set()
    for rule in rules:
        if rule_attr(rule, "severity") != "not_evaluated" and rule_attr(rule, "operator") != "not_evaluated":
            facts |= {str(rule_attr(rule, "field_key"))} | _facts_in(rule_attr(rule, "applies_when"))
    for condition in conditions:
        facts |= _facts_in(condition)
    for fact in list(facts):
        facts |= DERIVED_DEPENDENCIES.get(fact, frozenset())

    needed = set(BASE_FIELDS) | {
        fact.removeprefix("profile.") for fact in facts if fact.startswith("profile.")
    }
    if "bank_linkage_status" in needed:
        needed |= {"bank_aadhaar_linked", "bank_mobile_linked"}
    guardian = data.get("guardian_status")
    incomes = needed & _INCOMES
    if guardian == GuardianStatus.ONE_PARENT_ALIVE.value and incomes:
        needed -= _INCOMES
        if all(data.get(field) is None for field in _INCOMES):
            needed.add("father_annual_income")
    elif guardian != GuardianStatus.BOTH_PARENTS.value:
        needed -= _INCOMES
    if not data.get("disability_status"):
        needed.discard("disability_percent")
    return [field for field in FIELD_LABELS if field in needed and data.get(field) in (None, "")]


def missing_label(field: str, data: Mapping[str, Any]) -> str:
    if field in _INCOMES and data.get("guardian_status") == GuardianStatus.ONE_PARENT_ALIVE.value:
        return "The surviving parent's yearly income"
    return FIELD_LABELS[field]


def update_profile(db: Session, user: User, payload: ProfileUpdate, meta: ClientMeta) -> StudentProfile:
    profile = get_profile(user)
    changes = payload.model_dump(exclude_unset=True)

    def invalid(field: str, issue: str) -> AppError:
        return AppError(
            "VALIDATION_ERROR", "Please check the highlighted details.", 422, [{"field": field, "issue": issue}]
        )

    if changes.get("domicile_state_code") and db.get(State, changes["domicile_state_code"]) is None:
        raise invalid("domicile_state_code", "Choose a State or Union Territory from the list.")
    if "full_name" in changes:
        full_name = changes.pop("full_name")
        if full_name is None:
            raise invalid("full_name", "Enter your name.")
        user.full_name = full_name
    if "disability_status" in changes and changes["disability_status"] is None:
        changes["disability_status"] = False
    last4 = changes.pop("bank_account_last4", None)
    if last4:
        profile.bank_account_masked = f"XXXXXX{last4}"
    for field, value in changes.items():
        setattr(profile, field, value)

    if profile.guardian_status == GuardianStatus.ORPHAN_SUPPORTED_BY_GUARDIAN.value:
        profile.father_annual_income = profile.mother_annual_income = None
    elif (
        profile.guardian_status == GuardianStatus.ONE_PARENT_ALIVE.value
        and profile.father_annual_income is not None
        and profile.mother_annual_income is not None
    ):
        db.rollback()
        raise invalid("mother_annual_income", "Enter only the surviving parent's income.")
    if not profile.disability_status:
        profile.disability_percent = None

    log_event(
        db,
        action="profile.updated",
        entity_type="student_profile",
        entity_id=user.id,
        summary="Student updated their profile.",
        actor_user_id=user.id,
        actor_role="STUDENT",
        # Field names only: values are personal data.
        metadata={"fields": sorted(payload.model_fields_set)},
        ip=meta.ip,
        user_agent=meta.user_agent,
    )
    db.commit()
    return profile
