"""The signed-in student's profile, eligibility pre-check and dashboard."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import AuthPrincipal, client_meta, require_permission
from app.db.session import get_db
from app.schemas.applications import (
    DashboardResponse,
    EvaluationOut,
    PrecheckRequest,
    ProfileResponse,
    ProfileUpdate,
)
from app.services import application_service, profile_service

router = APIRouter()


@router.get("/profile", response_model=ProfileResponse)
def get_profile(principal: AuthPrincipal = Depends(require_permission("profile:read_own"))) -> dict:
    return application_service.profile_response(principal.user)


@router.put("/profile", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdate,
    request: Request,
    principal: AuthPrincipal = Depends(require_permission("profile:update_own")),
    db: Session = Depends(get_db),
) -> dict:
    profile_service.update_profile(db, principal.user, payload, client_meta(request))
    return application_service.profile_response(principal.user)


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(
    principal: AuthPrincipal = Depends(require_permission("application:read_own")),
    db: Session = Depends(get_db),
) -> dict:
    return application_service.dashboard(db, principal.user)


@router.post("/eligibility-precheck", response_model=EvaluationOut)
def eligibility_precheck(
    payload: PrecheckRequest,
    principal: AuthPrincipal = Depends(require_permission("application:create_own")),
    db: Session = Depends(get_db),
) -> dict:
    return application_service.precheck(db, principal.user, payload)
