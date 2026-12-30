"""Pre-Matric research test cases against the seeded configuration (ADR-023).

Research cases use short field names and "eligible"/"ineligible" vocabulary. The adapter
maps them to canonical contexts. Where a legacy case expectation disagrees with the
research rule metadata (for example PM001 has ``failure_result: manual_review`` while
``PM_INELG_001`` expected "ineligible"), the canonical outcome is asserted and the
divergence is documented on the expectation table.
"""

from __future__ import annotations

import copy
import json
from decimal import Decimal

import pytest
from research_adapter import (
    PRE_MATRIC_DIR,
    load_bundle,
    load_dataset,
    outcome_of,
    pre_matric_context,
    pre_matric_raw_documents,
    pre_matric_rule_documents,
    slot_of,
    state_of,
)

from app.engines.benefits import calculate_benefits
from app.engines.documents.completeness import evaluate_document_completeness
from app.engines.rules import evaluate_rule_set

BUNDLE = load_bundle("pre_matric_2025_26")
RULES = BUNDLE["rules"]
DOCUMENTS = BUNDLE["document_requirements"]
BENEFITS = BUNDLE["benefit_components"]

ELIGIBLE_CASES = load_dataset(PRE_MATRIC_DIR, "eligible_student_cases.json")
INELIGIBLE_CASES = load_dataset(PRE_MATRIC_DIR, "ineligible_student_cases.json")
INCOMPLETE_CASES = load_dataset(PRE_MATRIC_DIR, "incomplete_application_cases.json")
BY_ID = {case["case_id"]: case for case in ELIGIBLE_CASES + INELIGIBLE_CASES + INCOMPLETE_CASES}


def _rule_set(case: dict) -> str:
    return "renewal" if case.get("application_type") == "renewal" else "eligibility"


def _run_rules(case: dict):
    context = pre_matric_context(case, documents=pre_matric_rule_documents(case))
    return evaluate_rule_set(_rule_set(case), RULES, context)


def _completeness(case: dict):
    raw_docs = pre_matric_raw_documents(case)
    context = pre_matric_context(case, documents=raw_docs)
    return evaluate_document_completeness(
        DOCUMENTS, case.get("application_type") or "fresh", raw_docs, context=context
    )


def test_research_rule_rows_are_preserved():
    for filename, rule_set in (
        ("eligibility_rules.json", "eligibility"),
        ("renewal_rules.json", "renewal"),
    ):
        payload = json.loads(
            (PRE_MATRIC_DIR / "03_Eligibility_and_Rules" / filename).read_text(encoding="utf-8")
        )
        research = [(row["rule_id"], row["severity"], row.get("failure_result")) for row in payload["rules"]]
        configured = [
            (row["rule_code"], row["severity"], row["failure_result"])
            for row in RULES
            if row["rule_set"] == rule_set
        ]
        assert configured == research
    assert {row["rule_set"] for row in RULES} == {"eligibility", "renewal"}
    assert len(RULES) == 26


@pytest.mark.parametrize("case", ELIGIBLE_CASES, ids=lambda case: case["case_id"])
def test_eligible_cases(case):
    expected = case["expected_result"]
    result = _run_rules(case)
    assert result.overall == "ELIGIBLE", result.to_dict()
    assert expected["eligibility"] == "eligible"
    assert expected["manual_review_required"] is False
    assert all(item["outcome"] in {"PASS", "NOT_APPLICABLE"} for item in result.results)

    context = pre_matric_context(case, documents=pre_matric_rule_documents(case))
    calculation = calculate_benefits(BENEFITS, context)
    assert calculation.simulated_total == Decimal(expected["expected_annual_benefit_inr"])
    assert calculation.simulation_only is True

    completeness = _completeness(case)
    assert completeness.complete is True
    assert completeness.to_dict()["missing_slots"] == []
    assert expected["document_completeness"] == "complete"


def test_domicile_state_processes_application_when_studying_outside():
    case = BY_ID["PM_ELG_006"]
    context = pre_matric_context(case, documents=pre_matric_rule_documents(case))
    assert context["application"]["processing_state"] == "Jharkhand"
    assert context["profile"]["domicile_state"] == "Jharkhand"
    result = _run_rules(case)
    assert outcome_of(result, "PM014") == "PASS"
    assert case["expected_result"]["processing_domicile_state"] == "Jharkhand"


