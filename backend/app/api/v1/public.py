"""Public catalogue endpoints (docs/design/03-api-contract.md §4)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.schemes import Paginated, PublicMetaResponse, PublicSchemeDetail, PublicSchemeSummary
from app.services import scheme_service

router = APIRouter()


@router.get("/schemes", response_model=Paginated[PublicSchemeSummary])
def list_public_schemes(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict:
    items = scheme_service.list_public_schemes(db)
    return scheme_service.paginate(items, page, page_size)


@router.get(
    "/schemes/{code}",
    response_model=PublicSchemeDetail,
    response_model_exclude_none=True,
)
def get_public_scheme(code: str, db: Session = Depends(get_db)) -> dict:
    return scheme_service.get_public_scheme(db, code)


@router.get("/meta", response_model=PublicMetaResponse)
def get_public_meta(db: Session = Depends(get_db)) -> dict:
    return scheme_service.public_meta(db)
