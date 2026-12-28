"""Password hashing, password policy, JWT access tokens and opaque refresh tokens.

Implements docs/design/09-security-design.md §3. Password hashes never leave this module
except for storage in ``users.password_hash``.
"""

from __future__ import annotations

import hashlib
import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.errors import AppError

# Argon2id parameters from the design (64 MiB, time 2, parallelism 2).
_hasher = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2, hash_len=32, salt_len=16)

PASSWORD_MIN_LENGTH = 10
PASSWORD_MAX_LENGTH = 128

# Small built-in list of obviously trivial passwords (not a real breach corpus).
_COMMON_PASSWORDS = frozenset(
    {
        "password12",
        "password123",
        "password1234",
        "1234567890",
        "qwerty12345",
        "letmein1234",
        "welcome1234",
        "changeme123",
        "administrator",
        "scholarship",
    }
)

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_TYPE = "access"

REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/api/v1/auth"
CSRF_HEADER_NAME = "X-Requested-With"
CSRF_HEADER_VALUE = "fetch"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return False


def validate_password_policy(password: str, *, email: str | None = None) -> list[str]:
    """Return a list of policy problems; empty means the password is acceptable."""

    problems: list[str] = []
    if len(password) < PASSWORD_MIN_LENGTH:
        problems.append(f"Password must be at least {PASSWORD_MIN_LENGTH} characters long.")
    if len(password) > PASSWORD_MAX_LENGTH:
        problems.append(f"Password must be at most {PASSWORD_MAX_LENGTH} characters long.")
    categories = sum(
        [
            bool(re.search(r"[a-z]", password)),
            bool(re.search(r"[A-Z]", password)),
            bool(re.search(r"[0-9]", password)),
            bool(re.search(r"[^A-Za-z0-9]", password)),
        ]
    )
    if categories < 3:
        problems.append(
            "Password must contain at least 3 of: lowercase letters, uppercase letters, digits, symbols."
        )
    lowered = password.lower()
    if lowered in _COMMON_PASSWORDS:
        problems.append("Password is too common; choose a less predictable passphrase.")
    if email:
        local = email.split("@", 1)[0].lower()
        if len(local) >= 4 and local in lowered:
            problems.append("Password must not contain the email name.")
    return problems


def generate_refresh_token() -> str:
    """Opaque URL-safe refresh token (the raw value is only sent in the httpOnly cookie)."""

    return secrets.token_urlsafe(48)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def hash_email_for_audit(email: str) -> str:
    """Non-reversible short fingerprint so failed logins for unknown emails are not stored raw."""

    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()[:16]


def create_access_token(
    *,
    user_id: str,
    roles: list[str],
    token_version: int,
    secret: str,
    ttl_minutes: int,
    now: datetime | None = None,
) -> tuple[str, int, str]:
    """Return ``(jwt, expires_in_seconds, jti)``."""

    issued = now or datetime.now(UTC)
    expires = issued + timedelta(minutes=ttl_minutes)
    jti = secrets.token_hex(16)
    payload: dict[str, Any] = {
        "sub": user_id,
        "roles": roles,
        "token_version": token_version,
        "typ": ACCESS_TOKEN_TYPE,
        "iat": int(issued.timestamp()),
        "exp": int(expires.timestamp()),
        "jti": jti,
    }
    token = jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)
    return token, int((expires - issued).total_seconds()), jti


def decode_access_token(token: str, *, secret: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, secret, algorithms=[JWT_ALGORITHM], options={"require": ["sub", "exp", "iat"]})
    except jwt.ExpiredSignatureError as exc:
        raise AppError("UNAUTHENTICATED", "Session has expired. Please sign in again.", 401) from exc
    except jwt.InvalidTokenError as exc:
        raise AppError("UNAUTHENTICATED", "Invalid authentication token.", 401) from exc
    if payload.get("typ") != ACCESS_TOKEN_TYPE:
        raise AppError("UNAUTHENTICATED", "Invalid authentication token.", 401)
    return payload