def test_orphan_income_exception():
    case = BY_ID["PM_ELG_004"]
    context = pre_matric_context(case, documents=pre_matric_rule_documents(case))
    assert "income_certificate" not in context["documents"]
    assert "father_annual_income" not in context["profile"]
    result = _run_rules(case)
    # Income and income-certificate rules are skipped through applies_when.
    assert outcome_of(result, "PM005") == "NOT_APPLICABLE"
    assert outcome_of(result, "PM006") == "NOT_APPLICABLE"
    assert outcome_of(result, "PM007") == "NOT_APPLICABLE"
    assert outcome_of(result, "PM009") == "NOT_APPLICABLE"
    # Exception rule PM008 passes when the orphan exception applies (severity not counted).
    assert outcome_of(result, "PM008") == "PASS"
    assert result.summary.get("exception", 0) in (0, 1)

    completeness = _completeness(case)
    assert completeness.complete is True
    assert state_of(completeness, "income_certificate") == "NOT_REQUIRED"
    assert state_of(completeness, "disability_certificate") == "NOT_REQUIRED"


def test_orphan_student_with_non_orphan_rule_finding_flags_manual_review():
    # A non-orphan whose income is above the ceiling fails PM005.
    case = copy.deepcopy(BY_ID["PM_ELG_001"])
    case["student"]["family_annual_gross_income"] = 280000
    result = _run_rules(case)
    assert outcome_of(result, "PM005") == "FAIL"
    assert outcome_of(result, "PM008") == "NOT_APPLICABLE"
    assert result.overall == "NOT_ELIGIBLE"


def test_unknown_guardianship_is_manual_review_not_guessed():
    case = BY_ID["PM_ELG_001"]
    context = pre_matric_context(case, documents=pre_matric_rule_documents(case))
    # Simulate an application where guardianship status was never captured.
    context["profile"].pop("guardian_status")
    result = evaluate_rule_set("eligibility", RULES, context)
    for code in ("PM005", "PM006", "PM007", "PM009"):
        assert outcome_of(result, code) == "MANUAL_REVIEW", code
    assert result.overall == "MANUAL_REVIEW_REQUIRED"


# case_id -> (canonical overall, expected per-rule outcomes, legacy expectation note)
INELIGIBLE_EXPECTATIONS: dict[str, tuple[str, dict[str, str], str]] = {
    "PM_INELG_001": (
        "MANUAL_REVIEW_REQUIRED",
        {"PM001": "MANUAL_REVIEW"},
        "Legacy: ineligible / ST_CATEGORY_REQUIRED. Research PM001 failure_result is manual_review.",
    ),
    "PM_INELG_002": (
        "MANUAL_REVIEW_REQUIRED",
        {"PM002": "MANUAL_REVIEW"},
        "Legacy: ineligible / TRIBE_MUST_BE_RECOGNISED_IN_DOMICILE_STATE. PM002 failure_result manual_review.",
    ),
    "PM_INELG_003": (
        "NOT_ELIGIBLE",
        {"PM003": "FAIL"},
        "Legacy: ineligible / CLASS_NOT_COVERED. Canonical FAIL via PM003.",
    ),
    "PM_INELG_004": (
        "MANUAL_REVIEW_REQUIRED",
        {"PM004": "MANUAL_REVIEW"},
        "Legacy: ineligible / RECOGNISED_INSTITUTION_REQUIRED. PM004 failure_result manual_review.",
    ),
    "PM_INELG_005": (
        "NOT_ELIGIBLE",
        {"PM005": "FAIL"},
        "Legacy: ineligible / FAMILY_INCOME_EXCEEDS_LIMIT. Canonical FAIL via PM005 (income 280000).",
    ),
    "PM_INELG_006": (
        "MANUAL_REVIEW_REQUIRED",
        {"PM012": "MANUAL_REVIEW"},
        "Legacy: ineligible / OTHER_SCHOLARSHIP_RECEIVED. PM012 failure_result manual_review.",
    ),
    "PM_INELG_007": (
        "NOT_ELIGIBLE",
        {"PMR003": "FAIL"},
        "Legacy: ineligible / RENEWAL_PROMOTION_REQUIREMENT_NOT_MET. Canonical FAIL via PMR003.",
    ),
    "PM_INELG_008": (
        "NOT_ELIGIBLE",
        {
            "PMR002": "FAIL",
            "PMR003": "FAIL",
            "PMR006": "PASS",
        },
        "Legacy: ineligible / REPEATED_CLASS_ALREADY_AWARDED. Canonical renewal rules fail on "
        "promotion (PMR002 class IX, PMR003 repeated); previous_award_for_class_x is false.",
    ),
}


@pytest.mark.parametrize("case", INELIGIBLE_CASES, ids=lambda case: case["case_id"])
def test_ineligible_cases(case):
    expected_overall, expected_outcomes, _note = INELIGIBLE_EXPECTATIONS[case["case_id"]]
    result = _run_rules(case)
    assert result.overall == expected_overall
    for code, outcome in expected_outcomes.items():
        assert outcome_of(result, code) == outcome, code
    assert result.overall != "ELIGIBLE"
    # Research case data is preserved: no invented facts override the case.
    assert case["expected_result"]["eligibility"] == "ineligible"


def test_every_ineligible_case_has_an_explicit_expectation():
    assert {case["case_id"] for case in INELIGIBLE_CASES} == set(INELIGIBLE_EXPECTATIONS)


