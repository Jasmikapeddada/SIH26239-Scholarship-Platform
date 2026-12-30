"""Authentication endpoints (docs/design/03-api-contract.md §3)."""

from __future__ import annotations

import hashlib
from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import AuthPrincipal, get_current_principal
from app.core.client_ip import client_ip
from app.core.config import Settings
from app.core.errors import AppError
from app.core.rate_limit import limiter
from app.core.security import (
    CSRF_HEADER_NAME,
    CSRF_HEADER_VALUE,
    REFRESH_COOKIE_NAME,
    REFRESH_COOKIE_PATH,
)
from app.db.session import get_db
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    MeResponse,
    MessageResponse,
    OfficerProfileOut,
    RegisterRequest,
    ResetPasswordRequest,
    StudentProfileOut,
    UserSummary,
)
from app.services import auth_service
from app.services.auth_service import ClientMeta, IssuedSession

router = APIRouter()


def _meta(request: Request) -> ClientMeta:
    return ClientMeta(
        ip=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )


def _limit(request: Request, key: str, *, limit: int, window_seconds: int) -> None:
    settings: Settings = request.app.state.settings
    if not settings.rate_limit_enabled:
        return
    retry_after = limiter.hit(key, limit=limit, window_seconds=window_seconds)
    if retry_after is not None:
        raise AppError(
            "RATE_LIMITED",
            "Too many requests. Please try again later.",
            429,
            headers={"Retry-After": str(retry_after)},
        )


def _block_when_exhausted(request: Request, key: str, *, limit: int, window_seconds: int) -> None:
    """Raise 429 when ``limit`` failure events are already recorded for ``key``."""

    settings: Settings = request.app.state.settings
    if not settings.rate_limit_enabled:
        return
    retry_after = limiter.retry_after(key, limit=limit, window_seconds=window_seconds)
    if retry_after is not None:
        raise AppError(
            "RATE_LIMITED",
            "Too many failed attempts. Please try again later.",
            429,
            headers={"Retry-After": str(retry_after)},
        )


def _ip_key(request: Request, prefix: str) -> str:
    return f"{prefix}:ip:{client_ip(request) or 'unknown'}"


def _email_key(prefix: str, email: str) -> str:
    digest = hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()[:16]
    return f"{prefix}:{digest}"


def _set_refresh_cookie(response: Response, raw_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_token,
        max_age=settings.refresh_token_ttl_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite="strict",
        path=REFRESH_COOKIE_PATH,
    )


def _clear_refresh_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite="strict",
    )


def _require_csrf_header(request: Request) -> None:
    if request.headers.get(CSRF_HEADER_NAME) != CSRF_HEADER_VALUE:
        raise AppError("FORBIDDEN", "Missing or invalid request header.", 403)


def _auth_response(session: IssuedSession) -> AuthResponse:
    return AuthResponse(
        access_token=session.access_token,
        expires_in=session.expires_in,
        user=UserSummary(**auth_service.user_summary(session.user)),
    )


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=AuthResponse)
def register(
    payload: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)
) -> AuthResponse:
    settings: Settings = request.app.state.settings
    _limit(request, _ip_key(request, "register"), limit=settings.rl_register_per_hour, window_seconds=3600)
    session = auth_service.register_user(
        db,
        email=str(payload.email),
        password=payload.password,
        full_name=payload.full_name,
        mobile=payload.mobile,
        settings=settings,
        meta=_meta(request),
    )
    _set_refresh_cookie(response, session.refresh_token, settings)
    return _auth_response(session)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)
) -> AuthResponse:
    settings: Settings = request.app.state.settings
    _limit(request, _ip_key(request, "login"), limit=settings.rl_login_ip_per_min, window_seconds=60)
    email_key = _email_key("login:email", str(payload.email))
    _block_when_exhausted(
        request,
        email_key,
        limit=settings.rl_login_email_per_min,
        window_seconds=60,
    )
    try:
        session = auth_service.login_user(
            db,
            email=str(payload.email),
            password=payload.password,
            settings=settings,
            meta=_meta(request),
        )
    except AppError as exc:
        if exc.code == "UNAUTHENTICATED" and settings.rate_limit_enabled:
            # Only failed attempts count toward the per-email budget.
            limiter.hit(
                email_key, limit=settings.rl_login_email_per_min, window_seconds=60
            )
        raise
    _set_refresh_cookie(response, session.refresh_token, settings)
    return _auth_response(session)


@router.post("/refresh", response_model=AuthResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    settings: Settings = request.app.state.settings
    _require_csrf_header(request)
    _limit(request, _ip_key(request, "refresh"), limit=settings.rl_refresh_per_min, window_seconds=60)
    session = auth_service.refresh_session(
        db,
        raw_token=request.cookies.get(REFRESH_COOKIE_NAME),
        settings=settings,
        meta=_meta(request),
    )
    _set_refresh_cookie(response, session.refresh_token, settings)
    return _auth_response(session)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> Response:
    settings: Settings = request.app.state.settings
    _require_csrf_header(request)
    auth_service.logout_session(
        db,
        raw_token=request.cookies.get(REFRESH_COOKIE_NAME),
        settings=settings,
        meta=_meta(request),
    )
    _clear_refresh_cookie(response, settings)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post(
    "/forgot-password",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=ForgotPasswordResponse,
    response_model_exclude_none=True,
)
def forgot_password(
    payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)
) -> ForgotPasswordResponse:
    settings: Settings = request.app.state.settings
    _limit(
        request,
        _email_key("forgot:email", str(payload.email)),
        limit=settings.rl_forgot_per_15min,
        window_seconds=900,
    )
    dev_token = auth_service.request_password_reset(
        db, email=str(payload.email), settings=settings, meta=_meta(request)
    )
    body: dict[str, Any] = {
        "message": "If an account with that email exists, password reset instructions have been issued."
    }
    if dev_token is not None:
        body["dev_token"] = dev_token
    return ForgotPasswordResponse(**body)


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)
) -> MessageResponse:
    settings: Settings = request.app.state.settings
    _limit(request, _ip_key(request, "reset"), limit=settings.rl_reset_per_min, window_seconds=60)
    auth_service.reset_password(
        db,
        token=payload.token,
        new_password=payload.new_password,
        settings=settings,
        meta=_meta(request),
    )
    return MessageResponse(message="Password has been reset. Please sign in with your new password.")


@router.post("/change-password", response_model=AuthResponse)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    principal: AuthPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> AuthResponse:
    settings: Settings = request.app.state.settings
    session = auth_service.change_password(
        db,
        user_id=principal.user.id,
        current_password=payload.current_password,
        new_password=payload.new_password,
        settings=settings,
        meta=_meta(request),
    )
    _set_refresh_cookie(response, session.refresh_token, settings)
    return _auth_response(session)


@router.get("/me", response_model=MeResponse)
def me(principal: AuthPrincipal = Depends(get_current_principal)) -> MeResponse:
    user = principal.user
    student_profile = (
        StudentProfileOut.model_validate(user.student_profile) if user.student_profile else None
    )
    officer_profile = (
        OfficerProfileOut.model_validate(user.officer_profile) if user.officer_profile else None
    )
    return MeResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        mobile=user.mobile,
        status=user.status,
        roles=list(principal.roles),
        permissions=sorted(principal.permissions),
        must_change_password=user.must_change_password,
        student_profile=student_profile,
        officer_profile=officer_profile,
    )
