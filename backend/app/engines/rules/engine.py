"""Deterministic rule evaluation engine (docs/design/04-rules-engine-design.md §5, §8)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from app.engines.rules.aggregate import aggregate_outcomes
from app.engines.rules.conditions import evaluate_condition
from app.engines.rules.derived import DERIVED_DEPENDENCIES
from app.engines.rules.facts import MISSING, ConfigError, FactResolver, is_missing
from app.engines.rules.hashing import compute_rules_hash, rule_attr
from app.engines.rules.operators import (
    MISSING_AWARE_OPERATORS,
    OPERATOR_REGISTRY,
    TypeMismatchError,
)

OUTCOME_KEYS = ("PASS", "FAIL", "MISSING_INFORMATION", "MANUAL_REVIEW", "NOT_APPLICABLE")
SIMPLE_OPERATORS = frozenset({"is_true", "is_false"})
_FAILURE_OUTCOME = {
    "fail": "FAIL",
    "manual_review": "MANUAL_REVIEW",
    "missing_information": "MISSING_INFORMATION",
    "not_applicable": "NOT_APPLICABLE",
}


def json_safe(value: Any) -> Any:
    """Convert engine values to JSON-compatible scalars for result payloads."""

    if value is MISSING or value is None:
        return None
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, Mapping):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, list | tuple | set | frozenset):
        return [json_safe(item) for item in value]
    return str(value)


@dataclass
class RuleSetResult:
    rule_set: str
    scheme_version_id: str | None
    rules_hash: str
    overall: str
    evaluated_at: str
    results: list[dict[str, Any]] = field(default_factory=list)
    conflicts: list[dict[str, Any]] = field(default_factory=list)
    summary: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_set": self.rule_set,
            "scheme_version_id": self.scheme_version_id,
            "rules_hash": self.rules_hash,
            "overall": self.overall,
            "evaluated_at": self.evaluated_at,
            "results": self.results,
            "conflicts": self.conflicts,
            "summary": self.summary,
        }


def _utc_now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _result(
    rule: Any,
    *,
    outcome: str,
    message: str,
    actual: Any = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "rule_code": rule_attr(rule, "rule_code"),
        "name": rule_attr(rule, "name"),
        "severity": rule_attr(rule, "severity"),
        "outcome": outcome,
        "field_key": rule_attr(rule, "field_key"),
        "operator": rule_attr(rule, "operator"),
        "expected_value": json_safe(rule_attr(rule, "expected_value")),
        "actual_value": json_safe(actual),
        "message": message,
        "source_reference": rule_attr(rule, "source_reference"),
    }
    if rule_attr(rule, "policy_sources"):
        payload["policy_sources"] = rule_attr(rule, "policy_sources")
    if extra:
        payload.update(extra)
    return payload


def evaluate_rule(rule: Any, resolver: FactResolver) -> dict[str, Any]:
    """Evaluate one rule that has already been selected for the rule set."""

    severity = str(rule_attr(rule, "severity"))
    operator = str(rule_attr(rule, "operator"))
    expected = rule_attr(rule, "expected_value")
    failure_result = rule_attr(rule, "failure_result")
    pass_message = rule_attr(rule, "pass_message")
    fail_message = rule_attr(rule, "fail_message")
    missing_message = rule_attr(rule, "missing_message")
    description = rule_attr(rule, "description")
    informational = severity in ("informational", "not_evaluated")

    if severity == "not_evaluated" or operator == "not_evaluated":
        return _result(
            rule,
            outcome="NOT_APPLICABLE",
            message=description or fail_message or "Not evaluated for this scheme.",
        )
    if operator not in OPERATOR_REGISTRY:
        return _result(
            rule,
            outcome="NOT_APPLICABLE" if informational else "MISSING_INFORMATION",
            message=f"Configuration error: unknown operator '{operator}'.",
            extra={"config_error": True},
        )

    applies_when = rule_attr(rule, "applies_when")
    if applies_when is not None:
        try:
            condition = evaluate_condition(applies_when, resolver)
        except ConfigError as exc:
            return _result(
                rule,
                outcome="NOT_APPLICABLE" if informational else "MANUAL_REVIEW",
                message=f"Configuration error in applies_when: {exc}",
                extra={"config_error": True},
            )
        if condition is False:
            return _result(
                rule,
                outcome="NOT_APPLICABLE",
                message="Not applicable to this application.",
            )
        if condition is None:
            return _result(
                rule,
                outcome="MANUAL_REVIEW",
                message=(
                    "Cannot determine whether this rule applies: required information is "
                    "missing or unclear."
                ),
                extra={"applicability_unknown": True},
            )

    try:
        actual = resolver.resolve(str(rule_attr(rule, "field_key")))
    except ConfigError as exc:
        return _result(
            rule,
            outcome="NOT_APPLICABLE" if informational else "MISSING_INFORMATION",
            message=f"Configuration error: {exc}",
            extra={"config_error": True},
        )

    if operator == "always_manual_review":
        return _result(
            rule,
            outcome="MANUAL_REVIEW",
            actual=actual,
            message=fail_message or description or "Manual review required.",
        )

    if operator not in MISSING_AWARE_OPERATORS and is_missing(actual):
        if informational:
            return _result(
                rule,
                outcome="NOT_APPLICABLE",
                message=description or "Not evaluated: information is missing.",
            )
        return _result(
            rule,
            outcome="MISSING_INFORMATION",
            message=missing_message or "Required information is missing for this rule.",
        )

    try:
        outcome_bool = OPERATOR_REGISTRY[operator](actual, expected, resolver)
    except TypeMismatchError:
        return _result(
            rule,
            outcome="MANUAL_REVIEW",
            actual=actual,
            message="Value could not be interpreted for comparison.",
            extra={"type_mismatch": True},
        )
    except ConfigError as exc:
        return _result(
            rule,
            outcome="NOT_APPLICABLE" if informational else "MISSING_INFORMATION",
            actual=actual,
            message=f"Configuration error: {exc}",
            extra={"config_error": True},
        )

    if outcome_bool is MISSING:
        if informational:
            return _result(
                rule,
                outcome="NOT_APPLICABLE",
                actual=actual,
                message=description or "Not evaluated: referenced information is missing.",
            )
        return _result(
            rule,
            outcome="MISSING_INFORMATION",
            actual=actual,
            message=missing_message or "Required information is missing for this rule.",
        )

    if outcome_bool:
        return _result(
            rule,
            outcome="PASS",
            actual=actual,
            message=pass_message or "Condition met.",
        )

    outcome = _FAILURE_OUTCOME.get(str(failure_result) if failure_result else "", "MANUAL_REVIEW")
    default_messages = {
        "FAIL": "Condition not met.",
        "MANUAL_REVIEW": "Manual review required.",
        "MISSING_INFORMATION": "Required information is missing for this rule.",
        "NOT_APPLICABLE": "Condition does not apply.",
    }
    return _result(
        rule,
        outcome=outcome,
        actual=actual,
        message=fail_message or default_messages[outcome],
    )


def _conflict_affects(conflict_field: str, rule_field: str) -> bool:
    if conflict_field == rule_field:
        return True
    return conflict_field in DERIVED_DEPENDENCIES.get(rule_field, frozenset())


def _conflict_result(rule: Any, conflict: Mapping[str, Any]) -> dict[str, Any]:
    synthetic = {
        "rule_code": "SYSTEM_CONFLICT",
        "name": "Declared value conflicts with document-extracted value",
        "severity": "mandatory",
        "field_key": conflict.get("field_key"),
        "operator": "conflict",
        "expected_value": None,
        "source_reference": conflict.get("source_document"),
    }
    return _result(
        synthetic,
        outcome="MANUAL_REVIEW",
        actual=conflict.get("declared"),
        message=(
            "Declared value conflicts with the value extracted from a document; "
            "manual review required rather than trusting either value."
        ),
        extra={
            "synthetic": True,
            "related_rule_code": rule_attr(rule, "rule_code"),
            "extracted_value": json_safe(conflict.get("extracted")),
        },
    )


def evaluate_rule_set(
    rule_set: str,
    rules: Iterable[Any],
    context: Mapping[str, Any],
    *,
    scheme_version_id: str | None = None,
    evaluated_at: str | None = None,
) -> RuleSetResult:
    """Evaluate all active rules of ``rule_set`` against ``context``."""

    if rule_set not in ("eligibility", "renewal"):
        raise ConfigError(f"Unknown rule_set '{rule_set}'.")
    all_rules = list(rules)
    active = [
        rule
        for rule in all_rules
        if rule_attr(rule, "is_active", True) and rule_attr(rule, "rule_set") == rule_set
    ]
    active.sort(key=lambda rule: (rule_attr(rule, "sequence", 0) or 0, str(rule_attr(rule, "rule_code"))))

    raw_conflicts = context.get("conflicts", []) if isinstance(context, Mapping) else []
    conflicts = [
        {
            "field_key": item.get("field_key"),
            "declared": json_safe(item.get("declared")),
            "extracted": json_safe(item.get("extracted")),
            "source_document": item.get("source_document"),
        }
        for item in raw_conflicts
        if isinstance(item, Mapping) and item.get("field_key")
    ]

    resolver = FactResolver(context)
    results: list[dict[str, Any]] = []
    for rule in active:
        result = evaluate_rule(rule, resolver)
        results.append(result)
        field_key = str(rule_attr(rule, "field_key"))
        for conflict in conflicts:
            if _conflict_affects(str(conflict["field_key"]), field_key):
                results.append(_conflict_result(rule, conflict))

    summary = {key: 0 for key in OUTCOME_KEYS}
    for item in results:
        summary[item["outcome"]] = summary.get(item["outcome"], 0) + 1

    overall = aggregate_outcomes(results, conflicts)
    return RuleSetResult(
        rule_set=rule_set,
        scheme_version_id=str(scheme_version_id) if scheme_version_id is not None else None,
        rules_hash=compute_rules_hash(all_rules),
        overall=overall,
        evaluated_at=evaluated_at or _utc_now_iso(),
        results=results,
        conflicts=conflicts,
        summary=summary,
    )
