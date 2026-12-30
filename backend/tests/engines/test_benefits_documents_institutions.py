"""Unit tests for benefits, document completeness and institution eligibility engines."""

from __future__ import annotations

from decimal import Decimal

from app.engines.benefits import calculate_benefits
from app.engines.documents.completeness import evaluate_document_completeness
from app.engines.institutions.eligibility import evaluate_institution_eligibility


def comp(**overrides):
    base = {
        "component_key": "c1",
        "label": "Component",
        "calc_kind": "per_month_fixed",
        "applies_to": None,
        "rate": Decimal("525"),
        "months": Decimal("10"),
        "params": None,
        "is_additive": True,
        "reference_note": None,
        "source_reference": "test",
        "sequence": 1,
        "is_active": True,
    }
    base.update(overrides)
    return base


def test_per_month_and_per_year_are_added():
    components = [
        comp(component_key="maint", rate=Decimal("525"), months=Decimal("10")),
        comp(component_key="books", calc_kind="per_year_fixed", rate=Decimal("1000"), months=None, sequence=2),
    ]
    calc = calculate_benefits(components, {})
    assert calc.simulated_total == Decimal("6250")
    assert all(line.included_in_total for line in calc.lines)
    assert calc.simulation_only is True


def test_reference_only_and_percent_tier_excluded_from_total():
    components = [
        comp(component_key="maint", rate=Decimal("37000"), months=Decimal("12")),
        comp(
            component_key="contingency",
            calc_kind="reference_only",
            rate=None,
            months=None,
            reference_note="As per UGC rates",
            sequence=2,
        ),
        comp(
            component_key="hra",
            calc_kind="percent_tier",
            rate=None,
            months=None,
            params={"tiers": [{"category": "X", "percent": 30}]},
            reference_note="HRA per city category",
            sequence=3,
        ),
        comp(
            component_key="fee_cap",
            calc_kind="fee_cap_reference",
            rate=Decimal("250000"),
            months=None,
            is_additive=False,
            sequence=4,
        ),
    ]
    calc = calculate_benefits(components, {})
    assert calc.simulated_total == Decimal("444000")
    by_key = {line.component_key: line for line in calc.lines}
    assert by_key["contingency"].included_in_total is False
    assert by_key["contingency"].amount is None
    assert by_key["hra"].included_in_total is False
    assert by_key["fee_cap"].included_in_total is False
    assert by_key["fee_cap"].rate == Decimal("250000")


def test_conditional_benefit_applicable_false_not_evaluated():
    disability = comp(
        component_key="disability",
        rate=Decimal("600"),
        months=Decimal("12"),
        applies_to={"fact": "form.disability_allowance_claimed", "equals": True},
    )
    base = comp(component_key="base", rate=Decimal("225"), months=Decimal("10"))
    context = {"form": {"disability_allowance_claimed": True}}
    calc = calculate_benefits([base, disability], context)
    assert calc.simulated_total == Decimal("9450")
    context = {"form": {"disability_allowance_claimed": False}}
    calc = calculate_benefits([base, disability], context)
    assert calc.simulated_total == Decimal("2250")
    assert {line.component_key: line for line in calc.lines}["disability"].status == "not_applicable"
    context = {}
    calc = calculate_benefits([base, disability], context)
    assert calc.simulated_total == Decimal("2250")
    line = {line.component_key: line for line in calc.lines}["disability"]
    assert line.status == "not_evaluated"
    assert line.amount is None
    assert any(item.status == "not_evaluated" for item in calc.lines)


def _req(slot_key, requirement_type, application_type="both", condition=None, sequence=1):
    row = {
        "slot_key": slot_key,
        "label": slot_key.title(),
        "requirement_type": requirement_type,
        "application_type": application_type,
        "sequence": sequence,
        "is_active": True,
    }
    if condition is not None:
        row["condition"] = condition
    return row


def test_document_completeness_states():
    requirements = [
        _req("st", "mandatory", sequence=1),
        _req("income", "mandatory", application_type="fresh", sequence=2),
        _req(
            "disability",
            "conditional",
            condition={"fact": "form.disability_allowance_claimed", "equals": True},
            sequence=3,
        ),
        _req("photo", "informational", sequence=4),
        _req("renewal_only", "mandatory", application_type="renewal", sequence=5),
    ]
    docs = {"st": "available", "income": "missing", "disability": "missing", "photo": None}
    ctx = {"form": {"disability_allowance_claimed": True}}
    result = evaluate_document_completeness(requirements, "fresh", docs, context=ctx)
    by_key = {slot.slot_key: slot for slot in result.slots}
    assert by_key["st"].state == "SATISFIED" and not by_key["st"].blocking
    assert by_key["income"].state == "MISSING" and by_key["income"].blocking
    assert by_key["disability"].state == "MISSING" and by_key["disability"].blocking
    assert by_key["photo"].state == "OPTIONAL" and not by_key["photo"].blocking
    assert "renewal_only" not in by_key
    assert result.complete is False

    docs2 = {"st": "available", "income": {"status": "uploaded", "ai_status": "queued"}, "disability": None}
    ctx2 = {"form": {"disability_allowance_claimed": False}}
    result2 = evaluate_document_completeness(requirements, "fresh", docs2, context=ctx2)
    by_key2 = {slot.slot_key: slot for slot in result2.slots}
    assert by_key2["disability"].state == "NOT_REQUIRED"
    assert by_key2["income"].state == "PENDING_AI" and not by_key2["income"].blocking
    assert result2.complete is True

    # Unknown condition -> MANUAL_REVIEW, not blocking.
    docs3 = {"st": "available", "income": "valid", "disability": None}
    result3 = evaluate_document_completeness(requirements, "fresh", docs3, context={})
    by_key3 = {slot.slot_key: slot for slot in result3.slots}
    assert by_key3["disability"].state == "MANUAL_REVIEW" and not by_key3["disability"].blocking
    assert result3.complete is True

    docs4 = {"st": "expired_or_not_valid_for_application", "income": "unreadable", "disability": None}
    result4 = evaluate_document_completeness(requirements, "fresh", docs4, context=ctx2)
    by_key4 = {slot.slot_key: slot for slot in result4.slots}
    assert by_key4["st"].state == "INVALID" and by_key4["st"].blocking
    assert by_key4["income"].state == "UNREADABLE" and not by_key4["income"].blocking
    assert result4.complete is False


def test_institution_registry_absence_is_pending_not_rejected():
    result = evaluate_institution_eligibility("MOTA_POST_MATRIC_ST", None)
    assert result.outcome == "pending"
    assert len(result.checks) == 6
    assert all(check.status == "pending" for check in result.checks)


def test_institution_checks_outcome_precedence():
    full = {
        "institution_identity_verified": True,
        "institution_type_eligible": True,
        "recognition_verified": True,
        "course_identity_verified": True,
        "course_approved": True,
        "state_empanelled": True,
    }
    assert evaluate_institution_eligibility("MOTA_POST_MATRIC_ST", full).outcome == "verified"
    pending = dict(full, state_empanelled=None)
    assert evaluate_institution_eligibility("MOTA_POST_MATRIC_ST", pending).outcome == "pending"
    rejected = dict(full, course_approved=False)
    assert evaluate_institution_eligibility("MOTA_POST_MATRIC_ST", rejected).outcome == "not_verified"
    assert evaluate_institution_eligibility("MOTA_NFST_ST", {"status": "pending"}).outcome == "pending"
    assert evaluate_institution_eligibility("MOTA_TOP_CLASS_ST", full).outcome == "unsupported_scheme"
