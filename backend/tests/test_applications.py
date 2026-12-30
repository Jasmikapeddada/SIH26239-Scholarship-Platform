"""Student profile, pre-check, drafts, submission, withdrawal, timeline and notifications."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import func, select

from app.models import (
    Application,
    ApplicationRevision,
    AuditLog,
    Notification,
    RuleEvaluation,
    Scheme,
    SchemeRule,
    SchemeVersion,
    StatusHistory,
    WorkflowDefinition,
)
from app.seed.seed_data import ensure_admin, ensure_demo_institutions, ensure_demo_officers, ensure_demo_student
from tests.files import upload_needed

API = "/api/v1"
PASSWORD = "Synthetic-Secret-4mZ!"
PRE, POST, NFST = "MOTA_PRE_MATRIC_ST", "MOTA_POST_MATRIC_ST", "MOTA_NFST_ST"

PROFILE = {
    "dob": "2010-05-04",
    "domicile_state_code": "IN-AP",
    "domicile_district": "Fictional District",
    "category": "ST",
    "tribe_name": "Fictional Tribe",
    "guardian_status": "both_parents",
    "father_annual_income": 90000,
    "mother_annual_income": 30000,
    "bank_account_last4": "4321",
    "bank_ifsc": "SYNB0000001",
    "bank_account_type": "scheduled_bank_account",
    "bank_account_active": True,
    "bank_aadhaar_linked": True,
    "bank_mobile_linked": True,
}
FORMS = {
    PRE: {
        "form.class_level": "IX",
        "form.accommodation_type": "day_scholar",
        "form.school_type": "government",
        "form.studying_outside_domicile_state": False,
        "form.previous_award_for_same_class": False,
        "form.other_scholarship": False,
        "form.good_conduct_status": True,
        "form.regular_attendance_confirmed": True,
        "form.disability_allowance_claimed": False,
    },
    POST: {
        "form.course_group": "III",
        "form.course_level": "UG",
        "form.course_duration_years": 3,
        "form.institution_management": "government",
        "form.accommodation_type": "hosteller",
        "form.passed_class_x_or_higher": True,
        "form.completed_course_in_other_stream": False,
        "form.top_class_transition": False,
        "form.other_scholarship": False,
        "form.studying_outside_domicile_state": False,
        "form.disability_allowance_claimed": False,
    },
    NFST: {
        "form.course_level": "PHD",
        "form.study_mode": "regular_full_time",
        "form.pg_percentage": 50,
        "form.pg_marks_reported_as_cgpa": False,
        "form.qualifying_exam": "UGC_NET",
        "form.admission_date": "2026-07-01",
        "form.years_since_admission": 0,
        "form.stream": "sci",
        "form.award_stage": "JRF",
        "form.receiving_other_fellowship": False,
        "form.aadhaar_consent": True,
        "form.nsp_otr_done": True,
        "form.disability_claimed": False,
        "form.pvtg_claimed": False,
    },
}


def _login(client, email):
    response = client.post(f"{API}/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def student(client, db):
    ensure_demo_institutions(db)
    ensure_demo_student(db, email="student@example.test", password=PASSWORD)
    ensure_demo_student(db, email="other@example.test", password=PASSWORD)
    ensure_demo_officers(db, password=PASSWORD)
    ensure_admin(db, email="admin@example.test", password=PASSWORD)
    db.commit()
    return _login(client, "student@example.test")


@pytest.fixture
def ready(client, student):
    response = client.put(f"{API}/students/me/profile", json=PROFILE, headers=student)
    assert response.status_code == 200, response.text
    return student


def _create(client, headers, scheme=PRE, **extra):
    return client.post(f"{API}/applications", json={"scheme_code": scheme, **extra}, headers=headers)


def _filled(client, headers, scheme=PRE, documents=True):
    app = _create(client, headers, scheme).json()
    institution = client.get(f"{API}/schemes/{scheme}/institutions", headers=headers).json()[0]["id"]
    response = client.put(
        f"{API}/applications/{app['id']}",
        json={"row_version": app["row_version"], "form_data": FORMS[scheme], "institution_id": institution},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return upload_needed(client, headers, response.json()) if documents else response.json()


def _submit(client, headers, app, **extra):
    body = {"row_version": app["row_version"], "declaration_accepted": True, **extra}
    return client.post(f"{API}/applications/{app['id']}/submit", json=body, headers=headers)


def _rule(body, code):
    return next(row for row in body["evaluation"]["results"] if row["rule_code"] == code)


# -- profile ------------------------------------------------------------------------------


def test_profile_is_saved_masked_and_audited_without_values(client, db, student):
    before = client.get(f"{API}/students/me/profile", headers=student).json()
    assert before["completeness_percent"] == 40
    body = client.put(f"{API}/students/me/profile", json=PROFILE, headers=student).json()
    assert body["completeness_percent"] == 100 and body["missing_fields"] == []
    assert body["profile"]["bank_account_masked"] == "XXXXXX4321"
    entry = db.scalars(select(AuditLog).where(AuditLog.action == "profile.updated")).one()
    assert "4321" not in str(entry.metadata_json) and "Fictional Tribe" not in str(entry.metadata_json)


@pytest.mark.parametrize(
    "change",
    [
        {"tribe_name": "1234 5678 9012"},
        {"bank_account_last4": "123456789012"},
        {"bank_account_number": "123456789012"},
        {"bank_ifsc": "WRONG"},
        {"dob": "2999-01-01"},
        {"father_annual_income": -1},
        {"domicile_state_code": "XX"},
        {"student_code": "MINE"},
        {"full_name": None},
        {"guardian_status": "one_parent_alive"},  # both incomes are on file
    ],
)
def test_profile_rejects_unsafe_or_invalid_values(client, ready, change):
    response = client.put(f"{API}/students/me/profile", json=change, headers=ready)
    assert response.status_code == 422
    profile = client.get(f"{API}/students/me/profile", headers=ready).json()["profile"]
    assert profile["guardian_status"] == "both_parents" and profile["tribe_name"] == "Fictional Tribe"


def test_only_students_reach_student_endpoints(client, student):
    for email in ("state.officer@example.test", "admin@example.test"):
        headers = _login(client, email)
        assert client.get(f"{API}/students/me/profile", headers=headers).status_code == 403
        assert _create(client, headers).status_code == 403
        assert client.get(f"{API}/applications", headers=headers).status_code == 403
    assert client.get(f"{API}/applications").status_code == 401


# -- pre-check ----------------------------------------------------------------------------


def test_precheck_explains_and_is_stored_without_technical_details(client, db, ready):
    response = client.post(f"{API}/students/me/eligibility-precheck", json={"scheme_code": PRE}, headers=ready)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["summary"] == "information_needed"
    rows = {row["rule_code"]: row for row in body["results"]}
    assert rows["PM001"]["outcome"] == "PASS" and rows["PM005"]["outcome"] == "PASS"
    assert rows["PM002"]["checked_by"] == "officer" and rows["PM009"]["checked_by"] == "documents"
    assert "expected_value" not in rows["PM001"] and "OQ-" not in response.text
    stored = db.scalars(select(RuleEvaluation)).one()
    assert stored.application_id is None and stored.rules_hash


def test_income_above_the_limit_is_reported_but_never_blocks_submission(client, db, ready):
    client.put(f"{API}/students/me/profile", json={"father_annual_income": 900000}, headers=ready)
    app = _filled(client, ready)
    assert app["evaluation"]["summary"] == "conditions_not_met"
    assert _rule(app, "PM005")["outcome"] == "FAIL"
    response = _submit(client, ready, app)
    assert response.status_code == 200 and response.json()["status"] == "SUBMITTED"


def test_nfst_marks_below_55_go_to_an_officer_and_keep_both_sources(client, db, ready):
    app = _filled(client, ready, NFST)
    assert _rule(app, "NF003")["outcome"] == "MANUAL_REVIEW"
    assert app["evaluation"]["summary"] == "officer_review"
    # NFST has no income condition, so income is never requested.
    client.put(
        f"{API}/students/me/profile",
        json={"father_annual_income": None, "mother_annual_income": None},
        headers=ready,
    )
    response = _submit(client, ready, app)
    assert response.status_code == 200, response.text
    assert "policy_sources" not in response.text
    stored = db.scalars(select(RuleEvaluation).where(RuleEvaluation.revision_no == 1)).one()
    assert stored.overall != "NOT_ELIGIBLE"
    row = next(item for item in stored.results if item["rule_code"] == "NF003")
    assert row["outcome"] == "MANUAL_REVIEW" and len(row["policy_sources"]) == 2


def test_the_55_percent_threshold_is_configuration(client, db, ready):
    version = db.scalars(
        select(SchemeVersion).join(Scheme, Scheme.id == SchemeVersion.scheme_id).where(Scheme.code == NFST)
    ).one()
    admin = _login(client, "admin@example.test")
    draft = client.post(
        f"{API}/admin/schemes/{version.scheme_id}/versions",
        json={"academic_year": "2027-28", "version_label": "t1", "clone_from_version_id": str(version.id)},
        headers=admin,
    ).json()
    rule = db.scalars(
        select(SchemeRule).where(
            SchemeRule.scheme_version_id == uuid.UUID(draft["id"]), SchemeRule.rule_code == "NF003"
        )
    ).one()
    assert len(rule.policy_sources) == 2
    workflow = db.scalars(
        select(WorkflowDefinition).where(WorkflowDefinition.scheme_version_id == uuid.UUID(draft["id"]))
    ).one()
    assert workflow.student_withdrawal == "before_review"
    changed = client.patch(f"{API}/admin/rules/{rule.id}", json={"expected_value": 50}, headers=admin)
    assert changed.status_code == 200, changed.text
    assert changed.json()["expected_value"] == 50


# -- drafts -------------------------------------------------------------------------------


@pytest.mark.parametrize("scheme", [PRE, POST, NFST])
def test_full_journey_for_every_open_scheme(client, db, ready, scheme):
    app = _filled(client, ready, scheme)
    assert app["missing"] == [] and app["can_edit"]
    submitted = _submit(client, ready, app)
    assert submitted.status_code == 200, submitted.text
    body = submitted.json()
    assert body["status"] == "SUBMITTED" and body["revision_no"] == 1 and not body["can_edit"]
    assert body["application_no"].endswith("-000001")
    assert [item["to_status"] for item in body["timeline"]] == ["DRAFT", "SUBMITTED"]
    revision = db.scalars(select(ApplicationRevision)).one()
    assert revision.form_data_snapshot["form.accommodation_type" if scheme != NFST else "form.stream"]
    assert revision.profile_snapshot["tribe_name"] == "Fictional Tribe"
    inbox = client.get(f"{API}/notifications", headers=ready).json()
    assert inbox["unread"] == 1 and inbox["items"][0]["entity_id"] == app["id"]
    dashboard = client.get(f"{API}/students/me/dashboard", headers=ready).json()
    assert dashboard["active_applications_count"] == 1 and dashboard["unread_notifications"] == 1


def test_only_one_live_application_per_scheme_year_and_type(client, ready):
    first = _create(client, ready).json()
    again = _create(client, ready)
    assert again.status_code == 409 and again.json()["error"]["details"][0]["issue"] == first["id"]
    assert _create(client, ready, POST).status_code == 201
    assert _create(client, ready, application_type="renewal").status_code == 201
    assert _create(client, ready, "MOTA_TOP_CLASS_ST").status_code == 409


def test_database_refuses_a_second_live_application(db, client, ready):
    from sqlalchemy.exc import IntegrityError

    _create(client, ready)
    row = db.scalars(select(Application)).one()
    db.add(
        Application(
            student_user_id=row.student_user_id,
            scheme_id=row.scheme_id,
            scheme_version_id=row.scheme_version_id,
            academic_year=row.academic_year,
            application_type="fresh",
        )
    )
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_another_student_cannot_see_or_change_an_application(client, ready):
    app = _filled(client, ready)
    other = _login(client, "other@example.test")
    url = f"{API}/applications/{app['id']}"
    body = {"row_version": app["row_version"]}
    responses = [
        client.get(url, headers=other),
        client.get(f"{url}/timeline", headers=other),
        client.put(url, json={**body, "form_data": {}}, headers=other),
        client.delete(url, headers=other),
        client.post(f"{url}/submit", json={**body, "declaration_accepted": True}, headers=other),
        client.post(f"{url}/withdraw", json=body, headers=other),
        client.post(
            f"{API}/students/me/eligibility-precheck",
            json={"scheme_code": PRE, "application_id": app["id"]},
            headers=other,
        ),
    ]
    assert [response.status_code for response in responses] == [404] * 7
    assert client.get(f"{API}/applications", headers=other).json() == []
    assert client.get(url, headers=ready).json()["form_data"] == FORMS[PRE]


@pytest.mark.parametrize(
    "form",
    [
        {"form.class_level": "XII"},
        {"form.other_scholarship": "yes"},
        {"form.unknown": 1},
        {"form.class_level": {"nested": 1}},
    ],
)
def test_draft_rejects_invalid_answers(client, ready, form):
    app = _create(client, ready).json()
    response = client.put(
        f"{API}/applications/{app['id']}", json={"row_version": 0, "form_data": form}, headers=ready
    )
    assert response.status_code == 422 and response.json()["error"]["details"][0]["field"] in form


@pytest.mark.parametrize("value", [-1, 101, "abc", "NaN", True])
def test_number_limits_are_enforced(client, ready, value):
    app = _create(client, ready, NFST).json()
    response = client.put(
        f"{API}/applications/{app['id']}",
        json={"row_version": 0, "form_data": {"form.pg_percentage": value}},
        headers=ready,
    )
    assert response.status_code == 422


def test_answers_to_hidden_questions_are_dropped(client, ready):
    app = _create(client, ready, POST).json()
    url = f"{API}/applications/{app['id']}"
    data = {"form.institution_management": "private", "form.private_fee_cap_category": "engineering"}
    saved = client.put(url, json={"row_version": 0, "form_data": data}, headers=ready).json()
    assert saved["form_data"] == data
    data["form.institution_management"] = "government"
    saved = client.put(url, json={"row_version": 1, "form_data": data}, headers=ready).json()
    assert saved["form_data"] == {"form.institution_management": "government"}


def test_stale_edits_are_refused(client, ready):
    app = _filled(client, ready)
    url = f"{API}/applications/{app['id']}"
    stale = client.put(url, json={"row_version": 0, "form_data": {}}, headers=ready)
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "STALE_VERSION"
    assert _submit(client, ready, {**app, "row_version": 0}).status_code == 409


def test_institution_must_be_registered_for_the_scheme(client, ready):
    app = _create(client, ready).json()
    university = client.get(f"{API}/schemes/{NFST}/institutions", headers=ready).json()[0]["id"]
    for value in (university, str(uuid.uuid4())):
        response = client.put(
            f"{API}/applications/{app['id']}", json={"row_version": 0, "institution_id": value}, headers=ready
        )
        assert response.status_code == 422


def test_only_an_unsubmitted_draft_can_be_deleted(client, db, ready):
    app = _filled(client, ready)
    client.post(
        f"{API}/students/me/eligibility-precheck",
        json={"scheme_code": PRE, "application_id": app["id"]},
        headers=ready,
    )
    assert client.delete(f"{API}/applications/{app['id']}", headers=ready).status_code == 204
    assert db.scalar(select(func.count()).select_from(StatusHistory)) == 0
    submitted = _submit(client, ready, _filled(client, ready)).json()
    assert client.delete(f"{API}/applications/{submitted['id']}", headers=ready).status_code == 409


# -- submission and withdrawal ------------------------------------------------------------


def test_incomplete_draft_lists_everything_that_is_missing(client, student):
    app = _create(client, student).json()
    response = _submit(client, student, app, declaration_accepted=False)
    assert response.status_code == 422
    fields = {item["field"] for item in response.json()["error"]["details"]}
    assert {"profile.dob", "profile.guardian_status", "form.class_level", "institution_id"} <= fields
    assert "declaration_accepted" in fields
    assert client.get(f"{API}/applications/{app['id']}", headers=student).json()["status"] == "DRAFT"


def test_renewal_needs_the_previous_award(client, ready):
    app = _create(client, ready, application_type="renewal").json()
    assert "prior_award_reference" in {item["field"] for item in app["missing"]}
    saved = client.put(
        f"{API}/applications/{app['id']}",
        json={"row_version": 0, "prior_award_reference": "OLD/2024/17"},
        headers=ready,
    ).json()
    assert saved["prior_award_reference"] == "OLD/2024/17"
    assert "prior_award_reference" not in {item["field"] for item in saved["missing"]}


def test_submitted_application_is_frozen(client, ready):
    app = _submit(client, ready, _filled(client, ready)).json()
    url = f"{API}/applications/{app['id']}"
    assert client.put(url, json={"row_version": app["row_version"], "form_data": {}}, headers=ready).status_code == 409
    assert _submit(client, ready, app).status_code == 409
    client.put(f"{API}/students/me/profile", json={"tribe_name": "Changed Later"}, headers=ready)
    assert client.get(url, headers=ready).json()["student"]["tribe_name"] == "Fictional Tribe"


def test_withdraw_then_apply_again(client, ready):
    app = _submit(client, ready, _filled(client, ready)).json()
    assert app["can_withdraw"]
    response = client.post(
        f"{API}/applications/{app['id']}/withdraw",
        json={"row_version": app["row_version"], "reason": "Applied by mistake"},
        headers=ready,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "WITHDRAWN" and body["timeline"][-1]["reason"] == "Applied by mistake"
    again = _submit(client, ready, _filled(client, ready))
    assert again.status_code == 200 and again.json()["application_no"].endswith("-000002")


def test_withdrawal_follows_the_workflow_setting(client, db, ready):
    app = _submit(client, ready, _filled(client, ready)).json()
    for workflow in db.scalars(select(WorkflowDefinition)).all():
        workflow.student_withdrawal = "not_allowed"
    db.commit()
    response = client.post(
        f"{API}/applications/{app['id']}/withdraw", json={"row_version": app["row_version"]}, headers=ready
    )
    assert response.status_code == 409


def test_draft_follows_a_newly_activated_version(client, db, ready):
    app = _filled(client, ready)
    old = db.get(SchemeVersion, db.scalars(select(Application.scheme_version_id)).one())
    admin = _login(client, "admin@example.test")
    new = client.post(
        f"{API}/admin/schemes/{old.scheme_id}/versions",
        json={"academic_year": old.academic_year, "version_label": "t9", "clone_from_version_id": str(old.id)},
        headers=admin,
    ).json()
    activated = client.post(f"{API}/admin/scheme-versions/{new['id']}/activate", headers=admin)
    assert activated.status_code == 200, activated.text
    first = _submit(client, ready, app)
    assert first.status_code == 409 and first.json()["error"]["code"] == "SCHEME_UPDATED"
    current = client.get(f"{API}/applications/{app['id']}", headers=ready).json()
    assert current["version_label"] == "t9" and current["form_data"] == FORMS[PRE]
    assert _submit(client, ready, current).status_code == 200


# -- notifications ------------------------------------------------------------------------


def test_notifications_belong_to_their_user(client, db, ready):
    _submit(client, ready, _filled(client, ready))
    item = db.scalars(select(Notification)).one()
    other = _login(client, "other@example.test")
    assert client.post(f"{API}/notifications/{item.id}/read", headers=other).status_code == 404
    assert client.get(f"{API}/notifications", headers=other).json()["total"] == 0
    assert client.post(f"{API}/notifications/{item.id}/read", headers=ready).json()["read_at"]
    assert client.get(f"{API}/notifications?unread=true", headers=ready).json()["items"] == []
    assert client.post(f"{API}/notifications/read-all", headers=ready).status_code == 204
