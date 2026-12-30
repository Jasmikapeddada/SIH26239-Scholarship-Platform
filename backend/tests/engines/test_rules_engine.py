"""Unit tests for the deterministic rules engine (docs/design/04-rules-engine-design.md)."""

from __future__ import annotations

import copy

import pytest

from app.engines.rules import (
    ConfigError,
    evaluate_condition,
    evaluate_rule_set,
    validate_condition,
    validate_fact_path,
)
from app.engines.rules.facts import FactResolver


def rule(**overrides):
    base = {
        "rule_set": "eligibility",
        "rule_code": "R001",
        "sequence": 1,
        "name": "Test rule",
        "description": None,
        "field_key": "profile.category",
        "operator": "equals",
        "expected_value": "ST",
        "severity": "mandatory",
        "failure_result": "fail",
        "applies_when": None,
        "pass_message": None,
        "fail_message": None,
        "missing_message": None,
        "source_reference": "test",
        "notes": None,
        "is_active": True,
    }
    base.update(overrides)
    return base


def test_equals_string_is_case_insensitive():
    result = evaluate_rule_set("eligibility", [rule()], {"profile": {"category": " st "}})
    assert result.results[0]["outcome"] == "PASS"
    assert result.overall == "ELIGIBLE"


def test_missing_fact_yields_missing_information():
    result = evaluate_rule_set("eligibility", [rule()], {})
    assert result.results[0]["outcome"] == "MISSING_INFORMATION"
    assert result.overall == "INCOMPLETE_INFORMATION"


def test_informational_rule_missing_is_not_applicable_and_non_blocking():
    rules = [rule(rule_code="INFO", severity="informational", field_key="form.note")]
    result = evaluate_rule_set("eligibility", rules, {})
    assert result.results[0]["outcome"] == "NOT_APPLICABLE"
    assert result.overall == "ELIGIBLE"


def test_type_mismatch_yields_manual_review():
    rules = [rule(field_key="profile.annual_income", operator="less_than_or_equal", expected_value=250000)]
    result = evaluate_rule_set("eligibility", rules, {"profile": {"annual_income": "not-a-number"}})
    assert result.results[0]["outcome"] == "MANUAL_REVIEW"
    assert result.results[0].get("type_mismatch") is True
    assert result.overall == "MANUAL_REVIEW_REQUIRED"


def test_unknown_applies_when_fact_yields_manual_review():
    rules = [
        rule(
            applies_when={"fact": "form.disability_claimed", "equals": True},
            failure_result="manual_review",
        )
    ]
    result = evaluate_rule_set("eligibility", rules, {"profile": {"category": "ST"}})
    assert result.results[0]["outcome"] == "MANUAL_REVIEW"
    assert result.results[0].get("applicability_unknown") is True
    assert result.overall == "MANUAL_REVIEW_REQUIRED"


def test_applies_when_false_yields_not_applicable():
    rules = [rule(applies_when={"fact": "form.claim", "equals": True})]
    result = evaluate_rule_set("eligibility", rules, {"form": {"claim": False}})
    assert result.results[0]["outcome"] == "NOT_APPLICABLE"
    assert result.overall == "ELIGIBLE"


def test_unknown_operator_is_configuration_error_not_silent_pass():
    result = evaluate_rule_set("eligibility", [rule(operator="mystery")], {"profile": {"category": "ST"}})
    assert result.results[0]["outcome"] == "MISSING_INFORMATION"
    assert result.results[0].get("config_error") is True


def test_precedence_fail_beats_manual_review_and_missing():
    rules = [
        rule(rule_code="A", failure_result="fail", expected_value="X"),
        rule(
            rule_code="B",
            field_key="profile.other",
            operator="equals",
            expected_value=1,
            failure_result="manual_review",
        ),
        rule(rule_code="C", field_key="profile.unknown", operator="equals", expected_value=1),
    ]
    result = evaluate_rule_set("eligibility", rules, {"profile": {"category": "ST", "other": 2}})
    assert result.overall == "NOT_ELIGIBLE"
    assert result.summary["FAIL"] == 1
    assert result.summary["MANUAL_REVIEW"] == 1
    assert result.summary["MISSING_INFORMATION"] == 1


