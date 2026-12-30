"""Document versions, who may open them, and what a submission contains."""

from __future__ import annotations

import hashlib
import logging
import uuid
from collections.abc import Mapping
from datetime import date
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.enums import ApplicationStatus, AssignmentStatus, ScopeType
from app.core.errors import AppError
from app.db.base import utcnow
from app.engines.documents.completeness import (
    STATE_MANUAL_REVIEW,
    STATE_NOT_REQUIRED,
    STATE_OPTIONAL,
    evaluate_document_completeness,
)
from app.models import (
    Application,
    ApplicationRevision,
    Document,
    Institution,
    OfficerAssignment,
    User,
)
from app.services import scheme_service
from app.services.audit import log_event
from app.services.auth_service import ClientMeta
from app.services.storage import StorageService
from app.services.upload_check import CheckedFile

logger = logging.getLogger("app.documents")


def not_found() -> AppError:
    return AppError("NOT_FOUND", "Document not found.", 404)


def all_versions(db: Session, app_id: uuid.UUID) -> list[Document]:
    return list(
        db.scalars(
            select(Document)
            .where(Document.application_id == app_id)
            .order_by(Document.slot_key, Document.version_no.desc())
        ).all()
    )


def slots(
    db: Session, app: Application, context: Mapping[str, Any], *, submitted_only: bool = False
) -> list[dict[str, Any]]:
    """Every configured document with its files, and whether these answers need it."""

    rows = scheme_service._version_documents_for(db, app.scheme_version_id, app.application_type)
    max_upload_mb = get_settings().max_upload_mb
    versions = [
        doc for doc in all_versions(db, app.id) if doc.submitted_revision_no is not None or not submitted_only
    ]
    current = {doc.slot_key: doc for doc in versions if doc.is_current}
    states = {
        key: {"status": "previously_verified"}
        if doc.carried_forward
        else {"status": "uploaded", "ai_status": "pending"}
        for key, doc in current.items()
    }
    checked = {
        slot.slot_key: slot
        for slot in evaluate_document_completeness(rows, app.application_type, states, context=context).slots
    }
    needed = {STATE_NOT_REQUIRED: "no", STATE_MANUAL_REVIEW: "maybe", STATE_OPTIONAL: "optional"}
    labels = {row.slot_key: scheme_service.public_text(row.label) for row in rows}
    result = []
    for row in rows:
        slot, file = checked[row.slot_key], current.get(row.slot_key)
        optional = row.requirement_type == "informational"
        result.append(
            {
                "slot_key": row.slot_key,
                "label": labels[row.slot_key],
                "description": scheme_service.public_text(row.description),
                "requirement_type": row.requirement_type,
                "needed": "optional" if optional else needed.get(slot.state, "yes"),
                "blocking": slot.blocking,
                "state": slot.state,
                "accepted_formats": row.accepted_formats,
                "max_size_mb": min(row.max_size_mb or max_upload_mb, max_upload_mb),
                "is_identity": row.expected_document_type == "identity_document",
                "file": file,
                "earlier_files": [
                    doc for doc in versions if doc.slot_key == row.slot_key and not doc.is_current
                ],
                "same_file_as": [
                    labels[key]
                    for key, other in current.items()
                    if file is not None and key != row.slot_key and key in labels and other.sha256 == file.sha256
                ],
            }
        )
    return result


def missing(items: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {"field": f"documents.{item['slot_key']}", "issue": f"Upload: {item['label']}"}
        for item in items
        if item["blocking"]
    ]


def freeze(items: list[dict[str, Any]], revision_no: int) -> list[dict[str, Any]]:
    """Mark the files that are part of a submission and describe them for its snapshot.

    A file left in a slot these answers do not need is not submitted, so no officer sees it.
    """

    snapshot = []
    for item in items:
        file: Document | None = item["file"] if item["needed"] != "no" else None
        if file is not None and file.submitted_revision_no is None:
            file.submitted_revision_no = revision_no
        snapshot.append(
            {
                "slot_key": item["slot_key"],
                "label": item["label"],
                "needed": item["needed"],
                "state": item["state"],
                "same_file_as": item["same_file_as"] if file else [],
                "document": None
                if file is None
                else {
                    "id": str(file.id),
                    "version_no": file.version_no,
                    "filename": file.original_filename,
                    "mime_type": file.mime_type,
                    "size_bytes": file.size_bytes,
                    "sha256": file.sha256,
                    "carried_forward": file.carried_forward,
                },
            }
        )
    return snapshot


def add_version(
    db: Session, app: Application, slot_key: str, user: User, *, key: str, sha256: str, size: int,
    mime_type: str, filename: str, carried_from: uuid.UUID | None = None,
) -> Document:
    """Add the file as the current version. The caller holds the application row lock."""

    previous = db.scalars(
        select(Document).where(
            Document.application_id == app.id, Document.slot_key == slot_key, Document.is_current.is_(True)
        )
    ).first()
    last = db.scalar(
        select(func.max(Document.version_no)).where(
            Document.application_id == app.id, Document.slot_key == slot_key
        )
    )
    if previous is not None:
        previous.is_current = False
        previous.superseded_at = utcnow()
        db.flush()  # The database allows only one current file per slot.
    doc = Document(
        id=uuid.uuid4(),
        application_id=app.id,
        slot_key=slot_key,
        version_no=(last or 0) + 1,
        original_filename=filename,
        storage_key=key,
        mime_type=mime_type,
        size_bytes=size,
        sha256=sha256,
        uploaded_by=user.id,
        carried_from_id=carried_from,
    )
    db.add(doc)
    db.flush()
    return doc


