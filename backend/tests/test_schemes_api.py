"""Scheme catalogue, discovery and admin configuration API tests (Phase 4)."""

from __future__ import annotations

import re
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import AuditLog, FormField, Scheme, SchemeVersion
from app.seed import ensure_admin, ensure_demo_officers, ensure_demo_student

API = "/api/v1"
ADMIN_EMAIL = "admin@example.test"
ADMIN_PASSWORD = "Synthetic-Secret-4mZ!"
DEMO_PASSWORD = "Synthetic-Demo-8rT!"
STUDENT_EMAIL = "student@example.test"
ACTIVE_PRE = "MOTA_PRE_MATRIC_ST"
ACTIVE_POST = "MOTA_POST_MATRIC_ST"
ACTIVE_NFST = "MOTA_NFST_ST"
PENDING_TOP = "MOTA_TOP_CLASS_ST"
PENDING_NOS = "MOTA_NOS_ST"


@pytest.fixture
def seeded_users(db):
    ensure_admin(db, email=ADMIN_EMAIL, password=ADMIN_PASSWORD)
    ensure_demo_officers(db, password=DEMO_PASSWORD)
    ensure_demo_student(db, email=STUDENT_EMAIL, password=DEMO_PASSWORD)
    db.commit()


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin_headers(client, seeded_users) -> dict[str, str]:
    return _login(client, ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture
def student_headers(client, seeded_users) -> dict[str, str]:
    return _login(client, STUDENT_EMAIL, DEMO_PASSWORD)


@pytest.fixture
def officer_headers(client, seeded_users) -> dict[str, str]:
    return _login(client, "state.officer@example.test", DEMO_PASSWORD)


def _version_by_code(db, scheme_code: str, academic_year: str) -> SchemeVersion:
    db.expire_all()
    scheme = db.scalars(select(Scheme).where(Scheme.code == scheme_code)).one()
    return db.scalars(
        select(SchemeVersion).where(
            SchemeVersion.scheme_id == scheme.id,
            SchemeVersion.academic_year == academic_year,
            SchemeVersion.status == "active",
        )
    ).one()


def _audit_actions(db) -> list[str]:
    db.expire_all()
    return [row.action for row in db.scalars(select(AuditLog).order_by(AuditLog.id)).all()]


# ---------------------------------------------------------------------------------------
# Public catalogue
# ---------------------------------------------------------------------------------------


def test_public_catalogue_lists_active_and_research_pending(client, db):
    response = client.get(f"{API}/public/schemes")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 5
    assert body["page"] == 1 and body["page_size"] == 20 and body["pages"] == 1
    codes = [item["code"] for item in body["items"]]
    assert codes == [ACTIVE_PRE, ACTIVE_POST, ACTIVE_NFST, PENDING_TOP, PENDING_NOS]

    by_code = {item["code"]: item for item in body["items"]}
    for active_code in (ACTIVE_PRE, ACTIVE_POST, ACTIVE_NFST):
        item = by_code[active_code]
        assert item["status"] == "active"
        assert item["description"]
        assert item["guideline_title"]
        if active_code == ACTIVE_NFST:
            # NFST guideline is dated by selection year only; no calendar date is invented.
            assert item["guideline_date"] is None
        else:
            assert item["guideline_date"]
        assert "active_versions" not in item
        assert "benefits_summary" not in item
    for pending_code in (PENDING_TOP, PENDING_NOS):
        item = by_code[pending_code]
        assert item["status"] == "research_pending"
        assert "Research pending" in item["catalogue_note"]
        assert item["description"] == ""
        assert item["guideline_title"] is None and item["guideline_date"] is None

    paged = client.get(f"{API}/public/schemes", params={"page": 2, "page_size": 2}).json()
    assert [item["code"] for item in paged["items"]] == [ACTIVE_NFST, PENDING_TOP]
    assert paged["pages"] == 3 and paged["total"] == 5
    assert client.get(f"{API}/public/schemes", params={"page_size": 101}).status_code == 422


def test_public_detail_active_scheme_exposes_verified_summary_only(client, db):
    response = client.get(f"{API}/public/schemes/{ACTIVE_PRE}")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == ACTIVE_PRE
    assert body["status"] == "active"
    assert "Not a Government portal" in body["disclaimer"]
    assert len(body["active_versions"]) == 1
    version = body["active_versions"][0]
    assert version["academic_year"] == "2025-26"
    assert "Pre-Matric" in version["guideline_title"]
    assert version["guideline_url"].startswith("https://")
    assert len(version["eligibility_summary"]) == 26
    assert {row["rule_set"] for row in version["eligibility_summary"]} == {"eligibility", "renewal"}
    first = next(row for row in version["eligibility_summary"] if row["rule_code"] == "PM001")
    assert first["name"] == "Scheduled Tribe Category"
    assert first["source_reference"]
    # Implementation details (operators, expected values, conditions) are not public.
    assert "operator" not in first and "expected_value" not in first and "applies_when" not in first
    assert {row["component_key"] for row in version["benefits_summary"]} == {
        "pm_day_scholarship",
        "pm_hostel_scholarship",
        "pm_day_books",
        "pm_hostel_books",
        "pm_disability_day",
        "pm_disability_hostel",
    }
    assert all("rate" in row for row in version["benefits_summary"])
    assert len(version["document_checklist"]["fresh"]) == 6
    assert len(version["document_checklist"]["renewal"]) == 9
    renewal_slots = {row["slot_key"] for row in version["document_checklist"]["renewal"]}
    assert "previous_application_reference" in renewal_slots
    assert "previous_application_reference" not in {
        row["slot_key"] for row in version["document_checklist"]["fresh"]
    }
    assert [stage["stage_key"] for stage in version["workflow_summary"]] == [
        "INSTITUTION_REVIEW",
        "DISTRICT_REVIEW",
        "STATE_REVIEW",
        "APPROVED",
        "REJECTED",
    ]


def test_public_detail_research_pending_and_unknown_schemes(client, db):
    for pending_code in (PENDING_TOP, PENDING_NOS):
        response = client.get(f"{API}/public/schemes/{pending_code}")
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == pending_code
        assert body["status"] == "research_pending"
        assert "Research pending" in body["catalogue_note"]
        assert set(body) == {"code", "name", "status", "catalogue_note"}
    missing = client.get(f"{API}/public/schemes/DOES_NOT_EXIST")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"


def test_public_meta(client, db):
    response = client.get(f"{API}/public/meta")
    assert response.status_code == 200
    body = response.json()
    assert body["academic_years"] == ["2026-27", "2025-26"]
    assert len(body["states"]) == 36
    assert {"code": "IN-AP", "name": "Andhra Pradesh"} in body["states"]
    assert all(set(state) == {"code", "name"} for state in body["states"])
    assert "Not a Government portal" in body["disclaimer"]


# ---------------------------------------------------------------------------------------
# Student discovery
# ---------------------------------------------------------------------------------------


def test_student_config_returns_versioned_bundle(client, student_headers, officer_headers):
    url = f"{API}/schemes/{ACTIVE_PRE}/config"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=officer_headers).status_code == 403

    response = client.get(
        url, params={"academic_year": "2025-26", "application_type": "fresh"}, headers=student_headers
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["scheme_version_id"]
    assert body["scheme"] == {
        "code": ACTIVE_PRE,
        "name": "Pre-Matric Scholarship for ST Students",
        "short_name": "Pre-Matric ST",
    }
    assert body["academic_year"] == "2025-26"
    assert body["application_type"] == "fresh"
    assert body["version_label"] == "v3"
    assert body["guideline"]["title"] and body["guideline"]["date"] == "2022-10-17"
    assert "Not a Government portal" in body["disclaimer"]
    assert len(body["form_fields"]) == 9
    assert all(field["application_type"] == "fresh" and field["is_active"] for field in body["form_fields"])
    assert len(body["document_requirements"]) == 6
    assert all(doc["application_type"] in {"fresh", "both"} for doc in body["document_requirements"])
    assert len(body["benefit_components"]) == 6
    assert all(component["is_active"] for component in body["benefit_components"])
    assert [stage["stage_key"] for stage in body["workflow_summary"]][0] == "INSTITUTION_REVIEW"

    renewal = client.get(
        url, params={"academic_year": "2025-26", "application_type": "renewal"}, headers=student_headers
    ).json()
    assert len(renewal["form_fields"]) == 12
    assert len(renewal["document_requirements"]) == 9
    # Defaults: latest active academic year, fresh application type.
    default = client.get(url, headers=student_headers)
    assert default.status_code == 200
    assert default.json()["academic_year"] == "2025-26"
    assert default.json()["application_type"] == "fresh"


def test_student_config_errors_for_unavailable_scheme_or_year(client, student_headers):
    base = f"{API}/schemes"
    pending = client.get(f"{base}/{PENDING_TOP}/config", headers=student_headers)
    assert pending.status_code == 409
    assert pending.json()["error"]["code"] == "SCHEME_NOT_OPEN"
    nos = client.get(f"{base}/{PENDING_NOS}/config", headers=student_headers)
    assert nos.status_code == 409 and nos.json()["error"]["code"] == "SCHEME_NOT_OPEN"
    unknown = client.get(f"{base}/UNKNOWN/config", headers=student_headers)
    assert unknown.status_code == 404 and unknown.json()["error"]["code"] == "NOT_FOUND"
    wrong_year = client.get(
        f"{base}/{ACTIVE_PRE}/config", params={"academic_year": "2030-31"}, headers=student_headers
    )
    assert wrong_year.status_code == 404
    bad_type = client.get(f"{base}/{ACTIVE_PRE}/config", params={"application_type": "other"}, headers=student_headers)
    assert bad_type.status_code == 422
    bad_year = client.get(f"{base}/{ACTIVE_PRE}/config", params={"academic_year": "2025"}, headers=student_headers)
    assert bad_year.status_code == 422


def test_document_checklist_for_student_officer_and_nfst(client, student_headers, officer_headers, admin_headers):
    url = f"{API}/schemes/{ACTIVE_NFST}/document-checklist"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=admin_headers).status_code == 403

    for headers in (student_headers, officer_headers):
        response = client.get(url, params={"academic_year": "2026-27", "application_type": "fresh"}, headers=headers)
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["academic_year"] == "2026-27"
        assert body["scheme"]["code"] == ACTIVE_NFST
        assert len(body["items"]) == 11
        assert {item["slot_key"] for item in body["items"]} >= {"nsp_otr", "disability_certificate", "pvtg_certificate"}
        assert all(item["is_active"] for item in body["items"])

    renewal = client.get(
        url, params={"academic_year": "2026-27", "application_type": "renewal"}, headers=officer_headers
    ).json()
    assert len(renewal["items"]) == 8
    pending = client.get(f"{API}/schemes/{PENDING_TOP}/document-checklist", headers=officer_headers)
    assert pending.status_code == 409 and pending.json()["error"]["code"] == "SCHEME_NOT_OPEN"


