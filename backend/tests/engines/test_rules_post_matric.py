"""Post-Matric legacy test cases against the normalised configuration (ADR-023, OQ-12).

The Post-Matric research package stores terse legacy keys (``st``, ``income``,
``passed`` ...) and coarse legacy outcome names. ``research_adapter`` maps the legacy
inputs to canonical facts with documented baseline defaults. Expected canonical outcomes
are stated explicitly per case; divergences from the legacy labels are listed on the
expectation tables and in ADR-023.
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from research_adapter import (
    POST_MATRIC_DIR,
    load_bundle,
    load_dataset,
    outcome_of,
    post_matric_legacy_context,
    post_matric_legacy_documents,
    slot_of,
    state_of,
)

from app.engines.benefits import calculate_benefits
from app.engines.documents.completeness import evaluate_document_completeness
from app.engines.rules import evaluate_rule_set

BUNDLE = load_bundle("post_matric_2025_26")
RULES = BUNDLE["rules"]
DOCUMENTS = BUNDLE["document_requirements"]
BENEFITS = BUNDLE["benefit_components"]

ELIGIBLE_CASES = load_dataset(POST_MATRIC_DIR, "eligible_student_cases.json")
INELIGIBLE_CASES = load_dataset(POST_MATRIC_DIR, "ineligible_student_cases.json")
INCOMPLETE_CASES = load_dataset(POST_MATRIC_DIR, "incomplete_application_cases.json")
BY_ID = {case["id"]: case for case in ELIGIBLE_CASES + INELIGIBLE_CASES + INCOMPLETE_CASES}


def _run_rules(case: dict):
    context = post_matric_legacy_context(case)
    return evaluate_rule_set("eligibility", RULES, context)


def _completeness(case: dict):
    docs = post_matric_legacy_documents(case)
    context = post_matric_legacy_context(case, documents=docs)
    return evaluate_document_completeness(DOCUMENTS, "fresh", docs, context=context)


def test_normalised_rule_catalogue():
    eligibility = [row["rule_code"] for row in RULES if row["rule_set"] == "eligibility"]
    renewal = [row["rule_code"] for row in RULES if row["rule_set"] == "renewal"]
    assert eligibility == [f"PMT{index:03d}" for index in range(1, 11)]
    assert renewal == [f"PMTR{index:03d}" for index in range(1, 12)]
    for row in RULES:
        assert row["source_reference"].startswith("MoTA Post-Matric Scholarship guideline dated 15 March 2023")
        assert "OQ-12" in (row["notes"] or "")
        assert row["failure_result"] != "not_applicable"


@pytest.mark.parametrize("case", ELIGIBLE_CASES, ids=lambda case: case["id"])
def test_eligible_cases(case):
    result = _run_rules(case)
    assert result.overall == "ELIGIBLE", result.to_dict()
    assert case["expected"] == "ELIGIBLE_FOR_OFFICER_REVIEW"
    assert all(item["outcome"] in {"PASS", "NOT_APPLICABLE"} for item in result.results)


def test_orphan_guardian_is_exempt_from_income_criterion():
    case = BY_ID["PME03"]
    context = post_matric_legacy_context(case)
    assert "father_annual_income" not in context["profile"]
    result = _run_rules(case)
    assert outcome_of(result, "PMT005") == "NOT_APPLICABLE"
    assert result.overall == "ELIGIBLE"
    assert case["note"] == "Income criterion does not apply."


def test_study_in_other_state_with_government_institution_is_eligible():
    case = BY_ID["PME04"]
    context = post_matric_legacy_context(case)
    assert context["application"]["processing_state"] == "A"
    assert context["application"]["study_state"] == "B"
    assert context["form"]["institution_management"] == "government"
    result = _run_rules(case)
    assert outcome_of(result, "PMT010") == "NOT_APPLICABLE"
    assert result.overall == "ELIGIBLE"


# case_id -> (canonical overall, expected per-rule outcomes, legacy expectation note)
INELIGIBLE_EXPECTATIONS: dict[str, tuple[str, dict[str, str], str]] = {
    "PMI01": (
        "MANUAL_REVIEW_REQUIRED",
        {"PMT001": "MANUAL_REVIEW"},
        "Legacy: NOT_ELIGIBLE_RULE_FLAG. Normalised PMT001 failure_result is manual_review: "
        "ST status is verified against the certificate, never auto-rejected.",
    ),
    "PMI02": (
        "NOT_ELIGIBLE",
        {"PMT005": "FAIL"},
        "Legacy: NOT_ELIGIBLE_RULE_FLAG (income above 2.5 lakh). Canonical FAIL via PMT005.",
    ),
    "PMI03": (
        "NOT_ELIGIBLE",
        {"PMT003": "FAIL"},
        "Legacy: NOT_ELIGIBLE_RULE_FLAG (not passed). Canonical FAIL via PMT003.",
    ),
    "PMI04": (
        "MANUAL_REVIEW_REQUIRED",
        {"PMT007": "MANUAL_REVIEW"},
        "Legacy: MANUAL_REVIEW_REQUIRED. Matches PMT007 manual_review.",
    ),
    "PMI05": (
        "MANUAL_REVIEW_REQUIRED",
        {"PMT010": "MANUAL_REVIEW"},
        "Legacy: MANUAL_REVIEW_REQUIRED (verify domicile-State empanelment). Matches PMT010.",
    ),
    "PMI06": (
        "MANUAL_REVIEW_REQUIRED",
        {"PMT009": "MANUAL_REVIEW"},
        "Legacy: MANUAL_REVIEW_REQUIRED (Top Class transition). Matches PMT009.",
    ),
}


@pytest.mark.parametrize("case", INELIGIBLE_CASES, ids=lambda case: case["id"])
def test_ineligible_cases(case):
    expected_overall, expected_outcomes, _note = INELIGIBLE_EXPECTATIONS[case["id"]]
    result = _run_rules(case)
    assert result.overall == expected_overall
    for code, outcome in expected_outcomes.items():
        assert outcome_of(result, code) == outcome, code
    assert result.overall != "ELIGIBLE"


def test_every_ineligible_case_has_an_explicit_expectation():
    assert {case["id"] for case in INELIGIBLE_CASES} == set(INELIGIBLE_EXPECTATIONS)


def test_different_stream_restriction_flag_routes_to_manual_review():
    case = {"id": "DIRECT", "input": {"st": True, "passed": True, "income": 180000, "group": "I"}}
    baseline = _run_rules(case)
    assert outcome_of(baseline, "PMT008") == "PASS"
    assert baseline.overall == "ELIGIBLE"

    context = post_matric_legacy_context(case)
    context["form"]["completed_course_in_other_stream"] = True
    flagged = evaluate_rule_set("eligibility", RULES, context)
    assert outcome_of(flagged, "PMT008") == "MANUAL_REVIEW"
    assert flagged.overall == "MANUAL_REVIEW_REQUIRED"


def test_private_institution_with_empanelment_passes():
    case = {"id": "DIRECT", "input": {"st": True, "passed": True, "income": 180000, "privateInstitution": True,
                                      "empanelled": True}}
    result = _run_rules(case)
    assert outcome_of(result, "PMT010") == "PASS"
    assert result.overall == "ELIGIBLE"


INCOMPLETE_EXPECTATIONS: dict[str, dict[str, object]] = {
    "PMIC01": {"complete": False, "missing": ["st_certificate"]},
    "PMIC02": {"complete": False, "missing": ["income_certificate"]},
    "PMIC03": {"complete": False, "missing": ["disability_certificate"], "conditional": True},
    "PMIC04": {"complete": True, "not_required": ["disability_certificate"]},
    "PMIC05": {
        "complete": False,
        "missing": ["previous_qualification_certificates", "last_qualified_marksheet"],
    },
    # Bank details are informational in the document contract (structured bank facts are
    # validated by PMT006 instead), so a missing bank-details scan does not block.
    "PMIC06": {"complete": True, "optional": ["bank_details"]},
}


@pytest.mark.parametrize("case", INCOMPLETE_CASES, ids=lambda case: case["id"])
def test_incomplete_cases(case):
    expected = INCOMPLETE_EXPECTATIONS[case["id"]]
    completeness = _completeness(case)
    assert completeness.complete is expected["complete"], completeness.to_dict()
    if "missing" in expected:
        assert completeness.to_dict()["missing_slots"] == expected["missing"]
        for slot_key in expected["missing"]:
            slot = slot_of(completeness, slot_key)
            assert slot.state == "MISSING"
            assert slot.blocking is True
            if expected.get("conditional"):
                assert slot.requirement_type == "conditional"
    if "not_required" in expected:
        for slot_key in expected["not_required"]:
            slot = slot_of(completeness, slot_key)
            assert slot.requirement_type == "conditional"
            assert slot.state == "NOT_REQUIRED"
            assert slot.blocking is False
    if "optional" in expected:
        for slot_key in expected["optional"]:
            slot = slot_of(completeness, slot_key)
            assert slot.requirement_type == "informational"
            assert slot.state == "OPTIONAL"
            assert slot.blocking is False


def test_every_incomplete_case_has_an_explicit_expectation():
    assert {case["id"] for case in INCOMPLETE_CASES} == set(INCOMPLETE_EXPECTATIONS)


def test_conditional_disability_claim_does_not_block_regular_stipend():
    case = BY_ID["PMIC03"]
    docs = post_matric_legacy_documents(case)
    context = post_matric_legacy_context(case, documents=docs)
    completeness = evaluate_document_completeness(DOCUMENTS, "fresh", docs, context=context)
    assert completeness.complete is False
    assert completeness.to_dict()["missing_slots"] == ["disability_certificate"]
    calculation = calculate_benefits(BENEFITS, context)
    assert calculation.simulated_total == Decimal("12000")
    disability_lines = [line for line in calculation.lines if "disability" in line.component_key]
    assert all(line.included_in_total is False for line in disability_lines)
    assert all(line.status == "not_applicable" for line in disability_lines)


def test_bank_details_scan_is_informational_but_bank_readiness_is_enforced_by_rule():
    case = BY_ID["PMIC06"]
    completeness = _completeness(case)
    assert completeness.complete is True
    bank_slot = slot_of(completeness, "bank_details")
    assert bank_slot.requirement_type == "informational"
    assert bank_slot.state == "OPTIONAL"
    assert bank_slot.blocking is False
    # Structured bank details absent -> bank readiness cannot be verified.
    context = post_matric_legacy_context({"id": "DIRECT", "input": {}})
    for key in ("bank_account_active", "bank_aadhaar_linked", "bank_mobile_linked"):
        context["profile"].pop(key)
    result = evaluate_rule_set("eligibility", RULES, context)
    assert outcome_of(result, "PMT006") == "MISSING_INFORMATION"
    assert result.overall == "INCOMPLETE_INFORMATION"
    # Known non-ready bank state routes to manual review instead.
    context["profile"]["bank_mobile_linked"] = False
    context["profile"]["bank_account_active"] = True
    context["profile"]["bank_aadhaar_linked"] = True
    flagged = evaluate_rule_set("eligibility", RULES, context)
    assert outcome_of(flagged, "PMT006") == "MANUAL_REVIEW"
    assert flagged.overall == "MANUAL_REVIEW_REQUIRED"


# ---------------------------------------------------------------------------------------
# Verified benefit amounts (MoTA guideline 15 Mar 2023, Table 2 p7 / Note 4 p8)
# ---------------------------------------------------------------------------------------

STIPEND_RATES = {
    # group: (hosteller monthly, day-scholar monthly, months)
    "I": (1200, 550, 10),
    "II": (820, 530, 10),
    "III": (570, 300, 10),
    "IV": (380, 230, 10),
}


def _benefit_context(group: str, accommodation: str, **legacy_input: object) -> dict:
    case = {"id": "BENEFIT", "input": {"st": True, "passed": True, "income": 180000, "group": group, **legacy_input}}
    context = post_matric_legacy_context(case)
    context["form"]["accommodation_type"] = accommodation
    return context


@pytest.mark.parametrize("group", sorted(STIPEND_RATES))
@pytest.mark.parametrize("accommodation", ["hosteller", "day_scholar"])
def test_stipend_rates_by_group_and_accommodation(group, accommodation):
    hosteller_rate, day_rate, months = STIPEND_RATES[group]
    monthly = hosteller_rate if accommodation == "hosteller" else day_rate
    context = _benefit_context(group, accommodation)
    calculation = calculate_benefits(BENEFITS, context)
    assert calculation.simulated_total == Decimal(monthly * months)
    assert calculation.simulation_only is True
    stipend_lines = [line for line in calculation.lines if line.included_in_total]
    assert len(stipend_lines) == 1
    expected_key = f"pmt_group_{group.lower()}_{'hosteller' if accommodation == 'hosteller' else 'day'}"
    assert stipend_lines[0].component_key == expected_key
    assert stipend_lines[0].rate == Decimal(monthly)
    assert stipend_lines[0].months == Decimal(months)


def test_disability_allowance_is_additive_and_requires_valid_certificate():
    hosteller = _benefit_context("I", "hosteller", disability_allowance_claimed=True)
    hosteller["documents"]["disability_certificate"] = "valid"
    calculation = calculate_benefits(BENEFITS, hosteller)
    assert calculation.simulated_total == Decimal("12000") + Decimal("9600")

    day = _benefit_context("I", "day_scholar", disability_allowance_claimed=True)
    day["documents"]["disability_certificate"] = "valid"
    day_calc = calculate_benefits(BENEFITS, day)
    assert day_calc.simulated_total == Decimal("5500") + Decimal("7200")

    # Claimed without valid certificate -> allowance not applied.
    uncertified = _benefit_context("I", "hosteller", disability_allowance_claimed=True)
    uncertified["documents"]["disability_certificate"] = "missing"
    uncertified_calc = calculate_benefits(BENEFITS, uncertified)
    assert uncertified_calc.simulated_total == Decimal("12000")


def test_private_institution_fee_caps_are_reference_only():
    context = _benefit_context("I", "hosteller", privateInstitution=True, empanelled=True)
    context["form"]["private_fee_cap_category"] = "engineering"
    calculation = calculate_benefits(BENEFITS, context)
    # Fee ceilings never enter the simulated stipend total.
    assert calculation.simulated_total == Decimal("12000")
    cap_line = next(
        line for line in calculation.lines if line.component_key == "pmt_fee_cap_engineering"
    )
    assert cap_line.status == "applicable"
    assert cap_line.calc_kind == "fee_cap_reference"
    assert cap_line.rate == Decimal("250000")
    assert cap_line.included_in_total is False
    reference_lines = [line for line in calculation.lines if line.calc_kind == "fee_cap_reference"]
    assert {line.component_key for line in reference_lines} == {
        "pmt_fee_cap_engineering",
        "pmt_fee_cap_mbbs_ms_md",
        "pmt_fee_cap_other",
    }
    assert all(line.included_in_total is False for line in reference_lines)
    status_by_key = {line.component_key: line.status for line in reference_lines}
    assert status_by_key == {
        "pmt_fee_cap_engineering": "applicable",
        "pmt_fee_cap_mbbs_ms_md": "not_applicable",
        "pmt_fee_cap_other": "not_applicable",
    }

    # Private institution without fee-cap category: the condition cannot be determined.
    plain_private = _benefit_context("I", "hosteller", privateInstitution=True)
    plain_calc = calculate_benefits(BENEFITS, plain_private)
    assert plain_calc.simulated_total == Decimal("12000")
    assert all(
        line.status == "not_evaluated" and line.included_in_total is False
        for line in plain_calc.lines
        if line.calc_kind == "fee_cap_reference"
    )


def test_state_of_helper_is_available_for_document_states():
    case = BY_ID["PMIC04"]
    completeness = _completeness(case)
    assert state_of(completeness, "disability_certificate") == "NOT_REQUIRED"


def _income_state(application_type: str, guardian_status: str) -> str | None:
    docs = post_matric_legacy_documents(BY_ID["PME01"])
    docs["income_certificate"] = "missing"
    context = post_matric_legacy_context(BY_ID["PME01"], documents=docs)
    context["profile"]["guardian_status"] = guardian_status
    result = evaluate_document_completeness(DOCUMENTS, application_type, docs, context=context)
    return next((slot.state for slot in result.slots if slot.slot_key == "income_certificate"), None)


def test_income_certificate_is_asked_once_and_never_from_orphans():
    """Guideline section 3.3: Note 2 (once, at admission) and clause IV (orphans)."""

    assert _income_state("fresh", "both_parents") == "MISSING"
    assert _income_state("fresh", "orphan_supported_by_guardian") == "NOT_REQUIRED"
    assert _income_state("renewal", "both_parents") is None


@pytest.mark.parametrize("unconfirmed", [None, "good_conduct_status", "regular_attendance_confirmed"])
def test_renewal_needs_conduct_and_attendance(unconfirmed):
    form = {
        "previous_class_result": "pass",
        "promoted_to_next_class": True,
        "continuous_course_verified": True,
        "course_or_institution_changed": False,
        "course_discontinued": False,
        "remunerated_internship_active": False,
        "good_conduct_status": True,
        "regular_attendance_confirmed": True,
    }
    if unconfirmed:
        form[unconfirmed] = False
    # Recorded by officers, never asked of the student.
    application = {"false_statement_detected": False, "continuing_eligibility_verified": True}
    result = evaluate_rule_set("renewal", RULES, {"form": form, "application": application})
    assert result.overall == ("MANUAL_REVIEW_REQUIRED" if unconfirmed else "ELIGIBLE")
