"""Student applications: drafts, submission, withdrawal and tracking.

State machine (docs/design/05-workflow-routing-design.md). This module has the student's
transitions: (new) -> DRAFT -> SUBMITTED -> WITHDRAWN. Processing, corrections and officer
decisions are added by the phases that implement them. Every status change goes through
``_transition`` so history and row version can never be skipped.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import (
    ACTIVE_APPLICATION_STATUSES,
    AIStatus,
    ApplicationStatus,
    InstitutionStatus,
    NotificationType,
    SchemeEligibilityStatus,
    SchemeStatus,
    VersionStatus,
    WithdrawalPolicy,
)
from app.core.errors import AppError
from app.db.base import utcnow
from app.engines.benefits import calculate_benefits
from app.engines.rules.engine import RuleSetResult
from app.models import (
    Application,
    ApplicationCounter,
    ApplicationRevision,
    BenefitComponent,
    Document,
    FormField,
    Institution,
    InstitutionSchemeEligibility,
    RuleEvaluation,
    Scheme,
    SchemeVersion,
    StatusHistory,
    User,
    WorkflowDefinition,
    WorkflowStage,
)
from app.schemas.applications import (
    ApplicationCreate,
    ApplicationUpdate,
    PrecheckRequest,
    reject_aadhaar,
)
from app.services import document_service, eligibility_service, scheme_service
from app.services.audit import log_event
from app.services.auth_service import ClientMeta
from app.services.notification_service import notify, unread_count
from app.services.profile_service import (
    BASE_FIELDS,
    missing_label,
    missing_profile_fields,
    profile_data,
)
from app.services.storage import StorageService
from app.services.upload_check import check_upload

APPLICATION_DISCLAIMER = (
    "Academic prototype. This is not a government application and no real money is involved."
)
_MAX_TEXT = 500


def _row_conflict() -> AppError:
    return AppError(
        "STALE_VERSION",
        "This application was changed in another window. Reload it and try again.",
        409,
    )


def _audit(
    db: Session, user: User, meta: ClientMeta, action: str, app_id: uuid.UUID, summary: str, **data: Any
) -> None:
    log_event(
        db,
        action=action,
        entity_type="application",
        entity_id=app_id,
        summary=summary,
        actor_user_id=user.id,
        actor_role="STUDENT",
        metadata=data,
        ip=meta.ip,
        user_agent=meta.user_agent,
    )


def _transition(
    db: Session,
    app: Application,
    to_status: ApplicationStatus,
    *,
    action: str,
    actor: User,
    actor_role: str,
    reason: str | None = None,
    from_status: str | None = None,
) -> None:
    now = utcnow()
    db.add(
        StatusHistory(
            application_id=app.id,
            from_status=from_status,
            to_status=to_status.value,
            from_stage_key=app.current_stage_key,
            to_stage_key=app.current_stage_key,
            action=action,
            actor_user_id=actor.id,
            actor_role=actor_role,
            reason=reason,
            created_at=now,
        )
    )
    app.status = to_status.value
    app.last_status_changed_at = now


def _own(db: Session, user: User, app_id: uuid.UUID, *, lock: bool = False) -> Application:
    """The student's own application. Someone else's id looks exactly like a wrong one."""

    stmt = select(Application).where(Application.id == app_id, Application.student_user_id == user.id)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    app = db.scalars(stmt).first()
    if app is None:
        raise AppError("NOT_FOUND", "Application not found.", 404)
    return app


def _require_draft(app: Application) -> None:
    if app.status != ApplicationStatus.DRAFT.value:
        raise AppError("INVALID_STATE", "This application has been submitted and can no longer be changed.", 409)


# -- form answers -------------------------------------------------------------------------


def _fields(db: Session, version_id: uuid.UUID, application_type: str) -> list[FormField]:
    return list(
        db.scalars(
            select(FormField)
            .where(
                FormField.scheme_version_id == version_id,
                FormField.is_active.is_(True),
                FormField.application_type == application_type,
            )
            .order_by(FormField.sequence, FormField.field_key)
        ).all()
    )


def _visible(field: FormField, data: Mapping[str, Any]) -> bool:
    show_when = (field.validation or {}).get("show_when")
    return show_when is None or data.get(show_when["fact"]) == show_when["equals"]


def _clean_value(field: FormField, value: Any) -> Any:
    """Return the value to store, or raise ValueError with a message for the student."""

    kind, limits = field.input_type, field.validation or {}
    if kind == "checkbox":
        if not isinstance(value, bool):
            raise ValueError("Choose Yes or No.")
        return value
    if kind == "number":
        if isinstance(value, bool) or not isinstance(value, int | float | str):
            raise ValueError("Enter a number.")
        try:
            number = Decimal(str(value).strip())
        except InvalidOperation:
            raise ValueError("Enter a number.") from None
        if not number.is_finite():
            raise ValueError("Enter a number.")
        if limits.get("min") is not None and number < Decimal(str(limits["min"])):
            raise ValueError(f"Enter {limits['min']} or more.")
        if limits.get("max") is not None and number > Decimal(str(limits["max"])):
            raise ValueError(f"Enter {limits['max']} or less.")
        return int(number) if number == number.to_integral_value() else float(number)
    if not isinstance(value, str):
        raise ValueError("Enter a valid answer.")
    text = value.strip()
    if kind == "date":
        try:
            parsed = date.fromisoformat(text)
        except ValueError:
            raise ValueError("Enter a valid date.") from None
        if not 1900 <= parsed.year <= 2100:
            raise ValueError("Enter a valid date.")
        return parsed.isoformat()
    if kind in ("select", "radio"):
        if text not in {option["value"] for option in field.options or []}:
            raise ValueError("Choose one of the options.")
        return text
    if len(text) > _MAX_TEXT:
        raise ValueError(f"Use {_MAX_TEXT} characters or fewer.")
    reject_aadhaar(text)
    return text


def clean_form(fields: list[FormField], data: Mapping[str, Any], *, ignore_unknown: bool = False) -> dict[str, Any]:
    """Validate the answers given so far. Blank answers are allowed until submission."""

    known = {field.field_key for field in fields}
    errors = [] if ignore_unknown else [
        {"field": key[:80], "issue": "This question is not part of this form."} for key in data if key not in known
    ]
    clean: dict[str, Any] = {}
    for field in fields:
        value = data.get(field.field_key)
        if value is None or value == "":
            continue
        try:
            clean[field.field_key] = _clean_value(field, value)
        except ValueError as exc:
            if not ignore_unknown:
                errors.append({"field": field.field_key, "issue": str(exc)})
    if errors:
        raise AppError("VALIDATION_ERROR", "Please check the highlighted answers.", 422, errors)
    # An answer to a question that is no longer shown must not influence the rules.
    return {
        field.field_key: clean[field.field_key]
        for field in fields
        if field.field_key in clean and _visible(field, clean)
    }


# -- reading ------------------------------------------------------------------------------


def _scheme_and_version(db: Session, app: Application) -> tuple[Scheme, SchemeVersion]:
    return db.get_one(Scheme, app.scheme_id), db.get_one(SchemeVersion, app.scheme_version_id)


def _stage_label(db: Session, app: Application) -> str | None:
    if app.current_stage_key is None:
        return None
    return db.scalar(
        select(WorkflowStage.label)
        .join(WorkflowDefinition, WorkflowDefinition.id == WorkflowStage.workflow_id)
        .where(
            WorkflowDefinition.scheme_version_id == app.scheme_version_id,
            WorkflowStage.stage_key == app.current_stage_key,
        )
    )


def _summary(db: Session, app: Application, scheme: Scheme) -> dict[str, Any]:
    return {
        "id": app.id,
        "application_no": app.application_no,
        "scheme": scheme_service._scheme_ref(scheme),
        "academic_year": app.academic_year,
        "application_type": app.application_type,
        "status": app.status,
        "current_stage_label": _stage_label(db, app),
        "ai_status": app.ai_status,
        "submitted_at": app.submitted_at,
        "created_at": app.created_at,
        "updated_at": app.updated_at,
    }


def list_applications(
    db: Session,
    user: User,
    *,
    status: ApplicationStatus | None = None,
    scheme_code: str | None = None,
    academic_year: str | None = None,
) -> list[dict[str, Any]]:
    stmt = (
        select(Application, Scheme)
        .join(Scheme, Scheme.id == Application.scheme_id)
        .where(Application.student_user_id == user.id)
    )
    if status is not None:
        stmt = stmt.where(Application.status == status.value)
    if scheme_code is not None:
        stmt = stmt.where(Scheme.code == scheme_code)
    if academic_year is not None:
        stmt = stmt.where(Application.academic_year == academic_year)
    rows = db.execute(stmt.order_by(Application.created_at.desc(), Application.id)).all()
    return [_summary(db, app, scheme) for app, scheme in rows]


def timeline(db: Session, user: User, app_id: uuid.UUID) -> list[StatusHistory]:
    app = _own(db, user, app_id)
    return list(
        db.scalars(
            select(StatusHistory)
            .where(StatusHistory.application_id == app.id)
            .order_by(StatusHistory.created_at, StatusHistory.id)
        ).all()
    )


def _submitted_profile(db: Session, app: Application) -> dict[str, Any] | None:
    return db.scalar(
        select(ApplicationRevision.profile_snapshot).where(
            ApplicationRevision.application_id == app.id,
            ApplicationRevision.revision_no == app.revision_no,
        )
    )


def _missing(
    db: Session, app: Application, version: SchemeVersion, fields: list[FormField], profile: Mapping[str, Any]
) -> list[dict[str, str]]:
    benefits = db.scalars(
        select(BenefitComponent.applies_to).where(
            BenefitComponent.scheme_version_id == version.id, BenefitComponent.is_active.is_(True)
        )
    ).all()
    documents = scheme_service._version_documents_for(db, version.id, app.application_type)
    rules = eligibility_service.rules_for(db, version.id, app.application_type)
    conditions = [*benefits, *(row.condition for row in documents)]
    missing = [
        {"field": f"profile.{name}", "issue": missing_label(name, profile)}
        for name in missing_profile_fields(profile, rules, conditions)
    ]
    missing += [
        {"field": field.field_key, "issue": scheme_service.public_text(field.label) or field.field_key}
        for field in fields
        if field.required and _visible(field, app.form_data) and field.field_key not in app.form_data
    ]
    if app.institution_id is None:
        missing.append({"field": "institution_id", "issue": "Your institution"})
    if app.application_type == "renewal" and app.prior_application_id is None and not app.prior_award_reference:
        missing.append({"field": "prior_award_reference", "issue": "Reference number of your previous award"})
    return missing


def _withdrawal_allowed(db: Session, app: Application) -> bool:
    if app.status != ApplicationStatus.SUBMITTED.value:
        return False
    policy = db.scalar(
        select(WorkflowDefinition.student_withdrawal).where(
            WorkflowDefinition.scheme_version_id == app.scheme_version_id
        )
    )
    return policy == WithdrawalPolicy.BEFORE_REVIEW.value


def _stored_evaluation(db: Session, app: Application) -> RuleSetResult | None:
    row = db.scalars(
        select(RuleEvaluation)
        .where(RuleEvaluation.application_id == app.id, RuleEvaluation.revision_no == app.revision_no)
        .order_by(RuleEvaluation.created_at.desc())
    ).first()
    if row is None:
        return None
    return RuleSetResult(
        rule_set=eligibility_service.rule_set_for(app.application_type),
        scheme_version_id=str(row.scheme_version_id),
        rules_hash=row.rules_hash,
        overall=row.overall,
        evaluated_at=row.created_at.isoformat(),
        results=row.results,
    )


def _context(db: Session, app: Application, version: SchemeVersion, profile: Mapping[str, Any]) -> dict[str, Any]:
    return eligibility_service.build_context(
        db,
        profile=profile,
        form_data=app.form_data,
        institution_id=app.institution_id,
        version=version,
        application_type=app.application_type,
    )


def detail(db: Session, user: User, app: Application) -> dict[str, Any]:
    scheme, version = _scheme_and_version(db, app)
    fields = _fields(db, version.id, app.application_type)
    is_draft = app.status == ApplicationStatus.DRAFT.value
    # After submission the student sees what was submitted, not later profile changes.
    profile = (None if is_draft else _submitted_profile(db, app)) or profile_data(user)
    context = _context(db, app, version, profile)
    evaluation = (None if is_draft else _stored_evaluation(db, app)) or eligibility_service.evaluate(
        db, version, app.application_type, context
    )
    components = db.scalars(
        select(BenefitComponent).where(BenefitComponent.scheme_version_id == version.id)
    ).all()
    benefits = calculate_benefits(components, context)
    documents = document_service.slots(db, app, context)
    prior = db.get(Application, app.prior_application_id) if app.prior_application_id else None
    return {
        **_summary(db, app, scheme),
        "row_version": app.row_version,
        "revision_no": app.revision_no,
        "version_label": version.version_label,
        "form_data": app.form_data,
        "form_fields": [
            scheme_service._without_internal_refs(scheme_service.form_field_out(field)) for field in fields
        ],
        "institution": db.get(Institution, app.institution_id) if app.institution_id else None,
        "prior_application_no": prior.application_no if prior else None,
        "prior_award_reference": app.prior_award_reference,
        "student": profile,
        "missing": [*_missing(db, app, version, fields, profile), *document_service.missing(documents)]
        if is_draft
        else [],
        "documents": documents,
        "evaluation": eligibility_service.student_view(
            evaluation, institution_chosen=app.institution_id is not None
        ),
        "benefit_estimate": {
            "simulated_total": benefits.simulated_total,
            "lines": [
                {
                    "label": scheme_service.public_text(line.label),
                    "status": line.status,
                    "rate": line.rate,
                    "months": line.months,
                    "amount": line.amount if line.included_in_total else None,
                    "note": scheme_service.public_text(line.reference_note or line.note),
                }
                for line in benefits.lines
                if line.status != "not_applicable"
            ],
        },
        "timeline": timeline(db, user, app.id),
        "can_edit": is_draft,
        "can_withdraw": _withdrawal_allowed(db, app),
        "disclaimer": APPLICATION_DISCLAIMER,
    }


def get_application(db: Session, user: User, app_id: uuid.UUID) -> dict[str, Any]:
    return detail(db, user, _own(db, user, app_id))


# -- drafts -------------------------------------------------------------------------------


def create_application(
    db: Session, storage: StorageService, user: User, payload: ApplicationCreate, meta: ClientMeta
) -> dict[str, Any]:
    scheme, version = scheme_service.resolve_open_version(
        db, payload.scheme_code, academic_year=payload.academic_year
    )

    def live() -> uuid.UUID | None:
        return db.scalar(
            select(Application.id).where(
                Application.student_user_id == user.id,
                Application.scheme_id == scheme.id,
                Application.academic_year == version.academic_year,
                Application.application_type == payload.application_type,
                Application.status.in_([status.value for status in ACTIVE_APPLICATION_STATUSES]),
            )
        )

    def duplicate(existing: uuid.UUID | None) -> AppError:
        return AppError(
            "CONFLICT",
            "You already have an application of this type for this scheme and year.",
            409,
            [{"field": "application_id", "issue": str(existing)}],
        )

    existing = live()
    if existing is not None:
        raise duplicate(existing)

    prior = None
    if payload.application_type == "renewal":
        prior = db.scalar(
            select(Application.id)
            .where(
                Application.student_user_id == user.id,
                Application.scheme_id == scheme.id,
                Application.status == ApplicationStatus.APPROVED.value,
                Application.academic_year < version.academic_year,
            )
            .order_by(Application.academic_year.desc())
        )
    app = Application(
        id=uuid.uuid4(),
        student_user_id=user.id,
        scheme_id=scheme.id,
        scheme_version_id=version.id,
        academic_year=version.academic_year,
        application_type=payload.application_type,
        prior_application_id=prior,
        ai_status=AIStatus.NOT_STARTED.value,
        form_data={},
        revision_no=0,
        row_version=0,
    )
    db.add(app)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise duplicate(live()) from None
    _transition(db, app, ApplicationStatus.DRAFT, action="create_draft", actor=user, actor_role="STUDENT")
    _audit(db, user, meta, "application.created", app.id, "Student started an application.", scheme=scheme.code)
    copied = document_service.carry_forward(db, storage, app, user)
    _commit_or_discard(db, storage, copied)
    return detail(db, user, app)


def _follow_active_version(db: Session, app: Application) -> bool:
    """Move a draft to the version now in force. Returns True when it moved."""

    scheme, version = _scheme_and_version(db, app)
    if scheme.status == SchemeStatus.ACTIVE.value and version.status == VersionStatus.ACTIVE.value:
        return False
    _, active = scheme_service.resolve_open_version(db, scheme.code, academic_year=app.academic_year)
    app.scheme_version_id = active.id
    app.form_data = clean_form(
        _fields(db, active.id, app.application_type), app.form_data, ignore_unknown=True
    )
    return True


def institutions_for(db: Session, code: str, *, academic_year: str | None = None) -> list[Institution]:
    """Institutions registered for the scheme and year, verified or still to be verified."""

    scheme, version = scheme_service.resolve_open_version(db, code, academic_year=academic_year)
    return list(db.scalars(_institution_query(scheme.id, version.academic_year).order_by(Institution.name)).all())


def _institution_query(scheme_id: uuid.UUID, academic_year: str):
    return (
        select(Institution)
        .join(InstitutionSchemeEligibility, InstitutionSchemeEligibility.institution_id == Institution.id)
        .where(
            Institution.status == InstitutionStatus.ACTIVE.value,
            InstitutionSchemeEligibility.scheme_id == scheme_id,
            InstitutionSchemeEligibility.academic_year == academic_year,
            InstitutionSchemeEligibility.eligibility_status.in_(
                [
                    SchemeEligibilityStatus.VERIFIED_ELIGIBLE.value,
                    SchemeEligibilityStatus.PENDING_VERIFICATION.value,
                ]
            ),
        )
    )


def update_application(
    db: Session, user: User, app_id: uuid.UUID, payload: ApplicationUpdate, meta: ClientMeta
) -> dict[str, Any]:
    """Save a draft. Only the parts that were sent change; ``form_data`` is sent whole."""

    app = _own(db, user, app_id, lock=True)
    _require_draft(app)
    if app.row_version != payload.row_version:
        raise _row_conflict()
    moved = _follow_active_version(db, app)
    sent = payload.model_fields_set
    if "form_data" in sent:
        app.form_data = clean_form(
            _fields(db, app.scheme_version_id, app.application_type), payload.form_data, ignore_unknown=moved
        )
    if "institution_id" in sent:
        if payload.institution_id is not None and (
            db.scalars(
                _institution_query(app.scheme_id, app.academic_year).where(Institution.id == payload.institution_id)
            ).first()
            is None
        ):
            raise AppError(
                "VALIDATION_ERROR",
                "Please check the highlighted answers.",
                422,
                [{"field": "institution_id", "issue": "Choose an institution from the list."}],
            )
        app.institution_id = payload.institution_id
    if "prior_award_reference" in sent and app.application_type == "renewal":
        app.prior_award_reference = payload.prior_award_reference
    app.row_version += 1
    _audit(db, user, meta, "application.draft_saved", app.id, "Student saved a draft.", fields=sorted(sent))
    db.commit()
    return detail(db, user, app)


def _commit_or_discard(db: Session, storage: StorageService, new_keys: list[str]) -> None:
    """Commit. If that fails, also remove the files that were written for this change."""

    try:
        db.commit()
    except Exception:
        db.rollback()
        document_service.discard_files(storage, new_keys)
        raise


def upload_document(
    db: Session,
    storage: StorageService,
    user: User,
    app_id: uuid.UUID,
    *,
    slot_key: str,
    filename: str | None,
    data: bytes,
    meta: ClientMeta,
) -> dict[str, Any]:
    """Check and keep a file. A new file replaces the current one, which stays as an earlier version."""

    app = _own(db, user, app_id, lock=True)
    _require_draft(app)
    _follow_active_version(db, app)
    version = db.get_one(SchemeVersion, app.scheme_version_id)
    context = _context(db, app, version, profile_data(user))
    slot = next((row for row in document_service.slots(db, app, context) if row["slot_key"] == slot_key), None)
    if slot is None or slot["needed"] == "no":
        raise AppError(
            "VALIDATION_ERROR",
            "This document is not needed for your application.",
            422,
            [{"field": "slot_key", "issue": "This document is not needed for your application."}],
        )
    checked = check_upload(data, filename, slot["accepted_formats"], slot["max_size_mb"])
    key = storage.save(checked.data, checked.extension)
    try:
        doc = document_service.add_upload(db, app, slot_key, user, checked, key)
        app.row_version += 1
        _audit(
            db, user, meta, "document.uploaded", app.id, "Student uploaded a document.",
            document_id=str(doc.id), slot_key=slot_key, version_no=doc.version_no, size_bytes=doc.size_bytes,
        )
        db.commit()
    except Exception:
        db.rollback()
        document_service.discard_files(storage, [key])
        raise
    return detail(db, user, app)


def remove_document(
    db: Session, storage: StorageService, user: User, document_id: uuid.UUID, meta: ClientMeta
) -> dict[str, Any]:
    """Delete a document of an unsubmitted draft, with its earlier versions."""

    doc = db.get(Document, document_id)
    if doc is None:
        raise document_service.not_found()
    try:
        app = _own(db, user, doc.application_id, lock=True)
    except AppError:
        raise document_service.not_found() from None
    _require_draft(app)
    rows = [row for row in document_service.all_versions(db, app.id) if row.slot_key == doc.slot_key]
    if any(row.submitted_revision_no is not None for row in rows):
        raise AppError("INVALID_STATE", "A submitted document cannot be deleted.", 409)
    for row in rows:
        db.delete(row)
    app.row_version += 1
    _audit(
        db, user, meta, "document.deleted_draft", app.id, "Student removed a document from a draft.",
        slot_key=doc.slot_key, versions=len(rows),
    )
    db.commit()
    document_service.discard_files(storage, [row.storage_key for row in rows])
    return detail(db, user, app)


def list_documents(
    db: Session, user: User, permissions: frozenset[str], app_id: uuid.UUID
) -> dict[str, Any]:
    """Documents of one application, for its owner or for staff who may see it."""

    app = db.get(Application, app_id)
    who = document_service.access(db, user, permissions, app) if app else None
    if app is None or who is None:
        raise AppError("NOT_FOUND", "Application not found.", 404)
    _, version = _scheme_and_version(db, app)
    student = db.get_one(User, app.student_user_id)
    profile = _submitted_profile(db, app) or profile_data(student)
    context = _context(db, app, version, profile)
    return {"items": document_service.slots(db, app, context, submitted_only=who == "staff")}


def delete_draft(
    db: Session, storage: StorageService, user: User, app_id: uuid.UUID, meta: ClientMeta
) -> None:
    app = _own(db, user, app_id, lock=True)
    if app.status != ApplicationStatus.DRAFT.value or app.revision_no != 0:
        raise AppError("INVALID_STATE", "Only a draft that was never submitted can be deleted.", 409)
    keys = [doc.storage_key for doc in document_service.all_versions(db, app.id)]
    db.execute(delete(Document).where(Document.application_id == app.id))
    db.execute(delete(RuleEvaluation).where(RuleEvaluation.application_id == app.id))
    db.execute(delete(StatusHistory).where(StatusHistory.application_id == app.id))
    db.delete(app)
    _audit(db, user, meta, "application.draft_deleted", app.id, "Student deleted a draft.")
    db.commit()
    document_service.discard_files(storage, keys)


# -- submission ---------------------------------------------------------------------------


def _next_application_no(db: Session, scheme: Scheme, academic_year: str) -> str:
    """Take the next number for the scheme and year. The counter row stays locked until commit."""

    stmt = (
        select(ApplicationCounter)
        .where(ApplicationCounter.scheme_id == scheme.id, ApplicationCounter.academic_year == academic_year)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    counter = db.scalars(stmt).first()
    if counter is None:
        try:
            with db.begin_nested():
                db.add(ApplicationCounter(scheme_id=scheme.id, academic_year=academic_year, last_value=0))
        except IntegrityError:
            pass  # Another submission created it first; the locked read below waits for it.
        counter = db.scalars(stmt).one()
    prefix = scheme.code.removeprefix("MOTA_").removesuffix("_ST").replace("_", "-")[:15]
    while True:
        counter.last_value += 1
        number = f"{prefix}-{academic_year}-{counter.last_value:06d}"
        if db.scalar(select(Application.id).where(Application.application_no == number)) is None:
            return number


def _store_evaluation(
    db: Session, user: User, version: SchemeVersion, application_type: str, result: RuleSetResult,
    app: Application | None = None,
) -> None:
    db.add(
        RuleEvaluation(
            application_id=app.id if app else None,
            student_user_id=user.id,
            scheme_version_id=version.id,
            application_type=application_type,
            revision_no=app.revision_no if app else None,
            overall=result.overall,
            results=result.results,
            rules_hash=result.rules_hash,
        )
    )


def submit_application(
    db: Session,
    user: User,
    app_id: uuid.UUID,
    *,
    row_version: int,
    declaration_accepted: bool,
    meta: ClientMeta,
) -> dict[str, Any]:
    """Freeze the draft and hand it over. An unmet rule never blocks this: officers decide."""

    app = _own(db, user, app_id, lock=True)
    _require_draft(app)
    if app.row_version != row_version:
        raise _row_conflict()
    if _follow_active_version(db, app):
        app.row_version += 1
        db.commit()
        raise AppError(
            "SCHEME_UPDATED",
            "The rules of this scheme were updated. Please review your application and submit again.",
            409,
        )
    scheme, version = _scheme_and_version(db, app)
    fields = _fields(db, version.id, app.application_type)
    profile = profile_data(user)
    context = _context(db, app, version, profile)
    documents = document_service.slots(db, app, context)
    missing = [*_missing(db, app, version, fields, profile), *document_service.missing(documents)]
    if not declaration_accepted:
        missing.append({"field": "declaration_accepted", "issue": "Accept the declaration."})
    if missing:
        raise AppError("VALIDATION_ERROR", "Some required information is still missing.", 422, missing)

    result = eligibility_service.evaluate(db, version, app.application_type, context)
    now = utcnow()
    app.application_no = _next_application_no(db, scheme, app.academic_year)
    app.revision_no += 1
    app.row_version += 1
    app.submitted_at = now
    db.add(
        ApplicationRevision(
            application_id=app.id,
            revision_no=app.revision_no,
            source="initial",
            submitted_by=user.id,
            submitted_at=now,
            form_data_snapshot={
                **app.form_data,
                "institution_id": str(app.institution_id),
                "prior_award_reference": app.prior_award_reference,
                "scheme_version_id": str(version.id),
            },
            profile_snapshot=profile,
            documents_snapshot=document_service.freeze(documents, app.revision_no),
        )
    )
    _store_evaluation(db, user, version, app.application_type, result, app)
    _transition(
        db,
        app,
        ApplicationStatus.SUBMITTED,
        action="submit",
        actor=user,
        actor_role="STUDENT",
        from_status=ApplicationStatus.DRAFT.value,
    )
    notify(
        db,
        user_id=user.id,
        type=NotificationType.APPLICATION_SUBMITTED,
        title="Application submitted",
        body=f"Your {scheme.short_name} application {app.application_no} was submitted.",
        application_id=app.id,
        dedupe_key=f"submitted:{app.id}:{app.revision_no}",
    )
    _audit(
        db, user, meta, "application.submitted", app.id, "Student submitted an application.",
        application_no=app.application_no, revision_no=app.revision_no, overall=result.overall,
    )
    db.commit()
    return detail(db, user, app)


def withdraw_application(
    db: Session, user: User, app_id: uuid.UUID, *, row_version: int, reason: str | None, meta: ClientMeta
) -> dict[str, Any]:
    app = _own(db, user, app_id, lock=True)
    if not _withdrawal_allowed(db, app):
        raise AppError("INVALID_STATE", "This application cannot be withdrawn now.", 409)
    if app.row_version != row_version:
        raise _row_conflict()
    scheme, _ = _scheme_and_version(db, app)
    app.row_version += 1
    _transition(
        db,
        app,
        ApplicationStatus.WITHDRAWN,
        action="withdraw",
        actor=user,
        actor_role="STUDENT",
        reason=reason,
        from_status=ApplicationStatus.SUBMITTED.value,
    )
    notify(
        db,
        user_id=user.id,
        type=NotificationType.APPLICATION_WITHDRAWN,
        title="Application withdrawn",
        body=f"Your {scheme.short_name} application {app.application_no} was withdrawn.",
        application_id=app.id,
        dedupe_key=f"withdrawn:{app.id}",
    )
    _audit(db, user, meta, "application.withdrawn", app.id, "Student withdrew an application.")
    db.commit()
    return detail(db, user, app)


# -- pre-check and dashboard --------------------------------------------------------------


def precheck(db: Session, user: User, payload: PrecheckRequest) -> dict[str, Any]:
    if payload.application_id is not None:
        app = _own(db, user, payload.application_id)
        scheme, version = _scheme_and_version(db, app)
        if scheme.code != payload.scheme_code or app.application_type != payload.application_type:
            raise AppError("VALIDATION_ERROR", "That application belongs to another scheme or type.", 422)
        context = _context(db, app, version, profile_data(user))
        chosen = app.institution_id is not None
    else:
        app, chosen = None, False
        _, version = scheme_service.resolve_open_version(
            db, payload.scheme_code, academic_year=payload.academic_year
        )
        context = eligibility_service.build_context(
            db,
            profile=profile_data(user),
            form_data={},
            institution_id=None,
            version=version,
            application_type=payload.application_type,
        )
    result = eligibility_service.evaluate(db, version, payload.application_type, context)
    _store_evaluation(db, user, version, payload.application_type, result, app)
    db.commit()
    return eligibility_service.student_view(result, institution_chosen=chosen)


def profile_response(user: User) -> dict[str, Any]:
    data = profile_data(user)
    missing = missing_profile_fields(data)
    # Schemes ask for more (income, bank); the percentage covers what every scheme needs.
    return {
        "profile": data,
        "missing_fields": [{"field": name, "issue": missing_label(name, data)} for name in missing],
        "completeness_percent": round(100 * (1 - len(missing) / len(BASE_FIELDS))),
    }


def dashboard(db: Session, user: User) -> dict[str, Any]:
    items = list_applications(db, user)
    active = {status.value for status in ACTIVE_APPLICATION_STATUSES}
    return {
        "student_code": user.student_profile.student_code if user.student_profile else "",
        "full_name": user.full_name,
        "profile_completeness": profile_response(user)["completeness_percent"],
        "active_applications_count": sum(item["status"] in active for item in items),
        "corrections_pending_count": sum(
            item["status"] == ApplicationStatus.CORRECTION_REQUIRED.value for item in items
        ),
        "unread_notifications": unread_count(db, user.id),
        "applications": items[:5],
    }
