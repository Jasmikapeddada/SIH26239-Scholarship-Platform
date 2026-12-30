"""Stable SHA-256 hash of the rule rows used for an evaluation (doc 04 §8)."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from datetime import date, datetime
from decimal import Decimal
from typing import Any

RULE_HASH_FIELDS: tuple[str, ...] = (
    "rule_set",
    "rule_code",
    "sequence",
    "name",
    "description",
    "field_key",
    "operator",
    "expected_value",
    "severity",
    "failure_result",
    "applies_when",
    "pass_message",
    "fail_message",
    "missing_message",
    "source_reference",
    "notes",
    "policy_sources",
    "is_active",
)


def rule_attr(rule: Any, name: str, default: Any = None) -> Any:
    if isinstance(rule, Mapping):
        return rule.get(name, default)
    return getattr(rule, name, default)


def _canonical_default(value: Any) -> Any:
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, frozenset | set):
        return sorted(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def canonical_rules_payload(rules: Iterable[Any]) -> list[dict[str, Any]]:
    rows = [rule for rule in rules if rule_attr(rule, "is_active", True)]
    rows.sort(key=lambda rule: (str(rule_attr(rule, "rule_set")), str(rule_attr(rule, "rule_code"))))
    return [{field: rule_attr(rule, field) for field in RULE_HASH_FIELDS} for rule in rows]


def compute_rules_hash(rules: Iterable[Any]) -> str:
    payload = canonical_rules_payload(rules)
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=_canonical_default,
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()