# ---------------------------------------------------------------------------------------
# Admin access & read endpoints
# ---------------------------------------------------------------------------------------


def test_admin_routes_require_admin_schemes_permission(client, student_headers, officer_headers):
    assert client.get(f"{API}/admin/schemes").status_code == 401
    for headers in (student_headers, officer_headers):
        assert client.get(f"{API}/admin/schemes", headers=headers).status_code == 403
        assert client.post(f"{API}/admin/schemes", json={}, headers=headers).status_code == 403
    assert client.post(f"{API}/admin/schemes", json={}).status_code == 401


def test_admin_lists_schemes_versions_and_full_bundle(client, admin_headers, db):
    response = client.get(f"{API}/admin/schemes", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 5
    by_code = {item["code"]: item for item in body["items"]}
    for code in (ACTIVE_PRE, ACTIVE_POST, ACTIVE_NFST):
        assert by_code[code]["status"] == "active"
        assert len(by_code[code]["versions"]) == 1
        assert by_code[code]["versions"][0]["status"] == "active"
    for code in (PENDING_TOP, PENDING_NOS):
        assert by_code[code]["versions"] == []

    pending_only = client.get(
        f"{API}/admin/schemes", params={"status": "research_pending"}, headers=admin_headers
    ).json()
    assert {item["code"] for item in pending_only["items"]} == {PENDING_TOP, PENDING_NOS}
    assert client.get(
        f"{API}/admin/schemes", params={"status": "bogus"}, headers=admin_headers
    ).status_code == 422

    pre = by_code[ACTIVE_PRE]
    version_id = pre["versions"][0]["id"]
    versions = client.get(f"{API}/admin/schemes/{pre['id']}/versions", headers=admin_headers)
    assert versions.status_code == 200
    assert versions.json()["total"] == 1
    summary = versions.json()["items"][0]
    assert summary["counts"] == {
        "rules": 26,
        "form_fields": 21,
        "document_requirements": 9,
        "benefit_components": 6,
        "workflow_stages": 5,
        "workflow_transitions": 12,
    }

    detail = client.get(f"{API}/admin/scheme-versions/{version_id}", headers=admin_headers)
    assert detail.status_code == 200
    bundle = detail.json()
    assert bundle["scheme_code"] == ACTIVE_PRE
    assert len(bundle["rules"]) == 26
    assert len(bundle["form_fields"]) == 21
    assert len(bundle["document_requirements"]) == 9
    assert len(bundle["benefit_components"]) == 6
    assert len(bundle["workflow"]["stages"]) == 5
    assert len(bundle["workflow"]["transitions"]) == 12
    rule = next(row for row in bundle["rules"] if row["rule_code"] == "PM014")
    assert rule["operator"] == "equals_field" and rule["expected_value"] == "profile.domicile_state"
    assert rule["is_active"] is True

    missing = client.get(f"{API}/admin/scheme-versions/00000000-0000-0000-0000-000000000000", headers=admin_headers)
    assert missing.status_code == 404


# ---------------------------------------------------------------------------------------
# Admin catalogue CRUD
# ---------------------------------------------------------------------------------------


def test_admin_scheme_catalogue_create_update_and_audit(client, admin_headers, db):
    create_payload = {
        "code": "MOTA_SYNTHETIC_ST",
        "name": "Synthetic Test Scholarship",
        "short_name": "Synthetic",
        "description": "",
        "status": "research_pending",
        "catalogue_note": "Synthetic catalogue entry for tests.",
    }
    created = client.post(f"{API}/admin/schemes", json=create_payload, headers=admin_headers)
    assert created.status_code == 201, created.text
    scheme = created.json()
    assert scheme["code"] == "MOTA_SYNTHETIC_ST"
    assert scheme["status"] == "research_pending"
    assert scheme["versions"] == []
    assert scheme["ministry"] == "Ministry of Tribal Affairs"

    duplicate = client.post(f"{API}/admin/schemes", json=create_payload, headers=admin_headers)
    assert duplicate.status_code == 409 and duplicate.json()["error"]["code"] == "CONFLICT"
    lowercase = client.post(
        f"{API}/admin/schemes",
        json={**create_payload, "code": "lower_case"},
        headers=admin_headers,
    )
    assert lowercase.status_code == 422
    invalid_active = client.post(
        f"{API}/admin/schemes",
        json={**create_payload, "code": "MOTA_ACTIVE_EMPTY", "status": "active"},
        headers=admin_headers,
    )
    assert invalid_active.status_code == 422 and invalid_active.json()["error"]["code"] == "VALIDATION_ERROR"

    url = f"{API}/admin/schemes/{scheme['id']}"
    rejected = client.patch(url, json={"status": "active"}, headers=admin_headers)
    assert rejected.status_code == 422
    # A description alone is not enough: students would see an open scheme with no rules.
    no_version = client.patch(
        url, json={"status": "active", "description": "Described but empty."}, headers=admin_headers
    )
    assert no_version.status_code == 422
    assert no_version.json()["error"]["details"] == [{"field": "status", "issue": "no active version"}]
    assert rejected.json()["error"]["code"] == "VALIDATION_ERROR"

    updated = client.patch(
        url,
        json={
            "status": "inactive",
            "description": "Synthetic description for a test scheme.",
            "short_name": "Synth Renamed",
        },
        headers=admin_headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "inactive"
    assert updated.json()["short_name"] == "Synth Renamed"

    conflict = client.patch(
        f"{API}/admin/schemes/{scheme['id']}", json={"code": ACTIVE_PRE}, headers=admin_headers
    )
    assert conflict.status_code == 409

    actions = _audit_actions(db)
    assert "scheme.created" in actions and "scheme.updated" in actions
    row = db.scalars(select(AuditLog).where(AuditLog.action == "scheme.created")).one()
    assert "MOTA_SYNTHETIC_ST" in row.summary
    assert row.metadata_json == {"code": "MOTA_SYNTHETIC_ST", "status": "research_pending"}
    assert str(scheme["id"]) == row.entity_id


# ---------------------------------------------------------------------------------------
# Draft lifecycle: clone, activate, retire
# ---------------------------------------------------------------------------------------


def test_draft_version_clone_activate_retire_lifecycle(client, admin_headers, student_headers, db):
    source = _version_by_code(db, ACTIVE_PRE, "2025-26")
    scheme = db.get(Scheme, source.scheme_id)
    assert scheme is not None

    # Active versions are immutable.
    immutable = client.patch(
        f"{API}/admin/scheme-versions/{source.id}", json={"guideline_title": "Edited"}, headers=admin_headers
    )
    assert immutable.status_code == 409
    assert immutable.json()["error"]["code"] == "INVALID_STATE"

    # Clone into a new academic year draft; metadata copies unless overridden.
    created = client.post(
        f"{API}/admin/schemes/{scheme.id}/versions",
        json={"academic_year": "2026-27", "version_label": "v1", "clone_from_version_id": str(source.id)},
        headers=admin_headers,
    )
    assert created.status_code == 201, created.text
    draft = created.json()
    assert draft["status"] == "draft"
    assert draft["academic_year"] == "2026-27"
    assert draft["guideline_title"] == source.guideline_title
    assert draft["created_by"] is not None
    assert draft["counts"] == {
        "rules": 26,
        "form_fields": 21,
        "document_requirements": 9,
        "benefit_components": 6,
        "workflow_stages": 5,
        "workflow_transitions": 12,
    }
    # Cloned rows are independent copies.
    assert all(rule["id"] for rule in draft["rules"])
    assert all(rule["scheme_version_id"] == draft["id"] for rule in draft["rules"])

    duplicate = client.post(
        f"{API}/admin/schemes/{scheme.id}/versions",
        json={"academic_year": "2026-27", "version_label": "v1"},
        headers=admin_headers,
    )
    assert duplicate.status_code == 409

    # Draft rows are editable; public/student reads still use the active version until activation.
    draft_rule = draft["rules"][0]
    edited = client.patch(
        f"{API}/admin/rules/{draft_rule['id']}", json={"name": "Draft-only rename"}, headers=admin_headers
    )
    assert edited.status_code == 200 and edited.json()["name"] == "Draft-only rename"
    still_public = client.get(f"{API}/public/schemes/{ACTIVE_PRE}").json()
    assert "Draft-only rename" not in {row["name"] for row in still_public["active_versions"][0]["eligibility_summary"]}
    still_2026 = client.get(
        f"{API}/schemes/{ACTIVE_PRE}/config", params={"academic_year": "2026-27"}, headers=student_headers
    )
    assert still_2026.status_code == 404

    meta = client.patch(
        f"{API}/admin/scheme-versions/{draft['id']}",
        json={
            "guideline_title": "Synthetic 2026-27 draft guideline",
            "effective_from": "2026-04-01",
            "effective_to": "2027-03-31",
        },
        headers=admin_headers,
    )
    assert meta.status_code == 200 and meta.json()["guideline_title"] == "Synthetic 2026-27 draft guideline"

    activated = client.post(f"{API}/admin/scheme-versions/{draft['id']}/activate", headers=admin_headers)
    assert activated.status_code == 200, activated.text
    assert activated.json()["status"] == "active" and activated.json()["activated_at"] is not None
    # The 2025-26 active version for another academic year stays active.
    still_2025 = client.get(f"{API}/admin/scheme-versions/{source.id}", headers=admin_headers).json()
    assert still_2025["status"] == "active"

    # Student discovery now resolves the 2026-27 active version.
    config_2026 = client.get(
        f"{API}/schemes/{ACTIVE_PRE}/config", params={"academic_year": "2026-27"}, headers=student_headers
    )
    assert config_2026.status_code == 200
    assert config_2026.json()["scheme_version_id"] == draft["id"]
    assert config_2026.json()["guideline"]["title"] == "Synthetic 2026-27 draft guideline"

    # Replacing the 2026-27 active version retires the previous active one.
    second = client.post(
        f"{API}/admin/schemes/{scheme.id}/versions",
        json={"academic_year": "2026-27", "version_label": "v2", "clone_from_version_id": draft["id"]},
        headers=admin_headers,
    ).json()
    assert second["version_label"] == "v2"
    activated_v2 = client.post(f"{API}/admin/scheme-versions/{second['id']}/activate", headers=admin_headers)
    assert activated_v2.status_code == 200, activated_v2.text
    retired_first = client.get(f"{API}/admin/scheme-versions/{draft['id']}", headers=admin_headers).json()
    assert retired_first["status"] == "retired" and retired_first["retired_at"] is not None
    config_v2 = client.get(
        f"{API}/schemes/{ACTIVE_PRE}/config", params={"academic_year": "2026-27"}, headers=student_headers
    ).json()
    assert config_v2["scheme_version_id"] == second["id"] and config_v2["version_label"] == "v2"

    # Activation rules.
    reactivate = client.post(f"{API}/admin/scheme-versions/{second['id']}/activate", headers=admin_headers)
    assert reactivate.status_code == 409 and reactivate.json()["error"]["code"] == "INVALID_STATE"
    retire_v2 = client.post(f"{API}/admin/scheme-versions/{second['id']}/retire", headers=admin_headers)
    assert retire_v2.status_code == 200 and retire_v2.json()["status"] == "retired"
    again = client.post(f"{API}/admin/scheme-versions/{second['id']}/retire", headers=admin_headers)
    assert again.status_code == 409 and again.json()["error"]["code"] == "INVALID_STATE"
    retire_draft = client.post(
        f"{API}/admin/scheme-versions/{second['id']}/retire", headers=admin_headers
    )
    assert retire_draft.status_code == 409
    gone = client.get(
        f"{API}/schemes/{ACTIVE_PRE}/config", params={"academic_year": "2026-27"}, headers=student_headers
    )
    assert gone.status_code == 404
    # The 2025-26 version was never touched.
    assert _version_by_code(db, ACTIVE_PRE, "2025-26").status == "active"

    actions = _audit_actions(db)
    assert actions.count("scheme_version.created") == 2
    assert actions.count("scheme_version.activated") == 2
    assert "scheme_version.retired" in actions
    activated_events = list(
        db.scalars(select(AuditLog).where(AuditLog.action == "scheme_version.activated").order_by(AuditLog.id)).all()
    )
    assert activated_events[0].metadata_json["retired_version_ids"] == []
    assert activated_events[1].metadata_json["retired_version_ids"] == [draft["id"]]

    # The retired version is immutable too.
    retired_rule = retired_first["rules"][0]
    blocked = client.patch(
        f"{API}/admin/rules/{retired_rule['id']}", json={"name": "No"}, headers=admin_headers
    )
    assert blocked.status_code == 409 and blocked.json()["error"]["code"] == "INVALID_STATE"


def test_version_create_validates_source_and_dates(client, admin_headers, db):
    pre = _version_by_code(db, ACTIVE_PRE, "2025-26")
    nfst = _version_by_code(db, ACTIVE_NFST, "2026-27")
    scheme = db.get(Scheme, pre.scheme_id)
    assert scheme is not None

    wrong_scheme = client.post(
        f"{API}/admin/schemes/{scheme.id}/versions",
        json={"academic_year": "2026-27", "version_label": "v1", "clone_from_version_id": str(nfst.id)},
        headers=admin_headers,
    )
    assert wrong_scheme.status_code == 422 and wrong_scheme.json()["error"]["code"] == "VALIDATION_ERROR"

    missing_source = client.post(
        f"{API}/admin/schemes/{scheme.id}/versions",
        json={
            "academic_year": "2026-27",
            "version_label": "v1",
            "clone_from_version_id": "00000000-0000-0000-0000-000000000000",
        },
        headers=admin_headers,
    )
    assert missing_source.status_code == 404

    bad_dates = client.post(
        f"{API}/admin/schemes/{scheme.id}/versions",
        json={
            "academic_year": "2026-27",
            "version_label": "v1",
            "effective_from": "2027-04-01",
            "effective_to": "2026-04-01",
        },
        headers=admin_headers,
    )
    assert bad_dates.status_code == 422 and bad_dates.json()["error"]["code"] == "VALIDATION_ERROR"

    bad_year = client.post(
        f"{API}/admin/schemes/{scheme.id}/versions",
        json={"academic_year": "2026", "version_label": "v1"},
        headers=admin_headers,
    )
    assert bad_year.status_code == 422

    unknown_scheme = client.post(
        f"{API}/admin/schemes/00000000-0000-0000-0000-000000000000/versions",
        json={"academic_year": "2026-27", "version_label": "v1"},
        headers=admin_headers,
    )
    assert unknown_scheme.status_code == 404


# ---------------------------------------------------------------------------------------
# Draft-only configuration CRUD & validation
# ---------------------------------------------------------------------------------------

MINIMAL_WORKFLOW = {
    "version_label": "v1",
    "stages": [
        {"stage_key": "REVIEW", "label": "Review", "sequence": 1, "is_review_stage": True, "is_terminal": False},
        {"stage_key": "APPROVED", "label": "Approved", "sequence": 2, "is_review_stage": False, "is_terminal": True},
        {"stage_key": "REJECTED", "label": "Rejected", "sequence": 3, "is_review_stage": False, "is_terminal": True},
    ],
    "transitions": [
        {
            "from_stage_key": "REVIEW",
            "action_key": "approve",
            "to_stage_key": "APPROVED",
            "allowed_role_codes": ["STATE_OFFICER"],
            "sequence": 1,
        },
        {
            "from_stage_key": "REVIEW",
            "action_key": "reject",
            "to_stage_key": "REJECTED",
            "allowed_role_codes": ["STATE_OFFICER"],
            "requires_reason": True,
            "sequence": 2,
        },
    ],
}


@pytest.fixture
def draft_version(client, admin_headers, db):
    """A cloned draft of the seeded Pre-Matric 2025-26 version (no active impact)."""

    source = _version_by_code(db, ACTIVE_PRE, "2025-26")
    scheme = db.get(Scheme, source.scheme_id)
    assert scheme is not None
    response = client.post(
        f"{API}/admin/schemes/{scheme.id}/versions",
        json={"academic_year": "2027-28", "version_label": "draft-1", "clone_from_version_id": str(source.id)},
        headers=admin_headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_active_version_configuration_is_immutable(client, admin_headers, db):
    source = _version_by_code(db, ACTIVE_PRE, "2025-26")
    detail = client.get(f"{API}/admin/scheme-versions/{source.id}", headers=admin_headers).json()
    rule_id = detail["rules"][0]["id"]
    field_id = detail["form_fields"][0]["id"]
    doc_id = detail["document_requirements"][0]["id"]
    benefit_id = detail["benefit_components"][0]["id"]
    base = f"{API}/admin"

    assert client.post(
        f"{base}/scheme-versions/{source.id}/rules",
        json={
            "rule_set": "eligibility",
            "rule_code": "NEW1",
            "name": "New",
            "field_key": "profile.category",
            "operator": "equals",
            "expected_value": "ST",
            "severity": "mandatory",
            "source_reference": "Synthetic",
        },
        headers=admin_headers,
    ).status_code == 409
    for method, path, body in (
        ("patch", f"{base}/rules/{rule_id}", {"name": "X"}),
        ("delete", f"{base}/rules/{rule_id}", None),
        ("patch", f"{base}/form-fields/{field_id}", {"label": "X"}),
        ("delete", f"{base}/form-fields/{field_id}", None),
        ("patch", f"{base}/document-requirements/{doc_id}", {"label": "X"}),
        ("delete", f"{base}/document-requirements/{doc_id}", None),
        ("patch", f"{base}/benefit-components/{benefit_id}", {"label": "X"}),
        ("delete", f"{base}/benefit-components/{benefit_id}", None),
    ):
        kwargs = {"headers": admin_headers}
        if body is not None:
            kwargs["json"] = body
        response = getattr(client, method)(path, **kwargs)
        assert response.status_code == 409, (method, path, response.text)
        assert response.json()["error"]["code"] == "INVALID_STATE"
        assert "draft" in response.json()["error"]["message"].lower()
    assert client.put(
        f"{base}/scheme-versions/{source.id}/workflow", json=MINIMAL_WORKFLOW, headers=admin_headers
    ).status_code == 409


def test_draft_configuration_crud_rules_and_validation(client, admin_headers, draft_version, db):
    version_id = draft_version["id"]
    base = f"{API}/admin"

    # ---- rules
    rules_url = f"{base}/scheme-versions/{version_id}/rules"
    listed = client.get(rules_url, headers=admin_headers).json()
    assert listed["total"] == 26 and listed["items"][0]["rule_set"] == "eligibility"

    new_rule = {
        "rule_set": "eligibility",
        "rule_code": "SYN001",
        "sequence": 99,
        "name": "Synthetic extra rule",
        "field_key": "profile.category",
        "operator": "equals",
        "expected_value": "ST",
        "severity": "mandatory",
        "failure_result": "manual_review",
        "source_reference": "Synthetic test rule (not policy).",
    }
    created = client.post(rules_url, json=new_rule, headers=admin_headers)
    assert created.status_code == 201, created.text
    rule = created.json()
    assert rule["rule_code"] == "SYN001" and rule["is_active"] is True

    duplicate = client.post(rules_url, json=new_rule, headers=admin_headers)
    assert duplicate.status_code == 409 and duplicate.json()["error"]["code"] == "CONFLICT"

    invalid_no_expected = client.post(
        rules_url, json={**new_rule, "rule_code": "SYN002", "expected_value": None}, headers=admin_headers
    )
    assert invalid_no_expected.status_code == 422
    assert invalid_no_expected.json()["error"]["code"] == "VALIDATION_ERROR"
    invalid_operator = client.post(
        rules_url, json={**new_rule, "rule_code": "SYN003", "operator": "does_not_exist"}, headers=admin_headers
    )
    assert invalid_operator.status_code == 422
    invalid_fact = client.post(
        rules_url, json={**new_rule, "rule_code": "SYN004", "field_key": "secrets.password"}, headers=admin_headers
    )
    assert invalid_fact.status_code == 422
    invalid_derived = client.post(
        rules_url, json={**new_rule, "rule_code": "SYN005", "field_key": "derived.made_up"}, headers=admin_headers
    )
    assert invalid_derived.status_code == 422
    invalid_condition = client.post(
        rules_url,
        json={**new_rule, "rule_code": "SYN006", "applies_when": {"fact": "profile.category", "bogus": 1}},
        headers=admin_headers,
    )
    assert invalid_condition.status_code == 422

    patched = client.patch(
        f"{base}/rules/{rule['id']}",
        json={"name": "Renamed synthetic rule", "notes": "Draft edit."},
        headers=admin_headers,
    )
    assert patched.status_code == 200 and patched.json()["name"] == "Renamed synthetic rule"
    bad_patch = client.patch(f"{base}/rules/{rule['id']}", json={"operator": "nope"}, headers=admin_headers)
    assert bad_patch.status_code == 422
    renamed_code_conflict = client.patch(
        f"{base}/rules/{rule['id']}", json={"rule_code": "PM001", "rule_set": "eligibility"}, headers=admin_headers
    )
    assert renamed_code_conflict.status_code == 409

    deactivated = client.delete(f"{base}/rules/{rule['id']}", headers=admin_headers)
    assert deactivated.status_code == 200 and deactivated.json()["is_active"] is False
    listed_after = client.get(rules_url, headers=admin_headers).json()
    assert listed_after["total"] == 27
    row = next(item for item in listed_after["items"] if item["id"] == rule["id"])
    assert row["is_active"] is False
    reactivated = client.patch(f"{base}/rules/{rule['id']}", json={"is_active": True}, headers=admin_headers)
    assert reactivated.status_code == 200 and reactivated.json()["is_active"] is True
    assert client.patch(
        f"{base}/rules/00000000-0000-0000-0000-000000000000", json={"name": "x"}, headers=admin_headers
    ).status_code == 404

    # ---- form fields
    fields_url = f"{base}/scheme-versions/{version_id}/form-fields"
    assert client.get(fields_url, headers=admin_headers).json()["total"] == 21
    field_payload = {
        "application_type": "fresh",
        "field_key": "form.synthetic_note",
        "section": "Synthetic section",
        "label": "Synthetic note",
        "input_type": "text",
        "required": False,
        "sequence": 50,
    }
    field = client.post(fields_url, json=field_payload, headers=admin_headers)
    assert field.status_code == 201, field.text
    field_id = field.json()["id"]
    assert client.post(fields_url, json=field_payload, headers=admin_headers).status_code == 409
    bad_field = client.post(
        fields_url,
        json={**field_payload, "field_key": "form.choice", "input_type": "select", "options": []},
        headers=admin_headers,
    )
    assert bad_field.status_code == 422
    bad_field_key = client.post(fields_url, json={**field_payload, "field_key": "not_dotted"}, headers=admin_headers)
    assert bad_field_key.status_code == 422
    patched_field = client.patch(
        f"{base}/form-fields/{field_id}",
        json={"label": "Updated synthetic note", "required": True},
        headers=admin_headers,
    )
    assert patched_field.status_code == 200 and patched_field.json()["label"] == "Updated synthetic note"
    assert patched_field.json()["required"] is True
    deactivated_field = client.delete(f"{base}/form-fields/{field_id}", headers=admin_headers)
    assert deactivated_field.status_code == 200 and deactivated_field.json()["is_active"] is False
    assert client.get(fields_url, headers=admin_headers).json()["total"] == 22
    assert client.delete(
        f"{base}/form-fields/00000000-0000-0000-0000-000000000000", headers=admin_headers
    ).status_code == 404

    # ---- document requirements
    docs_url = f"{base}/scheme-versions/{version_id}/document-requirements"
    assert client.get(docs_url, headers=admin_headers).json()["total"] == 9
    doc_payload = {
        "application_type": "fresh",
        "slot_key": "synthetic_extra_document",
        "label": "Synthetic extra document",
        "description": "Only for tests.",
        "requirement_type": "conditional",
        "condition": {"fact": "form.synthetic_note", "equals": True},
        "sequence": 40,
    }
    doc = client.post(docs_url, json=doc_payload, headers=admin_headers)
    assert doc.status_code == 201, doc.text
    doc_id = doc.json()["id"]
    assert doc.json()["accepted_formats"] == ["pdf", "jpg", "jpeg", "png"]
    assert client.post(docs_url, json=doc_payload, headers=admin_headers).status_code == 409
    no_condition = client.post(
        docs_url, json={**doc_payload, "slot_key": "missing_condition", "condition": None}, headers=admin_headers
    )
    assert no_condition.status_code == 422
    bad_doc_condition = client.post(
        docs_url,
        json={**doc_payload, "slot_key": "bad_condition", "condition": {"fact": "nope", "equals": True}},
        headers=admin_headers,
    )
    assert bad_doc_condition.status_code == 422
    patched_doc = client.patch(
        f"{base}/document-requirements/{doc_id}",
        json={"label": "Updated synthetic document", "max_size_mb": 5},
        headers=admin_headers,
    )
    assert patched_doc.status_code == 200 and patched_doc.json()["max_size_mb"] == 5
    deactivated_doc = client.delete(f"{base}/document-requirements/{doc_id}", headers=admin_headers)
    assert deactivated_doc.status_code == 200 and deactivated_doc.json()["is_active"] is False
    assert client.delete(
        f"{base}/document-requirements/00000000-0000-0000-0000-000000000000", headers=admin_headers
    ).status_code == 404

    # ---- benefit components
    benefits_url = f"{base}/scheme-versions/{version_id}/benefit-components"
    assert client.get(benefits_url, headers=admin_headers).json()["total"] == 6
    benefit_payload = {
        "component_key": "synthetic_bonus",
        "label": "Synthetic bonus (test only)",
        "calc_kind": "per_year_fixed",
        "rate": 1000,
        "months": None,
        "is_additive": True,
        "source_reference": "Synthetic test component (not policy).",
        "sequence": 99,
    }
    benefit = client.post(benefits_url, json=benefit_payload, headers=admin_headers)
    assert benefit.status_code == 201, benefit.text
    benefit_id = benefit.json()["id"]
    assert Decimal(str(benefit.json()["rate"])) == Decimal("1000")
    assert client.post(benefits_url, json=benefit_payload, headers=admin_headers).status_code == 409
    missing_rate = client.post(
        benefits_url, json={**benefit_payload, "component_key": "no_rate", "rate": None}, headers=admin_headers
    )
    assert missing_rate.status_code == 422
    missing_months = client.post(
        benefits_url,
        json={**benefit_payload, "component_key": "monthly_no_months", "calc_kind": "per_month_fixed", "months": None},
        headers=admin_headers,
    )
    assert missing_months.status_code == 422
    reference_additive = client.post(
        benefits_url,
        json={**benefit_payload, "component_key": "bad_reference", "calc_kind": "reference_only", "is_additive": True},
        headers=admin_headers,
    )
    assert reference_additive.status_code == 422
    patched_benefit = client.patch(
        f"{base}/benefit-components/{benefit_id}",
        json={"rate": 1200.5, "label": "Updated bonus"},
        headers=admin_headers,
    )
    assert patched_benefit.status_code == 200
    assert Decimal(str(patched_benefit.json()["rate"])) == Decimal("1200.5")
    deactivated_benefit = client.delete(f"{base}/benefit-components/{benefit_id}", headers=admin_headers)
    assert deactivated_benefit.status_code == 200 and deactivated_benefit.json()["is_active"] is False
    assert client.delete(
        f"{base}/benefit-components/00000000-0000-0000-0000-000000000000", headers=admin_headers
    ).status_code == 404

    # ---- workflow
    workflow_url = f"{base}/scheme-versions/{version_id}/workflow"
    current = client.get(workflow_url, headers=admin_headers)
    assert current.status_code == 200
    assert len(current.json()["stages"]) == 5
    assert len(current.json()["transitions"]) == 12

    bad_workflow = client.put(
        workflow_url,
        json={**MINIMAL_WORKFLOW, "stages": MINIMAL_WORKFLOW["stages"][:2]},
        headers=admin_headers,
    )
    assert bad_workflow.status_code == 422
    bad_role = client.put(
        workflow_url,
        json={
            **MINIMAL_WORKFLOW,
            "transitions": [
                {**MINIMAL_WORKFLOW["transitions"][0], "allowed_role_codes": ["STUDENT"]},
                MINIMAL_WORKFLOW["transitions"][1],
            ],
        },
        headers=admin_headers,
    )
    assert bad_role.status_code == 422
    bad_action = client.put(
        workflow_url,
        json={**MINIMAL_WORKFLOW, "transitions": [{**MINIMAL_WORKFLOW["transitions"][0], "action_key": "teleport"}]},
        headers=admin_headers,
    )
    assert bad_action.status_code == 422
    replaced = client.put(workflow_url, json=MINIMAL_WORKFLOW, headers=admin_headers)
    assert replaced.status_code == 200, replaced.text
    assert [stage["stage_key"] for stage in replaced.json()["stages"]] == ["REVIEW", "APPROVED", "REJECTED"]
    assert len(replaced.json()["transitions"]) == 2
    assert client.get(workflow_url, headers=admin_headers).json()["stages"][0]["label"] == "Review"

    actions = _audit_actions(db)
    for action in (
        "scheme_rule.created",
        "scheme_rule.updated",
        "scheme_rule.deactivated",
        "scheme_form_field.created",
        "scheme_document_requirement.created",
        "scheme_benefit_component.created",
        "scheme_workflow.replaced",
    ):
        assert action in actions


def test_minimal_version_can_be_built_and_activated_from_scratch(client, admin_headers, student_headers):
    scheme = client.post(
        f"{API}/admin/schemes",
        json={
            "code": "MOTA_FROM_SCRATCH_ST",
            "name": "From-scratch synthetic scheme",
            "short_name": "From scratch",
            "description": "Synthetic scheme used to exercise activation validation.",
            "status": "inactive",
        },
        headers=admin_headers,
    )
    assert scheme.status_code == 201, scheme.text
    scheme_id = scheme.json()["id"]
    draft = client.post(
        f"{API}/admin/schemes/{scheme_id}/versions",
        json={"academic_year": "2026-27", "version_label": "v1"},
        headers=admin_headers,
    )
    assert draft.status_code == 201
    version_id = draft.json()["id"]
    base = f"{API}/admin"

    # Empty draft fails validation with every missing section reported.
    failed = client.post(f"{base}/scheme-versions/{version_id}/activate", headers=admin_headers)
    assert failed.status_code == 422
    error = failed.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    fields = {detail["field"] for detail in error["details"]}
    assert {"rules", "form_fields", "document_requirements", "benefit_components", "workflow"} <= fields

    rule_base = {
        "name": "Synthetic rule",
        "field_key": "profile.category",
        "operator": "equals",
        "expected_value": "ST",
        "severity": "mandatory",
        "failure_result": "manual_review",
        "source_reference": "Synthetic test rule (not policy).",
    }
    assert client.post(
        f"{base}/scheme-versions/{version_id}/rules",
        json={**rule_base, "rule_set": "eligibility", "rule_code": "SYN-E1"},
        headers=admin_headers,
    ).status_code == 201
    # Without a renewal rule activation still fails.
    still_failed = client.post(f"{base}/scheme-versions/{version_id}/activate", headers=admin_headers)
    assert still_failed.status_code == 422
    assert any("renewal" in detail["issue"] for detail in still_failed.json()["error"]["details"])
    assert client.post(
        f"{base}/scheme-versions/{version_id}/rules",
        json={**rule_base, "rule_set": "renewal", "rule_code": "SYN-R1"},
        headers=admin_headers,
    ).status_code == 201

    assert client.post(
        f"{base}/scheme-versions/{version_id}/form-fields",
        json={
            "application_type": "fresh",
            "field_key": "profile.category",
            "section": "Student",
            "label": "Category",
            "input_type": "text",
        },
        headers=admin_headers,
    ).status_code == 201
    assert client.post(
        f"{base}/scheme-versions/{version_id}/form-fields",
        json={
            "application_type": "renewal",
            "field_key": "form.previous_result",
            "section": "Study",
            "label": "Previous result",
            "input_type": "text",
        },
        headers=admin_headers,
    ).status_code == 201
    assert client.post(
        f"{base}/scheme-versions/{version_id}/document-requirements",
        json={
            "application_type": "both",
            "slot_key": "st_certificate",
            "label": "ST certificate",
            "requirement_type": "mandatory",
        },
        headers=admin_headers,
    ).status_code == 201
    assert client.post(
        f"{base}/scheme-versions/{version_id}/benefit-components",
        json={
            "component_key": "synthetic_annual",
            "label": "Synthetic annual benefit",
            "calc_kind": "per_year_fixed",
            "rate": 1000,
        },
        headers=admin_headers,
    ).status_code == 201
    assert client.put(
        f"{base}/scheme-versions/{version_id}/workflow", json=MINIMAL_WORKFLOW, headers=admin_headers
    ).status_code == 200

    activated = client.post(f"{base}/scheme-versions/{version_id}/activate", headers=admin_headers)
    assert activated.status_code == 200, activated.text
    assert activated.json()["status"] == "active" and activated.json()["counts"]["rules"] == 2

    # The scheme opens only now that it has an active version.
    opened = client.patch(f"{base}/schemes/{scheme_id}", json={"status": "active"}, headers=admin_headers)
    assert opened.status_code == 200, opened.text
    # Its only active version cannot be retired while the scheme stays open.
    stuck = client.post(f"{base}/scheme-versions/{version_id}/retire", headers=admin_headers)
    assert stuck.status_code == 409 and stuck.json()["error"]["code"] == "INVALID_STATE"

    # The new active version is discoverable by students and the public catalogue.
    config = client.get(
        f"{API}/schemes/MOTA_FROM_SCRATCH_ST/config", params={"academic_year": "2026-27"}, headers=student_headers
    )
    assert config.status_code == 200, config.text
    assert config.json()["scheme_version_id"] == version_id
    assert [field["field_key"] for field in config.json()["form_fields"]] == ["profile.category"]
    assert [doc["slot_key"] for doc in config.json()["document_requirements"]] == ["st_certificate"]
    public = client.get(f"{API}/public/schemes/MOTA_FROM_SCRATCH_ST")
    assert public.status_code == 200
    assert public.json()["active_versions"][0]["eligibility_summary"][0]["rule_code"] == "SYN-E1"


# ---------------------------------------------------------------------------------------
# Every open scheme, every application type
# ---------------------------------------------------------------------------------------

OPEN_SCHEMES = (
    ("MOTA_PRE_MATRIC_ST", "2025-26"),
    ("MOTA_POST_MATRIC_ST", "2025-26"),
    ("MOTA_NFST_ST", "2026-27"),
)
INTERNAL_REFERENCE = re.compile(r"\b(?:OQ|ADR)-\d+|\[Pending verification\]|\.(?:json|csv)\b")


@pytest.mark.parametrize("application_type", ["fresh", "renewal"])
@pytest.mark.parametrize(("code", "year"), OPEN_SCHEMES)
def test_student_configuration_loads_without_internal_references(
    client, student_headers, code, year, application_type
):
    params = {"academic_year": year, "application_type": application_type}
    config = client.get(f"{API}/schemes/{code}/config", params=params, headers=student_headers)
    assert config.status_code == 200, config.text
    assert config.json()["form_fields"] and config.json()["document_requirements"]
    checklist = client.get(f"{API}/schemes/{code}/document-checklist", params=params, headers=student_headers)
    assert checklist.status_code == 200, checklist.text
    public = client.get(f"{API}/public/schemes/{code}")
    for response in (config, checklist, public):
        assert not INTERNAL_REFERENCE.findall(response.text)


def test_admin_still_sees_full_provenance(client, admin_headers, db):
    version = _version_by_code(db, ACTIVE_NFST, "2026-27")
    detail = client.get(f"{API}/admin/scheme-versions/{version.id}", headers=admin_headers)
    assert "OQ-05" in detail.json()["source_notes"]


def test_text_stored_as_options_does_not_break_the_configuration(client, student_headers, db):
    """Databases seeded before the validator fix hold a sentence in ``options``."""

    version = _version_by_code(db, "MOTA_POST_MATRIC_ST", "2025-26")
    row = db.scalars(
        select(FormField).where(
            FormField.scheme_version_id == version.id, FormField.field_key == "form.top_class_transition"
        )
    ).one()
    row.options = "Requires academic-year-specific verification."
    db.commit()
    response = client.get(f"{API}/schemes/MOTA_POST_MATRIC_ST/config", headers=student_headers)
    assert response.status_code == 200, response.text
