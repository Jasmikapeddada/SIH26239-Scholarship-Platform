"""Scheme discovery for applicants (docs/design/03-api-contract.md §6)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import AuthPrincipal, require_any_role
from app.core.enums import OFFICER_ROLE_CODES, AppType, RoleCode
from app.db.session import get_db
from app.models import Institution
from app.schemas.applications import InstitutionRef
from app.schemas.schemes import DocumentChecklistResponse, SchemeConfigResponse
from app.services import application_service, scheme_service

router = APIRouter()

CHECKLIST_ROLES = tuple(
    sorted({RoleCode.STUDENT.value, *(role.value for role in OFFICER_ROLE_CODES)})
)


@router.get("/{code}/config", response_model=SchemeConfigResponse)
def get_scheme_config(
    code: str,
    academic_year: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    application_type: AppType = Query(default=AppType.FRESH),
    principal: AuthPrincipal = Depends(require_any_role(RoleCode.STUDENT.value)),
    db: Session = Depends(get_db),
) -> dict:
    return scheme_service.get_scheme_config(
        db, code, academic_year=academic_year, application_type=application_type.value
    )


@router.get("/{code}/document-checklist", response_model=DocumentChecklistResponse)
def get_document_checklist(
    code: str,
    academic_year: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    application_type: AppType = Query(default=AppType.FRESH),
    principal: AuthPrincipal = Depends(require_any_role(*CHECKLIST_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    return scheme_service.get_document_checklist(
        db, code, academic_year=academic_year, application_type=application_type.value
    )


@router.get("/{code}/institutions", response_model=list[InstitutionRef])
def list_institutions(
    code: str,
    academic_year: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    principal: AuthPrincipal = Depends(require_any_role(RoleCode.STUDENT.value)),
    db: Session = Depends(get_db),
) -> list[Institution]:
    return application_service.institutions_for(db, code, academic_year=academic_year)
