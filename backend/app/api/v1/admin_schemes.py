"""Admin scheme configuration endpoints (docs/design/03-api-contract.md §11.4).

All routes require the ``admin:schemes`` permission. Configuration rows can only be
created, edited or deactivated while their parent scheme version is a ``draft``; active
and retired versions are immutable snapshots and must be cloned into a new draft.
"""

from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import AuthPrincipal, require_permission
from app.core.client_ip import client_ip
from app.db.session import get_db
from app.schemas.schemes import (
    BenefitComponentCreate,
    BenefitComponentOut,
    BenefitComponentUpdate,
    DocumentRequirementCreate,
    DocumentRequirementOut,
    DocumentRequirementUpdate,
    FormFieldCreate,
    FormFieldOut,
    FormFieldUpdate,
    Paginated,
    RuleCreate,
    RuleOut,
    RuleUpdate,
    SchemeCreate,
    SchemeOut,
    SchemeUpdate,
    SchemeVersionCreate,
    SchemeVersionDetail,
    SchemeVersionOut,
    SchemeVersionUpdate,
    WorkflowIn,
    WorkflowOut,
)
from app.services import scheme_service
from app.services.scheme_service import SchemeActor

router = APIRouter(prefix="/admin")

_admin_only = require_permission("admin:schemes")


def _actor(principal: AuthPrincipal, request: Request) -> SchemeActor:
    return SchemeActor(
        user_id=principal.user.id,
        role=",".join(principal.roles) or None,
        ip=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )


# ---------------------------------------------------------------------------------------
# Scheme catalogue
# ---------------------------------------------------------------------------------------


