"""Operator registry (docs/design/04-rules-engine-design.md §5).

Operators have the signature ``fn(actual, expected, resolver) -> bool | MISSING``.
They raise ``TypeMismatchError`` when the input cannot be interpreted for comparison
(the engine maps that to ``MANUAL_REVIEW``) and ``ConfigError`` for malformed rule
configuration. In addition to the operators listed in doc 04, a small set of
research-domain operators is registered with documented semantics so the research
rule packages can be seeded without silently changing their meaning (see ADR-023).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from app.engines.rules.facts import MISSING, ConfigError, FactResolver, is_missing, parse_iso_date

OperatorFn = Callable[[Any, Any, FactResolver], Any]


class TypeMismatchError(ValueError):
    """The actual value could not be interpreted for this comparison."""


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)


def _decimal(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise TypeMismatchError("Boolean value is not numeric.")
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str) and value.strip():
        try:
            return Decimal(value.strip())
        except InvalidOperation as exc:
            raise TypeMismatchError(f"Value {value!r} is not numeric.") from exc
    raise TypeMismatchError("Value is not numeric.")


def _equals(actual: Any, expected: Any) -> bool:
    if isinstance(actual, bool) or isinstance(expected, bool):
        if isinstance(actual, bool) and isinstance(expected, bool):
            return actual is expected
        raise TypeMismatchError("Boolean cannot be compared with a non-boolean value.")
    if _is_number(actual) and _is_number(expected):
        return _decimal(actual) == _decimal(expected)
    if isinstance(actual, str) and isinstance(expected, str):
        return actual.strip().casefold() == expected.strip().casefold()
    if isinstance(actual, date) and isinstance(expected, str):
        parsed = parse_iso_date(expected)
        if parsed is not None:
            return actual == parsed
    if isinstance(expected, date) and isinstance(actual, str):
        parsed = parse_iso_date(actual)
        if parsed is not None:
            return parsed == expected
    raise TypeMismatchError("Values are not comparable.")


def _ordered(actual: Any, expected: Any) -> tuple[Any, Any]:
    if _is_number(actual) and _is_number(expected):
        return _decimal(actual), _decimal(expected)
    if isinstance(actual, str) and isinstance(expected, str):
        left, right = parse_iso_date(actual), parse_iso_date(expected)
        if left is not None and right is not None:
            return left, right
        raise TypeMismatchError("String values are not ISO dates for ordered comparison.")
    if isinstance(actual, date) and isinstance(expected, str):
        right = parse_iso_date(expected)
        if right is not None:
            return actual, right
    if isinstance(expected, date) and isinstance(actual, str):
        left = parse_iso_date(actual)
        if left is not None:
            return left, expected
    raise TypeMismatchError("Values are not comparable as numbers or dates.")


def op_equals(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    return _equals(actual, expected)


def op_not_equals(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    return not _equals(actual, expected)


def _expect_list(expected: Any, operator: str) -> list[Any]:
    if not isinstance(expected, (list, tuple)):
        raise ConfigError(f"Operator '{operator}' expects a list as expected_value.")
    return list(expected)


def op_in(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    return any(_equals(actual, item) for item in _expect_list(expected, "in"))


def op_not_in(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    return not any(_equals(actual, item) for item in _expect_list(expected, "not_in"))


def op_less_than(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    left, right = _ordered(actual, expected)
    return left < right


def op_less_than_or_equal(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    left, right = _ordered(actual, expected)
    return left <= right


def op_greater_than(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    left, right = _ordered(actual, expected)
    return left > right


def op_greater_than_or_equal(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    left, right = _ordered(actual, expected)
    return left >= right


def op_between(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    bounds = _expect_list(expected, "between")
    if len(bounds) != 2:
        raise ConfigError("Operator 'between' expects a two-item [min, max] range.")
    low, value = _ordered(bounds[0], actual)
    high, _ = _ordered(bounds[1], actual)
    return low <= value <= high


def op_matches(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    if not isinstance(actual, str):
        raise TypeMismatchError("Regular expression matching requires a string value.")
    if not isinstance(expected, str):
        raise ConfigError("Operator 'matches' expects a string pattern.")
    try:
        return re.fullmatch(expected, actual) is not None
    except re.error as exc:
        raise ConfigError(f"Invalid regular expression: {expected}") from exc


def op_is_true(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    if not isinstance(actual, bool):
        raise TypeMismatchError("Operator 'is_true' requires a boolean value.")
    return actual is True


def op_is_false(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    if not isinstance(actual, bool):
        raise TypeMismatchError("Operator 'is_false' requires a boolean value.")
    return actual is False


def op_is_present(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    return not is_missing(actual)


def op_always_manual_review(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    # The engine maps this operator to MANUAL_REVIEW before calling it.
    return True


def op_not_evaluated(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    # The engine maps this operator to NOT_APPLICABLE before calling it.
    return True


# --- Research-domain operators (documented extensions, ADR-023) -------------------------------


def op_equals_sum_of(actual: Any, expected: Any, resolver: FactResolver) -> Any:
    """True when ``actual`` equals the sum of the numeric context facts in ``expected``.

    Missing referenced facts return ``MISSING`` (never treated as zero).
    """

    paths = _expect_list(expected, "equals_sum_of")
    if not paths or not all(isinstance(path, str) for path in paths):
        raise ConfigError("Operator 'equals_sum_of' expects a non-empty list of context paths.")
    total = Decimal("0")
    for path in paths:
        value = resolver.resolve(path)
        if is_missing(value):
            return MISSING
        total += _decimal(value)
    return _decimal(actual) == total


def op_equals_field(actual: Any, expected: Any, resolver: FactResolver) -> Any:
    """True when ``actual`` equals another context fact named by ``expected``."""

    if not isinstance(expected, str) or not expected:
        raise ConfigError("Operator 'equals_field' expects a context path as expected_value.")
    other = resolver.resolve(expected)
    if is_missing(other):
        return MISSING
    return _equals(actual, other)


def op_valid_for_class_ix_and_x(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    """Income certificate validity for Pre-Matric fresh (Classes IX and X) applications.

    Valid statuses: ``valid`` (valid for the current application) and
    ``valid_for_class_ix_and_x``.
    """

    if not isinstance(actual, str):
        raise TypeMismatchError("Document validity status must be a string.")
    return actual.strip().lower() in {"valid", "valid_for_class_ix_and_x"}


def op_valid_for_class_x(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    """Income certificate validity for Pre-Matric Class X renewal.

    Valid statuses: ``valid``, ``valid_for_class_x`` (obtained at Class IX admission and
    still valid for Class X) and ``valid_for_class_ix_and_x``.
    """

    if not isinstance(actual, str):
        raise TypeMismatchError("Document validity status must be a string.")
    return actual.strip().lower() in {"valid", "valid_for_class_x", "valid_for_class_ix_and_x"}


def op_verified(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    if not isinstance(actual, str):
        raise TypeMismatchError("Verification status must be a string.")
    return actual.strip().lower() == "verified"


def op_verified_or_not_yet_processed(actual: Any, expected: Any, resolver: FactResolver) -> bool:
    if not isinstance(actual, str):
        raise TypeMismatchError("Verification status must be a string.")
    return actual.strip().lower() in {"verified", "not_yet_processed", "pending"}


OPERATOR_REGISTRY: dict[str, OperatorFn] = {
    "equals": op_equals,
    "not_equals": op_not_equals,
    "in": op_in,
    "not_in": op_not_in,
    "less_than": op_less_than,
    "less_than_or_equal": op_less_than_or_equal,
    "greater_than": op_greater_than,
    "greater_than_or_equal": op_greater_than_or_equal,
    "between": op_between,
    "matches": op_matches,
    "is_true": op_is_true,
    "is_false": op_is_false,
    "is_present": op_is_present,
    "always_manual_review": op_always_manual_review,
    "not_evaluated": op_not_evaluated,
    # Research-domain extensions:
    "equals_sum_of": op_equals_sum_of,
    "equals_field": op_equals_field,
    "valid_for_class_IX_and_X": op_valid_for_class_ix_and_x,
    "valid_for_class_X": op_valid_for_class_x,
    "verified": op_verified,
    "verified_or_not_yet_processed": op_verified_or_not_yet_processed,
}

# Operators that inspect the fact themselves (missing is meaningful to them).
MISSING_AWARE_OPERATORS = frozenset({"is_present", "always_manual_review", "not_evaluated"})

# Operators that do not use expected_value.
NO_EXPECTED_OPERATORS = frozenset({"is_true", "is_false", "is_present", "always_manual_review", "not_evaluated"})
