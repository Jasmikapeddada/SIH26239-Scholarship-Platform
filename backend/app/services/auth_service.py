"""Authentication service: registration, login, refresh rotation, logout, password reset.

Implements docs/design/09-security-design.md §3. Route handlers stay thin; all state
changes, audit events and token bookkeeping happen here in one transaction.
"""

from __future__ import annotations

import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.core.enums import RoleCode, UserStatus
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_email_for_audit,
    hash_password,
    hash_token,
    password_needs_rehash,
    validate_password_policy,
    verify_password,
)
from app.models.auth import PasswordResetToken, RefreshToken, Role, User
from app.models.profile import StudentProfile
from app.services.audit import log_event

logger = logging.getLogger("app.auth")

# Verified against when the email is unknown so timing does not reveal account existence.
_DUMMY_HASH = hash_password("Dummy-Password-Not-Used-1!")

_USER_LOAD = (
    selectinload(User.roles).selectinload(Role.permissions),
    selectinload(User.student_profile),
    selectinload(User.officer_profile),
)


@dataclass(frozen=True)
class ClientMeta:
    ip: str | None = None
    user_agent: str | None = None


@dataclass
class IssuedSession:
    access_token: str
    expires_in: int
    refresh_token: str
    user: User


def _now() -> datetime:
    return datetime.now(UTC)


def _as_utc(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _validation_error(field: str, issue: str) -> AppError:
    return AppError("VALIDATION_ERROR", "Request validation failed.", 422, [{"field": field, "issue": issue}])


def role_codes(user: User) -> list[str]:
    return sorted(role.code for role in user.roles)


def permission_codes(user: User) -> list[str]:
    codes = {perm.code for role in user.roles for perm in role.permissions}
    return sorted(codes)


def user_summary(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "mobile": user.mobile,
        "roles": role_codes(user),
        "status": user.status,
    }


def _load_user_by_email(db: Session, email: str) -> User | None:
    stmt = select(User).options(*_USER_LOAD).where(func.lower(User.email) == email)
    return db.scalars(stmt).first()


def _load_user_by_id(db: Session, user_id: uuid.UUID) -> User | None:
    stmt = select(User).options(*_USER_LOAD).where(User.id == user_id)
    return db.scalars(stmt).first()


def _role(db: Session, code: RoleCode) -> Role:
    role = db.scalars(select(Role).where(Role.code == code.value)).first()
    if role is None:
        raise AppError("INTERNAL_ERROR", "Role configuration is missing.", 500)
    return role


def _actor_role(user: User) -> str | None:
    codes = role_codes(user)
    return codes[0] if codes else None


def _issue_session(db: Session, user: User, settings: Settings, meta: ClientMeta) -> IssuedSession:
    token, expires_in, _ = create_access_token(
        user_id=str(user.id),
        roles=role_codes(user),
        token_version=user.token_version,
        secret=settings.jwt_secret,
        ttl_minutes=settings.access_token_ttl_min,
    )
    raw_refresh = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=_now() + timedelta(days=settings.refresh_token_ttl_days),
            ip=meta.ip,
            user_agent=(meta.user_agent or "")[:300] or None,
        )
    )
    return IssuedSession(access_token=token, expires_in=expires_in, refresh_token=raw_refresh, user=user)


def _revoke_all_refresh_tokens(db: Session, user_id: uuid.UUID, now: datetime) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )


def register_user(
    db: Session,
    *,
    email: str,
    password: str,
    full_name: str,
    mobile: str | None,
    settings: Settings,
    meta: ClientMeta,
) -> IssuedSession:
    normalized = _normalize_email(email)
    clean_mobile = mobile.strip() if mobile else None
    if clean_mobile == "":
        clean_mobile = None

    problems = validate_password_policy(password, email=normalized)
    if problems:
        raise _validation_error("password", " ".join(problems))

    existing_email = db.scalars(select(User.id).where(func.lower(User.email) == normalized)).first()
    if existing_email is not None:
        raise AppError("CONFLICT", "An account with this email already exists.", 409)
    if clean_mobile is not None:
        existing_mobile = db.scalars(select(User.id).where(User.mobile == clean_mobile)).first()
        if existing_mobile is not None:
            raise AppError(
                "CONFLICT",
                "An account with this mobile number already exists.",
                409,
                [{"field": "mobile", "issue": "Already registered."}],
            )

    user = User(
        email=normalized,
        password_hash=hash_password(password),
        full_name=full_name.strip(),
        mobile=clean_mobile,
        status=UserStatus.ACTIVE.value,
    )
    user.roles.append(_role(db, RoleCode.STUDENT))
    db.add(user)
    db.flush()
    db.add(
        StudentProfile(
            user_id=user.id,
            student_code=f"SIM-STU-{uuid.uuid4().hex[:8].upper()}",
        )
    )
    db.refresh(user)
    session = _issue_session(db, user, settings, meta)
    log_event(
        db,
        action="auth.register",
        entity_type="user",
        entity_id=user.id,
        summary="Student account registered.",
        actor_user_id=user.id,
        actor_role=RoleCode.STUDENT.value,
        metadata={"roles": role_codes(user)},
        ip=meta.ip,
        user_agent=meta.user_agent,
    )
    db.commit()
    user = _load_user_by_id(db, user.id) or user
    session.user = user
    return session


