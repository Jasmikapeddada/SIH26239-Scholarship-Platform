"""Authentication, session and RBAC tests (AUTH-01…10; docs/design/09-security-design.md §11)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import AuthPrincipal, require_permission
from app.core.config import Settings
from app.core.rate_limit import RateLimiter
from app.core.security import create_access_token, hash_token, verify_password
from app.main import create_app
from app.models import AuditLog, PasswordResetToken, RefreshToken, Role, User
from app.seed import ensure_admin, ensure_demo_officers, ensure_demo_student, seed_reference

STRONG_PASSWORD = "Synthetic-Phrase-9xQ!"
NEW_PASSWORD = "Synthetic-Phrase-7wK!"
ADMIN_PASSWORD = "Synthetic-Secret-4mZ!"
DEMO_PASSWORD = "Synthetic-Demo-8rT!"

STUDENT_EMAIL = "student.one@example.test"
API = "/api/v1/auth"
CSRF = {"X-Requested-With": "fetch"}


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register(
    client: TestClient,
    *,
    email: str = STUDENT_EMAIL,
    password: str = STRONG_PASSWORD,
    full_name: str = "Synthetic Student One",
    mobile: str | None = None,
    **extra: object,
):
    payload: dict[str, object] = {
        "email": email,
        "password": password,
        "full_name": full_name,
        **extra,
    }
    if mobile is not None:
        payload["mobile"] = mobile
    response = client.post(f"{API}/register", json=payload)
    return response


def _login(client: TestClient, email: str, password: str):
    return client.post(f"{API}/login", json={"email": email, "password": password})


def _client_for(
    settings: Settings, session_factory: sessionmaker[Session], **overrides: object
) -> TestClient:
    test_settings = settings.model_copy(update=overrides)
    application = create_app(test_settings)
    application.state.session_factory = session_factory
    return TestClient(application)


def _refresh_cookie(response) -> str:
    value = response.cookies.get("refresh_token")
    assert value, "refresh_token cookie missing"
    return value


def _use_refresh_cookie(client: TestClient, raw_token: str) -> None:
    client.cookies.clear()
    client.cookies.set("refresh_token", raw_token, path="/api/v1/auth")


def _age_rotation(db: Session, raw_token: str, seconds: int = 60) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == hash_token(raw_token))
        .values(revoked_at=datetime.now(UTC) - timedelta(seconds=seconds))
    )
    db.commit()


def _audit_rows(db: Session, action: str | None = None) -> list[AuditLog]:
    db.rollback()
    stmt = select(AuditLog).order_by(AuditLog.id)
    if action is not None:
        stmt = stmt.where(AuditLog.action == action)
    return list(db.scalars(stmt).all())


def _user(db: Session, email: str) -> User:
    db.rollback()
    user = db.scalars(
        select(User).where(func.lower(User.email) == email.lower())
    ).one()
    return user


# --------------------------------------------------------------------------- registration


def test_register_creates_student_with_hashed_password_profile_and_cookies(client, db):
    response = _register(client, mobile="SYN-MOB-0001")
    assert response.status_code == 201
    assert response.json()["token_type"] == "bearer"
    assert response.json()["expires_in"] == 20 * 60
    user_body = response.json()["user"]
    assert user_body["email"] == STUDENT_EMAIL
    assert user_body["roles"] == ["STUDENT"]
    assert user_body["status"] == "active"
    assert user_body["mobile"] == "SYN-MOB-0001"
    assert STRONG_PASSWORD not in response.text

    set_cookie = response.headers["set-cookie"].lower()
    assert "refresh_token=" in set_cookie
    assert "httponly" in set_cookie
    assert "samesite=strict" in set_cookie
    assert "path=/api/v1/auth" in set_cookie

    user = _user(db, STUDENT_EMAIL)
    assert user.password_hash != STRONG_PASSWORD
    assert user.password_hash.startswith("$argon2id$")
    assert verify_password(user.password_hash, STRONG_PASSWORD)
    assert user.token_version == 1
    assert user.student_profile is not None
    assert user.student_profile.student_code.startswith("SIM-STU-")

    raw_refresh = _refresh_cookie(response)
    tokens = db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id)).all()
    assert len(tokens) == 1
    assert tokens[0].token_hash == hash_token(raw_refresh)
    assert tokens[0].token_hash != raw_refresh
    assert tokens[0].revoked_at is None

    register_audit = _audit_rows(db, "auth.register")
    assert len(register_audit) == 1
    assert register_audit[0].actor_user_id == user.id
    assert register_audit[0].actor_role == "STUDENT"
    assert register_audit[0].request_id
    assert STRONG_PASSWORD not in str(register_audit[0].metadata_json)

    me = client.get(f"{API}/me", headers=_bearer(response.json()["access_token"]))
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["roles"] == ["STUDENT"]
    assert me_body["must_change_password"] is False
    assert "application:submit_own" in me_body["permissions"]
    assert "admin:users" not in me_body["permissions"]
    assert me_body["officer_profile"] is None
    assert me_body["student_profile"]["student_code"].startswith("SIM-STU-")


def test_register_rejects_weak_passwords_with_field_details(client, db):
    weak_cases = [
        ("weak0@example.test", "short1!A"),  # too short
        ("weak1@example.test", "alllowercaseletters"),  # one character class
        ("weak2@example.test", "Password123"),  # trivial/common password
        ("student.one@example.test", "Synthetic-student.one-9xQ!"),  # contains email local part
    ]
    for email, password in weak_cases:
        response = _register(client, email=email, password=password)
        assert response.status_code == 422, password
        error = response.json()["error"]
        assert error["code"] == "VALIDATION_ERROR"
        assert error["details"][0]["field"] == "password"
        assert password not in response.text
    assert db.scalar(select(func.count()).select_from(User)) == 0


def test_register_duplicate_email_is_case_insensitive_and_conflicts(client, db):
    assert _register(client).status_code == 201
    duplicate = _register(client, email="STUDENT.ONE@example.test")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "CONFLICT"
    assert duplicate.json()["error"]["message"] == "An account with this email already exists."


def test_register_duplicate_mobile_conflicts(client, db):
    assert _register(client, email="first@example.test", mobile="SYN-MOB-0002").status_code == 201
    duplicate = _register(client, email="second@example.test", mobile="SYN-MOB-0002")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["details"][0]["field"] == "mobile"


def test_register_rejects_unknown_fields(client):
    response = _register(client, role="ADMIN")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


# --------------------------------------------------------------------------- login


def test_login_success_and_failure_are_audited_without_raw_secrets(client, db):
    assert _register(client).status_code == 201
    client.cookies.clear()

    logged_in = _login(client, "Student.One@example.test", STRONG_PASSWORD)
    assert logged_in.status_code == 200
    assert logged_in.json()["user"]["email"] == STUDENT_EMAIL
    assert _refresh_cookie(logged_in)
    assert STRONG_PASSWORD not in logged_in.text
    assert _user(db, STUDENT_EMAIL).last_login_at is not None
    assert len(_audit_rows(db, "auth.login_success")) == 1

    client.cookies.clear()
    wrong = _login(client, STUDENT_EMAIL, "Definitely-Wrong-Pass-9!")
    assert wrong.status_code == 401
    assert wrong.json()["error"]["code"] == "UNAUTHENTICATED"
    assert wrong.json()["error"]["message"] == "Invalid email or password."
    assert "Definitely-Wrong-Pass-9!" not in wrong.text

    unknown = _login(client, "nobody@example.test", STRONG_PASSWORD)
    assert unknown.status_code == 401
    assert unknown.json()["error"]["message"] == wrong.json()["error"]["message"]

    failures = _audit_rows(db, "auth.login_failed")
    assert len(failures) == 2
    for row in failures:
        assert STUDENT_EMAIL not in str(row.metadata_json)
        assert "password" not in str(row.metadata_json).lower()
        assert "email_hash" in row.metadata_json
        assert row.actor_user_id is None or row.metadata_json.get("reason") == "invalid_credentials"
    assert {row.metadata_json["reason"] for row in failures} == {"invalid_credentials"}
    assert failures[1].actor_user_id is None


def test_disabled_user_cannot_login_and_existing_tokens_are_rejected(client, db):
    registered = _register(client)
    access = registered.json()["access_token"]
    raw_refresh = _refresh_cookie(registered)
    user = _user(db, STUDENT_EMAIL)

    db.execute(
        update(User).where(User.id == user.id).values(status="disabled")
    )
    db.commit()
    client.cookies.clear()

    login = _login(client, STUDENT_EMAIL, STRONG_PASSWORD)
    assert login.status_code == 401
    assert login.json()["error"]["message"] == "Invalid email or password."
    failures = _audit_rows(db, "auth.login_failed")
    assert failures[-1].metadata_json["reason"] == "account_not_active"

    me = client.get(f"{API}/me", headers=_bearer(access))
    assert me.status_code == 401

    _use_refresh_cookie(client, raw_refresh)
    refreshed = client.post(f"{API}/refresh", headers=CSRF)
    assert refreshed.status_code == 401
    db.rollback()
    rows = db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id)).all()
    assert all(row.revoked_at is not None for row in rows)


# --------------------------------------------------------------------------- access tokens / me


def test_me_rejects_missing_malformed_expired_and_forged_tokens(client, db, settings):
    registered = _register(client)
    user = _user(db, STUDENT_EMAIL)
    token = registered.json()["access_token"]

    assert client.get(f"{API}/me").status_code == 401
    assert client.get(f"{API}/me", headers={"Authorization": "Token abc"}).status_code == 401
    assert client.get(f"{API}/me", headers=_bearer("not-a-jwt")).status_code == 401

    forged, _, _ = create_access_token(
        user_id=str(user.id),
        roles=["STUDENT"],
        token_version=user.token_version,
        secret="some-other-secret-that-is-long-enough",
        ttl_minutes=20,
    )
    assert client.get(f"{API}/me", headers=_bearer(forged)).status_code == 401

    expired, _, _ = create_access_token(
        user_id=str(user.id),
        roles=["STUDENT"],
        token_version=user.token_version,
        secret=settings.jwt_secret,
        ttl_minutes=20,
        now=datetime.now(UTC) - timedelta(minutes=40),
    )
    expired_response = client.get(f"{API}/me", headers=_bearer(expired))
    assert expired_response.status_code == 401
    assert expired_response.json()["error"]["code"] == "UNAUTHENTICATED"
    assert "expired" in expired_response.json()["error"]["message"].lower()

    assert client.get(f"{API}/me", headers=_bearer(token)).status_code == 200


def test_access_token_with_stale_token_version_is_rejected(client, db, settings):
    registered = _register(client)
    user = _user(db, STUDENT_EMAIL)
    db.execute(update(User).where(User.id == user.id).values(token_version=user.token_version + 1))
    db.commit()
    response = client.get(f"{API}/me", headers=_bearer(registered.json()["access_token"]))
    assert response.status_code == 401


# --------------------------------------------------------------------------- refresh rotation


def test_refresh_rotates_tokens_and_reuse_revokes_family(client, db):
    registered = _register(client)
    raw_r1 = _refresh_cookie(registered)
    access_1 = registered.json()["access_token"]

    rotated = client.post(f"{API}/refresh", headers=CSRF)
    assert rotated.status_code == 200
    raw_r2 = _refresh_cookie(rotated)
    assert raw_r2 != raw_r1
    assert rotated.json()["access_token"] != access_1
    assert len(_audit_rows(db, "auth.refresh")) == 1

    user = _user(db, STUDENT_EMAIL)
    rows = {
        row.token_hash: row
        for row in db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id)).all()
    }
    first, second = rows[hash_token(raw_r1)], rows[hash_token(raw_r2)]
    assert first.revoked_at is not None
    assert first.replaced_by_id == second.id
    assert second.revoked_at is None

    # Replaying the rotated-out token after the two-tab grace period is treated as reuse:
    # 401 and whole family revoked.
    _age_rotation(db, raw_r1)
    _use_refresh_cookie(client, raw_r1)
    replay = client.post(f"{API}/refresh", headers=CSRF)
    assert replay.status_code == 401
    reuse_audit = _audit_rows(db, "auth.refresh_reuse_detected")
    assert len(reuse_audit) == 1
    db.rollback()
    rows = db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id)).all()
    assert all(row.revoked_at is not None for row in rows)

    _use_refresh_cookie(client, raw_r2)
    assert client.post(f"{API}/refresh", headers=CSRF).status_code == 401


def test_two_tabs_refreshing_together_both_stay_signed_in(client, db):
    raw_r1 = _refresh_cookie(_register(client))
    first_tab = client.post(f"{API}/refresh", headers=CSRF)
    raw_first = _refresh_cookie(first_tab)
    _use_refresh_cookie(client, raw_r1)
    second_tab = client.post(f"{API}/refresh", headers=CSRF)
    assert (first_tab.status_code, second_tab.status_code) == (200, 200)
    raw_second = _refresh_cookie(second_tab)
    assert _audit_rows(db, "auth.refresh_reuse_detected") == []
    # Whichever cookie the browser kept, the next refresh works.
    for raw in (raw_first, raw_second):
        _use_refresh_cookie(client, raw)
        assert client.post(f"{API}/refresh", headers=CSRF).status_code == 200


def test_sign_out_ends_every_tab_even_inside_the_grace_period(client, db):
    raw_r1 = _refresh_cookie(_register(client))
    raw_first = _refresh_cookie(client.post(f"{API}/refresh", headers=CSRF))
    _use_refresh_cookie(client, raw_r1)
    assert client.post(f"{API}/refresh", headers=CSRF).status_code == 200
    # Sign out with one tab's token; the sibling and the just-rotated token must both die.
    assert client.post(f"{API}/logout", headers=CSRF).status_code == 204
    for raw in (raw_first, raw_r1):
        _use_refresh_cookie(client, raw)
        assert client.post(f"{API}/refresh", headers=CSRF).status_code == 401


def test_refresh_requires_csrf_header_and_cookie(client, db):
    registered = _register(client)
    raw = _refresh_cookie(registered)

    no_header = client.post(f"{API}/refresh")
    assert no_header.status_code == 403
    assert no_header.json()["error"]["code"] == "FORBIDDEN"

    client.cookies.clear()
    no_cookie = client.post(f"{API}/refresh", headers=CSRF)
    assert no_cookie.status_code == 401

    _use_refresh_cookie(client, raw)
    assert client.post(f"{API}/refresh", headers=CSRF).status_code == 200


def test_expired_refresh_token_is_rejected(client, db):
    registered = _register(client)
    raw = _refresh_cookie(registered)
    user = _user(db, STUDENT_EMAIL)
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id)
        .values(expires_at=datetime.now(UTC) - timedelta(seconds=5))
    )
    db.commit()
    _use_refresh_cookie(client, raw)
    response = client.post(f"{API}/refresh", headers=CSRF)
    assert response.status_code == 401
    db.rollback()
    row = db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id)).one()
    assert row.revoked_at is not None


def test_logout_revokes_refresh_token_clears_cookie_and_is_csrf_protected(client, db):
    registered = _register(client)
    raw = _refresh_cookie(registered)
    user = _user(db, STUDENT_EMAIL)

    blocked = client.post(f"{API}/logout")
    assert blocked.status_code == 403

    response = client.post(f"{API}/logout", headers=CSRF)
    assert response.status_code == 204
    set_cookie = response.headers.get("set-cookie", "").lower()
    assert "refresh_token=" in set_cookie
    assert "path=/api/v1/auth" in set_cookie

    db.rollback()
    row = db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id)).one()
    assert row.revoked_at is not None
    assert len(_audit_rows(db, "auth.logout")) == 1

    _use_refresh_cookie(client, raw)
    assert client.post(f"{API}/refresh", headers=CSRF).status_code == 401


# --------------------------------------------------------------------------- password reset


def test_forgot_password_always_returns_202_without_token_in_test_env(client, db):
    assert _register(client).status_code == 201
    user = _user(db, STUDENT_EMAIL)

    known = client.post(f"{API}/forgot-password", json={"email": STUDENT_EMAIL})
    unknown = client.post(f"{API}/forgot-password", json={"email": "nobody@example.test"})
    assert known.status_code == 202 and unknown.status_code == 202
    assert known.json() == unknown.json()
    assert "dev_token" not in known.json()
    assert "dev_token" not in unknown.json()

    db.rollback()
    rows = db.scalars(select(PasswordResetToken).where(PasswordResetToken.user_id == user.id)).all()
    assert len(rows) == 1
    assert len(rows[0].token_hash) == 64 and rows[0].used_at is None
    assert len(_audit_rows(db, "auth.password_reset_requested")) == 1


def test_development_forgot_password_returns_dev_token_and_reset_flow(client, db, session_factory, settings):
    with _client_for(
        settings, session_factory, env="development", dev_expose_reset_token=True
    ) as dev_client:
        registered = _register(dev_client)
        old_access = registered.json()["access_token"]
        raw_refresh = _refresh_cookie(registered)
        dev_client.cookies.clear()
        user = _user(db, STUDENT_EMAIL)

        forgot = dev_client.post(f"{API}/forgot-password", json={"email": STUDENT_EMAIL})
        assert forgot.status_code == 202
        dev_token = forgot.json()["dev_token"]
        db.rollback()
        row = db.scalars(select(PasswordResetToken).where(PasswordResetToken.user_id == user.id)).one()
        assert row.token_hash == hash_token(dev_token)

        # Weak passwords are rejected before the token is consumed.
        weak = dev_client.post(
            f"{API}/reset-password", json={"token": dev_token, "new_password": "alllowercaseletters"}
        )
        assert weak.status_code == 422
        assert weak.json()["error"]["details"][0]["field"] == "new_password"

        reset = dev_client.post(
            f"{API}/reset-password", json={"token": dev_token, "new_password": NEW_PASSWORD}
        )
        assert reset.status_code == 200
        assert NEW_PASSWORD not in reset.text

        reuse = dev_client.post(
            f"{API}/reset-password", json={"token": dev_token, "new_password": "Another-Phrase-3pL!"}
        )
        assert reuse.status_code == 400
        assert reuse.json()["error"]["code"] == "BAD_REQUEST"

        db.rollback()
        user = _user(db, STUDENT_EMAIL)
        assert user.token_version == 2
        assert verify_password(user.password_hash, NEW_PASSWORD)
        assert dev_client.get(f"{API}/me", headers=_bearer(old_access)).status_code == 401
        _use_refresh_cookie(dev_client, raw_refresh)
        assert dev_client.post(f"{API}/refresh", headers=CSRF).status_code == 401

        assert _login(dev_client, STUDENT_EMAIL, STRONG_PASSWORD).status_code == 401
        assert _login(dev_client, STUDENT_EMAIL, NEW_PASSWORD).status_code == 200
        assert len(_audit_rows(db, "auth.password_reset_completed")) == 1


def test_reset_password_rejects_expired_and_unknown_tokens(client, db, session_factory, settings):
    assert _register(client).status_code == 201
    user = _user(db, STUDENT_EMAIL)
    with _client_for(
        settings, session_factory, env="development", dev_expose_reset_token=True
    ) as dev_client:
        dev_token = dev_client.post(
            f"{API}/forgot-password", json={"email": STUDENT_EMAIL}
        ).json()["dev_token"]

    db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user.id)
        .values(expires_at=datetime.now(UTC) - timedelta(minutes=1))
    )
    db.commit()
    expired = client.post(
        f"{API}/reset-password", json={"token": dev_token, "new_password": NEW_PASSWORD}
    )
    assert expired.status_code == 400

    unknown = client.post(
        f"{API}/reset-password",
        json={"token": "x" * 43, "new_password": NEW_PASSWORD},
    )
    assert unknown.status_code == 400
    assert unknown.json()["error"]["message"] == "Password reset link is invalid or has expired."


# --------------------------------------------------------------------------- change password


def test_change_password_rotates_tokens_and_audits(client, db):
    registered = _register(client)
    old_access = registered.json()["access_token"]
    raw_old_refresh = _refresh_cookie(registered)
    user = _user(db, STUDENT_EMAIL)

    wrong_current = client.post(
        f"{API}/change-password",
        headers=_bearer(old_access),
        json={"current_password": "Wrong-Current-9!", "new_password": NEW_PASSWORD},
    )
    assert wrong_current.status_code == 422
    assert wrong_current.json()["error"]["details"][0]["field"] == "current_password"

    weak_new = client.post(
        f"{API}/change-password",
        headers=_bearer(old_access),
        json={"current_password": STRONG_PASSWORD, "new_password": "short1!A"},
    )
    assert weak_new.status_code == 422
    assert weak_new.json()["error"]["details"][0]["field"] == "new_password"

    same = client.post(
        f"{API}/change-password",
        headers=_bearer(old_access),
        json={"current_password": STRONG_PASSWORD, "new_password": STRONG_PASSWORD},
    )
    assert same.status_code == 422

    unauthenticated = client.post(
        f"{API}/change-password",
        json={"current_password": STRONG_PASSWORD, "new_password": NEW_PASSWORD},
    )
    assert unauthenticated.status_code == 401

    changed = client.post(
        f"{API}/change-password",
        headers=_bearer(old_access),
        json={"current_password": STRONG_PASSWORD, "new_password": NEW_PASSWORD},
    )
    assert changed.status_code == 200
    new_access = changed.json()["access_token"]
    raw_new_refresh = _refresh_cookie(changed)
    assert new_access != old_access
    assert raw_new_refresh != raw_old_refresh
    assert NEW_PASSWORD not in changed.text

    db.rollback()
    user = _user(db, STUDENT_EMAIL)
    assert user.token_version == 2
    assert verify_password(user.password_hash, NEW_PASSWORD)

    assert client.get(f"{API}/me", headers=_bearer(old_access)).status_code == 401
    assert client.get(f"{API}/me", headers=_bearer(new_access)).status_code == 200

    # The fresh refresh token works once.
    refreshed = client.post(f"{API}/refresh", headers=CSRF)
    assert refreshed.status_code == 200
    raw_after_refresh = _refresh_cookie(refreshed)

    # The pre-change refresh token was revoked; replaying it kills the whole family.
    _use_refresh_cookie(client, raw_old_refresh)
    assert client.post(f"{API}/refresh", headers=CSRF).status_code == 401
    _use_refresh_cookie(client, raw_after_refresh)
    assert client.post(f"{API}/refresh", headers=CSRF).status_code == 401

    client.cookies.clear()
    assert _login(client, STUDENT_EMAIL, STRONG_PASSWORD).status_code == 401
    assert _login(client, STUDENT_EMAIL, NEW_PASSWORD).status_code == 200

    audit = _audit_rows(db, "auth.password_changed")
    assert len(audit) == 1 and audit[0].actor_user_id == user.id


def test_audit_never_stores_passwords_or_tokens(client, db):
    registered = _register(client)
    access = registered.json()["access_token"]
    refresh = _refresh_cookie(registered)
    client.post(
        f"{API}/change-password",
        headers=_bearer(access),
        json={"current_password": STRONG_PASSWORD, "new_password": NEW_PASSWORD},
    )
    _login(client, STUDENT_EMAIL, NEW_PASSWORD)
    _login(client, STUDENT_EMAIL, STRONG_PASSWORD)
    dump = "\n".join(
        f"{row.action} {row.summary} {row.metadata_json} {row.user_agent}"
        for row in _audit_rows(db)
    )
    for secret in (STRONG_PASSWORD, NEW_PASSWORD, access, refresh):
        assert secret not in dump


# --------------------------------------------------------------------------- RBAC dependencies


def test_permission_dependency_and_role_matrix(settings, session_factory, db):
    ensure_admin(db, email="admin@example.test", password=ADMIN_PASSWORD)
    ensure_demo_officers(db, password=DEMO_PASSWORD)
    ensure_demo_student(db, email="demo.student@example.test", password=DEMO_PASSWORD)
    db.commit()

    application = create_app(settings)
    application.state.session_factory = session_factory

    @application.get("/_test/admin-only")
    def _admin_only(principal: AuthPrincipal = Depends(require_permission("admin:users"))) -> dict:
        return {"user": str(principal.user.id)}

    @application.get("/_test/review-only")
    def _review_only(
        principal: AuthPrincipal = Depends(require_permission("application:review_scoped")),
    ) -> dict:
        return {"user": str(principal.user.id)}

    with TestClient(application) as test_client:
        assert test_client.get("/_test/admin-only").status_code == 401

        admin_login = _login(test_client, "admin@example.test", ADMIN_PASSWORD)
        assert admin_login.status_code == 200
        admin_token = admin_login.json()["access_token"]
        assert admin_login.json()["user"]["roles"] == ["ADMIN"]
        assert test_client.get("/_test/admin-only", headers=_bearer(admin_token)).status_code == 200
        assert test_client.get("/_test/review-only", headers=_bearer(admin_token)).status_code == 403
        admin_me = test_client.get(f"{API}/me", headers=_bearer(admin_token)).json()
        assert "admin:users" in admin_me["permissions"]
        assert "application:review_scoped" not in admin_me["permissions"]
        assert admin_me["student_profile"] is None and admin_me["officer_profile"] is None

        expected_officers = {
            "institution.officer@example.test": ("INSTITUTION_OFFICER", True),
            "district.officer@example.test": ("DISTRICT_OFFICER", True),
            "state.officer@example.test": ("STATE_OFFICER", True),
            "ministry.officer@example.test": ("CENTRAL_OFFICER", True),
            "committee.member@example.test": ("SELECTION_COMMITTEE", False),
        }
        for email, (role_code, can_rerun) in expected_officers.items():
            login = _login(test_client, email, DEMO_PASSWORD)
            assert login.status_code == 200, email
            token = login.json()["access_token"]
            assert login.json()["user"]["roles"] == [role_code]
            assert test_client.get("/_test/review-only", headers=_bearer(token)).status_code == 200
            assert test_client.get("/_test/admin-only", headers=_bearer(token)).status_code == 403
            me = test_client.get(f"{API}/me", headers=_bearer(token)).json()
            assert "application:review_scoped" in me["permissions"]
            assert "admin:users" not in me["permissions"]
            assert ("ai:rerun_scoped" in me["permissions"]) is can_rerun
            assert me["officer_profile"] is not None
            assert me["student_profile"] is None

        student_login = _login(test_client, "demo.student@example.test", DEMO_PASSWORD)
        assert student_login.status_code == 200
        student_token = student_login.json()["access_token"]
        assert student_login.json()["user"]["roles"] == ["STUDENT"]
        assert test_client.get("/_test/review-only", headers=_bearer(student_token)).status_code == 403
        assert test_client.get("/_test/admin-only", headers=_bearer(student_token)).status_code == 403
        student_me = test_client.get(f"{API}/me", headers=_bearer(student_token)).json()
        assert "application:submit_own" in student_me["permissions"]
        assert "application:read_scoped" not in student_me["permissions"]
        assert student_me["student_profile"] is not None
        assert student_me["officer_profile"] is None


# --------------------------------------------------------------------------- rate limiting


def test_login_failures_are_rate_limited_per_email(settings, session_factory):
    with _client_for(
        settings,
        session_factory,
        rate_limit_enabled=True,
        rl_login_email_per_min=3,
        rl_login_ip_per_min=50,
    ) as test_client:
        with Session(session_factory.kw["bind"]) as seed_session:
            seed_reference(seed_session)
            ensure_demo_student(
                seed_session, email="rate.student@example.test", password=STRONG_PASSWORD
            )
            seed_session.commit()

        for _ in range(3):
            assert _login(test_client, "rate.student@example.test", "Wrong-Password-1!").status_code == 401

        blocked = _login(test_client, "rate.student@example.test", STRONG_PASSWORD)
        assert blocked.status_code == 429
        assert blocked.json()["error"]["code"] == "RATE_LIMITED"
        assert int(blocked.headers["Retry-After"]) >= 1

        # Another email is unaffected by this email's failure budget.
        other = _login(test_client, "someone.else@example.test", "Wrong-Password-1!")
        assert other.status_code == 401


def test_login_is_rate_limited_per_ip(settings, session_factory):
    with _client_for(
        settings,
        session_factory,
        rate_limit_enabled=True,
        rl_login_ip_per_min=3,
        rl_login_email_per_min=50,
    ) as test_client:
        with Session(session_factory.kw["bind"]) as seed_session:
            seed_reference(seed_session)
            seed_session.commit()
        for index in range(3):
            response = _login(test_client, f"ip{index}@example.test", "Wrong-Password-1!")
            assert response.status_code == 401
        blocked = _login(test_client, "ip3@example.test", "Wrong-Password-1!")
        assert blocked.status_code == 429
        assert blocked.json()["error"]["code"] == "RATE_LIMITED"
        assert "Retry-After" in blocked.headers


def test_registration_limit_is_counted_per_visitor_behind_the_proxy(settings, session_factory):
    proxy = "172.28.0.10"
    application = create_app(
        settings.model_copy(
            update={"rate_limit_enabled": True, "rl_register_per_hour": 1, "trusted_proxies": proxy}
        )
    )
    application.state.session_factory = session_factory
    with Session(session_factory.kw["bind"]) as seed_session:
        seed_reference(seed_session)
        seed_session.commit()

    def register(peer: str, forwarded: str | None, email: str) -> int:
        headers = {"X-Forwarded-For": forwarded} if forwarded else {}
        visitor = TestClient(application, client=(peer, 50000), headers=headers)
        return _register(visitor, email=email, mobile=None).status_code

    assert register(proxy, "203.0.113.5", "a@example.test") == 201
    assert register(proxy, "203.0.113.5", "b@example.test") == 429
    # Another visitor through the same proxy has a separate budget.
    assert register(proxy, "203.0.113.6", "c@example.test") == 201
    # A forged left-hand entry does not change the address our proxy recorded.
    assert register(proxy, "198.51.100.1, 203.0.113.6", "d@example.test") == 429
    # A visitor who bypasses the proxy cannot choose their own address.
    assert register("203.0.113.9", None, "e@example.test") == 201
    assert register("203.0.113.9", "198.51.100.2", "f@example.test") == 429

    with Session(session_factory.kw["bind"]) as check:
        ips = set(check.scalars(select(AuditLog.ip).where(AuditLog.action == "auth.register")).all())
    assert ips == {"203.0.113.5", "203.0.113.6", "203.0.113.9"}


def test_reset_token_is_never_returned_by_default_or_for_staff(settings, session_factory, db):
    ensure_admin(db, email="admin@example.test", password=ADMIN_PASSWORD)
    ensure_demo_student(db, email=STUDENT_EMAIL, password=STRONG_PASSWORD)
    db.commit()
    with _client_for(settings, session_factory, env="development") as default_client:
        response = default_client.post(f"{API}/forgot-password", json={"email": STUDENT_EMAIL})
        assert response.status_code == 202 and "dev_token" not in response.json()
    with _client_for(
        settings, session_factory, env="development", dev_expose_reset_token=True
    ) as opted_in:
        staff = opted_in.post(f"{API}/forgot-password", json={"email": "admin@example.test"})
        assert staff.status_code == 202 and "dev_token" not in staff.json()


def test_register_and_forgot_password_are_rate_limited(settings, session_factory):
    with _client_for(
        settings,
        session_factory,
        rate_limit_enabled=True,
        rl_register_per_hour=2,
        rl_forgot_per_15min=2,
        rl_login_ip_per_min=50,
    ) as test_client:
        with Session(session_factory.kw["bind"]) as seed_session:
            seed_reference(seed_session)
            seed_session.commit()
        assert _register(test_client, email="reg1@example.test").status_code == 201
        assert _register(test_client, email="reg2@example.test").status_code == 201
        blocked = _register(test_client, email="reg3@example.test")
        assert blocked.status_code == 429
        assert blocked.json()["error"]["code"] == "RATE_LIMITED"
        assert int(blocked.headers["Retry-After"]) >= 1

        first = test_client.post(f"{API}/forgot-password", json={"email": "reg1@example.test"})
        second = test_client.post(f"{API}/forgot-password", json={"email": "reg1@example.test"})
        third = test_client.post(f"{API}/forgot-password", json={"email": "reg1@example.test"})
        assert first.status_code == second.status_code == 202
        assert third.status_code == 429
        assert int(third.headers["Retry-After"]) >= 1
        # A different email still has its own budget.
        other = test_client.post(f"{API}/forgot-password", json={"email": "reg2@example.test"})
        assert other.status_code == 202


def test_rate_limiter_sliding_window_unit():
    now = [1000.0]
    limiter = RateLimiter(clock=lambda: now[0])
    assert limiter.hit("k", limit=2, window_seconds=60) is None
    now[0] += 10
    assert limiter.hit("k", limit=2, window_seconds=60) is None
    now[0] += 1
    retry = limiter.hit("k", limit=2, window_seconds=60)
    assert retry == 49
    assert limiter.retry_after("k", limit=2, window_seconds=60) == 49
    # Advance past the first event: the 1010 event is still inside the window.
    now[0] += 50  # 1061
    assert limiter.hit("k", limit=2, window_seconds=60) is None
    assert limiter.hit("k", limit=2, window_seconds=60) == 9  # 1010 event expires at 1070
    now[0] += 9  # 1070
    assert limiter.retry_after("k", limit=2, window_seconds=60) is None
    assert limiter.hit("k", limit=2, window_seconds=60) is None
    assert limiter.hit("k", limit=2, window_seconds=60) == 51  # 1061 event expires at 1121
    limiter.reset()
    assert limiter.hit("k", limit=2, window_seconds=60) is None


def test_seed_role_relationships_are_loaded(db):
    roles = {role.code: role for role in db.scalars(select(Role)).all()}
    assert {role.code for role in roles["ADMIN"].permissions} >= {"admin:users", "admin:settings"}
    assert "application:review_scoped" not in {perm.code for perm in roles["ADMIN"].permissions}
    assert "admin:users" not in {perm.code for perm in roles["STUDENT"].permissions}