@router.get("/schemes", response_model=Paginated[SchemeOut])
def list_schemes(
    status: Literal["active", "research_pending", "inactive"] | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    schemes = scheme_service.list_schemes_admin(db, status=status)
    items = [
        scheme_service.scheme_out(scheme, scheme_service.scheme_versions_for(db, scheme.id))
        for scheme in schemes
    ]
    return scheme_service.paginate(items, page, page_size)


@router.post("/schemes", response_model=SchemeOut, status_code=201)
def create_scheme(
    payload: SchemeCreate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    scheme = scheme_service.create_scheme(db, payload, _actor(principal, request))
    return scheme_service.scheme_out(scheme, [])


@router.patch("/schemes/{scheme_id}", response_model=SchemeOut)
def update_scheme(
    scheme_id: uuid.UUID,
    payload: SchemeUpdate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    scheme = scheme_service.update_scheme(db, scheme_id, payload, _actor(principal, request))
    return scheme_service.scheme_out(scheme, scheme_service.scheme_versions_for(db, scheme.id))


# ---------------------------------------------------------------------------------------
# Scheme versions
# ---------------------------------------------------------------------------------------


@router.get("/schemes/{scheme_id}/versions", response_model=Paginated[SchemeVersionOut])
def list_scheme_versions(
    scheme_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    scheme = scheme_service.get_scheme_or_404(db, scheme_id)
    versions = scheme_service.scheme_versions_for(db, scheme.id)
    items = [scheme_service.version_out(db, version, scheme.code) for version in versions]
    return scheme_service.paginate(items, page, page_size)


@router.post("/schemes/{scheme_id}/versions", response_model=SchemeVersionDetail, status_code=201)
def create_scheme_version(
    scheme_id: uuid.UUID,
    payload: SchemeVersionCreate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    actor = _actor(principal, request)
    version = scheme_service.create_version(db, scheme_id, payload, actor)
    scheme = scheme_service.get_scheme_or_404(db, version.scheme_id)
    return scheme_service.version_detail(db, version, scheme.code)


@router.get("/scheme-versions/{version_id}", response_model=SchemeVersionDetail)
def get_scheme_version(
    version_id: uuid.UUID,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    version = scheme_service.get_version_or_404(db, version_id)
    return scheme_service.version_detail(db, version)


@router.patch("/scheme-versions/{version_id}", response_model=SchemeVersionDetail)
def update_scheme_version(
    version_id: uuid.UUID,
    payload: SchemeVersionUpdate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    actor = _actor(principal, request)
    version = scheme_service.update_version_metadata(db, version_id, payload, actor)
    return scheme_service.version_detail(db, version)


@router.post("/scheme-versions/{version_id}/activate", response_model=SchemeVersionDetail)
def activate_scheme_version(
    version_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    actor = _actor(principal, request)
    version = scheme_service.activate_version(db, version_id, actor)
    return scheme_service.version_detail(db, version)


@router.post("/scheme-versions/{version_id}/retire", response_model=SchemeVersionDetail)
def retire_scheme_version(
    version_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    actor = _actor(principal, request)
    version = scheme_service.retire_version(db, version_id, actor)
    return scheme_service.version_detail(db, version)


# ---------------------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------------------


@router.get("/scheme-versions/{version_id}/rules", response_model=Paginated[RuleOut])
def list_rules(
    version_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=100),
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    scheme_service.get_version_or_404(db, version_id)
    items = [scheme_service.rule_out(rule) for rule in scheme_service._load_rules(db, version_id)]
    return scheme_service.paginate(items, page, page_size)


@router.post("/scheme-versions/{version_id}/rules", response_model=RuleOut, status_code=201)
def create_rule(
    version_id: uuid.UUID,
    payload: RuleCreate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    rule = scheme_service.create_rule(db, version_id, payload, _actor(principal, request))
    return scheme_service.rule_out(rule)


@router.patch("/rules/{rule_id}", response_model=RuleOut)
def update_rule(
    rule_id: uuid.UUID,
    payload: RuleUpdate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    rule = scheme_service.update_rule(db, rule_id, payload, _actor(principal, request))
    return scheme_service.rule_out(rule)


@router.delete("/rules/{rule_id}", response_model=RuleOut)
def deactivate_rule(
    rule_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    rule = scheme_service.deactivate_rule(db, rule_id, _actor(principal, request))
    return scheme_service.rule_out(rule)


# ---------------------------------------------------------------------------------------
# Form fields
# ---------------------------------------------------------------------------------------


@router.get("/scheme-versions/{version_id}/form-fields", response_model=Paginated[FormFieldOut])
def list_form_fields(
    version_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=100),
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    scheme_service.get_version_or_404(db, version_id)
    items = [scheme_service.form_field_out(row) for row in scheme_service._load_form_fields(db, version_id)]
    return scheme_service.paginate(items, page, page_size)


@router.post("/scheme-versions/{version_id}/form-fields", response_model=FormFieldOut, status_code=201)
def create_form_field(
    version_id: uuid.UUID,
    payload: FormFieldCreate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    field = scheme_service.create_form_field(db, version_id, payload, _actor(principal, request))
    return scheme_service.form_field_out(field)


@router.patch("/form-fields/{field_id}", response_model=FormFieldOut)
def update_form_field(
    field_id: uuid.UUID,
    payload: FormFieldUpdate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    field = scheme_service.update_form_field(db, field_id, payload, _actor(principal, request))
    return scheme_service.form_field_out(field)


@router.delete("/form-fields/{field_id}", response_model=FormFieldOut)
def deactivate_form_field(
    field_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    field = scheme_service.deactivate_form_field(db, field_id, _actor(principal, request))
    return scheme_service.form_field_out(field)


# ---------------------------------------------------------------------------------------
# Document requirements
# ---------------------------------------------------------------------------------------


@router.get(
    "/scheme-versions/{version_id}/document-requirements",
    response_model=Paginated[DocumentRequirementOut],
)
def list_document_requirements(
    version_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=100),
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    scheme_service.get_version_or_404(db, version_id)
    items = [
        scheme_service.document_requirement_out(row)
        for row in scheme_service._load_document_requirements(db, version_id)
    ]
    return scheme_service.paginate(items, page, page_size)


@router.post(
    "/scheme-versions/{version_id}/document-requirements",
    response_model=DocumentRequirementOut,
    status_code=201,
)
def create_document_requirement(
    version_id: uuid.UUID,
    payload: DocumentRequirementCreate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    doc = scheme_service.create_document_requirement(
        db, version_id, payload, _actor(principal, request)
    )
    return scheme_service.document_requirement_out(doc)


@router.patch("/document-requirements/{requirement_id}", response_model=DocumentRequirementOut)
def update_document_requirement(
    requirement_id: uuid.UUID,
    payload: DocumentRequirementUpdate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    doc = scheme_service.update_document_requirement(
        db, requirement_id, payload, _actor(principal, request)
    )
    return scheme_service.document_requirement_out(doc)


@router.delete("/document-requirements/{requirement_id}", response_model=DocumentRequirementOut)
def deactivate_document_requirement(
    requirement_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    doc = scheme_service.deactivate_document_requirement(
        db, requirement_id, _actor(principal, request)
    )
    return scheme_service.document_requirement_out(doc)


# ---------------------------------------------------------------------------------------
# Benefit components
# ---------------------------------------------------------------------------------------


@router.get(
    "/scheme-versions/{version_id}/benefit-components",
    response_model=Paginated[BenefitComponentOut],
)
def list_benefit_components(
    version_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=100),
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    scheme_service.get_version_or_404(db, version_id)
    items = [
        scheme_service.benefit_component_out(row)
        for row in scheme_service._load_benefit_components(db, version_id)
    ]
    return scheme_service.paginate(items, page, page_size)


@router.post(
    "/scheme-versions/{version_id}/benefit-components",
    response_model=BenefitComponentOut,
    status_code=201,
)
def create_benefit_component(
    version_id: uuid.UUID,
    payload: BenefitComponentCreate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    component = scheme_service.create_benefit_component(
        db, version_id, payload, _actor(principal, request)
    )
    return scheme_service.benefit_component_out(component)


@router.patch("/benefit-components/{component_id}", response_model=BenefitComponentOut)
def update_benefit_component(
    component_id: uuid.UUID,
    payload: BenefitComponentUpdate,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    component = scheme_service.update_benefit_component(
        db, component_id, payload, _actor(principal, request)
    )
    return scheme_service.benefit_component_out(component)


@router.delete("/benefit-components/{component_id}", response_model=BenefitComponentOut)
def deactivate_benefit_component(
    component_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    component = scheme_service.deactivate_benefit_component(
        db, component_id, _actor(principal, request)
    )
    return scheme_service.benefit_component_out(component)


# ---------------------------------------------------------------------------------------
# Workflow
# ---------------------------------------------------------------------------------------


@router.get("/scheme-versions/{version_id}/workflow", response_model=WorkflowOut)
def get_workflow(
    version_id: uuid.UUID,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    return scheme_service.get_workflow_admin(db, version_id)


@router.put("/scheme-versions/{version_id}/workflow", response_model=WorkflowOut)
def replace_workflow(
    version_id: uuid.UUID,
    payload: WorkflowIn,
    request: Request,
    principal: AuthPrincipal = Depends(_admin_only),
    db: Session = Depends(get_db),
) -> dict:
    return scheme_service.replace_workflow(db, version_id, payload, _actor(principal, request))
