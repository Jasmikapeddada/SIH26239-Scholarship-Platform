"""In-app notifications (docs/design/05-workflow-routing-design.md §11)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.enums import NotificationType
from app.core.errors import AppError
from app.db.base import utcnow
from app.models import Notification


def notify(
    db: Session,
    *,
    user_id: uuid.UUID,
    type: NotificationType,
    title: str,
    body: str,
    application_id: uuid.UUID,
    dedupe_key: str,
) -> None:
    """Add a notification to the current transaction, once per ``dedupe_key``."""

    exists = db.scalar(
        select(Notification.id).where(Notification.user_id == user_id, Notification.dedupe_key == dedupe_key)
    )
    if exists is None:
        db.add(
            Notification(
                user_id=user_id,
                type=type.value,
                title=title,
                body=body,
                entity_type="application",
                entity_id=str(application_id),
                dedupe_key=dedupe_key,
            )
        )


def unread_count(db: Session, user_id: uuid.UUID) -> int:
    return db.scalar(
        select(func.count()).select_from(Notification).where(
            Notification.user_id == user_id, Notification.read_at.is_(None)
        )
    ) or 0


def list_notifications(
    db: Session, user_id: uuid.UUID, *, unread: bool, page: int, page_size: int
) -> dict[str, Any]:
    where = [Notification.user_id == user_id]
    if unread:
        where.append(Notification.read_at.is_(None))
    total = db.scalar(select(func.count()).select_from(Notification).where(*where)) or 0
    items = db.scalars(
        select(Notification)
        .where(*where)
        .order_by(Notification.created_at.desc(), Notification.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": -(-total // page_size),
        "unread": unread_count(db, user_id),
    }


def mark_read(db: Session, user_id: uuid.UUID, notification_id: uuid.UUID) -> Notification:
    row = db.scalars(
        select(Notification).where(Notification.id == notification_id, Notification.user_id == user_id)
    ).first()
    if row is None:
        raise AppError("NOT_FOUND", "Notification not found.", 404)
    if row.read_at is None:
        row.read_at = utcnow()
        db.commit()
    return row


def mark_all_read(db: Session, user_id: uuid.UUID) -> None:
    db.execute(
        update(Notification)
        .where(Notification.user_id == user_id, Notification.read_at.is_(None))
        .values(read_at=utcnow())
    )
    db.commit()
