"""Opening and removing documents (docs/design/03-api-contract.md §8)."""

from __future__ import annotations

import uuid
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import AuthPrincipal, client_meta, get_current_principal, get_storage, require_permission
from app.db.session import get_db
from app.schemas.applications import ApplicationDetail
from app.services import application_service, document_service
from app.services.storage import StorageService

router = APIRouter()


@router.get("/{document_id}/file")
def open_document(
    document_id: uuid.UUID,
    request: Request,
    disposition: Literal["inline", "attachment"] = "inline",
    principal: AuthPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage),
) -> Response:
    doc, data = document_service.open_file(
        db,
        storage,
        principal.user,
        principal.roles,
        principal.permissions,
        document_id,
        client_meta(request),
    )
    return Response(
        content=data,
        media_type=doc.mime_type,
        headers={
            "Content-Disposition": f"{disposition}; filename*=UTF-8''{quote(doc.original_filename, safe='')}",
            "Cache-Control": "private, no-store",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.delete("/{document_id}", response_model=ApplicationDetail)
def delete_document(
    document_id: uuid.UUID,
    request: Request,
    principal: AuthPrincipal = Depends(require_permission("document:delete_own_draft")),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage),
) -> dict:
    return application_service.remove_document(
        db, storage, principal.user, document_id, client_meta(request)
    )