def add_upload(
    db: Session, app: Application, slot_key: str, user: User, checked: CheckedFile, key: str
) -> Document:
    return add_version(
        db,
        app,
        slot_key,
        user,
        key=key,
        sha256=hashlib.sha256(checked.data).hexdigest(),
        size=len(checked.data),
        mime_type=checked.mime_type,
        filename=checked.filename,
    )


def discard_files(storage: StorageService, keys: list[str]) -> None:
    """Remove files whose rows are gone. A failure leaves an unreachable file, never a broken row."""

    for key in keys:
        try:
            storage.delete(key)
        except OSError:
            logger.error("A stored document could not be deleted")


def carry_forward(db: Session, storage: StorageService, app: Application, user: User) -> list[str]:
    """Copy the reusable files of the approved earlier application. Returns the new storage keys."""

    if app.prior_application_id is None:
        return []
    keys: list[str] = []
    for row in scheme_service._version_documents_for(db, app.scheme_version_id, app.application_type):
        if not row.carry_forward:
            continue
        source = db.scalars(
            select(Document).where(
                Document.application_id == app.prior_application_id,
                Document.slot_key == row.slot_key,
                Document.is_current.is_(True),
                Document.submitted_revision_no.is_not(None),
            )
        ).first()
        if source is None:
            continue
        try:
            key = storage.save(storage.read(source.storage_key), source.storage_key.rpartition(".")[2])
        except OSError:
            # The student can still upload it, so a lost file must not stop the renewal.
            logger.error("Document %s could not be carried forward", source.id)
            continue
        keys.append(key)
        add_version(
            db,
            app,
            row.slot_key,
            user,
            key=key,
            sha256=source.sha256,
            size=source.size_bytes,
            mime_type=source.mime_type,
            filename=source.original_filename,
            carried_from=source.id,
        )
    return keys


# -- opening files ------------------------------------------------------------------------


def _officer_covers(db: Session, user: User, app: Application) -> bool:
    """Does one of the officer's assignments in force today cover this application?"""

    today = date.today()
    profile = (
        db.scalar(
            select(ApplicationRevision.profile_snapshot).where(
                ApplicationRevision.application_id == app.id,
                ApplicationRevision.revision_no == app.revision_no,
            )
        )
        or {}
    )
    institution = db.get(Institution, app.institution_id) if app.institution_id else None
    assignments = db.scalars(
        select(OfficerAssignment).where(
            OfficerAssignment.user_id == user.id,
            OfficerAssignment.role_code.in_([role.code for role in user.roles]),
            OfficerAssignment.status == AssignmentStatus.ACTIVE.value,
            OfficerAssignment.valid_from <= today,
            or_(OfficerAssignment.valid_to.is_(None), OfficerAssignment.valid_to >= today),
            or_(OfficerAssignment.scheme_id.is_(None), OfficerAssignment.scheme_id == app.scheme_id),
        )
    ).all()
    for item in assignments:
        if item.scope_type == ScopeType.INSTITUTION.value:
            covers = institution is not None and item.institution_id == institution.id
        elif item.scope_type == ScopeType.DISTRICT.value:
            covers = institution is not None and (item.state_code, item.district) == (
                institution.state_code,
                institution.district,
            )
        elif item.scope_type == ScopeType.STATE.value:
            # The home State decides, not the State of the institution.
            covers = item.state_code == profile.get("domicile_state_code")
        else:
            covers = item.scope_type in (ScopeType.MINISTRY.value, ScopeType.COMMITTEE.value)
        if covers:
            return True
    return False


def access(db: Session, user: User, permissions: frozenset[str], app: Application) -> str | None:
    """'owner', 'staff' or None. Staff never see anything that was not submitted."""

    if app.student_user_id == user.id and "document:read_own" in permissions:
        return "owner"
    if app.status == ApplicationStatus.DRAFT.value:
        return None
    if "admin:applications" in permissions:
        return "staff"
    if "document:view_scoped" in permissions and _officer_covers(db, user, app):
        return "staff"
    return None


def open_file(
    db: Session,
    storage: StorageService,
    user: User,
    roles: tuple[str, ...],
    permissions: frozenset[str],
    document_id: uuid.UUID,
    meta: ClientMeta,
) -> tuple[Document, bytes]:
    doc = db.get(Document, document_id)
    app = db.get(Application, doc.application_id) if doc else None
    if doc is None or app is None:
        raise not_found()
    who = access(db, user, permissions, app)
    if who is None or (who == "staff" and doc.submitted_revision_no is None):
        raise not_found()
    try:
        data = storage.read(doc.storage_key)
    except OSError:
        data = b""
    if hashlib.sha256(data).hexdigest() != doc.sha256:
        logger.error("Stored document %s is missing or altered", doc.id)
        raise AppError("FILE_UNAVAILABLE", "This file cannot be opened. Please contact support.", 500)
    log_event(
        db,
        action="document.viewed",
        entity_type="document",
        entity_id=doc.id,
        summary="Opened a document.",
        actor_user_id=user.id,
        actor_role=roles[0] if roles else None,
        metadata={"application_id": str(app.id), "slot_key": doc.slot_key, "version_no": doc.version_no},
        ip=meta.ip,
        user_agent=meta.user_agent,
    )
    db.commit()
    return doc, data
