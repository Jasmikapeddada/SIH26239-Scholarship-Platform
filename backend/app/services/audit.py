"""Append-only audit trail writer (docs/design/09-security-design.md §7)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import request_id_var
from app.models.audit import AuditLog


def log_event(
    db: Session,
    *,
    action: str,
    entity_type: str,
    summary: str,
    entity_id: str | uuid.UUID | None = None,
    actor_user_id: uuid.UUID | None = None,
    actor_role: str | None = None,
    metadata: dict[str, Any] | None = None,
    ip: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Add an audit row to the current transaction. Never pass secrets or raw PII here."""

    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            summary=summary,
            metadata_json=metadata or {},
            request_id=request_id_var.get(),
            ip=ip,
            user_agent=(user_agent or "")[:300] or None,
        )
    )
