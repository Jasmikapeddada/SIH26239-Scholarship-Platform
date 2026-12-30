"""NFST research test cases against the seeded configuration (ADR-023).

NFST research totals include the UGC-reference contingency amount. The seeded
configuration marks contingency as ``reference_only`` (ADR-021, OQ-06), so the benefit
engine's ``simulated_total`` is lower by that reference amount. Tests compare
``simulated_total + contingency reference`` to the research expectation and assert the
contingency line is displayed but excluded from the total.
"""

from __future__ import annotations

import copy
import json
from decimal import Decimal

import pytest
from research_adapter import (
    NFST_DIR,
    NFST_JRF_CONTINGENCY_REFERENCE,
    load_bundle,
    load_dataset,
    nfst_context,
    nfst_documents,
    nfst_rule_documents,
    outcome_of,
    slot_of,
    state_of,
)

from app.engines.benefits import calculate_benefits
from app.engines.documents.completeness import evaluate_document_completeness
from app.engines.rules import evaluate_rule_set

BUNDLE = load_bundle("nfst_2026_27")
RULES = BUNDLE["rules"]
DOCUMENTS = BUNDLE["document_requirements"]
BENEFITS = BUNDLE["benefit_components"]

ELIGIBLE_CASES = load_dataset(NFST_DIR, "eligible_student_cases.json")
INELIGIBLE_CASES = load_dataset(NFST_DIR, "ineligible_student_cases.json")
INCOMPLETE_CASES = load_dataset(NFST_DIR, "incomplete_application_cases.json")
BY_ID = {case["case_id"]: case for case in ELIGIBLE_CASES + INELIGIBLE_CASES + INCOMPLETE_CASES}


# The research states the M.Phil limit only in prose; the configuration makes it a rule.
MPHIL_TENURE_RULES = {"NF009M", "NFR004M"}


def _run_rules(case: dict):
    context = nfst_context(case, documents=nfst_rule_documents(case))
    return evaluate_rule_set("eligibility", RULES, context)


def _completeness(case: dict):
    raw_docs = nfst_documents(case)
    context = nfst_context(case, documents=raw_docs)
    return evaluate_document_completeness(DOCUMENTS, "fresh", raw_docs, context=context)


def test_research_rule_rows_are_preserved():
    for filename, rule_set in (
        ("eligibility_rules.json", "eligibility"),
        ("renewal_rules.json", "renewal"),
    ):
        payload = json.loads(
            (NFST_DIR / "03_Eligibility_and_Rules" / filename).read_text(encoding="utf-8")
        )
        research = [(row["rule_id"], row["severity"], row.get("failure_result")) for row in payload["rules"]]
        configured = [
            (row["rule_code"], row["severity"], row["failure_result"])
            for row in RULES
            if row["rule_set"] == rule_set and row["rule_code"] not in MPHIL_TENURE_RULES
        ]
        assert configured == research
    assert {row["rule_set"] for row in RULES} == {"eligibility", "renewal"}
    assert len(RULES) == 28


@pytest.mark.parametrize("case", ELIGIBLE_CASES, ids=lambda case: case["case_id"])
def test_eligible_cases(case):
    expected = case["expected_result"]
    result = _run_rules(case)
    assert result.overall == "ELIGIBLE", result.to_dict()
    assert expected["eligibility"] == "eligible"
    assert expected["manual_review_required"] is False
    assert all(item["outcome"] in {"PASS", "NOT_APPLICABLE"} for item in result.results)
    # NFST eligibility is not selection; the research case says selection is subject to merit.
    assert expected["selection"] == "subject_to_merit"
    assert outcome_of(result, "NF016") == "NOT_APPLICABLE"

    context = nfst_context(case, documents=nfst_rule_documents(case))
    calculation = calculate_benefits(BENEFITS, context)
    stream = case["student"]["stream"]
    contingency = NFST_JRF_CONTINGENCY_REFERENCE[stream]
    assert calculation.simulated_total + Decimal(contingency) == Decimal(
        expected["expected_first_year_benefit_excluding_hra_inr"]
    )
    # Contingency is displayed as a reference line but excluded from the simulated total.
    contingency_lines = [line for line in calculation.lines if line.component_key.startswith("nfst_contingency_")]
    matching = [
        line
        for line in contingency_lines
        if line.status == "applicable"
    ]
    assert len(matching) == 1
    assert matching[0].calc_kind == "reference_only"
    assert matching[0].included_in_total is False
    assert all(line.included_in_total is False for line in contingency_lines)
    hra = next(line for line in calculation.lines if line.component_key == "nfst_hra")
    assert hra.calc_kind == "percent_tier"
    assert hra.included_in_total is False

    completeness = _completeness(case)
    assert completeness.complete is True
    assert completeness.to_dict()["missing_slots"] == []
    assert expected["document_completeness"] == "complete"