def login_user(
    db: Session, *, email: str, password: str, settings: Settings, meta: ClientMeta
) -> IssuedSession:
    normalized = _normalize_email(email)
    user = _load_user_by_email(db, normalized)
    password_hash = user.password_hash if user is not None else _DUMMY_HASH
    password_ok = verify_password(password_hash, password)

    if user is None or not password_ok:
        log_event(
            db,
            action="auth.login_failed",
            entity_type="user",
            entity_id=user.id if user is not None else None,
            summary="Login failed: invalid credentials.",
            actor_user_id=None,
            metadata={"email_hash": hash_email_for_audit(normalized), "reason": "invalid_credentials"},
            ip=meta.ip,
            user_agent=meta.user_agent,
        )
        db.commit()
        raise AppError("UNAUTHENTICATED", "Invalid email or password.", 401)

    if user.status != UserStatus.ACTIVE.value:
        log_event(
            db,
            action="auth.login_failed",
            entity_type="user",
            entity_id=user.id,
            summary="Login failed: account not active.",
            actor_user_id=None,
            actor_role=_actor_role(user),
            metadata={"email_hash": hash_email_for_audit(normalized), "reason": "account_not_active"},
            ip=meta.ip,
            user_agent=meta.user_agent,
        )
        db.commit()
        raise AppError("UNAUTHENTICATED", "Invalid email or password.", 401)

    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    user.last_login_at = _now()
    session = _issue_session(db, user, settings, meta)
    log_event(
        db,
        action="auth.login_success",
        entity_type="user",
        entity_id=user.id,
        summary="Login succeeded.",
        actor_user_id=user.id,
        actor_role=_actor_role(user),
        metadata={"roles": role_codes(user)},
        ip=meta.ip,
        user_agent=meta.user_agent,
    )
    db.commit()
    return session


def _within_rotation_grace(db: Session, row: RefreshToken, settings: Settings, now: datetime) -> bool:
    """True when a just-rotated token is a second tab's request, not a replay.

    The token must have been rotated (not revoked by sign-out, a password change or reuse
    detection) within the grace period, and its sign-in must still have a live token.
    """

    if row.revoked_at is None or row.replaced_by_id is None:
        return False
    if now - _as_utc(row.revoked_at) > timedelta(seconds=settings.refresh_reuse_grace_seconds):
        return False
    live = db.scalars(
        select(RefreshToken.id).where(
            RefreshToken.family_id == row.family_id,
            RefreshToken.revoked_at.is_(None),
        )
    ).first()
    return live is not None


def refresh_session(
    db: Session, *, raw_token: str | None, settings: Settings, meta: ClientMeta
) -> IssuedSession:
    if not raw_token:
        raise AppError("UNAUTHENTICATED", "Session is missing or has expired. Please sign in again.", 401)

    token_hash = hash_token(raw_token)
    row = db.scalars(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
    ).first()
    if row is None:
        raise AppError("UNAUTHENTICATED", "Session is missing or has expired. Please sign in again.", 401)

    now = _now()
    user = _load_user_by_id(db, row.user_id)

    if row.revoked_at is not None and not _within_rotation_grace(db, row, settings, now):
        # Reuse of an already-rotated token: revoke the whole family for this user.
        _revoke_all_refresh_tokens(db, row.user_id, now)
        log_event(
            db,
            action="auth.refresh_reuse_detected",
            entity_type="refresh_token",
            entity_id=row.id,
            summary="Revoked refresh token was presented again; all sessions revoked.",
            actor_user_id=row.user_id,
            actor_role=_actor_role(user) if user is not None else None,
            ip=meta.ip,
            user_agent=meta.user_agent,
        )
        db.commit()
        raise AppError("UNAUTHENTICATED", "Session is no longer valid. Please sign in again.", 401)

    if _as_utc(row.expires_at) <= now:
        row.revoked_at = now
        db.commit()
        raise AppError("UNAUTHENTICATED", "Session has expired. Please sign in again.", 401)

    if user is None or user.status != UserStatus.ACTIVE.value:
        row.revoked_at = now
        db.commit()
        raise AppError("UNAUTHENTICATED", "Session is no longer valid. Please sign in again.", 401)

    raw_new = generate_refresh_token()
    new_row = RefreshToken(
        user_id=user.id,
        family_id=row.family_id,
        token_hash=hash_token(raw_new),
        expires_at=now + timedelta(days=settings.refresh_token_ttl_days),
        ip=meta.ip,
        user_agent=(meta.user_agent or "")[:300] or None,
    )
    db.add(new_row)
    db.flush()
    if row.revoked_at is None:
        row.revoked_at = now
        row.replaced_by_id = new_row.id
    token, expires_in, _ = create_access_token(
        user_id=str(user.id),
        roles=role_codes(user),
        token_version=user.token_version,
        secret=settings.jwt_secret,
        ttl_minutes=settings.access_token_ttl_min,
    )
    log_event(
        db,
        action="auth.refresh",
        entity_type="refresh_token",
        entity_id=new_row.id,
        summary="Access token refreshed; refresh token rotated.",
        actor_user_id=user.id,
        actor_role=_actor_role(user),
        ip=meta.ip,
        user_agent=meta.user_agent,
    )
    db.commit()
    return IssuedSession(access_token=token, expires_in=expires_in, refresh_token=raw_new, user=user)


