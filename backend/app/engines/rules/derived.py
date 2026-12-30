"""Derived facts registry (docs/design/04-rules-engine-design.md §4).

Every key here is computed in code from base context facts. ``derived.*`` keys that
are not registered are configuration errors (never silently treated as satisfied).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from app.engines.rules.facts import MISSING, FactResolver, is_missing, parse_iso_date

# Revised NFST guideline section 3.1. Rules NF009/NF009M encode the exact comparisons.
NFST_TENURE_YEARS = {"PHD": Decimal("5"), "MPHIL": Decimal("2")}

DerivedFn = Callable[[FactResolver], Any]


def _as_decimal(value: Any) -> Decimal | None:
    if value is MISSING or value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str) and value.strip():
        try:
            return Decimal(value.strip())
        except InvalidOperation:
            return None
    return None


def _family_income_total(resolver: FactResolver) -> Any:
    status = resolver.resolve("profile.guardian_status")
    if is_missing(status):
        return MISSING
    father = _as_decimal(resolver.resolve("profile.father_annual_income"))
    mother = _as_decimal(resolver.resolve("profile.mother_annual_income"))
    if status == "orphan_supported_by_guardian":
        # Not applicable: income rules are skipped through applies_when.
        return MISSING
    if status == "one_parent_alive":
        present = [value for value in (father, mother) if value is not None]
        # Only one surviving parent's income is counted; ambiguity must not be guessed.
        return present[0] if len(present) == 1 else MISSING
    if father is None or mother is None:
        # Both parents are declared, so a partial sum would understate the family income.
        # A parent with no income must be declared as 0, never left blank.
        return MISSING
    return father + mother


def _student_age_on_1_august(resolver: FactResolver) -> Any:
    dob = parse_iso_date(resolver.resolve("profile.dob"))
    academic_year = resolver.resolve("application.academic_year")
    if dob is None or is_missing(academic_year):
        return MISSING
    try:
        start_year = int(str(academic_year).split("-")[0])
    except (TypeError, ValueError):
        return MISSING
    reference = date(start_year, 8, 1)
    if reference < dob:
        return MISSING
    return reference.year - dob.year - ((reference.month, reference.day) < (dob.month, dob.day))


def _is_orphan_under_guardian(resolver: FactResolver) -> Any:
    status = resolver.resolve("profile.guardian_status")
    if is_missing(status):
        return MISSING
    return status == "orphan_supported_by_guardian"


def _tribe_listed_for_domicile(resolver: FactResolver) -> Any:
    """Membership in a notified ST list for the domicile State.

    No official State/UT notified-ST list is seeded in the prototype (OQ-10), so without
    an explicit lookup result the fact is MISSING rather than defaulting to true/false.
    ``profile.tribe_listed_for_domicile`` carries the notified-list lookup result (from an
    official list source, never inferred from the applicant's claim). Synthetic fixtures
    may supply it to stand in for that lookup.
    """

    value = resolver.resolve("profile.tribe_listed_for_domicile")
    if isinstance(value, bool):
        return value
    return MISSING


def _has_other_scholarship_conflict(resolver: FactResolver) -> Any:
    value = resolver.resolve("form.other_scholarship")
    if not isinstance(value, bool):
        return MISSING
    return value


def _remaining_course_tenure_years(resolver: FactResolver) -> Any:
    years = _as_decimal(resolver.resolve("form.years_since_admission"))
    max_tenure = NFST_TENURE_YEARS.get(str(resolver.resolve("form.course_level")))
    if years is None or max_tenure is None:
        return MISSING
    remaining = max_tenure - years
    return remaining if remaining > 0 else Decimal("0")


def _bank_ready(resolver: FactResolver) -> Any:
    flags = [
        resolver.resolve("profile.bank_account_active"),
        resolver.resolve("profile.bank_aadhaar_linked"),
        resolver.resolve("profile.bank_mobile_linked"),
    ]
    if any(not isinstance(flag, bool) for flag in flags):
        return MISSING
    return all(flags)


DERIVED_FACTS: dict[str, DerivedFn] = {
    "derived.family_income_total": _family_income_total,
    "derived.student_age_on_1_august": _student_age_on_1_august,
    "derived.is_orphan_under_guardian": _is_orphan_under_guardian,
    "derived.tribe_listed_for_domicile": _tribe_listed_for_domicile,
    "derived.has_other_scholarship_conflict": _has_other_scholarship_conflict,
    "derived.remaining_course_tenure_years": _remaining_course_tenure_years,
    "derived.bank_ready": _bank_ready,
}

# Base facts each derived fact consumes; used for declared-vs-extracted conflict detection.
DERIVED_DEPENDENCIES: dict[str, frozenset[str]] = {
    "derived.family_income_total": frozenset(
        {
            "profile.guardian_status",
            "profile.father_annual_income",
            "profile.mother_annual_income",
        }
    ),
    "derived.student_age_on_1_august": frozenset({"profile.dob", "application.academic_year"}),
    "derived.is_orphan_under_guardian": frozenset({"profile.guardian_status"}),
    "derived.tribe_listed_for_domicile": frozenset({"profile.tribe_name", "profile.domicile_state_code"}),
    "derived.has_other_scholarship_conflict": frozenset({"form.other_scholarship"}),
    "derived.remaining_course_tenure_years": frozenset({"form.years_since_admission", "form.course_level"}),
    "derived.bank_ready": frozenset(
        {
            "profile.bank_account_active",
            "profile.bank_aadhaar_linked",
            "profile.bank_mobile_linked",
        }
    ),
}
