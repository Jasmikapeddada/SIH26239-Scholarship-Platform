"""Benefit calculation engine (docs/design/02-database-design.md §5, ADR-021).

Only additive fixed components (``per_month_fixed``, ``per_year_fixed``) contribute to
``simulated_total``. ``reference_only``, ``percent_tier`` and ``fee_cap_reference``
components are displayed with their reference notes/source and excluded from totals
until verified. Conditional components (``applies_to``) use the shared condition DSL;
an unknown condition yields ``not_evaluated`` (never assumed applicable).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from app.engines.rules.conditions import evaluate_condition
from app.engines.rules.engine import json_safe
from app.engines.rules.facts import ConfigError, FactResolver
from app.engines.rules.hashing import rule_attr

ADDITIVE_CALC_KINDS = frozenset({"per_month_fixed", "per_year_fixed"})
REFERENCE_CALC_KINDS = frozenset({"reference_only", "percent_tier", "fee_cap_reference"})
KNOWN_CALC_KINDS = ADDITIVE_CALC_KINDS | REFERENCE_CALC_KINDS


@dataclass
class BenefitLine:
    component_key: str
    label: str
    calc_kind: str
    status: str  # applicable | not_applicable | not_evaluated
    amount: Decimal | None
    months: Decimal | None
    rate: Decimal | None
    included_in_total: bool
    reference_note: str | None = None
    source_reference: str | None = None
    note: str | None = None
    params: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "component_key": self.component_key,
            "label": self.label,
            "calc_kind": self.calc_kind,
            "status": self.status,
            "rate": json_safe(self.rate),
            "months": json_safe(self.months),
            "amount": json_safe(self.amount),
            "included_in_total": self.included_in_total,
            "reference_note": self.reference_note,
            "source_reference": self.source_reference,
            "note": self.note,
            "params": json_safe(self.params),
        }


@dataclass
class BenefitCalculation:
    scheme_version_id: str | None
    simulated_total: Decimal
    currency: str = "INR"
    simulation_only: bool = True
    lines: list[BenefitLine] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "scheme_version_id": self.scheme_version_id,
            "currency": self.currency,
            "simulation_only": self.simulation_only,
            "simulated_total": json_safe(self.simulated_total),
            "lines": [line.to_dict() for line in self.lines],
        }


def _as_decimal(value: Any) -> Decimal | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _component_amount(component: Any) -> tuple[Decimal | None, Decimal | None, Decimal | None]:
    calc_kind = str(rule_attr(component, "calc_kind"))
    rate = _as_decimal(rule_attr(component, "rate"))
    months = _as_decimal(rule_attr(component, "months"))
    if calc_kind not in ADDITIVE_CALC_KINDS:
        return None, months, rate
    if rate is None:
        raise ConfigError(f"Benefit component '{rule_attr(component, 'component_key')}' is missing a rate.")
    if calc_kind == "per_month_fixed":
        if months is None:
            raise ConfigError(
                f"Benefit component '{rule_attr(component, 'component_key')}' needs months for per_month_fixed."
            )
        return rate * months, months, rate
    return rate, months, rate


def calculate_benefits(
    components: Iterable[Any],
    context: Mapping[str, Any],
    *,
    scheme_version_id: str | None = None,
) -> BenefitCalculation:
    """Calculate a simulated benefit breakdown for the given context.

    Context shape matches the rules engine: ``profile.*``, ``form.*``, ``institution.*``,
    ``documents.*``, ``application.*``, ``derived.*``.
    """

    active = [
        component
        for component in components
        if rule_attr(component, "is_active", True) and rule_attr(component, "calc_kind") in KNOWN_CALC_KINDS
    ]
    active.sort(key=lambda c: (rule_attr(c, "sequence", 0) or 0, str(rule_attr(c, "component_key"))))
    resolver = FactResolver(context)
    lines: list[BenefitLine] = []
    total = Decimal("0")

    for component in active:
        key = str(rule_attr(component, "component_key"))
        calc_kind = str(rule_attr(component, "calc_kind"))
        label = str(rule_attr(component, "label"))
        reference_note = rule_attr(component, "reference_note")
        source_reference = rule_attr(component, "source_reference")
        is_additive = bool(rule_attr(component, "is_additive", True))

        applies_to = rule_attr(component, "applies_to")
        status = "applicable"
        note: str | None = None
        if applies_to is not None:
            condition = evaluate_condition(applies_to, resolver)
            if condition is False:
                status = "not_applicable"
                note = "Condition not met for this application."
            elif condition is None:
                status = "not_evaluated"
                note = "Condition could not be determined from available information."

        amount: Decimal | None = None
        months: Decimal | None = None
        rate: Decimal | None = None
        if status == "not_applicable":
            lines.append(
                BenefitLine(
                    component_key=key,
                    label=label,
                    calc_kind=calc_kind,
                    status=status,
                    amount=None,
                    months=None,
                    rate=None,
                    included_in_total=False,
                    reference_note=reference_note,
                    source_reference=source_reference,
                    note=note,
                    params=json_safe(rule_attr(component, "params")),
                )
            )
            continue

        if calc_kind in ADDITIVE_CALC_KINDS:
            amount, months, rate = _component_amount(component)
            if calc_kind == "per_year_fixed":
                months = months if months is not None else Decimal("1")
            if status == "applicable" and is_additive and amount is not None:
                total += amount
                included = True
            else:
                included = False
                if status == "applicable":
                    note = note or "Non-additive component excluded from simulated total."
        else:
            rate = _as_decimal(rule_attr(component, "rate"))
            months = _as_decimal(rule_attr(component, "months"))
            included = False
            if status == "applicable" and not reference_note:
                note = "Reference component excluded from simulated total (ADR-021)."

        lines.append(
            BenefitLine(
                component_key=key,
                label=label,
                calc_kind=calc_kind,
                status=status,
                amount=amount if status == "applicable" else None,
                months=months,
                rate=rate,
                included_in_total=included,
                reference_note=reference_note,
                source_reference=source_reference,
                note=note,
                params=json_safe(rule_attr(component, "params")),
            )
        )

    return BenefitCalculation(
        scheme_version_id=str(scheme_version_id) if scheme_version_id is not None else None,
        simulated_total=total,
        lines=lines,
    )