def test_manual_review_beats_missing():
    rules = [
        rule(
            rule_code="B",
            field_key="profile.other",
            operator="equals",
            expected_value=1,
            failure_result="manual_review",
        ),
        rule(rule_code="C", field_key="profile.unknown", operator="equals", expected_value=1),
    ]
    result = evaluate_rule_set("eligibility", rules, {"profile": {"other": 2}})
    assert result.overall == "MANUAL_REVIEW_REQUIRED"


def test_exception_severity_does_not_fail_but_reports_outcome():
    rules = [
        rule(
            rule_code="EX",
            field_key="derived.is_orphan_under_guardian",
            operator="equals",
            expected_value=True,
            severity="exception",
            failure_result="not_applicable",
        )
    ]
    result = evaluate_rule_set("eligibility", rules, {"profile": {"guardian_status": "both_parents"}})
    assert result.results[0]["outcome"] == "NOT_APPLICABLE"
    assert result.overall == "ELIGIBLE"


def test_orphan_derived_fact_and_income_total():
    context = {
        "profile": {
            "guardian_status": "orphan_supported_by_guardian",
            "father_annual_income": None,
            "mother_annual_income": None,
        }
    }
    resolver = FactResolver(context)
    assert resolver.resolve("derived.is_orphan_under_guardian") is True
    from app.engines.rules.facts import is_missing

    assert is_missing(resolver.resolve("derived.family_income_total"))

    both = {
        "profile": {
            "guardian_status": "both_parents",
            "father_annual_income": 150000,
            "mother_annual_income": 80000,
        }
    }
    assert FactResolver(both).resolve("derived.family_income_total") == 230000


def test_one_parent_alive_income_requires_exactly_one_value():
    resolver = FactResolver(
        {
            "profile": {
                "guardian_status": "one_parent_alive",
                "father_annual_income": 100000,
                "mother_annual_income": None,
            }
        }
    )
    assert resolver.resolve("derived.family_income_total") == 100000
    ambiguous = FactResolver(
        {
            "profile": {
                "guardian_status": "one_parent_alive",
                "father_annual_income": 100000,
                "mother_annual_income": 90000,
            }
        }
    )
    from app.engines.rules.facts import is_missing

    assert is_missing(ambiguous.resolve("derived.family_income_total"))


def test_student_age_on_1_august():
    context = {"profile": {"dob": "1990-08-01"}, "application": {"academic_year": "2026-27"}}
    assert FactResolver(context).resolve("derived.student_age_on_1_august") == 36
    context["profile"]["dob"] = "1990-08-02"
    assert FactResolver(context).resolve("derived.student_age_on_1_august") == 35


def test_future_dob_age_is_missing():
    context = {"profile": {"dob": "2030-01-01"}, "application": {"academic_year": "2026-27"}}
    assert FactResolver(context).resolve("derived.student_age_on_1_august") is not None
    from app.engines.rules.facts import is_missing

    assert is_missing(FactResolver(context).resolve("derived.student_age_on_1_august"))


def test_conflict_injects_system_conflict_and_forces_manual_review():
    rules = [rule(field_key="profile.category", operator="equals", expected_value="ST")]
    context = {
        "profile": {"category": "ST"},
        "conflicts": [
            {"field_key": "profile.category", "declared": "ST", "extracted": "OBC", "source_document": "st_certificate"}
        ],
    }
    result = evaluate_rule_set("eligibility", rules, context)
    assert result.overall == "MANUAL_REVIEW_REQUIRED"
    synthetic = [item for item in result.results if item["rule_code"] == "SYSTEM_CONFLICT"]
    assert synthetic and synthetic[0]["synthetic"] is True
    assert result.conflicts[0]["source_document"] == "st_certificate"


def test_conflict_on_derived_dependency_affects_rule():
    rules = [
        rule(
            rule_code="INC",
            field_key="derived.family_income_total",
            operator="less_than_or_equal",
            expected_value=250000,
        )
    ]
    context = {
        "profile": {
            "guardian_status": "both_parents",
            "father_annual_income": 100000,
            "mother_annual_income": 100000,
        },
        "conflicts": [
            {
                "field_key": "profile.father_annual_income",
                "declared": 100000,
                "extracted": 180000,
                "source_document": "income_certificate",
            }
        ],
    }
    result = evaluate_rule_set("eligibility", rules, context)
    assert result.overall == "MANUAL_REVIEW_REQUIRED"
    assert any(item["rule_code"] == "SYSTEM_CONFLICT" for item in result.results)


