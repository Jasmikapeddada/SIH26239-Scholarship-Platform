import pytest
from sqlalchemy import select

from app.core.enums import RoleCode, SchemeStatus, UserStatus
from app.core.permissions import ALL_PERMISSIONS, ROLE_PERMISSION_CODES
from app.engines.rules.facts import ConfigError
from app.models import IntegrationConfig, OfficerAssignment, Permission, Role, Scheme, State, User
from app.seed import ensure_admin, ensure_demo_officers, ensure_demo_student, seed_reference
from app.seed.scheme_config import load_configs, validate_form_field


def test_seed_reference_is_idempotent(db):
    first = seed_reference(db)
    db.commit()
    second = seed_reference(db)
    db.commit()
    # The db fixture seeds once; repeat calls must be no-ops.
    for result in (first, second):
        assert (
            result.states,
            result.roles,
            result.permissions,
            result.schemes,
            result.integrations,
            result.scheme_versions,
        ) == (0, 0, 0, 0, 0, 0)
    from app.models import SchemeVersion

    versions = db.scalars(select(SchemeVersion)).all()
    assert len(versions) == 3
    assert all(version.status == "active" for version in versions)

    assert len(db.scalars(select(State)).all()) == 36
    assert len(db.scalars(select(Role)).all()) == len(RoleCode)
    assert len(db.scalars(select(Permission)).all()) == len(ALL_PERMISSIONS)
    assert len(db.scalars(select(Scheme)).all()) == 5
    assert len(db.scalars(select(IntegrationConfig)).all()) == 4
    roles = {role.code: role for role in db.scalars(select(Role)).all()}
    for role_code, permission_codes in ROLE_PERMISSION_CODES.items():
        assert {perm.code for perm in roles[role_code.value].permissions} == set(permission_codes)


def test_catalogue_status_reflects_research(db):
    schemes = {scheme.code: scheme for scheme in db.scalars(select(Scheme)).all()}
    assert schemes["MOTA_PRE_MATRIC_ST"].status == SchemeStatus.ACTIVE.value
    assert schemes["MOTA_POST_MATRIC_ST"].status == SchemeStatus.ACTIVE.value
    assert schemes["MOTA_NFST_ST"].status == SchemeStatus.ACTIVE.value
    for placeholder in ("MOTA_TOP_CLASS_ST", "MOTA_NOS_ST"):
        scheme = schemes[placeholder]
        assert scheme.status == SchemeStatus.RESEARCH_PENDING.value
        assert "Research pending" in (scheme.catalogue_note or "")
        assert scheme.description == ""
    for scheme in schemes.values():
        assert scheme.guideline_date is None and scheme.guideline_title is None


def test_integrations_never_live(db):
    configs = db.scalars(select(IntegrationConfig)).all()
    assert {config.mode for config in configs} <= {"manual", "mock"}
    assert all(config.enabled is False for config in configs)


def test_admin_creation_and_password_policy(db):
    with pytest.raises(ValueError):
        ensure_admin(db, email="admin@example.test", password="weakpassword")
    admin = ensure_admin(db, email="Admin@example.test", password="Synthetic-Phrase-9xQ!")
    db.commit()
    assert admin.email == "admin@example.test"
    assert [role.code for role in admin.roles] == [RoleCode.ADMIN.value]
    assert admin.password_hash != "Synthetic-Phrase-9xQ!"
    again = ensure_admin(db, email="admin@example.test", password="Another-Strong-Pass-2!")
    assert again.id == admin.id


def test_demo_seed_is_synthetic_and_idempotent(db):
    password = "Synthetic-Demo-Pass-1!"
    officers = ensure_demo_officers(db, password=password)
    student = ensure_demo_student(db, email="student@example.test", password=password)
    db.commit()
    assert len(officers) == 5
    assert all(user.email.endswith("@example.test") for user in officers)
    assignments = db.scalars(select(OfficerAssignment)).all()
    assert len(assignments) == 5
    assert {assignment.scope_type for assignment in assignments} == {
        "institution",
        "district",
        "state",
        "ministry",
        "committee",
    }
    assert student.student_profile is not None
    assert student.student_profile.student_code.startswith("SIM-STU-")
    assert student.student_profile.domicile_district == "Fictional District"
    assert student.status == UserStatus.ACTIVE.value

    ensure_demo_officers(db, password=password)
    ensure_demo_student(db, email="student@example.test", password=password)
    db.commit()
    assert len(db.scalars(select(User)).all()) == 6
    assert len(db.scalars(select(OfficerAssignment)).all()) == 5


def _live_versions(db, code):
    from app.models import SchemeVersion

    scheme = db.scalars(select(Scheme).where(Scheme.code == code)).one()
    rows = db.scalars(select(SchemeVersion).where(SchemeVersion.scheme_id == scheme.id)).all()
    return {row.version_label: row for row in rows}


def _as_old_database(db, code, **changes):
    """Relabel the seeded version so the bundled one looks new to the next seed run."""

    version = _live_versions(db, code)["v3"]
    version.version_label = "v1"
    for key, value in changes.items():
        setattr(version, key, value)
    db.commit()


def test_reseeding_replaces_an_earlier_bundled_version(db):
    _as_old_database(db, "MOTA_POST_MATRIC_ST")
    seed_reference(db)
    db.commit()
    rows = _live_versions(db, "MOTA_POST_MATRIC_ST")
    assert (rows["v1"].status, rows["v3"].status) == ("retired", "active")
    assert rows["v1"].retired_at is not None


def test_reseeding_never_replaces_an_administrators_version(db):
    admin = ensure_admin(db, email="admin@example.test", password="Synthetic-Secret-4mZ!")
    _as_old_database(db, "MOTA_POST_MATRIC_ST", created_by=admin.id)
    _as_old_database(db, "MOTA_NFST_ST", status="retired")
    seed_reference(db)
    db.commit()
    post, nfst = _live_versions(db, "MOTA_POST_MATRIC_ST"), _live_versions(db, "MOTA_NFST_ST")
    assert (post["v1"].status, post["v3"].status) == ("active", "draft")
    assert (nfst["v1"].status, nfst["v3"].status) == ("retired", "draft")


def test_form_field_options_must_be_a_list():
    row = {
        "application_type": "fresh",
        "field_key": "form.x",
        "input_type": "checkbox",
        "section": "s",
        "label": "l",
    }
    validate_form_field({**row, "options": None}, "row")
    with pytest.raises(ConfigError):
        validate_form_field({**row, "options": "a sentence"}, "row")


@pytest.mark.parametrize("config", load_configs(), ids=lambda config: config["scheme_code"])
def test_every_rule_input_can_be_supplied(config):
    """A rule reading a form field or document that is never collected would stay "missing" forever."""

    for rule_set, application_type in (("eligibility", "fresh"), ("renewal", "renewal")):
        available = {f"documents.{row['slot_key']}" for row in config["document_requirements"]
                     if row["application_type"] in (application_type, "both")}
        available |= {row["field_key"] for row in config["form_fields"][application_type]}
        used = {row["field_key"] for row in config["rules"] if row["rule_set"] == rule_set}
        unmet = {key for key in used if key.startswith(("form.", "documents."))} - available
        assert not unmet, (rule_set, unmet)
