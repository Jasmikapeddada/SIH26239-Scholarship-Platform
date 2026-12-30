"""``applies_when`` / ``applies_to`` / document-condition DSL (doc 04 §6).

JSON forms::

    {"fact": "profile.disability_status", "equals": true}
    {"all": [cond, ...]} | {"any": [cond, ...]} | {"not": cond}

Evaluation is three-valued (``True`` / ``False`` / ``None`` = unknown). Any missing
fact or type mismatch makes a leaf unknown; the caller decides what unknown means
(for rules: ``MANUAL_REVIEW``; for conditional documents: prompt the student).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.engines.rules.facts import MISSING, ConfigError, FactResolver
from app.engines.rules.operators import OPERATOR_REGISTRY, TypeMismatchError

_ALLOWED_NAMESPACES = frozenset({"profile", "form", "institution", "documents", "application", "derived"})


def validate_fact_path(path: str) -> None:
    if not isinstance(path, str) or "." not in path:
        raise ConfigError(f"Fact path '{path}' must be a dotted namespace path.")
    namespace = path.split(".", 1)[0]
    if namespace not in _ALLOWED_NAMESPACES:
        raise ConfigError(f"Fact path '{path}' uses unknown namespace '{namespace}'.")


def validate_condition(expr: Any) -> None:
    """Structural validation used by the seed validator and admin workflow checks."""

    if not isinstance(expr, Mapping):
        raise ConfigError("Condition expression must be a JSON object.")
    if "all" in expr or "any" in expr:
        key = "all" if "all" in expr else "any"
        if set(expr) != {key}:
            raise ConfigError(f"Condition '{key}' cannot be combined with other keys.")
        children = expr[key]
        if not isinstance(children, list) or not children:
            raise ConfigError(f"Condition '{key}' must be a non-empty list.")
        for child in children:
            validate_condition(child)
        return
    if "not" in expr:
        if set(expr) != {"not"}:
            raise ConfigError("Condition 'not' cannot be combined with other keys.")
        validate_condition(expr["not"])
        return
    if "fact" not in expr:
        raise ConfigError("Condition leaf must contain 'fact'.")
    keys = set(expr) - {"fact"}
    if len(keys) != 1:
        raise ConfigError("Condition leaf must contain exactly one operator key.")
    operator = next(iter(keys))
    if operator not in OPERATOR_REGISTRY:
        raise ConfigError(f"Unknown condition operator '{operator}'.")
    fact = expr["fact"]
    validate_fact_path(fact)
    if fact.startswith("derived."):
        from app.engines.rules.derived import DERIVED_FACTS

        if fact not in DERIVED_FACTS:
            raise ConfigError(f"Unknown derived fact '{fact}'.")


def evaluate_condition(expr: Any, resolver: FactResolver) -> bool | None:
    if not isinstance(expr, Mapping):
        raise ConfigError("Condition expression must be a JSON object.")
    if "all" in expr or "any" in expr:
        key = "all" if "all" in expr else "any"
        if set(expr) != {key} or not isinstance(expr[key], list) or not expr[key]:
            raise ConfigError(f"Malformed '{key}' condition.")
        outcomes = [evaluate_condition(child, resolver) for child in expr[key]]
        if key == "all":
            if any(outcome is False for outcome in outcomes):
                return False
            if all(outcome is True for outcome in outcomes):
                return True
            return None
        if any(outcome is True for outcome in outcomes):
            return True
        if all(outcome is False for outcome in outcomes):
            return False
        return None
    if "not" in expr:
        if set(expr) != {"not"}:
            raise ConfigError("Malformed 'not' condition.")
        outcome = evaluate_condition(expr["not"], resolver)
        return None if outcome is None else not outcome
    if "fact" not in expr:
        raise ConfigError("Condition leaf must contain 'fact'.")
    keys = set(expr) - {"fact"}
    if len(keys) != 1:
        raise ConfigError("Condition leaf must contain exactly one operator key.")
    operator = next(iter(keys))
    if operator not in OPERATOR_REGISTRY:
        raise ConfigError(f"Unknown condition operator '{operator}'.")
    actual = resolver.resolve(str(expr["fact"]))
    # A missing fact makes a condition unknown, except that is_present can see absence.
    if operator != "is_present" and (actual is MISSING or actual is None):
        return None
    try:
        result = OPERATOR_REGISTRY[operator](actual, expr[operator], resolver)
    except TypeMismatchError:
        return None
    if result is MISSING or result is None:
        return None
    return bool(result)
