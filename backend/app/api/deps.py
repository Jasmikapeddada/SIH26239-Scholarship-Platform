"""Authentication and authorisation dependencies for FastAPI routes."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.client_ip import client_ip
from app.core.enums import UserStatus
from app.core.errors import AppError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.auth import Role, User
from app.services.auth_service import ClientMeta
from app.services.storage import LocalFileStorage, StorageService


@dataclass
class AuthPrincipal:
    user: User
    roles: tuple[str, ...]
    permissions: frozenset[str]


def get_storage(request: Request) -> StorageService:
    return LocalFileStorage(request.app.state.settings.storage_root)


def client_meta(request: Request) -> ClientMeta:
    return ClientMeta(ip=client_ip(request), user_agent=request.headers.get("user-agent"))


def _load_user(db: Session, user_id: str) -> User | None:
    import uuid

    try:
        parsed = uuid.UUID(user_id)
    except (ValueError, TypeError):
        return None
    stmt = (
        select(User)
        .options(
            selectinload(User.roles).selectinload(Role.permissions),
            selectinload(User.student_profile),
            selectinload(User.officer_profile),
        )
        .where(User.id == parsed)
    )
    return db.scalars(stmt).first()


def get_current_principal(request: Request, db: Session = Depends(get_db)) -> AuthPrincipal:
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AppError("UNAUTHENTICATED", "Authentication required.", 401)
    settings = request.app.state.settings
    payload = decode_access_token(token.strip(), secret=settings.jwt_secret)
    user = _load_user(db, str(payload.get("sub", "")))
    if user is None or user.status != UserStatus.ACTIVE.value:
        raise AppError("UNAUTHENTICATED", "Authentication required.", 401)
    if payload.get("token_version") != user.token_version:
        raise AppError("UNAUTHENTICATED", "Session is no longer valid. Please sign in again.", 401)
    roles = tuple(sorted(role.code for role in user.roles))
    permissions = frozenset(perm.code for role in user.roles for perm in role.permissions)
    return AuthPrincipal(user=user, roles=roles, permissions=permissions)


def require_permission(permission: str) -> Callable[[AuthPrincipal], AuthPrincipal]:
    def dependency(principal: AuthPrincipal = Depends(get_current_principal)) -> AuthPrincipal:
        if permission not in principal.permissions:
            raise AppError("FORBIDDEN", "You do not have permission to perform this action.", 403)
        return principal

    return dependency


def require_any_role(*role_codes: str) -> Callable[[AuthPrincipal], AuthPrincipal]:
    allowed = frozenset(role_codes)

    def dependency(principal: AuthPrincipal = Depends(get_current_principal)) -> AuthPrincipal:
        if not allowed.intersection(principal.roles):
            raise AppError("FORBIDDEN", "You do not have permission to perform this action.", 403)
        return principal

    return dependency
