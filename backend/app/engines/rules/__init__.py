"""Deterministic rules engine (docs/design/04-rules-engine-design.md)."""

from app.engines.rules.aggregate import aggregate_outcomes
from app.engines.rules.conditions import evaluate_condition, validate_condition, validate_fact_path
from app.engines.rules.engine import RuleSetResult, evaluate_rule, evaluate_rule_set, json_safe
from app.engines.rules.facts import MISSING, ConfigError, FactResolver, is_missing, resolve_path
from app.engines.rules.hashing import canonical_rules_payload, compute_rules_hash

__all__ = [
    "ConfigError",
    "FactResolver",
    "MISSING",
    "RuleSetResult",
    "aggregate_outcomes",
    "canonical_rules_payload",
    "compute_rules_hash",
    "evaluate_condition",
    "evaluate_rule",
    "evaluate_rule_set",
    "is_missing",
    "json_safe",
    "resolve_path",
    "validate_condition",
    "validate_fact_path",
]
