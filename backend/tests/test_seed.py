import pytest
from sqlalchemy import select

from app.core.enums import RoleCode, SchemeStatus, UserStatus
from app.core.permissions import ALL_PERMISSIONS, ROLE_PERMISSION_CODES
from app.models import IntegrationConfig, OfficerAssignment, Permission, Role, Scheme, State, User
from app.seed import ensure_admin, ensure_demo_officers, ensure_demo_student, seed_reference


def test_seed_reference_is_idempotent(db):
    first = seed_reference(db)
    db.commit()
    second = seed_reference(db)
    db.commit()
    # The db fixture seeds once; repeat calls must be no-ops.
    for result in (first, second):
        assert (result.states, result.roles, result.permissions, result.schemes, result.integrations) == (
            0,
            0,
            0,
            0,
            0,
        )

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