def test_escort_reader_assistance_added_only_when_disability_claimed():
    with_disability = BY_ID["NF_ELG_005"]
    context = nfst_context(with_disability, documents=nfst_rule_documents(with_disability))
    calculation = calculate_benefits(BENEFITS, context)
    escort = next(line for line in calculation.lines if line.component_key == "nfst_escort_reader")
    assert escort.status == "applicable"
    assert escort.included_in_total is True
    assert calculation.simulated_total == Decimal("444000") + Decimal("24000")

    without = BY_ID["NF_ELG_001"]
    plain_context = nfst_context(without, documents=nfst_rule_documents(without))
    plain = calculate_benefits(BENEFITS, plain_context)
    plain_escort = next(line for line in plain.lines if line.component_key == "nfst_escort_reader")
    assert plain_escort.status == "not_applicable"
    assert plain.simulated_total == Decimal("444000")


@pytest.mark.parametrize(
    ("course", "years", "overall", "applied"),
    [
        ("PHD", 4, "ELIGIBLE", "NF009"),
        ("PHD", 5, "NOT_ELIGIBLE", "NF009"),
        ("MPHIL", 1, "ELIGIBLE", "NF009M"),
        ("MPHIL", 2, "NOT_ELIGIBLE", "NF009M"),
    ],
)
def test_fresh_tenure_depends_on_course(course, years, overall, applied):
    case = copy.deepcopy(BY_ID["NF_ELG_001"])
    context = nfst_context(case, documents=nfst_rule_documents(case))
    context["form"].update(course_level=course, years_since_admission=years)
    result = evaluate_rule_set("eligibility", RULES, context)
    assert result.overall == overall
    other = ({"NF009", "NF009M"} - {applied}).pop()
    assert outcome_of(result, applied) == ("PASS" if overall == "ELIGIBLE" else "FAIL")
    assert outcome_of(result, other) == "NOT_APPLICABLE"


@pytest.mark.parametrize(
    ("course", "years", "upgradation", "overall"),
    [
        ("PHD", 1, "not_applicable", "ELIGIBLE"),
        ("PHD", 2, "pending", "MANUAL_REVIEW_REQUIRED"),
        ("PHD", 2, "completed", "ELIGIBLE"),
        ("PHD", 5, "completed", "NOT_ELIGIBLE"),
        ("MPHIL", 1, "not_applicable", "ELIGIBLE"),
        ("MPHIL", 2, "not_applicable", "NOT_ELIGIBLE"),
    ],
)
def test_renewal_tenure_and_upgradation(course, years, upgradation, overall):
    context = {
        "form": {
            "award_record_exists": True,
            "full_time_continuing": True,
            "course_level": course,
            "years_completed": years,
            "srf_upgradation": upgradation,
            "receiving_other_fellowship": False,
            "thesis_submitted": False,
            "leave_days_in_year": 10,
            "claim_age_years": 0,
        },
        "documents": {"continuation_certificate": "verified", "progress_report": "submitted"},
    }
    assert evaluate_rule_set("renewal", RULES, context).overall == overall


def test_mphil_is_paid_the_single_guideline_rate():
    case = copy.deepcopy(BY_ID["NF_ELG_001"])
    for stage in ("JRF", "SRF"):
        context = nfst_context(case, documents=nfst_rule_documents(case))
        context["form"].update(course_level="MPHIL", award_stage=stage)
        assert calculate_benefits(BENEFITS, context).simulated_total == Decimal("444000")


