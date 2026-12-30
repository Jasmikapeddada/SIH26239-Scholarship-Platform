"""The signed-in user's own notifications (docs/design/03-api-contract.md §9)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import AuthPrincipal, require_permission
from app.db.session import get_db
from app.models import Notification
from app.schemas.applications import NotificationOut, NotificationPage
from app.services import notification_service

router = APIRouter()
own = require_permission("notification:read_own")


@router.get("", response_model=NotificationPage)
def list_notifications(
    unread: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    principal: AuthPrincipal = Depends(own),
    db: Session = Depends(get_db),
) -> dict:
    return notification_service.list_notifications(
        db, principal.user.id, unread=unread, page=page, page_size=page_size
    )


@router.post("/read-all", status_code=204)
def mark_all_read(principal: AuthPrincipal = Depends(own), db: Session = Depends(get_db)) -> Response:
    notification_service.mark_all_read(db, principal.user.id)
    return Response(status_code=204)


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(
    notification_id: uuid.UUID, principal: AuthPrincipal = Depends(own), db: Session = Depends(get_db)
) -> Notification:
    return notification_service.mark_read(db, principal.user.id, notification_id)