def test_operators_sum_of_verified_not_evaluated():
    rules = [
        rule(
            rule_code="SUM",
            field_key="derived.family_income_total",
            operator="equals_sum_of",
            expected_value=["profile.father_annual_income", "profile.mother_annual_income"],
            failure_result="manual_review",
        ),
        rule(
            rule_code="DOC",
            field_key="documents.income_certificate",
            operator="valid_for_class_IX_and_X",
            expected_value=True,
            failure_result="manual_review",
        ),
        rule(
            rule_code="NF016",
            field_key="profile.income",
            operator="not_evaluated",
            expected_value=None,
            severity="conditional",
            failure_result="not_applicable",
        ),
    ]
    context = {
        "profile": {
            "guardian_status": "both_parents",
            "father_annual_income": 100000,
            "mother_annual_income": 50000,
        },
        "documents": {"income_certificate": "valid_for_class_ix_and_x"},
    }
    result = evaluate_rule_set("eligibility", rules, context)
    by_code = {item["rule_code"]: item for item in result.results}
    assert by_code["SUM"]["outcome"] == "PASS"
    assert by_code["DOC"]["outcome"] == "PASS"
    assert by_code["NF016"]["outcome"] == "NOT_APPLICABLE"
    assert result.overall == "ELIGIBLE"


def test_rules_hash_is_stable_and_changes_with_content():
    rules = [rule(rule_code="A"), rule(rule_code="B", expected_value="OTHER")]
    first = evaluate_rule_set("eligibility", rules, {"profile": {"category": "ST"}})
    second = evaluate_rule_set("eligibility", list(reversed(copy.deepcopy(rules))), {"profile": {"category": "ST"}})
    assert first.rules_hash == second.rules_hash
    assert first.rules_hash.startswith("sha256:")

    changed = copy.deepcopy(rules)
    changed[0]["expected_value"] = "CHANGED"
    third = evaluate_rule_set("eligibility", changed, {"profile": {"category": "ST"}})
    assert third.rules_hash != first.rules_hash


def test_condition_validation_and_three_valued_logic():
    validate_fact_path("profile.category")
    validate_condition({"all": [{"fact": "form.a", "equals": True}, {"not": {"fact": "form.b", "is_present": True}}]})
    with pytest.raises(ConfigError):
        validate_condition({"fact": "profile.category"})
    with pytest.raises(ConfigError):
        validate_condition({"fact": "profile.category", "mystery": 1})
    with pytest.raises(ConfigError):
        validate_condition({"all": []})
    with pytest.raises(ConfigError):
        validate_fact_path("category")
    with pytest.raises(ConfigError):
        validate_fact_path("weird.category")

    resolver = FactResolver({"form": {"a": True}})
    all_expr = {"all": [{"fact": "form.a", "equals": True}, {"fact": "form.b", "equals": True}]}
    any_expr = {"any": [{"fact": "form.a", "equals": True}, {"fact": "form.b", "equals": True}]}
    assert evaluate_condition(all_expr, resolver) is None
    assert evaluate_condition(any_expr, resolver) is True


def test_no_rules_overall_eligible_with_empty_summary():
    result = evaluate_rule_set("eligibility", [], {})
    assert result.overall == "ELIGIBLE"
    assert result.results == []
    assert result.rules_hash.startswith("sha256:")


@pytest.mark.parametrize(
    ("profile", "outcome"),
    [
        ({"father_annual_income": 240000}, "MISSING_INFORMATION"),
        ({"mother_annual_income": 10000}, "MISSING_INFORMATION"),
        ({"father_annual_income": 240000, "mother_annual_income": 0}, "PASS"),
        ({"father_annual_income": 200000, "mother_annual_income": 60000}, "FAIL"),
    ],
)
def test_family_income_needs_both_parents(profile, outcome):
    income_rule = rule(
        field_key="derived.family_income_total", operator="less_than_or_equal", expected_value=250000
    )
    context = {"profile": {"guardian_status": "both_parents", **profile}}
    assert evaluate_rule_set("eligibility", [income_rule], context).results[0]["outcome"] == outcome
