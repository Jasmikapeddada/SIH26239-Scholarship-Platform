"""Student applications (docs/design/03-api-contract.md §7 and §8). Owners only, except the document list."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import AuthPrincipal, client_meta, get_current_principal, get_storage, require_permission
from app.core.enums import ApplicationStatus
from app.core.errors import AppError
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.schemas.applications import (
    ApplicationCreate,
    ApplicationDetail,
    ApplicationSubmit,
    ApplicationSummary,
    ApplicationUpdate,
    ApplicationWithdraw,
    DocumentList,
    TimelineResponse,
)
from app.services import application_service as service
from app.services.storage import StorageService

router = APIRouter()


@router.post("", response_model=ApplicationDetail, status_code=201)
def create_application(
    payload: ApplicationCreate,
    request: Request,
    principal: AuthPrincipal = Depends(require_permission("application:create_own")),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage),
) -> dict:
    return service.create_application(db, storage, principal.user, payload, client_meta(request))


@router.get("", response_model=list[ApplicationSummary])
def list_applications(
    status: ApplicationStatus | None = None,
    scheme_code: str | None = Query(default=None, max_length=60),
    academic_year: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    principal: AuthPrincipal = Depends(require_permission("application:read_own")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return service.list_applications(
        db, principal.user, status=status, scheme_code=scheme_code, academic_year=academic_year
    )


@router.get("/{application_id}", response_model=ApplicationDetail)
def get_application(
    application_id: uuid.UUID,
    principal: AuthPrincipal = Depends(require_permission("application:read_own")),
    db: Session = Depends(get_db),
) -> dict:
    return service.get_application(db, principal.user, application_id)


@router.put("/{application_id}", response_model=ApplicationDetail)
def update_application(
    application_id: uuid.UUID,
    payload: ApplicationUpdate,
    request: Request,
    principal: AuthPrincipal = Depends(require_permission("application:update_own")),
    db: Session = Depends(get_db),
) -> dict:
    return service.update_application(db, principal.user, application_id, payload, client_meta(request))


@router.delete("/{application_id}", status_code=204)
def delete_application(
    application_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(require_permission("application:update_own")),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage),
) -> Response:
    service.delete_draft(db, storage, principal.user, application_id, client_meta(request))
    return Response(status_code=204)


@router.post("/{application_id}/submit", response_model=ApplicationDetail)
def submit_application(
    application_id: uuid.UUID,
    payload: ApplicationSubmit,
    request: Request,
    principal: AuthPrincipal = Depends(require_permission("application:submit_own")),
    db: Session = Depends(get_db),
) -> dict:
    return service.submit_application(
        db,
        principal.user,
        application_id,
        row_version=payload.row_version,
        declaration_accepted=payload.declaration_accepted,
        meta=client_meta(request),
    )


@router.post("/{application_id}/withdraw", response_model=ApplicationDetail)
def withdraw_application(
    application_id: uuid.UUID,
    payload: ApplicationWithdraw,
    request: Request,
    principal: AuthPrincipal = Depends(require_permission("application:withdraw_own")),
    db: Session = Depends(get_db),
) -> dict:
    return service.withdraw_application(
        db,
        principal.user,
        application_id,
        row_version=payload.row_version,
        reason=payload.reason,
        meta=client_meta(request),
    )


@router.get("/{application_id}/timeline", response_model=TimelineResponse)
def get_timeline(
    application_id: uuid.UUID,
    principal: AuthPrincipal = Depends(require_permission("application:read_own")),
    db: Session = Depends(get_db),
) -> dict:
    return {"items": service.timeline(db, principal.user, application_id)}


@router.get("/{application_id}/documents", response_model=DocumentList)
def list_documents(
    application_id: uuid.UUID,
    principal: AuthPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> dict:
    return service.list_documents(db, principal.user, principal.permissions, application_id)


@router.post("/{application_id}/documents", response_model=ApplicationDetail, status_code=201)
def upload_document(
    application_id: uuid.UUID,
    request: Request,
    slot_key: str = Form(max_length=120),
    file: UploadFile = File(),
    principal: AuthPrincipal = Depends(require_permission("document:upload_own")),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage),
) -> dict:
    settings = request.app.state.settings
    if settings.rate_limit_enabled:
        wait = limiter.hit(
            f"upload:{principal.user.id}", limit=settings.rl_upload_per_hour, window_seconds=3600
        )
        if wait is not None:
            raise AppError(
                "RATE_LIMITED",
                "You have uploaded many files in the last hour. Please try again later.",
                429,
                headers={"Retry-After": str(wait)},
            )
    return service.upload_document(
        db,
        storage,
        principal.user,
        application_id,
        slot_key=slot_key,
        filename=file.filename,
        data=file.file.read(),
        meta=client_meta(request),
    )
