"""Document upload, versions, access, submission gate and carry-forward."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.models import (
    Application,
    ApplicationRevision,
    AuditLog,
    Document,
    OfficerAssignment,
    Scheme,
)
from app.services import document_service
from app.services.storage import LocalFileStorage
from app.services.upload_check import safe_filename
from tests.files import image, pdf, upload, upload_needed
from tests.test_applications import (
    API,
    FORMS,
    NFST,
    PRE,
    _create,
    _filled,
    _login,
    _submit,
    ready,  # noqa: F401
    student,  # noqa: F401
)


def _stored(settings) -> list[Path]:
    return [path for path in Path(settings.storage_root).rglob("*") if path.is_file()]


def _slot(app: dict, key: str) -> dict:
    return next(row for row in app["documents"] if row["slot_key"] == key)


def _open(client, headers, document_id, **params):
    return client.get(f"{API}/documents/{document_id}/file", params=params, headers=headers)


@pytest.fixture
def draft(client, ready):  # noqa: F811
    return _filled(client, ready, documents=False)


# -- checking files -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "data", "status"),
    [
        ("a.pdf", b"", 422),
        ("a.pdf", b"%PDF-1.7 broken", 422),
        ("a.pdf", pdf(password="secret"), 422),
        ("a.png", image("PNG")[:60], 422),
        ("a.jpg", image("JPEG", size=(200, 200))[:400], 422),
        ("a.png", image("PNG", size=(8000, 8000)), 422),
        ("a.png", image("JPEG"), 415),
        ("a.jpg", pdf(), 415),
        ("a.pdf", b"MZ\x90\x00 program", 415),
        ("a.html", b"<script>alert(1)</script>", 415),
        ("a.pdf", b"<script>alert(1)</script>", 415),
        ("a.svg", b"<svg onload='alert(1)'/>", 415),
        ("a.exe", pdf(), 415),
        ("a", pdf(), 415),
        ("a.pdf", b"%PDF-" + b"0" * (5 * 1024 * 1024), 413),
    ],
)
def test_unsafe_or_unreadable_files_are_refused_and_not_kept(client, db, ready, draft, settings, name, data, status):  # noqa: F811
    response = upload(client, ready, draft["id"], "st_certificate", name, data)
    assert response.status_code == status, response.text
    assert response.json()["error"]["details"][0]["field"] == "file"
    assert _stored(settings) == [] and db.scalar(select(func.count(Document.id))) == 0


def test_only_the_configured_formats_and_documents_are_accepted(client, ready, draft):  # noqa: F811
    assert upload(client, ready, draft["id"], "photograph", "me.pdf", pdf()).status_code == 415
    assert upload(client, ready, draft["id"], "photograph", "me.JPEG", image("JPEG")).status_code == 201
    for slot in ("unknown", "../../etc", "disability_certificate"):  # The last one is not needed here.
        response = upload(client, ready, draft["id"], slot, "a.pdf", pdf())
        assert response.status_code == 422 and response.json()["error"]["details"][0]["field"] == "slot_key"


def test_requests_that_are_too_large_are_refused_before_reading(client, ready, draft):  # noqa: F811
    response = upload(client, ready, draft["id"], "st_certificate", "a.pdf", b"0" * (12 * 1024 * 1024))
    assert response.status_code == 413 and response.json()["error"]["code"] == "FILE_TOO_LARGE"
    streamed = client.post(f"{API}/auth/login", content=iter([b"{}"]))
    assert streamed.status_code == 411


@pytest.mark.parametrize(
    ("given", "kept"),
    [
        ("../../etc/passwd.pdf", "passwd.pdf"),
        ("C:\\Users\\me\\card.pdf", "card.pdf"),
        ("bad\r\nX-Header: 1\x00\u202e.pdf", "badX-Header: 1.pdf"),
        ("EAadhaar_1234 5678 9012.pdf", "EAadhaar_XXXXXXXXXXXX.pdf"),
        ("", "document"),
        (None, "document"),
    ],
)
def test_filenames_are_cleaned(given, kept):
    assert safe_filename(given) == kept
    assert len(safe_filename("a" * 900 + ".pdf")) < 170


@pytest.mark.parametrize("key", ["../x.pdf", "/etc/passwd", "2026/12/../../../x.pdf", "2026/12/a.pdf", ""])
def test_storage_refuses_any_other_path(tmp_path, key):
    with pytest.raises(ValueError):
        LocalFileStorage(tmp_path).read(key)


def test_upload_limit_per_hour(client, app, ready, draft):  # noqa: F811
    app.state.settings.rate_limit_enabled = True
    app.state.settings.rl_upload_per_hour = 1
    assert upload(client, ready, draft["id"], "st_certificate", "a.pdf", pdf()).status_code == 201
    response = upload(client, ready, draft["id"], "st_certificate", "a.pdf", pdf())
    assert response.status_code == 429 and int(response.headers["Retry-After"]) > 0


# -- versions -----------------------------------------------------------------------------


def test_replace_keeps_the_earlier_version_and_remove_deletes_everything(client, db, ready, draft, settings):  # noqa: F811
    first = upload(client, ready, draft["id"], "st_certificate", "one.pdf", pdf("one")).json()
    second = upload(client, ready, draft["id"], "st_certificate", "two.pdf", pdf("two")).json()
    slot = _slot(second, "st_certificate")
    assert slot["file"]["version_no"] == 2 and slot["file"]["filename"] == "two.pdf"
    assert [row["filename"] for row in slot["earlier_files"]] == ["one.pdf"]
    assert second["row_version"] == first["row_version"] + 1
    for secret in ("storage_key", "sha256"):
        assert secret not in str(second)

    old = _open(client, ready, slot["earlier_files"][0]["id"], disposition="attachment")
    assert old.content == pdf("one") and old.headers["content-disposition"].startswith("attachment")
    new = _open(client, ready, slot["file"]["id"])
    assert new.headers["content-type"] == "application/pdf"
    assert new.headers["x-content-type-options"] == "nosniff"
    assert new.headers["cache-control"] == "private, no-store"

    response = client.delete(f"{API}/documents/{slot['file']['id']}", headers=ready)
    assert response.status_code == 200 and _slot(response.json(), "st_certificate")["file"] is None
    assert _stored(settings) == [] and db.scalars(select(Document)).all() == []
    actions = set(db.scalars(select(AuditLog.action)).all())
    assert {"document.uploaded", "document.viewed", "document.deleted_draft"} <= actions


def test_the_same_file_in_two_places_is_reported_not_refused(client, ready, draft):  # noqa: F811
    upload(client, ready, draft["id"], "st_certificate", "a.pdf", pdf())
    body = upload(client, ready, draft["id"], "domicile_certificate", "b.pdf", pdf()).json()
    assert _slot(body, "st_certificate")["same_file_as"] == [_slot(body, "domicile_certificate")["label"]]


def test_a_failed_save_leaves_no_file_behind(client, ready, draft, settings, monkeypatch):  # noqa: F811
    def fail(*args, **kwargs):
        raise RuntimeError("database down")

    monkeypatch.setattr(document_service, "add_upload", fail)
    response = upload(client, ready, draft["id"], "st_certificate", "a.pdf", pdf())
    assert response.status_code == 500 and "database down" not in response.text
    assert _stored(settings) == []


def test_deleting_a_draft_deletes_its_files(client, db, ready, draft, settings):  # noqa: F811
    upload(client, ready, draft["id"], "st_certificate", "a.pdf", pdf())
    assert len(_stored(settings)) == 1
    assert client.delete(f"{API}/applications/{draft['id']}", headers=ready).status_code == 204
    assert _stored(settings) == [] and db.scalars(select(Document)).all() == []


def test_a_missing_or_altered_file_is_never_served(client, ready, draft, settings):  # noqa: F811
    body = upload(client, ready, draft["id"], "st_certificate", "a.pdf", pdf()).json()
    path, file_id = _stored(settings)[0], _slot(body, "st_certificate")["file"]["id"]
    path.write_bytes(b"changed")
    response = _open(client, ready, file_id)
    assert response.status_code == 500 and response.json()["error"]["code"] == "FILE_UNAVAILABLE"
    path.unlink()
    assert _open(client, ready, file_id).status_code == 500
    assert str(path) not in response.text


# -- submission ---------------------------------------------------------------------------


def test_needed_documents_block_submission_and_are_frozen_with_it(client, db, ready, draft):  # noqa: F811
    issues = {row["field"] for row in draft["missing"]}
    assert "documents.st_certificate" in issues and "documents.disability_certificate" not in issues
    response = _submit(client, ready, draft)
    assert response.status_code == 422
    assert "documents.st_certificate" in {row["field"] for row in response.json()["error"]["details"]}

    upload(client, ready, draft["id"], "st_certificate", "old.pdf", pdf("old"))
    full = upload_needed(client, ready, client.get(f"{API}/applications/{draft['id']}", headers=ready).json())
    replaced = upload(client, ready, draft["id"], "st_certificate", "new.pdf", pdf("new")).json()
    assert full["missing"] == [] and _submit(client, ready, full).status_code == 409  # A file changed since.
    submitted = _submit(client, ready, replaced)
    assert submitted.status_code == 200, submitted.text

    snapshot = db.scalars(select(ApplicationRevision)).one().documents_snapshot
    row = next(item for item in snapshot if item["slot_key"] == "st_certificate")
    assert row["document"]["filename"] == "new.pdf" and row["document"]["version_no"] == 2
    assert len(row["document"]["sha256"]) == 64 and "storage_key" not in str(snapshot)

    file_id = _slot(submitted.json(), "st_certificate")["file"]["id"]
    assert upload(client, ready, draft["id"], "st_certificate", "x.pdf", pdf()).status_code == 409
    assert client.delete(f"{API}/documents/{file_id}", headers=ready).status_code == 409
    assert _open(client, ready, file_id).content == pdf("new")


def test_a_file_that_is_no_longer_needed_is_not_submitted(client, db, ready):  # noqa: F811
    app = _filled(client, ready, documents=False)

    def answer(claimed: bool) -> dict:
        row_version = client.get(f"{API}/applications/{app['id']}", headers=ready).json()["row_version"]
        form = {**FORMS[PRE], "form.disability_allowance_claimed": claimed}
        body = {"row_version": row_version, "form_data": form}
        return client.put(f"{API}/applications/{app['id']}", json=body, headers=ready).json()

    client.put(
        f"{API}/students/me/profile", json={"disability_status": True, "disability_percent": 50}, headers=ready
    )
    assert _slot(answer(True), "disability_certificate")["needed"] == "yes"
    assert upload(client, ready, app["id"], "disability_certificate", "d.pdf", pdf("d")).status_code == 201
    body = upload_needed(client, ready, answer(False))
    slot = _slot(body, "disability_certificate")
    assert slot["needed"] == "no" and slot["file"] is not None
    assert _submit(client, ready, body).status_code == 200
    admin = _login(client, "admin@example.test")
    assert _open(client, admin, slot["file"]["id"]).status_code == 404
    items = client.get(f"{API}/applications/{app['id']}/documents", headers=admin).json()["items"]
    assert next(row for row in items if row["slot_key"] == "disability_certificate")["file"] is None


# -- access -------------------------------------------------------------------------------


def test_other_students_and_visitors_cannot_reach_documents(client, ready, draft):  # noqa: F811
    body = upload(client, ready, draft["id"], "st_certificate", "a.pdf", pdf()).json()
    file_id = _slot(body, "st_certificate")["file"]["id"]
    other = _login(client, "other@example.test")
    assert _open(client, other, file_id).status_code == 404
    assert client.delete(f"{API}/documents/{file_id}", headers=other).status_code == 404
    assert client.get(f"{API}/applications/{draft['id']}/documents", headers=other).status_code == 404
    assert upload(client, other, draft["id"], "st_certificate", "a.pdf", pdf()).status_code == 404
    assert _open(client, other, uuid.uuid4()).status_code == 404
    assert _open(client, {}, file_id).status_code == 401


OFFICERS = ["institution.officer", "district.officer", "state.officer", "ministry.officer", "committee.member"]


def test_staff_see_submitted_documents_inside_their_area_only(client, db, ready):  # noqa: F811
    app = _filled(client, ready, NFST, documents=False)
    replaced = upload(client, ready, app["id"], "st_certificate", "private.pdf", pdf("private")).json()
    private = _slot(replaced, "st_certificate")["file"]["id"]
    upload(client, ready, app["id"], "st_certificate", "final.pdf", pdf("final"))
    app = upload_needed(client, ready, client.get(f"{API}/applications/{app['id']}", headers=ready).json())
    file_id = _slot(app, "st_certificate")["file"]["id"]
    staff = {name: _login(client, f"{name}@example.test") for name in [*OFFICERS, "admin"]}
    for headers in staff.values():  # Nobody sees a draft.
        assert _open(client, headers, file_id).status_code == 404
    assert _submit(client, ready, app).status_code == 200

    def who_can_open(document_id) -> set[str]:
        return {name for name, headers in staff.items() if _open(client, headers, document_id).status_code == 200}

    # The chosen university is not the institution officer's own institution.
    allowed = {"district.officer", "state.officer", "ministry.officer", "committee.member", "admin"}
    assert who_can_open(file_id) == allowed
    assert who_can_open(private) == set()  # Replaced before submission: the student's business only.
    listing = client.get(f"{API}/applications/{app['id']}/documents", headers=staff["state.officer"])
    assert listing.status_code == 200 and "private.pdf" not in listing.text and "final.pdf" in listing.text

    row = db.get(Application, uuid.UUID(app["id"]))
    for assignment in db.scalars(select(OfficerAssignment)).all():
        if assignment.scope_type == "institution":
            assignment.institution_id = row.institution_id
        elif assignment.scope_type == "district":
            assignment.district = "Another District"
        elif assignment.scope_type == "state":
            assignment.state_code = "IN-TG"
        elif assignment.scope_type == "ministry":
            assignment.scheme_id = db.scalar(select(Scheme.id).where(Scheme.code == PRE))
        else:
            assignment.status = "revoked"
    db.commit()
    assert who_can_open(file_id) == {"institution.officer", "admin"}


# -- renewal ------------------------------------------------------------------------------


def test_renewal_reuses_the_approved_income_certificate(client, db, ready, settings):  # noqa: F811
    first = _filled(client, ready)
    assert _submit(client, ready, first).status_code == 200
    row = db.get(Application, uuid.UUID(first["id"]))
    row.status, row.academic_year = "APPROVED", "2024-25"
    db.commit()

    before = len(_stored(settings))
    renewal = _create(client, ready, PRE, application_type="renewal").json()
    slot = _slot(renewal, "income_certificate")
    assert slot["file"]["carried_forward"] is True and slot["file"]["version_no"] == 1
    assert "documents.income_certificate" not in {item["field"] for item in renewal["missing"]}
    assert _slot(renewal, "st_certificate")["file"] is None
    assert len(_stored(settings)) == before + 1  # Its own copy, so removing it cannot touch the original.
    assert client.delete(f"{API}/documents/{slot['file']['id']}", headers=ready).status_code == 200
    original = _slot(client.get(f"{API}/applications/{first['id']}", headers=ready).json(), "income_certificate")
    assert _open(client, ready, original["file"]["id"]).status_code == 200


def test_renewal_without_an_earlier_application_asks_for_the_certificate(client, ready):  # noqa: F811
    renewal = _create(client, ready, PRE, application_type="renewal").json()
    assert "documents.income_certificate" in {item["field"] for item in renewal["missing"]}
