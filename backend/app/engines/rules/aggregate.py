"""Overall aggregation precedence (docs/design/04-rules-engine-design.md §7)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

CONTRIBUTING_SEVERITIES = frozenset({"mandatory", "conditional"})


def aggregate_outcomes(
    results: Iterable[Mapping[str, Any]], conflicts: Iterable[Mapping[str, Any]] = ()
) -> str:
    """FAIL → NOT_ELIGIBLE; MANUAL_REVIEW/conflict → MANUAL_REVIEW_REQUIRED;
    MISSING_INFORMATION → INCOMPLETE_INFORMATION; otherwise ELIGIBLE.

    Only ``mandatory`` and ``conditional`` rules contribute; ``informational`` and
    ``not_evaluated`` results are recorded for context but never change the overall.
    """

    contributing = [item for item in results if item.get("severity") in CONTRIBUTING_SEVERITIES]
    if any(item.get("outcome") == "FAIL" for item in contributing):
        return "NOT_ELIGIBLE"
    if any(item.get("outcome") == "MANUAL_REVIEW" for item in contributing) or any(
        True for _ in conflicts
    ):
        return "MANUAL_REVIEW_REQUIRED"
    if any(item.get("outcome") == "MISSING_INFORMATION" for item in contributing):
        return "INCOMPLETE_INFORMATION"
    return "ELIGIBLE"