def test_srf_stage_benefit_totals():
    base = copy.deepcopy(BY_ID["NF_ELG_005"])
    base["student"]["stream"] = "hss"
    base["student"]["award_stage"] = "SRF"
    context = nfst_context(base, documents=nfst_rule_documents(base))
    calculation = calculate_benefits(BENEFITS, context)
    assert calculation.simulated_total == Decimal("504000") + Decimal("24000")
    # Research example: SRF HSS with disability excluding HRA = 548500 (incl. 20500 contingency).
    assert calculation.simulated_total + Decimal("20500") == Decimal("548500")

    # Research example: SRF SCI (no disability) excluding HRA = 529000 (incl. 25000 contingency).
    base_sci = copy.deepcopy(BY_ID["NF_ELG_004"])
    base_sci["student"]["award_stage"] = "SRF"
    context_sci = nfst_context(base_sci, documents=nfst_rule_documents(base_sci))
    science = calculate_benefits(BENEFITS, context_sci)
    assert science.simulated_total == Decimal("504000")
    assert science.simulated_total + Decimal("25000") == Decimal("529000")


def test_age_is_computed_on_first_august_of_academic_year():
    eligible = _run_rules(BY_ID["NF_ELG_003"])
    assert outcome_of(eligible, "NF005") == "PASS"
    ineligible = _run_rules(BY_ID["NF_INELG_004"])
    assert outcome_of(ineligible, "NF005") == "MANUAL_REVIEW"
    assert ineligible.overall == "MANUAL_REVIEW_REQUIRED"
    # Research case says "older than 36 on 1 August 2026"; legacy expected ineligible.
    assert BY_ID["NF_INELG_004"]["expected_result"]["eligibility"] == "ineligible"


def test_income_fact_is_not_evaluated_even_when_supplied():
    case = copy.deepcopy(BY_ID["NF_ELG_001"])
    context = nfst_context(case, documents=nfst_rule_documents(case))
    context["profile"]["annual_income"] = 999999
    result = evaluate_rule_set("eligibility", RULES, context)
    assert outcome_of(result, "NF016") == "NOT_APPLICABLE"
    assert result.overall == "ELIGIBLE"


def test_missing_notified_list_lookup_stays_missing_information():
    case = BY_ID["NF_ELG_001"]
    context = nfst_context(case, documents=nfst_rule_documents(case))
    context["profile"].pop("tribe_listed_for_domicile")
    result = evaluate_rule_set("eligibility", RULES, context)
    assert outcome_of(result, "NF002") == "MISSING_INFORMATION"
    assert result.overall == "INCOMPLETE_INFORMATION"


def test_disability_percentage_rule_is_conditional():
    case = copy.deepcopy(BY_ID["NF_ELG_001"])
    case["student"]["disability_percentage"] = 40
    passed = _run_rules(case)
    assert outcome_of(passed, "NF015") == "PASS"
    case["student"]["disability_percentage"] = 39
    failed = _run_rules(case)
    assert outcome_of(failed, "NF015") == "MANUAL_REVIEW"
    assert failed.overall == "MANUAL_REVIEW_REQUIRED"
    plain = _run_rules(BY_ID["NF_ELG_001"])
    assert outcome_of(plain, "NF015") == "NOT_APPLICABLE"