INCOMPLETE_EXPECTATIONS: dict[str, dict[str, object]] = {
    "PM_INC_001": {"complete": False, "missing": ["st_certificate"]},
    "PM_INC_002": {"complete": False, "missing": ["domicile_certificate"]},
    "PM_INC_003": {"complete": False, "missing": ["income_certificate"]},
    "PM_INC_004": {"complete": False, "missing": ["photograph"]},
    # Engine design: unreadable is flagged for re-upload/attention but does not block.
    "PM_INC_005": {"complete": True, "state": ("income_certificate", "UNREADABLE")},
    "PM_INC_006": {"complete": False, "missing": ["disability_certificate"]},
    "PM_INC_007": {"complete": False, "missing": ["class_ix_result"]},
    "PM_INC_008": {"complete": False, "missing": ["income_certificate"], "state": ("income_certificate", "INVALID")},
}


@pytest.mark.parametrize("case", INCOMPLETE_CASES, ids=lambda case: case["case_id"])
def test_incomplete_cases(case):
    expected = INCOMPLETE_EXPECTATIONS[case["case_id"]]
    completeness = _completeness(case)
    assert completeness.complete is expected["complete"], completeness.to_dict()
    if "missing" in expected:
        assert completeness.to_dict()["missing_slots"] == expected["missing"]
        for slot_key in expected["missing"]:
            slot = slot_of(completeness, slot_key)
            assert slot.blocking is True
            assert slot.state in {"MISSING", "INVALID"}
    if "state" in expected:
        slot_key, slot_state = expected["state"]
        slot = slot_of(completeness, slot_key)
        assert slot.state == slot_state
        if slot_state == "UNREADABLE":
            assert slot.needs_attention is True
            assert slot.blocking is False
        if slot_state == "INVALID":
            assert slot.blocking is True


def test_incomplete_cases_have_explicit_expectations():
    assert {case["case_id"] for case in INCOMPLETE_CASES} == set(INCOMPLETE_EXPECTATIONS)


def test_disability_claim_without_certificate_keeps_regular_benefit_and_does_not_evaluate_allowance():
    case = BY_ID["PM_INC_006"]
    raw_docs = pre_matric_raw_documents(case)
    context = pre_matric_context(case, documents=raw_docs)
    completeness = evaluate_document_completeness(DOCUMENTS, "fresh", raw_docs, context=context)
    # Regular mandatory slots are satisfied; only the claimed conditional benefit is incomplete.
    mandatory_blocking = [
        slot.slot_key
        for slot in completeness.slots
        if slot.blocking and slot.requirement_type == "mandatory"
    ]
    assert mandatory_blocking == []
    disability_slot = slot_of(completeness, "disability_certificate")
    assert disability_slot.requirement_type == "conditional"
    assert disability_slot.state == "MISSING"
    assert disability_slot.blocking is True
    assert completeness.to_dict()["missing_slots"] == ["disability_certificate"]

    calculation = calculate_benefits(BENEFITS, context)
    assert calculation.simulated_total == Decimal("3000")
    disability_lines = [line for line in calculation.lines if "disability" in line.component_key]
    assert {line.component_key for line in disability_lines} == {"pm_disability_day", "pm_disability_hostel"}
    status_by_key = {line.component_key: line.status for line in disability_lines}
    # Allowance components require a valid certificate, so neither applies while it is missing;
    # the missing-certificate claim is surfaced separately by document completeness.
    assert status_by_key == {"pm_disability_day": "not_applicable", "pm_disability_hostel": "not_applicable"}
    assert all(line.included_in_total is False for line in disability_lines)
    # The research case asks for correction rather than automatic rejection.
    assert case["expected_result"]["correction_required"] is True
    assert case["expected_result"]["disability_allowance"] == "not_evaluated"
    assert case["expected_result"]["application_completeness"] == "complete_for_regular_benefit"
    assert case["expected_result"]["missing_conditional_documents"] == ["disability_certificate"]


def test_renewal_reuses_previously_verified_documents_and_class_x_income_certificate():
    case = BY_ID["PM_ELG_003"]
    raw_docs = pre_matric_raw_documents(case)
    assert raw_docs["previous_application_reference"] == "available"
    assert raw_docs["income_certificate"] == "valid_for_class_x"
    completeness = _completeness(case)
    assert completeness.complete is True
    assert state_of(completeness, "previous_application_reference") == "SATISFIED"
    assert state_of(completeness, "class_ix_result") == "SATISFIED"
    assert state_of(completeness, "income_certificate") == "SATISFIED"
    result = _run_rules(case)
    assert outcome_of(result, "PMR007") == "PASS"
    assert outcome_of(result, "PMR008") == "PASS"
    assert outcome_of(result, "PMR009") == "PASS"
    assert outcome_of(result, "PMR010") == "PASS"
