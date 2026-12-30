"""Scheme configuration seeding and validation (Phase 4).

Bundles in ``app/seed/configs/*.json`` are generated from the research package by
``backend/scripts/build_scheme_configs.py`` and committed. Seeding is idempotent:
the content of an existing ``(scheme_code, academic_year, version_label)`` is
never modified so administrator edits are preserved across restarts.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import (
    AppType,
    FormFieldInputType,
    RequirementType,
    ReviewAction,
    RoleCode,
    RuleFailureResult,
    RuleSet,
    RuleSeverity,
    VersionStatus,
    WithdrawalPolicy,
)
from app.db.base import utcnow
from app.engines.benefits import ADDITIVE_CALC_KINDS, KNOWN_CALC_KINDS
from app.engines.rules.conditions import validate_condition, validate_fact_path
from app.engines.rules.derived import DERIVED_FACTS
from app.engines.rules.facts import ConfigError, is_missing
from app.engines.rules.operators import NO_EXPECTED_OPERATORS, OPERATOR_REGISTRY
from app.models import (
    BenefitComponent,
    DocumentRequirement,
    FormField,
    Scheme,
    SchemeRule,
    SchemeVersion,
    WorkflowDefinition,
    WorkflowStage,
    WorkflowTransition,
)
from app.services.audit import log_event

CONFIG_DIR = Path(__file__).resolve().parent / "configs"
CORRECTION_SENTINEL = "__CORRECTION__"

_RULE_SETS = {item.value for item in RuleSet}
_SEVERITIES = {item.value for item in RuleSeverity}
_FAILURE_RESULTS = {item.value for item in RuleFailureResult}
_APP_TYPES = {item.value for item in AppType}
_FORM_INPUT_TYPES = {item.value for item in FormFieldInputType}
_REQUIREMENT_TYPES = {item.value for item in RequirementType}
_REVIEW_ACTIONS = {item.value for item in ReviewAction}
_ROLE_CODES = {item.value for item in RoleCode}
_TERMINAL_STAGES = {"APPROVED", "REJECTED"}
_DOC_APP_TYPES = {*_APP_TYPES, "both"}


@dataclass
class ConfigSeedResult:
    versions_created: int = 0
    versions_total: int = 0
    created_labels: list[str] | None = None


def load_configs(directory: Path | None = None) -> list[dict[str, Any]]:
    base = directory or CONFIG_DIR
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(base.glob("*.json"))]


def _parse_date(value: Any, label: str) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise ConfigError(f"{label}: invalid ISO date {value!r}") from exc


def _require(condition: bool, label: str, message: str) -> None:
    if not condition:
        raise ConfigError(f"{label}: {message}")


def validate_rule(rule: Mapping[str, Any], label: str) -> None:
    _require(rule.get("rule_set") in _RULE_SETS, label, f"invalid rule_set {rule.get('rule_set')!r}")
    _require(bool(str(rule.get("rule_code") or "").strip()), label, "rule_code is required")
    _require(len(str(rule.get("rule_code"))) <= 24, label, "rule_code exceeds 24 characters")
    _require(bool(str(rule.get("name") or "").strip()), label, "name is required")
    field_key = rule.get("field_key")
    _require(isinstance(field_key, str) and bool(field_key), label, "field_key is required")
    validate_fact_path(str(field_key))
    if str(field_key).startswith("derived.") and str(field_key) not in DERIVED_FACTS:
        raise ConfigError(f"{label}: unknown derived fact '{field_key}'")
    operator = rule.get("operator")
    _require(operator in OPERATOR_REGISTRY, label, f"unknown operator {operator!r}")
    _require(rule.get("severity") in _SEVERITIES, label, f"invalid severity {rule.get('severity')!r}")
    failure_result = rule.get("failure_result")
    _require(
        failure_result is None or failure_result in _FAILURE_RESULTS,
        label,
        f"invalid failure_result {failure_result!r}",
    )
    if operator not in NO_EXPECTED_OPERATORS:
        _require(
            not is_missing(rule.get("expected_value")),
            label,
            f"operator '{operator}' requires expected_value",
        )
    applies_when = rule.get("applies_when")
    if applies_when is not None:
        validate_condition(applies_when)
    _require(bool(str(rule.get("source_reference") or "").strip()), label, "source_reference is required")
    sources = rule.get("policy_sources")
    if sources is not None:
        _require(
            isinstance(sources, list)
            and all(
                isinstance(item, Mapping)
                and all(isinstance(item.get(key), str) and item[key].strip() for key in ("source", "position"))
                for item in sources
            ),
            label,
            "policy_sources must be a list of {source, position, reference} objects",
        )


def validate_form_field(row: Mapping[str, Any], label: str) -> None:
    _require(row.get("application_type") in _APP_TYPES, label, "invalid application_type")
    field_key = row.get("field_key")
    _require(isinstance(field_key, str) and "." in field_key, label, "field_key must be a dotted path")
    _require(row.get("input_type") in _FORM_INPUT_TYPES, label, f"invalid input_type {row.get('input_type')!r}")
    _require(bool(str(row.get("section") or "").strip()), label, "section is required")
    _require(bool(str(row.get("label") or "").strip()), label, "label is required")
    options = row.get("options")
    if row.get("input_type") in {"select", "radio", "multiselect"}:
        _require(isinstance(options, list) and bool(options), label, "choice fields require non-empty options")
    _require(
        options is None or isinstance(options, list),
        label,
        "options must be a list of {value, label} objects or empty",
    )
    if isinstance(options, list):
        for option in options:
            _require(
                isinstance(option, Mapping) and "value" in option and "label" in option,
                label,
                "options must be {value, label} objects",
            )
    show_when = (row.get("validation") or {}).get("show_when")
    if show_when is not None:
        # The browser evaluates this too, so only a single "equals" test is supported.
        _require(
            isinstance(show_when, Mapping)
            and set(show_when) == {"fact", "equals"}
            and str(show_when["fact"]).startswith("form."),
            label,
            'validation.show_when must be {"fact": "form.<field>", "equals": <value>}',
        )


def validate_document_requirement(row: Mapping[str, Any], label: str) -> None:
    _require(row.get("application_type") in _DOC_APP_TYPES, label, "invalid application_type")
    _require(bool(str(row.get("slot_key") or "").strip()), label, "slot_key is required")
    _require(bool(str(row.get("label") or "").strip()), label, "label is required")
    req_type = row.get("requirement_type")
    _require(req_type in _REQUIREMENT_TYPES, label, f"invalid requirement_type {req_type!r}")
    formats = row.get("accepted_formats")
    _require(isinstance(formats, list) and bool(formats), label, "accepted_formats must be non-empty")
    _require(all(isinstance(fmt, str) and fmt.strip() for fmt in formats), label, "accepted_formats must be strings")
    max_size = row.get("max_size_mb")
    _require(max_size is None or (isinstance(max_size, int) and max_size > 0), label, "max_size_mb must be positive")
    _require(isinstance(row.get("carry_forward", False), bool), label, "carry_forward must be true or false")
    condition = row.get("condition")
    if req_type == "conditional":
        _require(condition is not None, label, "conditional slots require a condition")
    if condition is not None:
        validate_condition(condition)


def validate_benefit_component(row: Mapping[str, Any], label: str) -> None:
    key = row.get("component_key")
    _require(isinstance(key, str) and 0 < len(key) <= 60, label, "component_key is required (max 60 chars)")
    calc_kind = row.get("calc_kind")
    _require(calc_kind in KNOWN_CALC_KINDS, label, f"invalid calc_kind {calc_kind!r}")
    if row.get("is_additive", True) and calc_kind in ADDITIVE_CALC_KINDS:
        _require(row.get("rate") is not None, label, "additive fixed components require a rate")
        if calc_kind == "per_month_fixed":
            _require(row.get("months") is not None, label, "per_month_fixed components require months")
        _require(Decimal(str(row["rate"])) >= 0, label, "rate cannot be negative")
        if row.get("months") is not None:
            _require(Decimal(str(row["months"])) >= 0, label, "months cannot be negative")
    if calc_kind not in ADDITIVE_CALC_KINDS:
        _require(row.get("is_additive", True) is False, label, "non-additive calc_kind requires is_additive=false")
    applies_to = row.get("applies_to")
    if applies_to is not None:
        validate_condition(applies_to)


def validate_workflow(workflow: Mapping[str, Any], label: str) -> None:
    stages = workflow.get("stages")
    transitions = workflow.get("transitions")
    withdrawal = workflow.get("student_withdrawal", WithdrawalPolicy.NOT_ALLOWED.value)
    _require(
        withdrawal in {item.value for item in WithdrawalPolicy},
        label,
        f"invalid student_withdrawal {withdrawal!r}",
    )
    _require(isinstance(stages, list) and bool(stages), label, "workflow requires stages")
    _require(isinstance(transitions, list) and bool(transitions), label, "workflow requires transitions")
    stage_by_key: dict[str, Mapping[str, Any]] = {}
    for stage in stages:
        key = stage.get("stage_key")
        _require(isinstance(key, str) and 0 < len(key) <= 32, label, f"invalid stage_key {key!r}")
        _require(key not in stage_by_key, label, f"duplicate stage_key '{key}'")
        _require(bool(str(stage.get("label") or "").strip()), label, f"stage '{key}' is missing a label")
        stage_by_key[key] = stage
    for terminal in _TERMINAL_STAGES:
        _require(terminal in stage_by_key, label, f"workflow must define terminal stage '{terminal}'")
        _require(bool(stage_by_key[terminal].get("is_terminal")), label, f"stage '{terminal}' must be terminal")
        _require(
            not stage_by_key[terminal].get("is_review_stage", True),
            label,
            f"stage '{terminal}' cannot be a review stage",
        )
    review_stages = sorted(
        (
            stage
            for stage in stages
            if stage.get("is_review_stage", True) and stage["stage_key"] not in _TERMINAL_STAGES
        ),
        key=lambda stage: int(stage.get("sequence") or 0),
    )
    _require(bool(review_stages), label, "workflow requires at least one review stage")
    last_review_key = review_stages[-1]["stage_key"]

    seen: set[tuple[str, str]] = set()
    actions_by_stage: dict[str, set[str]] = {}
    forward_from_last: list[str] = []
    for transition in transitions:
        from_key = transition.get("from_stage_key")
        action = transition.get("action_key")
        to_key = transition.get("to_stage_key")
        _require(from_key in stage_by_key, label, f"transition from unknown stage '{from_key}'")
        _require(
            from_key not in _TERMINAL_STAGES,
            label,
            f"terminal stage '{from_key}' cannot have outgoing transitions",
        )
        _require(action in _REVIEW_ACTIONS, label, f"unknown action_key '{action}'")
        pair = (str(from_key), str(action))
        _require(pair not in seen, label, f"duplicate transition ({from_key}, {action})")
        seen.add(pair)
        if action == "request_correction":
            _require(to_key == CORRECTION_SENTINEL, label, "request_correction must target the correction sentinel")
        elif action == "remark":
            _require(to_key == from_key, label, "remark must self-transition to from_stage_key")
        else:
            _require(
                to_key in stage_by_key,
                label,
                f"transition ({from_key}, {action}) targets unknown stage '{to_key}'",
            )
        roles = transition.get("allowed_role_codes")
        _require(
            isinstance(roles, list) and bool(roles),
            label,
            f"transition ({from_key}, {action}) needs allowed roles",
        )
        for role in roles:
            _require(
                role in _ROLE_CODES and role not in {"STUDENT", "ADMIN"},
                label,
                f"invalid officer role '{role}'",
            )
        if action == "request_correction":
            _require(
                bool(transition.get("requires_correction_items")),
                label,
                "request_correction requires correction items",
            )
            _require(bool(transition.get("requires_reason")), label, "request_correction requires a reason summary")
        if action in {"reject", "recommend_reject"}:
            _require(bool(transition.get("requires_reason")), label, f"{action} requires a reason")
        if action == "remark":
            _require(bool(transition.get("requires_remarks")), label, "remark requires remarks")
        if action == "approve":
            _require(to_key == "APPROVED", label, "approve must transition to APPROVED")
        if action == "reject":
            _require(to_key == "REJECTED", label, "reject must transition to REJECTED")
        if from_key == last_review_key and action == "verify_forward":
            forward_from_last.append(str(to_key))
        actions_by_stage.setdefault(str(from_key), set()).add(str(action))
        condition = transition.get("condition")
        if condition is not None:
            validate_condition(condition)
    last_actions = actions_by_stage.get(str(last_review_key), set())
    _require(
        "approve" in last_actions and "reject" in last_actions,
        label,
        f"last review stage '{last_review_key}' must define approve and reject actions",
    )
    _require(
        not forward_from_last or any(key not in stage_by_key or not stage_by_key[key].get("is_review_stage", True)
                                     for key in forward_from_last),
        label,
        "verify_forward from the last review stage must target a terminal/decision stage",
    )
    for stage in review_stages:
        key = str(stage["stage_key"])
        stage_actions = actions_by_stage.get(key, set())
        outgoing = {
            str(transition.get("action_key"))
            for transition in transitions
            if transition.get("from_stage_key") == key and transition.get("action_key") != "remark"
        }
        _require(bool(outgoing), label, f"review stage '{key}' has no outgoing action")
        if key != last_review_key:
            _require(
                bool({"verify_forward", "recommend_approve", "approve"} & stage_actions),
                label,
                f"review stage '{key}' must forward or decide",
            )


def validate_config(config: Mapping[str, Any]) -> None:
    label = f"{config.get('scheme_code')}/{config.get('academic_year')}/{config.get('version_label')}"
    _require(bool(str(config.get("scheme_code") or "").strip()), label, "scheme_code is required")
    _require(bool(str(config.get("academic_year") or "").strip()), label, "academic_year is required")
    _require(bool(str(config.get("version_label") or "").strip()), label, "version_label is required")
    _parse_date(config.get("guideline_date"), label + " guideline_date")
    effective_from = _parse_date(config.get("effective_from"), label + " effective_from")
    effective_to = _parse_date(config.get("effective_to"), label + " effective_to")
    if effective_from and effective_to:
        _require(effective_from <= effective_to, label, "effective_from must not be after effective_to")

    rules = config.get("rules") or []
    codes: set[tuple[str, str]] = set()
    for rule in rules:
        rlabel = f"{label} rule {rule.get('rule_code')}"
        validate_rule(rule, rlabel)
        key = (str(rule["rule_set"]), str(rule["rule_code"]))
        _require(key not in codes, rlabel, "duplicate (rule_set, rule_code)")
        codes.add(key)
    _require(bool(rules), label, "at least one rule is required")

    fields = config.get("form_fields") or {}
    field_keys: set[tuple[str, str]] = set()
    for app_type, rows in fields.items():
        _require(app_type in _APP_TYPES, label, f"unknown form_fields application type '{app_type}'")
        for row in rows:
            flabel = f"{label} form field {app_type}/{row.get('field_key')}"
            payload = dict(row)
            payload["application_type"] = app_type
            validate_form_field(payload, flabel)
            key = (app_type, str(row["field_key"]))
            _require(key not in field_keys, flabel, "duplicate field_key for application type")
            field_keys.add(key)
    _require(bool(field_keys), label, "at least one form field is required")

    docs = config.get("document_requirements") or []
    _require(bool(docs), label, "at least one document requirement is required")
    doc_keys: set[tuple[str, str]] = set()
    for row in docs:
        dlabel = f"{label} document {row.get('application_type')}/{row.get('slot_key')}"
        validate_document_requirement(row, dlabel)
        key = (str(row["application_type"]), str(row["slot_key"]))
        _require(key not in doc_keys, dlabel, "duplicate (application_type, slot_key)")
        doc_keys.add(key)

    benefits = config.get("benefit_components") or []
    _require(bool(benefits), label, "at least one benefit component is required")
    component_keys: set[str] = set()
    for row in benefits:
        blabel = f"{label} benefit {row.get('component_key')}"
        validate_benefit_component(row, blabel)
        _require(str(row["component_key"]) not in component_keys, blabel, "duplicate component_key")
        component_keys.add(str(row["component_key"]))

    workflow = config.get("workflow")
    _require(isinstance(workflow, Mapping), label, "workflow is required")
    validate_workflow(workflow, label)


def seed_scheme_configs(db: Session, directory: Path | None = None) -> ConfigSeedResult:
    """Insert missing bundled scheme versions.

    A new version is active when the year has no version yet or when it replaces an earlier
    bundled version. It is only a draft once an administrator has managed that year.
    """

    result = ConfigSeedResult(created_labels=[])
    configs = load_configs(directory)
    for config in configs:
        validate_config(config)
    for config in configs:
        scheme_code = str(config["scheme_code"])
        academic_year = str(config["academic_year"])
        version_label = str(config["version_label"])
        scheme = db.scalars(select(Scheme).where(Scheme.code == scheme_code)).first()
        if scheme is None:
            raise ConfigError(f"Scheme catalogue entry '{scheme_code}' is missing; seed reference data first.")
        existing = db.scalars(
            select(SchemeVersion).where(
                SchemeVersion.scheme_id == scheme.id,
                SchemeVersion.academic_year == academic_year,
                SchemeVersion.version_label == version_label,
            )
        ).first()
        if existing is not None:
            continue
        now: datetime = utcnow()
        siblings = db.scalars(
            select(SchemeVersion).where(
                SchemeVersion.scheme_id == scheme.id,
                SchemeVersion.academic_year == academic_year,
            )
        ).all()
        active = next((row for row in siblings if row.status == VersionStatus.ACTIVE.value), None)
        status = str(config.get("status") or VersionStatus.ACTIVE.value)
        supersedes = active is not None and active.created_by is None and status == VersionStatus.ACTIVE.value
        if supersedes:
            # The active version is an earlier bundled one (active versions are immutable, so
            # it is unedited): the corrected bundle replaces it, exactly like an activation.
            active.status = VersionStatus.RETIRED.value
            active.retired_at = now
            db.flush()
        elif siblings:
            # An administrator has taken over this year; never change what is live.
            status = VersionStatus.DRAFT.value
        version = SchemeVersion(
            scheme_id=scheme.id,
            academic_year=academic_year,
            version_label=version_label,
            status=status,
            guideline_title=config.get("guideline_title"),
            guideline_date=_parse_date(config.get("guideline_date"), version_label),
            guideline_url=config.get("guideline_url"),
            source_notes=config.get("source_notes"),
            effective_from=_parse_date(config.get("effective_from"), version_label),
            effective_to=_parse_date(config.get("effective_to"), version_label),
            created_by=None,
            activated_at=now if status == VersionStatus.ACTIVE.value else None,
        )
        db.add(version)
        db.flush()
        if supersedes:
            log_event(
                db,
                action="scheme_version.activated",
                entity_type="scheme_version",
                entity_id=version.id,
                summary=f"Seed activated corrected version {version_label} for {scheme_code} ({academic_year}).",
                metadata={
                    "scheme_code": scheme_code,
                    "academic_year": academic_year,
                    "version_label": version_label,
                    "retired_version_ids": [str(active.id)],
                },
            )

        for rule in config["rules"]:
            db.add(
                SchemeRule(
                    scheme_version_id=version.id,
                    rule_set=rule["rule_set"],
                    rule_code=rule["rule_code"],
                    sequence=int(rule.get("sequence") or 0),
                    name=rule["name"],
                    description=rule.get("description"),
                    field_key=rule["field_key"],
                    operator=rule["operator"],
                    expected_value=rule.get("expected_value"),
                    severity=rule["severity"],
                    failure_result=rule.get("failure_result"),
                    applies_when=rule.get("applies_when"),
                    pass_message=rule.get("pass_message"),
                    fail_message=rule.get("fail_message"),
                    missing_message=rule.get("missing_message"),
                    source_reference=rule.get("source_reference"),
                    notes=rule.get("notes"),
                    policy_sources=rule.get("policy_sources"),
                    is_active=bool(rule.get("is_active", True)),
                )
            )
        for app_type, rows in config["form_fields"].items():
            for row in rows:
                db.add(
                    FormField(
                        scheme_version_id=version.id,
                        application_type=app_type,
                        field_key=row["field_key"],
                        section=row["section"],
                        label=row["label"],
                        input_type=row["input_type"],
                        required=bool(row.get("required", False)),
                        options=row.get("options"),
                        validation=row.get("validation"),
                        help_text=row.get("help_text"),
                        sequence=int(row.get("sequence") or 0),
                        is_active=bool(row.get("is_active", True)),
                    )
                )
        for row in config["document_requirements"]:
            db.add(
                DocumentRequirement(
                    scheme_version_id=version.id,
                    application_type=row["application_type"],
                    slot_key=row["slot_key"],
                    label=row["label"],
                    description=row.get("description"),
                    requirement_type=row["requirement_type"],
                    condition=row.get("condition"),
                    accepted_formats=list(row["accepted_formats"]),
                    max_size_mb=row.get("max_size_mb"),
                    expected_document_type=row.get("expected_document_type"),
                    sequence=int(row.get("sequence") or 0),
                    carry_forward=bool(row.get("carry_forward", False)),
                    ai_validation_policy=row.get("ai_validation_policy"),
                    source_reference=row.get("source_reference"),
                    is_active=bool(row.get("is_active", True)),
                )
            )
        for row in config["benefit_components"]:
            db.add(
                BenefitComponent(
                    scheme_version_id=version.id,
                    component_key=row["component_key"],
                    label=row["label"],
                    calc_kind=row["calc_kind"],
                    applies_to=row.get("applies_to"),
                    rate=Decimal(str(row["rate"])) if row.get("rate") is not None else None,
                    months=Decimal(str(row["months"])) if row.get("months") is not None else None,
                    params=row.get("params"),
                    is_additive=bool(row.get("is_additive", True)),
                    reference_note=row.get("reference_note"),
                    source_reference=row.get("source_reference"),
                    sequence=int(row.get("sequence") or 0),
                    is_active=bool(row.get("is_active", True)),
                )
            )
        workflow_cfg = config["workflow"]
        workflow = WorkflowDefinition(
            scheme_version_id=version.id,
            version_label=str(workflow_cfg.get("version_label") or "v1"),
            status=str(workflow_cfg.get("status") or "active"),
            notes=workflow_cfg.get("notes"),
            student_withdrawal=workflow_cfg.get("student_withdrawal", WithdrawalPolicy.NOT_ALLOWED.value),
        )
        db.add(workflow)
        db.flush()
        for stage in workflow_cfg["stages"]:
            db.add(
                WorkflowStage(
                    workflow_definition_id=workflow.id,
                    stage_key=stage["stage_key"],
                    label=stage["label"],
                    sequence=int(stage.get("sequence") or 0),
                    is_review_stage=bool(stage.get("is_review_stage", True)),
                    is_terminal=bool(stage.get("is_terminal", False)),
                    description=stage.get("description"),
                )
            )
        for transition in workflow_cfg["transitions"]:
            db.add(
                WorkflowTransition(
                    workflow_definition_id=workflow.id,
                    from_stage_key=transition["from_stage_key"],
                    action_key=transition["action_key"],
                    to_stage_key=transition["to_stage_key"],
                    allowed_role_codes=list(transition["allowed_role_codes"]),
                    requires_reason=bool(transition.get("requires_reason", False)),
                    requires_remarks=bool(transition.get("requires_remarks", False)),
                    requires_correction_items=bool(transition.get("requires_correction_items", False)),
                    condition=transition.get("condition"),
                    sequence=int(transition.get("sequence") or 0),
                    is_active=bool(transition.get("is_active", True)),
                )
            )
        db.flush()
        result.versions_created += 1
        result.created_labels.append(f"{scheme_code}:{academic_year}:{version_label}")
    result.versions_total = len(configs)
    return result