# case_id -> (canonical overall, expected per-rule outcomes, legacy expectation note)
INELIGIBLE_EXPECTATIONS: dict[str, tuple[str, dict[str, str], str]] = {
    "NF_INELG_001": (
        "MANUAL_REVIEW_REQUIRED",
        {"NF001": "MANUAL_REVIEW"},
        "Legacy: ineligible / NF001. Research NF001 failure_result is manual_review.",
    ),
    "NF_INELG_002": (
        "NOT_ELIGIBLE",
        {"NF004": "FAIL"},
        "State SET is not a listed qualifying examination; canonical FAIL via NF004.",
    ),
    "NF_INELG_003": (
        "INCOMPLETE_INFORMATION",
        {"NF004": "MISSING_INFORMATION"},
        "Legacy: ineligible / NF004 for a null qualifying test. Engine treats null as missing "
        "information rather than an automatic fail (must not auto-reject on absent data).",
    ),
    "NF_INELG_004": (
        "MANUAL_REVIEW_REQUIRED",
        {"NF005": "MANUAL_REVIEW"},
        "Legacy: ineligible / NF005 (older than 36). Research NF005 failure_result is manual_review.",
    ),
    "NF_INELG_005": (
        "NOT_ELIGIBLE",
        {"NF006": "FAIL"},
        "Course M.Sc is not covered; canonical FAIL via NF006.",
    ),
    "NF_INELG_006": (
        "NOT_ELIGIBLE",
        {"NF007": "FAIL"},
        "Part-time study; canonical FAIL via NF007.",
    ),
    "NF_INELG_007": (
        "NOT_ELIGIBLE",
        {"NF009": "FAIL"},
        "Admission 2021-03-31 leaves no tenure by 1 April 2026; canonical FAIL via NF009.",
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
    assert case["expected_result"]["eligibility"] == "ineligible"


def test_every_ineligible_case_has_an_explicit_expectation():
    assert {case["case_id"] for case in INELIGIBLE_CASES} == set(INELIGIBLE_EXPECTATIONS)


INCOMPLETE_EXPECTATIONS: dict[str, dict[str, object]] = {
    "NF_INC_001": {"complete": False, "missing": ["st_certificate"]},
    "NF_INC_002": {"complete": False, "missing": ["pg_marksheet"]},
    "NF_INC_003": {"complete": False, "missing": ["admission_certificate"]},
    "NF_INC_004": {"complete": False, "missing": ["test_certificate"]},
    # Engine design: unreadable is flagged for attention but does not block.
    "NF_INC_005": {"complete": True, "state": ("dob_proof", "UNREADABLE")},
    # Research case expects disability_certificate to be required although the case carries
    # no disability-claim field. With no claim the conditional slot is NOT_REQUIRED and
    # completeness stays true (never blocks a student who has not claimed the benefit).
    "NF_INC_006": {"complete": True, "state": ("disability_certificate", "NOT_REQUIRED")},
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
            assert slot.state == "MISSING"
    if "state" in expected:
        slot_key, slot_state = expected["state"]
        slot = slot_of(completeness, slot_key)
        assert slot.state == slot_state
        assert slot.blocking is False
        if slot_state == "UNREADABLE":
            assert slot.needs_attention is True
        if slot_state == "NOT_REQUIRED":
            assert slot.requirement_type == "conditional"


def test_every_incomplete_case_has_an_explicit_expectation():
    assert {case["case_id"] for case in INCOMPLETE_CASES} == set(INCOMPLETE_EXPECTATIONS)


def test_claimed_disability_without_certificate_blocks_conditional_slot():
    case = copy.deepcopy(BY_ID["NF_ELG_001"])
    case["student"]["disability_percentage"] = 50
    completeness = _completeness(case)
    assert completeness.complete is False
    assert completeness.to_dict()["missing_slots"] == ["disability_certificate"]
    slot = slot_of(completeness, "disability_certificate")
    assert slot.requirement_type == "conditional"
    assert slot.state == "MISSING"
    assert slot.blocking is True

    context = nfst_context(case, documents=nfst_documents(case))
    calculation = calculate_benefits(BENEFITS, context)
    escort = next(line for line in calculation.lines if line.component_key == "nfst_escort_reader")
    assert escort.included_in_total is False
    assert calculation.simulated_total == Decimal("444000")


def test_baseline_nsp_otr_document_is_satisfied_in_research_cases():
    case = BY_ID["NF_ELG_001"]
    raw_docs = nfst_documents(case)
    assert raw_docs["nsp_otr"] == "available"
    completeness = _completeness(case)
    assert state_of(completeness, "nsp_otr") == "SATISFIED"