def logout_session(
    db: Session, *, raw_token: str | None, settings: Settings, meta: ClientMeta
) -> None:
    if not raw_token:
        return
    now = _now()
    row = db.scalars(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_token)).with_for_update()
    ).first()
    if row is None:
        return
    # A second tab may hold a sibling token of the same sign-in: end the whole family.
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == row.family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    user = _load_user_by_id(db, row.user_id)
    log_event(
        db,
        action="auth.logout",
        entity_type="refresh_token",
        entity_id=row.id,
        summary="User logged out; refresh token revoked.",
        actor_user_id=row.user_id,
        actor_role=_actor_role(user) if user is not None else None,
        ip=meta.ip,
        user_agent=meta.user_agent,
    )
    db.commit()


def request_password_reset(
    db: Session, *, email: str, settings: Settings, meta: ClientMeta
) -> str | None:
    """Always returns silently for unknown emails. Returns a dev token only when enabled.

    The token is returned only in development, only when ``DEV_EXPOSE_RESET_TOKEN`` is on, and
    never for administrator or officer accounts."""

    normalized = _normalize_email(email)
    user = _load_user_by_email(db, normalized)
    dev_token: str | None = None
    if user is not None and user.status == UserStatus.ACTIVE.value:
        raw_token = secrets.token_urlsafe(32)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=_now() + timedelta(minutes=settings.password_reset_ttl_min),
            )
        )
        if (
            settings.env == "development"
            and settings.dev_expose_reset_token
            and role_codes(user) == [RoleCode.STUDENT.value]
        ):
            dev_token = raw_token
        log_event(
            db,
            action="auth.password_reset_requested",
            entity_type="user",
            entity_id=user.id,
            summary="Password reset requested.",
            actor_user_id=user.id,
            ip=meta.ip,
            user_agent=meta.user_agent,
        )
        db.commit()
    return dev_token


def reset_password(
    db: Session, *, token: str, new_password: str, settings: Settings, meta: ClientMeta
) -> None:
    now = _now()
    row = db.scalars(
        select(PasswordResetToken)
        .where(PasswordResetToken.token_hash == hash_token(token))
        .with_for_update()
    ).first()
    if row is None or row.used_at is not None or _as_utc(row.expires_at) <= now:
        raise AppError("BAD_REQUEST", "Password reset link is invalid or has expired.", 400)

    user = _load_user_by_id(db, row.user_id)
    if user is None or user.status != UserStatus.ACTIVE.value:
        raise AppError("BAD_REQUEST", "Password reset link is invalid or has expired.", 400)

    problems = validate_password_policy(new_password, email=user.email)
    if problems:
        raise _validation_error("new_password", " ".join(problems))

    user.password_hash = hash_password(new_password)
    user.token_version += 1
    row.used_at = now
    _revoke_all_refresh_tokens(db, user.id, now)
    log_event(
        db,
        action="auth.password_reset_completed",
        entity_type="user",
        entity_id=user.id,
        summary="Password reset completed; all sessions revoked.",
        actor_user_id=user.id,
        actor_role=_actor_role(user),
        ip=meta.ip,
        user_agent=meta.user_agent,
    )
    db.commit()


def change_password(
    db: Session,
    *,
    user_id: uuid.UUID,
    current_password: str,
    new_password: str,
    settings: Settings,
    meta: ClientMeta,
) -> IssuedSession:
    user = _load_user_by_id(db, user_id)
    if user is None or user.status != UserStatus.ACTIVE.value:
        raise AppError("UNAUTHENTICATED", "Authentication required.", 401)
    if not verify_password(user.password_hash, current_password):
        raise _validation_error("current_password", "Current password is incorrect.")
    problems = validate_password_policy(new_password, email=user.email)
    if problems:
        raise _validation_error("new_password", " ".join(problems))
    if current_password == new_password:
        raise _validation_error("new_password", "New password must differ from the current password.")

    now = _now()
    user.password_hash = hash_password(new_password)
    user.token_version += 1
    user.must_change_password = False
    _revoke_all_refresh_tokens(db, user.id, now)
    session = _issue_session(db, user, settings, meta)
    log_event(
        db,
        action="auth.password_changed",
        entity_type="user",
        entity_id=user.id,
        summary="Password changed; previous sessions revoked.",
        actor_user_id=user.id,
        actor_role=_actor_role(user),
        ip=meta.ip,
        user_agent=meta.user_agent,
    )
    db.commit()
    return session


def permissions_for(user: User) -> list[str]:
    return permission_codes(user)
