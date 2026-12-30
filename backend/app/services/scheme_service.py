"""Scheme catalogue and versioned configuration service (Phase 4).

Reads power the public catalogue, student discovery and admin screens. Mutations are
draft-only for versioned configuration rows; activation validates the full bundle with the
same validators used by the seed loader, retires the previous active version for the same
scheme and academic year, and records an audit event. Applications bound to old versions
are never modified.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import PROTOTYPE_DISCLAIMER, SchemeStatus, VersionStatus
from app.core.errors import AppError
from app.core.public_text import public_text
from app.db.base import utcnow
from app.models import (
    BenefitComponent,
    DocumentRequirement,
    FormField,
    Scheme,
    SchemeRule,
    SchemeVersion,
    State,
    WorkflowDefinition,
    WorkflowStage,
    WorkflowTransition,
)
from app.schemas.schemes import (
    BenefitComponentCreate,
    BenefitComponentUpdate,
    DocumentRequirementCreate,
    DocumentRequirementUpdate,
    FormFieldCreate,
    FormFieldUpdate,
    RuleCreate,
    RuleUpdate,
    SchemeCreate,
    SchemeUpdate,
    SchemeVersionCreate,
    SchemeVersionUpdate,
    WorkflowIn,
)
from app.seed.scheme_config import (
    validate_benefit_component,
    validate_document_requirement,
    validate_form_field,
    validate_rule,
    validate_workflow,
)
from app.services.audit import log_event

try:  # ConfigError is re-exported by the rules engines package.
    from app.engines.rules.facts import ConfigError
except ImportError:  # pragma: no cover - defensive for package re-organisation
    from app.engines.rules import ConfigError  # type: ignore[no-redef]


@dataclass(frozen=True)
class SchemeActor:
    """Minimal actor context for audit logging (no secrets or raw PII)."""

    user_id: uuid.UUID
    role: str | None = None
    ip: str | None = None
    user_agent: str | None = None


# ---------------------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------------------


def _audit(
    db: Session,
    actor: SchemeActor,
    *,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | str | None,
    summary: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    log_event(
        db,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary,
        actor_user_id=actor.user_id,
        actor_role=actor.role,
        metadata=metadata or {},
        ip=actor.ip,
        user_agent=actor.user_agent,
    )


def _commit(db: Session, conflict_message: str = "The change conflicts with an existing record.") -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError("CONFLICT", conflict_message, 409) from exc


def _validation_error(exc: ConfigError) -> AppError:
    label, _, issue = str(exc).partition(": ")
    return AppError(
        "VALIDATION_ERROR",
        str(exc),
        422,
        details=[{"field": label or "config", "issue": issue or str(exc)}],
    )


def _require_draft(version: SchemeVersion) -> None:
    if version.status != VersionStatus.DRAFT.value:
        raise AppError(
            "INVALID_STATE",
            "Scheme configuration can only be edited while the version is a draft. "
            "Clone the version to a new draft to make changes.",
            409,
            details=[{"field": "status", "issue": f"DRAFT required, got {version.status}"}],
        )


def _require_dates_ordered(*, effective_from: Any, effective_to: Any) -> None:
    if effective_from is not None and effective_to is not None and effective_from > effective_to:
        raise AppError(
            "VALIDATION_ERROR",
            "effective_from must not be after effective_to.",
            422,
            details=[{"field": "effective_from", "issue": "must not be after effective_to"}],
        )


def paginate(items: list[Any], page: int, page_size: int) -> dict[str, Any]:
    total = len(items)
    pages = max(1, (total + page_size - 1) // page_size)
    start = (page - 1) * page_size
    return {
        "items": items[start : start + page_size],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }


# ---------------------------------------------------------------------------------------
# Serializers
# ---------------------------------------------------------------------------------------


def scheme_version_summary(version: SchemeVersion) -> dict[str, Any]:
    return {
        "id": version.id,
        "academic_year": version.academic_year,
        "version_label": version.version_label,
        "status": version.status,
        "guideline_title": version.guideline_title,
        "guideline_date": version.guideline_date,
        "effective_from": version.effective_from,
        "effective_to": version.effective_to,
        "created_at": version.created_at,
        "activated_at": version.activated_at,
        "retired_at": version.retired_at,
    }


def scheme_out(scheme: Scheme, versions: list[SchemeVersion] | None = None) -> dict[str, Any]:
    ordered = sorted(versions or [], key=lambda v: (v.academic_year, v.created_at), reverse=True)
    return {
        "id": scheme.id,
        "code": scheme.code,
        "name": scheme.name,
        "short_name": scheme.short_name,
        "description": scheme.description,
        "academic_level": scheme.academic_level,
        "scheme_type": scheme.scheme_type,
        "ministry": scheme.ministry,
        "guideline_title": scheme.guideline_title,
        "guideline_date": scheme.guideline_date,
        "status": scheme.status,
        "display_order": scheme.display_order,
        "catalogue_note": scheme.catalogue_note,
        "created_at": scheme.created_at,
        "updated_at": scheme.updated_at,
        "versions": [scheme_version_summary(version) for version in ordered],
    }


_RULE_FIELDS = (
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
)


def rule_payload(rule: SchemeRule) -> dict[str, Any]:
    return {field: getattr(rule, field) for field in _RULE_FIELDS}


def rule_out(rule: SchemeRule) -> dict[str, Any]:
    return {
        "id": rule.id,
        "scheme_version_id": rule.scheme_version_id,
        **rule_payload(rule),
        "is_active": rule.is_active,
    }


_FORM_FIELD_FIELDS = (
    "application_type",
    "field_key",
    "section",
    "label",
    "input_type",
    "required",
    "options",
    "validation",
    "help_text",
    "sequence",
)


def form_field_payload(field: FormField) -> dict[str, Any]:
    return {name: getattr(field, name) for name in _FORM_FIELD_FIELDS}


def form_field_out(field: FormField) -> dict[str, Any]:
    data = {
        "id": field.id,
        "scheme_version_id": field.scheme_version_id,
        **form_field_payload(field),
        "is_active": field.is_active,
    }
    if not isinstance(data["options"], list):
        # Versions seeded before options were validated may hold text here; one bad row must
        # not make the whole configuration unreadable.
        data["options"] = None
    return data


def _without_internal_refs(row: dict[str, Any]) -> dict[str, Any]:
    """Copy of an output row with internal project references removed from its prose."""

    prose = ("label", "description", "help_text", "source_reference", "reference_note")
    return {key: public_text(value) if key in prose else value for key, value in row.items()}


_DOCUMENT_FIELDS = (
    "application_type",
    "slot_key",
    "label",
    "description",
    "requirement_type",
    "condition",
    "accepted_formats",
    "max_size_mb",
    "expected_document_type",
    "sequence",
    "carry_forward",
    "ai_validation_policy",
    "source_reference",
)


def document_requirement_payload(doc: DocumentRequirement) -> dict[str, Any]:
    return {name: getattr(doc, name) for name in _DOCUMENT_FIELDS}


def document_requirement_out(doc: DocumentRequirement) -> dict[str, Any]:
    return {
        "id": doc.id,
        "scheme_version_id": doc.scheme_version_id,
        **document_requirement_payload(doc),
        "is_active": doc.is_active,
    }


_BENEFIT_FIELDS = (
    "component_key",
    "label",
    "calc_kind",
    "applies_to",
    "rate",
    "months",
    "params",
    "is_additive",
    "reference_note",
    "source_reference",
    "sequence",
)


def benefit_component_payload(component: BenefitComponent) -> dict[str, Any]:
    return {name: getattr(component, name) for name in _BENEFIT_FIELDS}


def benefit_component_out(component: BenefitComponent) -> dict[str, Any]:
    return {
        "id": component.id,
        "scheme_version_id": component.scheme_version_id,
        **benefit_component_payload(component),
        "is_active": component.is_active,
    }


def workflow_out(
    workflow: WorkflowDefinition,
    stages: list[WorkflowStage],
    transitions: list[WorkflowTransition],
) -> dict[str, Any]:
    return {
        "id": workflow.id,
        "scheme_version_id": workflow.scheme_version_id,
        "version_label": workflow.version_label,
        "status": workflow.status,
        "notes": workflow.notes,
        "student_withdrawal": workflow.student_withdrawal,
        "stages": [
            {
                "id": stage.id,
                "stage_key": stage.stage_key,
                "label": stage.label,
                "sequence": stage.sequence,
                "is_review_stage": stage.is_review_stage,
                "is_terminal": stage.is_terminal,
                "description": stage.description,
            }
            for stage in sorted(stages, key=lambda item: (item.sequence, item.stage_key))
        ],
        "transitions": [
            {
                "id": transition.id,
                "from_stage_key": transition.from_stage_key,
                "action_key": transition.action_key,
                "to_stage_key": transition.to_stage_key,
                "allowed_role_codes": list(transition.allowed_role_codes or []),
                "requires_reason": transition.requires_reason,
                "requires_remarks": transition.requires_remarks,
                "requires_correction_items": transition.requires_correction_items,
                "condition": transition.condition,
                "sequence": transition.sequence,
                "is_active": transition.is_active,
            }
            for transition in sorted(
                transitions,
                key=lambda item: (item.sequence, item.from_stage_key, item.action_key),
            )
        ],
    }


# ---------------------------------------------------------------------------------------
# Queries
# ---------------------------------------------------------------------------------------


def _load_rules(db: Session, version_id: uuid.UUID) -> list[SchemeRule]:
    return list(
        db.scalars(
            select(SchemeRule)
            .where(SchemeRule.scheme_version_id == version_id)
            .order_by(SchemeRule.rule_set, SchemeRule.sequence, SchemeRule.rule_code, SchemeRule.id)
        ).all()
    )


def _load_form_fields(db: Session, version_id: uuid.UUID) -> list[FormField]:
    return list(
        db.scalars(
            select(FormField)
            .where(FormField.scheme_version_id == version_id)
            .order_by(FormField.application_type, FormField.sequence, FormField.field_key, FormField.id)
        ).all()
    )


def _load_document_requirements(db: Session, version_id: uuid.UUID) -> list[DocumentRequirement]:
    return list(
        db.scalars(
            select(DocumentRequirement)
            .where(DocumentRequirement.scheme_version_id == version_id)
            .order_by(
                DocumentRequirement.application_type,
                DocumentRequirement.sequence,
                DocumentRequirement.slot_key,
                DocumentRequirement.id,
            )
        ).all()
    )


def _load_benefit_components(db: Session, version_id: uuid.UUID) -> list[BenefitComponent]:
    return list(
        db.scalars(
            select(BenefitComponent)
            .where(BenefitComponent.scheme_version_id == version_id)
            .order_by(BenefitComponent.sequence, BenefitComponent.component_key, BenefitComponent.id)
        ).all()
    )


def _load_workflow_parts(
    db: Session, workflow: WorkflowDefinition
) -> tuple[list[WorkflowStage], list[WorkflowTransition]]:
    stages = list(
        db.scalars(
            select(WorkflowStage)
            .where(WorkflowStage.workflow_definition_id == workflow.id)
            .order_by(WorkflowStage.sequence, WorkflowStage.stage_key)
        ).all()
    )
    transitions = list(
        db.scalars(
            select(WorkflowTransition)
            .where(WorkflowTransition.workflow_definition_id == workflow.id)
            .order_by(WorkflowTransition.sequence, WorkflowTransition.from_stage_key, WorkflowTransition.action_key)
        ).all()
    )
    return stages, transitions


def _load_workflow(db: Session, version_id: uuid.UUID) -> dict[str, Any] | None:
    workflow = db.scalars(
        select(WorkflowDefinition).where(WorkflowDefinition.scheme_version_id == version_id)
    ).first()
    if workflow is None:
        return None
    stages, transitions = _load_workflow_parts(db, workflow)
    return workflow_out(workflow, stages, transitions)


def get_scheme_or_404(db: Session, scheme_id: uuid.UUID) -> Scheme:
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise AppError("NOT_FOUND", "Scheme not found.", 404)
    return scheme


def get_version_or_404(db: Session, version_id: uuid.UUID) -> SchemeVersion:
    version = db.get(SchemeVersion, version_id)
    if version is None:
        raise AppError("NOT_FOUND", "Scheme version not found.", 404)
    return version


def _get_scheme(db: Session, scheme_id: uuid.UUID) -> Scheme:
    return get_scheme_or_404(db, scheme_id)


def _get_version(db: Session, version_id: uuid.UUID) -> SchemeVersion:
    version = db.get(SchemeVersion, version_id)
    if version is None:
        raise AppError("NOT_FOUND", "Scheme version not found.", 404)
    return version


def version_counts(db: Session, version: SchemeVersion) -> dict[str, int]:
    workflow = db.scalars(
        select(WorkflowDefinition).where(WorkflowDefinition.scheme_version_id == version.id)
    ).first()
    stages: list[WorkflowStage] = []
    transitions: list[WorkflowTransition] = []
    if workflow is not None:
        stages, transitions = _load_workflow_parts(db, workflow)
    return {
        "rules": len(_load_rules(db, version.id)),
        "form_fields": len(_load_form_fields(db, version.id)),
        "document_requirements": len(_load_document_requirements(db, version.id)),
        "benefit_components": len(_load_benefit_components(db, version.id)),
        "workflow_stages": len(stages),
        "workflow_transitions": len(transitions),
    }


def version_out(db: Session, version: SchemeVersion, scheme_code: str | None = None) -> dict[str, Any]:
    if scheme_code is None:
        scheme = db.get(Scheme, version.scheme_id)
        scheme_code = scheme.code if scheme else ""
    return {
        "id": version.id,
        "scheme_id": version.scheme_id,
        "scheme_code": scheme_code,
        "academic_year": version.academic_year,
        "version_label": version.version_label,
        "status": version.status,
        "guideline_title": version.guideline_title,
        "guideline_date": version.guideline_date,
        "guideline_url": version.guideline_url,
        "source_notes": version.source_notes,
        "effective_from": version.effective_from,
        "effective_to": version.effective_to,
        "created_by": version.created_by,
        "created_at": version.created_at,
        "activated_at": version.activated_at,
        "retired_at": version.retired_at,
        "counts": version_counts(db, version),
    }


def version_detail(db: Session, version: SchemeVersion, scheme_code: str | None = None) -> dict[str, Any]:
    data = version_out(db, version, scheme_code)
    data["rules"] = [rule_out(row) for row in _load_rules(db, version.id)]
    data["form_fields"] = [form_field_out(row) for row in _load_form_fields(db, version.id)]
    data["document_requirements"] = [
        document_requirement_out(row) for row in _load_document_requirements(db, version.id)
    ]
    data["benefit_components"] = [
        benefit_component_out(row) for row in _load_benefit_components(db, version.id)
    ]
    data["workflow"] = _load_workflow(db, version.id)
    return data


# ---------------------------------------------------------------------------------------
# Public catalogue and student discovery reads
# ---------------------------------------------------------------------------------------


def _active_versions(db: Session, scheme_id: uuid.UUID) -> list[SchemeVersion]:
    return list(
        db.scalars(
            select(SchemeVersion)
            .where(
                SchemeVersion.scheme_id == scheme_id,
                SchemeVersion.status == VersionStatus.ACTIVE.value,
            )
            .order_by(SchemeVersion.academic_year.desc(), SchemeVersion.activated_at.desc())
        ).all()
    )


def list_public_schemes(db: Session) -> list[dict[str, Any]]:
    schemes = db.scalars(select(Scheme).order_by(Scheme.display_order, Scheme.code)).all()
    items: list[dict[str, Any]] = []
    for scheme in schemes:
        active = _active_versions(db, scheme.id)
        latest = active[0] if active else None
        items.append(
            {
                "code": scheme.code,
                "name": scheme.name,
                "short_name": scheme.short_name,
                "description": scheme.description,
                "academic_level": scheme.academic_level,
                "scheme_type": scheme.scheme_type,
                "ministry": scheme.ministry,
                "status": scheme.status,
                "display_order": scheme.display_order,
                "catalogue_note": scheme.catalogue_note,
                "guideline_title": scheme.guideline_title or (latest.guideline_title if latest else None),
                "guideline_date": scheme.guideline_date or (latest.guideline_date if latest else None),
            }
        )
    return items


def _public_version_summary(db: Session, version: SchemeVersion) -> dict[str, Any]:
    rules = [row for row in _load_rules(db, version.id) if row.is_active]
    benefits = [row for row in _load_benefit_components(db, version.id) if row.is_active]
    docs = [row for row in _load_document_requirements(db, version.id) if row.is_active]
    workflow = _load_workflow(db, version.id)

    def _doc_item(doc: DocumentRequirement) -> dict[str, Any]:
        return {
            "slot_key": doc.slot_key,
            "label": doc.label,
            "description": public_text(doc.description),
            "requirement_type": doc.requirement_type,
            "accepted_formats": list(doc.accepted_formats or []),
            "sequence": doc.sequence,
        }

    checklist: dict[str, list[dict[str, Any]]] = {"fresh": [], "renewal": []}
    for row in sorted(docs, key=lambda item: (item.sequence, item.slot_key)):
        if row.application_type in ("fresh", "both"):
            checklist["fresh"].append(_doc_item(row))
        if row.application_type in ("renewal", "both"):
            checklist["renewal"].append(_doc_item(row))

    return {
        "id": version.id,
        "academic_year": version.academic_year,
        "version_label": version.version_label,
        "guideline_title": version.guideline_title,
        "guideline_date": version.guideline_date,
        "guideline_url": version.guideline_url,
        # Internal configuration notes are for administrators only.
        "source_notes": None,
        "effective_from": version.effective_from,
        "effective_to": version.effective_to,
        "eligibility_summary": [
            {
                "rule_code": row.rule_code,
                "rule_set": row.rule_set,
                "name": row.name,
                "description": public_text(row.description),
                "severity": row.severity,
                "source_reference": public_text(row.source_reference),
            }
            for row in rules
        ],
        "benefits_summary": [
            {
                "component_key": row.component_key,
                "label": row.label,
                "calc_kind": row.calc_kind,
                "rate": row.rate,
                "months": row.months,
                "reference_note": public_text(row.reference_note),
                "source_reference": public_text(row.source_reference),
            }
            for row in benefits
        ],
        "document_checklist": checklist,
        "workflow_summary": (
            [
                {"stage_key": stage["stage_key"], "label": stage["label"], "sequence": stage["sequence"]}
                for stage in workflow["stages"]
            ]
            if workflow
            else []
        ),
    }


def get_public_scheme(db: Session, code: str) -> dict[str, Any]:
    scheme = db.scalars(select(Scheme).where(Scheme.code == code)).first()
    if scheme is None:
        raise AppError("NOT_FOUND", "Scheme not found.", 404)
    if scheme.status != SchemeStatus.ACTIVE.value:
        # Never expose unverified rules, rates or documents for a non-active catalogue entry.
        return {
            "code": scheme.code,
            "name": scheme.name,
            "status": scheme.status,
            "catalogue_note": scheme.catalogue_note,
        }
    active = _active_versions(db, scheme.id)
    latest = active[0] if active else None
    return {
        "code": scheme.code,
        "name": scheme.name,
        "short_name": scheme.short_name,
        "description": scheme.description,
        "academic_level": scheme.academic_level,
        "scheme_type": scheme.scheme_type,
        "ministry": scheme.ministry,
        "status": scheme.status,
        "catalogue_note": scheme.catalogue_note,
        "display_order": scheme.display_order,
        "active_versions": [_public_version_summary(db, version) for version in active],
        "disclaimer": PROTOTYPE_DISCLAIMER,
        "guideline_title": scheme.guideline_title or (latest.guideline_title if latest else None),
        "guideline_date": scheme.guideline_date or (latest.guideline_date if latest else None),
    }


def public_meta(db: Session) -> dict[str, Any]:
    years = list(
        db.scalars(
            select(SchemeVersion.academic_year)
            .where(SchemeVersion.status == VersionStatus.ACTIVE.value)
            .distinct()
            .order_by(SchemeVersion.academic_year.desc())
        ).all()
    )
    states = db.scalars(select(State).order_by(State.name)).all()
    return {
        "academic_years": years,
        "states": [{"code": state.code, "name": state.name} for state in states],
        "disclaimer": PROTOTYPE_DISCLAIMER,
    }


def resolve_open_version(
    db: Session, code: str, *, academic_year: str | None = None
) -> tuple[Scheme, SchemeVersion]:
    scheme = db.scalars(select(Scheme).where(Scheme.code == code)).first()
    if scheme is None:
        raise AppError("NOT_FOUND", "Scheme not found.", 404)
    if scheme.status != SchemeStatus.ACTIVE.value:
        raise AppError(
            "SCHEME_NOT_OPEN",
            "This scheme is not open for applications.",
            409,
            details=[{"field": "scheme_code", "issue": f"Scheme status is '{scheme.status}'."}],
        )
    stmt = select(SchemeVersion).where(
        SchemeVersion.scheme_id == scheme.id,
        SchemeVersion.status == VersionStatus.ACTIVE.value,
    )
    if academic_year is not None:
        stmt = stmt.where(SchemeVersion.academic_year == academic_year)
    version = db.scalars(
        stmt.order_by(SchemeVersion.academic_year.desc(), SchemeVersion.activated_at.desc())
    ).first()
    if version is None:
        raise AppError(
            "NOT_FOUND",
            "No active scheme configuration is available for the requested academic year.",
            404,
            details=[{"field": "academic_year", "issue": academic_year or "no active academic year"}],
        )
    return scheme, version


def _scheme_ref(scheme: Scheme) -> dict[str, Any]:
    return {"code": scheme.code, "name": scheme.name, "short_name": scheme.short_name}


def _version_documents_for(db: Session, version_id: uuid.UUID, application_type: str) -> list[DocumentRequirement]:
    return list(
        db.scalars(
            select(DocumentRequirement)
            .where(
                DocumentRequirement.scheme_version_id == version_id,
                DocumentRequirement.is_active.is_(True),
                DocumentRequirement.application_type.in_([application_type, "both"]),
            )
            .order_by(DocumentRequirement.sequence, DocumentRequirement.slot_key, DocumentRequirement.id)
        ).all()
    )


def get_scheme_config(db: Session, code: str, *, academic_year: str | None, application_type: str) -> dict[str, Any]:
    scheme, version = resolve_open_version(db, code, academic_year=academic_year)
    fields = list(
        db.scalars(
            select(FormField)
            .where(
                FormField.scheme_version_id == version.id,
                FormField.is_active.is_(True),
                FormField.application_type == application_type,
            )
            .order_by(FormField.sequence, FormField.field_key, FormField.id)
        ).all()
    )
    docs = _version_documents_for(db, version.id, application_type)
    benefits = [
        row
        for row in _load_benefit_components(db, version.id)
        if row.is_active
    ]
    workflow = _load_workflow(db, version.id)
    return {
        "scheme_version_id": version.id,
        "scheme": _scheme_ref(scheme),
        "academic_year": version.academic_year,
        "application_type": application_type,
        "version_label": version.version_label,
        "guideline": {
            "title": version.guideline_title,
            "date": version.guideline_date,
            "url": version.guideline_url,
        },
        # Internal configuration notes are for administrators only.
        "source_notes": None,
        "disclaimer": PROTOTYPE_DISCLAIMER,
        "form_fields": [_without_internal_refs(form_field_out(row)) for row in fields],
        "document_requirements": [_without_internal_refs(document_requirement_out(row)) for row in docs],
        "benefit_components": [_without_internal_refs(benefit_component_out(row)) for row in benefits],
        "workflow_summary": (
            [
                {"stage_key": stage["stage_key"], "label": stage["label"], "sequence": stage["sequence"]}
                for stage in workflow["stages"]
            ]
            if workflow
            else []
        ),
    }


def get_document_checklist(
    db: Session, code: str, *, academic_year: str | None, application_type: str
) -> dict[str, Any]:
    scheme, version = resolve_open_version(db, code, academic_year=academic_year)
    docs = _version_documents_for(db, version.id, application_type)
    return {
        "scheme_version_id": version.id,
        "scheme": _scheme_ref(scheme),
        "academic_year": version.academic_year,
        "application_type": application_type,
        "version_label": version.version_label,
        "items": [_without_internal_refs(document_requirement_out(row)) for row in docs],
        "disclaimer": PROTOTYPE_DISCLAIMER,
    }


# ---------------------------------------------------------------------------------------
# Admin: scheme catalogue
# ---------------------------------------------------------------------------------------


def _validate_scheme_state(status: str, description: str | None) -> None:
    if status == SchemeStatus.ACTIVE.value and not (description or "").strip():
        raise AppError(
            "VALIDATION_ERROR",
            "An active scheme requires a description.",
            422,
            details=[{"field": "description", "issue": "required when status is active"}],
        )


def _require_active_version(has_active_version: bool) -> None:
    if not has_active_version:
        raise AppError(
            "VALIDATION_ERROR",
            "A scheme can be active only when it has an active version. Activate a version first.",
            422,
            details=[{"field": "status", "issue": "no active version"}],
        )


def list_schemes_admin(db: Session, *, status: str | None = None) -> list[Scheme]:
    stmt = select(Scheme).order_by(Scheme.display_order, Scheme.code)
    if status is not None:
        stmt = stmt.where(Scheme.status == status)
    return list(db.scalars(stmt).all())


def scheme_versions_for(db: Session, scheme_id: uuid.UUID) -> list[SchemeVersion]:
    return list(
        db.scalars(
            select(SchemeVersion)
            .where(SchemeVersion.scheme_id == scheme_id)
            .order_by(SchemeVersion.academic_year.desc(), SchemeVersion.created_at.desc(), SchemeVersion.version_label)
        ).all()
    )


def create_scheme(db: Session, payload: SchemeCreate, actor: SchemeActor) -> Scheme:
    _validate_scheme_state(payload.status, payload.description)
    if payload.status == SchemeStatus.ACTIVE.value:
        _require_active_version(False)  # a new catalogue entry has no versions yet
    existing = db.scalars(select(Scheme).where(Scheme.code == payload.code)).first()
    if existing is not None:
        raise AppError(
            "CONFLICT",
            f"Scheme code '{payload.code}' already exists.",
            409,
            details=[{"field": "code", "issue": "duplicate"}],
        )
    scheme = Scheme(**payload.model_dump())
    db.add(scheme)
    db.flush()
    _audit(
        db,
        actor,
        action="scheme.created",
        entity_type="scheme",
        entity_id=scheme.id,
        summary=f"Created scheme catalogue entry {scheme.code}.",
        metadata={"code": scheme.code, "status": scheme.status},
    )
    _commit(db)
    db.refresh(scheme)
    return scheme


def update_scheme(db: Session, scheme_id: uuid.UUID, payload: SchemeUpdate, actor: SchemeActor) -> Scheme:
    scheme = _get_scheme(db, scheme_id)
    data = payload.model_dump(exclude_unset=True)
    if "code" in data and data["code"] != scheme.code:
        duplicate = db.scalars(select(Scheme).where(Scheme.code == data["code"], Scheme.id != scheme.id)).first()
        if duplicate is not None:
            raise AppError(
                "CONFLICT",
                f"Scheme code '{data['code']}' already exists.",
                409,
                details=[{"field": "code", "issue": "duplicate"}],
            )
    new_status = data.get("status", scheme.status)
    new_description = data.get("description", scheme.description)
    _validate_scheme_state(new_status, new_description)
    if new_status == SchemeStatus.ACTIVE.value and scheme.status != SchemeStatus.ACTIVE.value:
        _require_active_version(bool(_active_versions(db, scheme.id)))
    if not data:
        return scheme
    for field, value in data.items():
        setattr(scheme, field, value)
    scheme.updated_at = utcnow()
    _audit(
        db,
        actor,
        action="scheme.updated",
        entity_type="scheme",
        entity_id=scheme.id,
        summary=f"Updated scheme catalogue entry {scheme.code}.",
        metadata={"code": scheme.code, "fields": sorted(data)},
    )
    _commit(db)
    db.refresh(scheme)
    return scheme


# ---------------------------------------------------------------------------------------
# Admin: scheme versions
# ---------------------------------------------------------------------------------------


def create_version(
    db: Session, scheme_id: uuid.UUID, payload: SchemeVersionCreate, actor: SchemeActor
) -> SchemeVersion:
    scheme = _get_scheme(db, scheme_id)
    duplicate = db.scalars(
        select(SchemeVersion).where(
            SchemeVersion.scheme_id == scheme.id,
            SchemeVersion.academic_year == payload.academic_year,
            SchemeVersion.version_label == payload.version_label,
        )
    ).first()
    if duplicate is not None:
        raise AppError(
            "CONFLICT",
            f"Version '{payload.version_label}' already exists for {payload.academic_year}.",
            409,
            details=[{"field": "version_label", "issue": "duplicate"}],
        )

    data = payload.model_dump(exclude_unset=True)
    source_id = data.pop("clone_from_version_id", None)
    source: SchemeVersion | None = None
    if source_id is not None:
        source = db.get(SchemeVersion, source_id)
        if source is None:
            raise AppError("NOT_FOUND", "Clone source version not found.", 404)
        if source.scheme_id != scheme.id:
            raise AppError(
                "VALIDATION_ERROR",
                "Clone source version belongs to a different scheme.",
                422,
                details=[{"field": "clone_from_version_id", "issue": "must belong to the same scheme"}],
            )
        for field in (
            "guideline_title",
            "guideline_date",
            "guideline_url",
            "source_notes",
            "effective_from",
            "effective_to",
        ):
            if data.get(field) is None:
                data[field] = getattr(source, field)

    data.setdefault("academic_year", payload.academic_year)
    data.setdefault("version_label", payload.version_label)
    _require_dates_ordered(
        effective_from=data.get("effective_from"),
        effective_to=data.get("effective_to"),
    )
    version = SchemeVersion(
        scheme_id=scheme.id,
        academic_year=payload.academic_year,
        version_label=payload.version_label,
        status=VersionStatus.DRAFT.value,
        guideline_title=data.get("guideline_title"),
        guideline_date=data.get("guideline_date"),
        guideline_url=data.get("guideline_url"),
        source_notes=data.get("source_notes"),
        effective_from=data.get("effective_from"),
        effective_to=data.get("effective_to"),
        created_by=actor.user_id,
        created_at=utcnow(),
    )
    db.add(version)
    db.flush()

    if source is not None:
        for rule in _load_rules(db, source.id):
            db.add(
                SchemeRule(
                    scheme_version_id=version.id,
                    rule_set=rule.rule_set,
                    rule_code=rule.rule_code,
                    sequence=rule.sequence,
                    name=rule.name,
                    description=rule.description,
                    field_key=rule.field_key,
                    operator=rule.operator,
                    expected_value=rule.expected_value,
                    severity=rule.severity,
                    failure_result=rule.failure_result,
                    applies_when=rule.applies_when,
                    pass_message=rule.pass_message,
                    fail_message=rule.fail_message,
                    missing_message=rule.missing_message,
                    source_reference=rule.source_reference,
                    notes=rule.notes,
                    policy_sources=rule.policy_sources,
                    is_active=rule.is_active,
                )
            )
        for field in _load_form_fields(db, source.id):
            db.add(
                FormField(
                    scheme_version_id=version.id,
                    application_type=field.application_type,
                    field_key=field.field_key,
                    section=field.section,
                    label=field.label,
                    input_type=field.input_type,
                    required=field.required,
                    options=field.options,
                    validation=field.validation,
                    help_text=field.help_text,
                    sequence=field.sequence,
                    is_active=field.is_active,
                )
            )
        for doc in _load_document_requirements(db, source.id):
            db.add(
                DocumentRequirement(
                    scheme_version_id=version.id,
                    application_type=doc.application_type,
                    slot_key=doc.slot_key,
                    label=doc.label,
                    description=doc.description,
                    requirement_type=doc.requirement_type,
                    condition=doc.condition,
                    accepted_formats=list(doc.accepted_formats or []),
                    max_size_mb=doc.max_size_mb,
                    expected_document_type=doc.expected_document_type,
                    sequence=doc.sequence,
                    carry_forward=doc.carry_forward,
                    ai_validation_policy=doc.ai_validation_policy,
                    source_reference=doc.source_reference,
                    is_active=doc.is_active,
                )
            )
        for component in _load_benefit_components(db, source.id):
            db.add(
                BenefitComponent(
                    scheme_version_id=version.id,
                    component_key=component.component_key,
                    label=component.label,
                    calc_kind=component.calc_kind,
                    applies_to=component.applies_to,
                    rate=component.rate,
                    months=component.months,
                    params=component.params,
                    is_additive=component.is_additive,
                    reference_note=component.reference_note,
                    source_reference=component.source_reference,
                    sequence=component.sequence,
                    is_active=component.is_active,
                )
            )
        source_workflow = db.scalars(
            select(WorkflowDefinition).where(WorkflowDefinition.scheme_version_id == source.id)
        ).first()
        if source_workflow is not None:
            source_stages, source_transitions = _load_workflow_parts(db, source_workflow)
            workflow = WorkflowDefinition(
                scheme_version_id=version.id,
                version_label=source_workflow.version_label,
                status=source_workflow.status,
                notes=source_workflow.notes,
                student_withdrawal=source_workflow.student_withdrawal,
            )
            db.add(workflow)
            db.flush()
            for stage in source_stages:
                db.add(
                    WorkflowStage(
                        workflow_definition_id=workflow.id,
                        stage_key=stage.stage_key,
                        label=stage.label,
                        sequence=stage.sequence,
                        is_review_stage=stage.is_review_stage,
                        is_terminal=stage.is_terminal,
                        description=stage.description,
                    )
                )
            for transition in source_transitions:
                db.add(
                    WorkflowTransition(
                        workflow_definition_id=workflow.id,
                        from_stage_key=transition.from_stage_key,
                        action_key=transition.action_key,
                        to_stage_key=transition.to_stage_key,
                        allowed_role_codes=list(transition.allowed_role_codes or []),
                        requires_reason=transition.requires_reason,
                        requires_remarks=transition.requires_remarks,
                        requires_correction_items=transition.requires_correction_items,
                        condition=transition.condition,
                        sequence=transition.sequence,
                        is_active=transition.is_active,
                    )
                )
        db.flush()

    _audit(
        db,
        actor,
        action="scheme_version.created",
        entity_type="scheme_version",
        entity_id=version.id,
        summary=(
            f"Created draft version {version.version_label} for {scheme.code} ({version.academic_year})"
            + (f" cloned from {source.version_label}." if source is not None else ".")
        ),
        metadata={
            "scheme_code": scheme.code,
            "academic_year": version.academic_year,
            "version_label": version.version_label,
            "clone_from_version_id": str(source.id) if source is not None else None,
        },
    )
    _commit(db, "A version with this academic year and label already exists.")
    db.refresh(version)
    return version


def update_version_metadata(
    db: Session, version_id: uuid.UUID, payload: SchemeVersionUpdate, actor: SchemeActor
) -> SchemeVersion:
    version = _get_version(db, version_id)
    _require_draft(version)
    data = payload.model_dump(exclude_unset=True)
    effective_from = data.get("effective_from", version.effective_from)
    effective_to = data.get("effective_to", version.effective_to)
    _require_dates_ordered(effective_from=effective_from, effective_to=effective_to)
    for field, value in data.items():
        setattr(version, field, value)
    _audit(
        db,
        actor,
        action="scheme_version.updated",
        entity_type="scheme_version",
        entity_id=version.id,
        summary=f"Updated metadata for draft version {version.version_label}.",
        metadata={"fields": sorted(data)},
    )
    _commit(db)
    db.refresh(version)
    return version


def _activation_issues(db: Session, version: SchemeVersion) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []

    rules = [row for row in _load_rules(db, version.id) if row.is_active]
    if not rules:
        issues.append({"field": "rules", "issue": "At least one active rule is required."})
    present_sets = {row.rule_set for row in rules}
    for rule_set in ("eligibility", "renewal"):
        if rule_set not in present_sets:
            issues.append(
                {"field": "rules", "issue": f"At least one active '{rule_set}' rule is required."}
            )
    for rule in rules:
        try:
            validate_rule(rule_payload(rule), f"rule {rule.rule_code}")
        except ConfigError as exc:
            issues.append({"field": f"rules.{rule.rule_code}", "issue": str(exc)})

    fields = [row for row in _load_form_fields(db, version.id) if row.is_active]
    for application_type in ("fresh", "renewal"):
        if not any(row.application_type == application_type for row in fields):
            issues.append(
                {
                    "field": "form_fields",
                    "issue": f"At least one active form field is required for '{application_type}' applications.",
                }
            )
    for field in fields:
        try:
            validate_form_field(form_field_payload(field), f"form field {field.application_type}/{field.field_key}")
        except ConfigError as exc:
            issues.append({"field": f"form_fields.{field.application_type}.{field.field_key}", "issue": str(exc)})

    docs = [row for row in _load_document_requirements(db, version.id) if row.is_active]
    for application_type in ("fresh", "renewal"):
        if not any(row.application_type in (application_type, "both") for row in docs):
            issues.append(
                {
                    "field": "document_requirements",
                    "issue": (
                        "At least one active document requirement is required for "
                        f"'{application_type}' applications."
                    ),
                }
            )
    for doc in docs:
        try:
            validate_document_requirement(
                document_requirement_payload(doc), f"document requirement {doc.application_type}/{doc.slot_key}"
            )
        except ConfigError as exc:
            issues.append({"field": f"document_requirements.{doc.slot_key}", "issue": str(exc)})

    benefits = [row for row in _load_benefit_components(db, version.id) if row.is_active]
    if not benefits:
        issues.append({"field": "benefit_components", "issue": "At least one active benefit component is required."})
    for component in benefits:
        try:
            validate_benefit_component(
                benefit_component_payload(component), f"benefit component {component.component_key}"
            )
        except ConfigError as exc:
            issues.append({"field": f"benefit_components.{component.component_key}", "issue": str(exc)})

    workflow = db.scalars(
        select(WorkflowDefinition).where(WorkflowDefinition.scheme_version_id == version.id)
    ).first()
    if workflow is None:
        issues.append({"field": "workflow", "issue": "A workflow definition is required."})
    else:
        stages, transitions = _load_workflow_parts(db, workflow)
        workflow_payload = {
            "stages": [
                {
                    "stage_key": stage.stage_key,
                    "label": stage.label,
                    "sequence": stage.sequence,
                    "is_review_stage": stage.is_review_stage,
                    "is_terminal": stage.is_terminal,
                    "description": stage.description,
                }
                for stage in stages
            ],
            "transitions": [
                {
                    "from_stage_key": transition.from_stage_key,
                    "action_key": transition.action_key,
                    "to_stage_key": transition.to_stage_key,
                    "allowed_role_codes": list(transition.allowed_role_codes or []),
                    "requires_reason": transition.requires_reason,
                    "requires_remarks": transition.requires_remarks,
                    "requires_correction_items": transition.requires_correction_items,
                    "condition": transition.condition,
                    "sequence": transition.sequence,
                }
                for transition in transitions
                if transition.is_active
            ],
        }
        try:
            validate_workflow(workflow_payload, "workflow")
        except ConfigError as exc:
            issues.append({"field": "workflow", "issue": str(exc)})
    return issues


def activate_version(db: Session, version_id: uuid.UUID, actor: SchemeActor) -> SchemeVersion:
    version = _get_version(db, version_id)
    if version.status != VersionStatus.DRAFT.value:
        raise AppError(
            "INVALID_STATE",
            "Only draft versions can be activated.",
            409,
            details=[{"field": "status", "issue": f"DRAFT required, got {version.status}"}],
        )
    issues = _activation_issues(db, version)
    if issues:
        raise AppError(
            "VALIDATION_ERROR",
            "Scheme version is incomplete and cannot be activated.",
            422,
            details=issues,
        )
    now: datetime = utcnow()
    previous_ids = list(
        db.scalars(
            select(SchemeVersion.id).where(
                SchemeVersion.scheme_id == version.scheme_id,
                SchemeVersion.academic_year == version.academic_year,
                SchemeVersion.status == VersionStatus.ACTIVE.value,
                SchemeVersion.id != version.id,
            )
        ).all()
    )
    if previous_ids:
        # Retire first so the partial unique index "one active per scheme/year" holds.
        db.execute(
            update(SchemeVersion)
            .where(SchemeVersion.id.in_(previous_ids))
            .values(status=VersionStatus.RETIRED.value, retired_at=now)
        )
        db.flush()
    version.status = VersionStatus.ACTIVE.value
    version.activated_at = now
    db.flush()
    scheme = db.get(Scheme, version.scheme_id)
    _audit(
        db,
        actor,
        action="scheme_version.activated",
        entity_type="scheme_version",
        entity_id=version.id,
        summary=(
            f"Activated version {version.version_label} for {scheme.code if scheme else version.scheme_id} "
            f"({version.academic_year})."
        ),
        metadata={
            "scheme_code": scheme.code if scheme else None,
            "academic_year": version.academic_year,
            "version_label": version.version_label,
            "retired_version_ids": [str(item) for item in previous_ids],
        },
    )
    _commit(db)
    db.refresh(version)
    return version


def retire_version(db: Session, version_id: uuid.UUID, actor: SchemeActor) -> SchemeVersion:
    version = _get_version(db, version_id)
    if version.status != VersionStatus.ACTIVE.value:
        raise AppError(
            "INVALID_STATE",
            "Only active versions can be retired.",
            409,
            details=[{"field": "status", "issue": f"ACTIVE required, got {version.status}"}],
        )
    scheme = db.get(Scheme, version.scheme_id)
    if (
        scheme is not None
        and scheme.status == SchemeStatus.ACTIVE.value
        and not any(row.id != version.id for row in _active_versions(db, scheme.id))
    ):
        raise AppError(
            "INVALID_STATE",
            "This is the scheme's only active version. Activate a replacement, or set the scheme "
            "to inactive, before retiring it.",
            409,
            details=[{"field": "status", "issue": "only active version of an active scheme"}],
        )
    version.status = VersionStatus.RETIRED.value
    version.retired_at = utcnow()
    db.flush()
    _audit(
        db,
        actor,
        action="scheme_version.retired",
        entity_type="scheme_version",
        entity_id=version.id,
        summary=(
            f"Retired version {version.version_label} for {scheme.code if scheme else version.scheme_id} "
            f"({version.academic_year})."
        ),
        metadata={
            "scheme_code": scheme.code if scheme else None,
            "academic_year": version.academic_year,
            "version_label": version.version_label,
        },
    )
    _commit(db)
    db.refresh(version)
    return version


# ---------------------------------------------------------------------------------------
# Admin: rules CRUD
# ---------------------------------------------------------------------------------------


def create_rule(db: Session, version_id: uuid.UUID, payload: RuleCreate, actor: SchemeActor) -> SchemeRule:
    version = _get_version(db, version_id)
    _require_draft(version)
    data = payload.model_dump()
    try:
        validate_rule(data, f"rule {payload.rule_code}")
    except ConfigError as exc:
        raise _validation_error(exc) from exc
    duplicate = db.scalars(
        select(SchemeRule).where(
            SchemeRule.scheme_version_id == version.id,
            SchemeRule.rule_set == payload.rule_set,
            SchemeRule.rule_code == payload.rule_code,
        )
    ).first()
    if duplicate is not None:
        raise AppError(
            "CONFLICT",
            f"Rule code '{payload.rule_code}' already exists in rule set '{payload.rule_set}'.",
            409,
            details=[{"field": "rule_code", "issue": "duplicate"}],
        )
    rule = SchemeRule(scheme_version_id=version.id, **data)
    db.add(rule)
    db.flush()
    _audit(
        db,
        actor,
        action="scheme_rule.created",
        entity_type="scheme_rule",
        entity_id=rule.id,
        summary=f"Added rule {rule.rule_code} to draft version {version.version_label}.",
        metadata={"scheme_version_id": str(version.id), "rule_set": rule.rule_set, "rule_code": rule.rule_code},
    )
    _commit(db, "A rule with this code already exists in the rule set.")
    db.refresh(rule)
    return rule


def update_rule(db: Session, rule_id: uuid.UUID, payload: RuleUpdate, actor: SchemeActor) -> SchemeRule:
    rule = db.get(SchemeRule, rule_id)
    if rule is None:
        raise AppError("NOT_FOUND", "Rule not found.", 404)
    version = _get_version(db, rule.scheme_version_id)
    _require_draft(version)
    data = payload.model_dump(exclude_unset=True)
    if not data:
        return rule
    merged = rule_payload(rule)
    merged.update(data)
    try:
        validate_rule(merged, f"rule {merged.get('rule_code')}")
    except ConfigError as exc:
        raise _validation_error(exc) from exc
    if "rule_set" in data or "rule_code" in data:
        duplicate = db.scalars(
            select(SchemeRule).where(
                SchemeRule.scheme_version_id == version.id,
                SchemeRule.rule_set == merged["rule_set"],
                SchemeRule.rule_code == merged["rule_code"],
                SchemeRule.id != rule.id,
            )
        ).first()
        if duplicate is not None:
            raise AppError(
                "CONFLICT",
                f"Rule code '{merged['rule_code']}' already exists in rule set '{merged['rule_set']}'.",
                409,
                details=[{"field": "rule_code", "issue": "duplicate"}],
            )
    for field, value in data.items():
        setattr(rule, field, value)
    _audit(
        db,
        actor,
        action="scheme_rule.updated",
        entity_type="scheme_rule",
        entity_id=rule.id,
        summary=f"Updated rule {rule.rule_code} in draft version {version.version_label}.",
        metadata={"scheme_version_id": str(version.id), "fields": sorted(data)},
    )
    _commit(db, "A rule with this code already exists in the rule set.")
    db.refresh(rule)
    return rule


def deactivate_rule(db: Session, rule_id: uuid.UUID, actor: SchemeActor) -> SchemeRule:
    rule = db.get(SchemeRule, rule_id)
    if rule is None:
        raise AppError("NOT_FOUND", "Rule not found.", 404)
    version = _get_version(db, rule.scheme_version_id)
    _require_draft(version)
    if rule.is_active:
        rule.is_active = False
        _audit(
            db,
            actor,
            action="scheme_rule.deactivated",
            entity_type="scheme_rule",
            entity_id=rule.id,
            summary=f"Deactivated rule {rule.rule_code} in draft version {version.version_label}.",
            metadata={"scheme_version_id": str(version.id), "rule_code": rule.rule_code},
        )
        _commit(db)
        db.refresh(rule)
    return rule


# ---------------------------------------------------------------------------------------
# Admin: form fields CRUD
# ---------------------------------------------------------------------------------------


def create_form_field(
    db: Session, version_id: uuid.UUID, payload: FormFieldCreate, actor: SchemeActor
) -> FormField:
    version = _get_version(db, version_id)
    _require_draft(version)
    data = payload.model_dump()
    try:
        validate_form_field(data, f"form field {payload.application_type}/{payload.field_key}")
    except ConfigError as exc:
        raise _validation_error(exc) from exc
    duplicate = db.scalars(
        select(FormField).where(
            FormField.scheme_version_id == version.id,
            FormField.application_type == payload.application_type,
            FormField.field_key == payload.field_key,
        )
    ).first()
    if duplicate is not None:
        raise AppError(
            "CONFLICT",
            f"Form field '{payload.field_key}' already exists for '{payload.application_type}' applications.",
            409,
            details=[{"field": "field_key", "issue": "duplicate"}],
        )
    field = FormField(scheme_version_id=version.id, **data)
    db.add(field)
    db.flush()
    _audit(
        db,
        actor,
        action="scheme_form_field.created",
        entity_type="form_field",
        entity_id=field.id,
        summary=f"Added form field {field.field_key} to draft version {version.version_label}.",
        metadata={"scheme_version_id": str(version.id), "field_key": field.field_key},
    )
    _commit(db, "A form field with this key already exists for the application type.")
    db.refresh(field)
    return field


def update_form_field(
    db: Session, field_id: uuid.UUID, payload: FormFieldUpdate, actor: SchemeActor
) -> FormField:
    field = db.get(FormField, field_id)
    if field is None:
        raise AppError("NOT_FOUND", "Form field not found.", 404)
    version = _get_version(db, field.scheme_version_id)
    _require_draft(version)
    data = payload.model_dump(exclude_unset=True)
    if not data:
        return field
    merged = form_field_payload(field)
    merged.update(data)
    try:
        validate_form_field(merged, f"form field {merged.get('application_type')}/{merged.get('field_key')}")
    except ConfigError as exc:
        raise _validation_error(exc) from exc
    if "application_type" in data or "field_key" in data:
        duplicate = db.scalars(
            select(FormField).where(
                FormField.scheme_version_id == version.id,
                FormField.application_type == merged["application_type"],
                FormField.field_key == merged["field_key"],
                FormField.id != field.id,
            )
        ).first()
        if duplicate is not None:
            raise AppError(
                "CONFLICT",
                f"Form field '{merged['field_key']}' already exists for '{merged['application_type']}' applications.",
                409,
                details=[{"field": "field_key", "issue": "duplicate"}],
            )
    for name, value in data.items():
        setattr(field, name, value)
    _audit(
        db,
        actor,
        action="scheme_form_field.updated",
        entity_type="form_field",
        entity_id=field.id,
        summary=f"Updated form field {field.field_key} in draft version {version.version_label}.",
        metadata={"scheme_version_id": str(version.id), "fields": sorted(data)},
    )
    _commit(db, "A form field with this key already exists for the application type.")
    db.refresh(field)
    return field


def deactivate_form_field(db: Session, field_id: uuid.UUID, actor: SchemeActor) -> FormField:
    field = db.get(FormField, field_id)
    if field is None:
        raise AppError("NOT_FOUND", "Form field not found.", 404)
    version = _get_version(db, field.scheme_version_id)
    _require_draft(version)
    if field.is_active:
        field.is_active = False
        _audit(
            db,
            actor,
            action="scheme_form_field.deactivated",
            entity_type="form_field",
            entity_id=field.id,
            summary=f"Deactivated form field {field.field_key} in draft version {version.version_label}.",
            metadata={"scheme_version_id": str(version.id), "field_key": field.field_key},
        )
        _commit(db)
        db.refresh(field)
    return field


# ---------------------------------------------------------------------------------------
# Admin: document requirements CRUD
# ---------------------------------------------------------------------------------------


def create_document_requirement(
    db: Session, version_id: uuid.UUID, payload: DocumentRequirementCreate, actor: SchemeActor
) -> DocumentRequirement:
    version = _get_version(db, version_id)
    _require_draft(version)
    data = payload.model_dump()
    try:
        validate_document_requirement(data, f"document requirement {payload.application_type}/{payload.slot_key}")
    except ConfigError as exc:
        raise _validation_error(exc) from exc
    duplicate = db.scalars(
        select(DocumentRequirement).where(
            DocumentRequirement.scheme_version_id == version.id,
            DocumentRequirement.application_type == payload.application_type,
            DocumentRequirement.slot_key == payload.slot_key,
        )
    ).first()
    if duplicate is not None:
        raise AppError(
            "CONFLICT",
            f"Document slot '{payload.slot_key}' already exists for '{payload.application_type}' applications.",
            409,
            details=[{"field": "slot_key", "issue": "duplicate"}],
        )
    doc = DocumentRequirement(scheme_version_id=version.id, **data)
    db.add(doc)
    db.flush()
    _audit(
        db,
        actor,
        action="scheme_document_requirement.created",
        entity_type="document_requirement",
        entity_id=doc.id,
        summary=f"Added document requirement {doc.slot_key} to draft version {version.version_label}.",
        metadata={"scheme_version_id": str(version.id), "slot_key": doc.slot_key},
    )
    _commit(db, "A document requirement with this slot already exists for the application type.")
    db.refresh(doc)
    return doc


def update_document_requirement(
    db: Session, requirement_id: uuid.UUID, payload: DocumentRequirementUpdate, actor: SchemeActor
) -> DocumentRequirement:
    doc = db.get(DocumentRequirement, requirement_id)
    if doc is None:
        raise AppError("NOT_FOUND", "Document requirement not found.", 404)
    version = _get_version(db, doc.scheme_version_id)
    _require_draft(version)
    data = payload.model_dump(exclude_unset=True)
    if not data:
        return doc
    merged = document_requirement_payload(doc)
    merged.update(data)
    try:
        validate_document_requirement(
            merged, f"document requirement {merged.get('application_type')}/{merged.get('slot_key')}"
        )
    except ConfigError as exc:
        raise _validation_error(exc) from exc
    if "application_type" in data or "slot_key" in data:
        duplicate = db.scalars(
            select(DocumentRequirement).where(
                DocumentRequirement.scheme_version_id == version.id,
                DocumentRequirement.application_type == merged["application_type"],
                DocumentRequirement.slot_key == merged["slot_key"],
                DocumentRequirement.id != doc.id,
            )
        ).first()
        if duplicate is not None:
            raise AppError(
                "CONFLICT",
                f"Document slot '{merged['slot_key']}' already exists for '{merged['application_type']}' applications.",
                409,
                details=[{"field": "slot_key", "issue": "duplicate"}],
            )
    for name, value in data.items():
        setattr(doc, name, value)
    _audit(
        db,
        actor,
        action="scheme_document_requirement.updated",
        entity_type="document_requirement",
        entity_id=doc.id,
        summary=f"Updated document requirement {doc.slot_key} in draft version {version.version_label}.",
        metadata={"scheme_version_id": str(version.id), "fields": sorted(data)},
    )
    _commit(db, "A document requirement with this slot already exists for the application type.")
    db.refresh(doc)
    return doc


def deactivate_document_requirement(db: Session, requirement_id: uuid.UUID, actor: SchemeActor) -> DocumentRequirement:
    doc = db.get(DocumentRequirement, requirement_id)
    if doc is None:
        raise AppError("NOT_FOUND", "Document requirement not found.", 404)
    version = _get_version(db, doc.scheme_version_id)
    _require_draft(version)
    if doc.is_active:
        doc.is_active = False
        _audit(
            db,
            actor,
            action="scheme_document_requirement.deactivated",
            entity_type="document_requirement",
            entity_id=doc.id,
            summary=f"Deactivated document requirement {doc.slot_key} in draft version {version.version_label}.",
            metadata={"scheme_version_id": str(version.id), "slot_key": doc.slot_key},
        )
        _commit(db)
        db.refresh(doc)
    return doc


# ---------------------------------------------------------------------------------------
# Admin: benefit components CRUD
# ---------------------------------------------------------------------------------------


def _decimal_or_none(value: Any) -> Decimal | None:
    if value is None:
        return None
    return value if isinstance(value, Decimal) else Decimal(str(value))


def create_benefit_component(
    db: Session, version_id: uuid.UUID, payload: BenefitComponentCreate, actor: SchemeActor
) -> BenefitComponent:
    version = _get_version(db, version_id)
    _require_draft(version)
    data = payload.model_dump()
    try:
        validate_benefit_component(data, f"benefit component {payload.component_key}")
    except ConfigError as exc:
        raise _validation_error(exc) from exc
    duplicate = db.scalars(
        select(BenefitComponent).where(
            BenefitComponent.scheme_version_id == version.id,
            BenefitComponent.component_key == payload.component_key,
        )
    ).first()
    if duplicate is not None:
        raise AppError(
            "CONFLICT",
            f"Benefit component '{payload.component_key}' already exists in this version.",
            409,
            details=[{"field": "component_key", "issue": "duplicate"}],
        )
    component = BenefitComponent(
        scheme_version_id=version.id,
        component_key=data["component_key"],
        label=data["label"],
        calc_kind=data["calc_kind"],
        applies_to=data["applies_to"],
        rate=_decimal_or_none(data["rate"]),
        months=_decimal_or_none(data["months"]),
        params=data["params"],
        is_additive=data["is_additive"],
        reference_note=data["reference_note"],
        source_reference=data["source_reference"],
        sequence=data["sequence"],
    )
    db.add(component)
    db.flush()
    _audit(
        db,
        actor,
        action="scheme_benefit_component.created",
        entity_type="benefit_component",
        entity_id=component.id,
        summary=f"Added benefit component {component.component_key} to draft version {version.version_label}.",
        metadata={"scheme_version_id": str(version.id), "component_key": component.component_key},
    )
    _commit(db, "A benefit component with this key already exists in this version.")
    db.refresh(component)
    return component


def update_benefit_component(
    db: Session, component_id: uuid.UUID, payload: BenefitComponentUpdate, actor: SchemeActor
) -> BenefitComponent:
    component = db.get(BenefitComponent, component_id)
    if component is None:
        raise AppError("NOT_FOUND", "Benefit component not found.", 404)
    version = _get_version(db, component.scheme_version_id)
    _require_draft(version)
    data = payload.model_dump(exclude_unset=True)
    if not data:
        return component
    merged = benefit_component_payload(component)
    merged.update(data)
    try:
        validate_benefit_component(merged, f"benefit component {merged.get('component_key')}")
    except ConfigError as exc:
        raise _validation_error(exc) from exc
    if "component_key" in data and data["component_key"] != component.component_key:
        duplicate = db.scalars(
            select(BenefitComponent).where(
                BenefitComponent.scheme_version_id == version.id,
                BenefitComponent.component_key == data["component_key"],
                BenefitComponent.id != component.id,
            )
        ).first()
        if duplicate is not None:
            raise AppError(
                "CONFLICT",
                f"Benefit component '{data['component_key']}' already exists in this version.",
                409,
                details=[{"field": "component_key", "issue": "duplicate"}],
            )
    for name, value in data.items():
        if name in ("rate", "months"):
            value = _decimal_or_none(value)
        setattr(component, name, value)
    _audit(
        db,
        actor,
        action="scheme_benefit_component.updated",
        entity_type="benefit_component",
        entity_id=component.id,
        summary=f"Updated benefit component {component.component_key} in draft version {version.version_label}.",
        metadata={"scheme_version_id": str(version.id), "fields": sorted(data)},
    )
    _commit(db, "A benefit component with this key already exists in this version.")
    db.refresh(component)
    return component


def deactivate_benefit_component(db: Session, component_id: uuid.UUID, actor: SchemeActor) -> BenefitComponent:
    component = db.get(BenefitComponent, component_id)
    if component is None:
        raise AppError("NOT_FOUND", "Benefit component not found.", 404)
    version = _get_version(db, component.scheme_version_id)
    _require_draft(version)
    if component.is_active:
        component.is_active = False
        _audit(
            db,
            actor,
            action="scheme_benefit_component.deactivated",
            entity_type="benefit_component",
            entity_id=component.id,
            summary=(
                f"Deactivated benefit component {component.component_key} "
                f"in draft version {version.version_label}."
            ),
            metadata={"scheme_version_id": str(version.id), "component_key": component.component_key},
        )
        _commit(db)
        db.refresh(component)
    return component


# ---------------------------------------------------------------------------------------
# Admin: workflow
# ---------------------------------------------------------------------------------------


def get_workflow_admin(db: Session, version_id: uuid.UUID) -> dict[str, Any]:
    version = _get_version(db, version_id)
    workflow = _load_workflow(db, version.id)
    if workflow is None:
        raise AppError("NOT_FOUND", "Workflow definition not found.", 404)
    return workflow


def replace_workflow(db: Session, version_id: uuid.UUID, payload: WorkflowIn, actor: SchemeActor) -> dict[str, Any]:
    version = _get_version(db, version_id)
    _require_draft(version)
    data = payload.model_dump()
    workflow_payload = {"stages": data["stages"], "transitions": data["transitions"]}
    try:
        validate_workflow(workflow_payload, "workflow")
    except ConfigError as exc:
        raise _validation_error(exc) from exc

    existing = db.scalars(
        select(WorkflowDefinition).where(WorkflowDefinition.scheme_version_id == version.id)
    ).first()
    if existing is not None:
        db.execute(delete(WorkflowTransition).where(WorkflowTransition.workflow_definition_id == existing.id))
        db.execute(delete(WorkflowStage).where(WorkflowStage.workflow_definition_id == existing.id))
        db.delete(existing)
        db.flush()
    workflow = WorkflowDefinition(
        scheme_version_id=version.id,
        version_label=payload.version_label,
        status=payload.status,
        notes=payload.notes,
        student_withdrawal=payload.student_withdrawal,
    )
    db.add(workflow)
    db.flush()
    for stage in data["stages"]:
        db.add(
            WorkflowStage(
                workflow_definition_id=workflow.id,
                stage_key=stage["stage_key"],
                label=stage["label"],
                sequence=stage["sequence"],
                is_review_stage=stage["is_review_stage"],
                is_terminal=stage["is_terminal"],
                description=stage["description"],
            )
        )
    for transition in data["transitions"]:
        db.add(
            WorkflowTransition(
                workflow_definition_id=workflow.id,
                from_stage_key=transition["from_stage_key"],
                action_key=transition["action_key"],
                to_stage_key=transition["to_stage_key"],
                allowed_role_codes=list(transition["allowed_role_codes"]),
                requires_reason=transition["requires_reason"],
                requires_remarks=transition["requires_remarks"],
                requires_correction_items=transition["requires_correction_items"],
                condition=transition["condition"],
                sequence=transition["sequence"],
            )
        )
    db.flush()
    _audit(
        db,
        actor,
        action="scheme_workflow.replaced",
        entity_type="workflow_definition",
        entity_id=workflow.id,
        summary=f"Replaced workflow for draft version {version.version_label}.",
        metadata={
            "scheme_version_id": str(version.id),
            "stages": len(data["stages"]),
            "transitions": len(data["transitions"]),
        },
    )
    _commit(db)
    stages, transitions = _load_workflow_parts(db, workflow)
    return workflow_out(workflow, stages, transitions)
