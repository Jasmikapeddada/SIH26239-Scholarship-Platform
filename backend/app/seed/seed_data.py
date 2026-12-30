"""Idempotent seeding of reference data for the prototype.

Run with ``python -m app.seed``. Everything seeded is reference/identity data only:
no scheme rules, rates or guidelines content is invented here (those arrive in Phase 4
from verified research files). Demo officers/institution are clearly fictional.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import (
    AssignmentStatus,
    InstitutionCodeType,
    InstitutionStatus,
    InstitutionType,
    IntegrationMode,
    IntegrationProviderKey,
    ManagementType,
    RoleCode,
    SchemeEligibilityStatus,
    SchemeStatus,
    ScopeType,
    UserStatus,
    VersionStatus,
)
from app.core.permissions import ALL_PERMISSIONS, ROLE_NAMES, ROLE_PERMISSION_CODES
from app.core.security import hash_password, validate_password_policy
from app.models import (
    Institution,
    InstitutionSchemeEligibility,
    IntegrationConfig,
    OfficerAssignment,
    OfficerProfile,
    Permission,
    Role,
    Scheme,
    SchemeVersion,
    State,
    StudentProfile,
    User,
)

logger = logging.getLogger("app.seed")

# ISO 3166-2:IN codes and names (public reference data).
STATES: tuple[tuple[str, str], ...] = (
    ("IN-AN", "Andaman and Nicobar Islands"),
    ("IN-AP", "Andhra Pradesh"),
    ("IN-AR", "Arunachal Pradesh"),
    ("IN-AS", "Assam"),
    ("IN-BR", "Bihar"),
    ("IN-CH", "Chandigarh"),
    ("IN-CG", "Chhattisgarh"),
    ("IN-DH", "Dadra and Nagar Haveli and Daman and Diu"),
    ("IN-DL", "Delhi"),
    ("IN-GA", "Goa"),
    ("IN-GJ", "Gujarat"),
    ("IN-HP", "Himachal Pradesh"),
    ("IN-HR", "Haryana"),
    ("IN-JH", "Jharkhand"),
    ("IN-JK", "Jammu and Kashmir"),
    ("IN-KA", "Karnataka"),
    ("IN-KL", "Kerala"),
    ("IN-LA", "Ladakh"),
    ("IN-LD", "Lakshadweep"),
    ("IN-MH", "Maharashtra"),
    ("IN-ML", "Meghalaya"),
    ("IN-MN", "Manipur"),
    ("IN-MP", "Madhya Pradesh"),
    ("IN-MZ", "Mizoram"),
    ("IN-NL", "Nagaland"),
    ("IN-OD", "Odisha"),
    ("IN-PB", "Punjab"),
    ("IN-PY", "Puducherry"),
    ("IN-RJ", "Rajasthan"),
    ("IN-SK", "Sikkim"),
    ("IN-TS", "Telangana"),
    ("IN-TN", "Tamil Nadu"),
    ("IN-TR", "Tripura"),
    ("IN-UP", "Uttar Pradesh"),
    ("IN-UK", "Uttarakhand"),
    ("IN-WB", "West Bengal"),
)

# Catalogue identity only. Pre-Matric and Post-Matric are researched (status active);
# NFST revised guideline is researched; Top Class and NOS research is missing (OQ-03/OQ-04)
# so they are listed as research_pending using placeholder internal codes (OQ-14).
SCHEMES: tuple[dict[str, object], ...] = (
    {
        "code": "MOTA_PRE_MATRIC_ST",
        "name": "Pre-Matric Scholarship for ST Students",
        "short_name": "Pre-Matric ST",
        "description": (
            "Centrally Sponsored Pre-Matric Scholarship Scheme for Scheduled Tribe students "
            "studying in Classes IX and X."
        ),
        "academic_level": "Classes IX-X",
        "scheme_type": "centrally_sponsored",
        "status": SchemeStatus.ACTIVE.value,
        "display_order": 1,
        "catalogue_note": "Guideline coverage 2021-22 to 2025-26 (continuation for 2026-27 pending verification).",
    },
    {
        "code": "MOTA_POST_MATRIC_ST",
        "name": "Post-Matric Scholarship for ST Students",
        "short_name": "Post-Matric ST",
        "description": (
            "Post-Matric Scholarship for Scheduled Tribe students from Class XI through "
            "Post-Graduation."
        ),
        "academic_level": "Class XI to Post-Graduation",
        "scheme_type": "centrally_sponsored",
        "status": SchemeStatus.ACTIVE.value,
        "display_order": 2,
        "catalogue_note": "Guideline dated 15-03-2023; rules are being normalised from the research package.",
    },
    {
        "code": "MOTA_NFST_ST",
        "name": "National Fellowship for Higher Education of ST Students (NFST)",
        "short_name": "NFST",
        "description": (
            "Fellowship for Scheduled Tribe students pursuing M.Phil. or Ph.D. in recognised "
            "universities/institutions."
        ),
        "academic_level": "M.Phil / Ph.D",
        "scheme_type": "central_sector",
        "status": SchemeStatus.ACTIVE.value,
        "display_order": 3,
        "catalogue_note": "Based on the revised guideline for selection year 2026-27 onwards.",
    },
    {
        "code": "MOTA_TOP_CLASS_ST",
        "name": "National Scholarship Scheme for Higher Education of ST Students (Top Class)",
        "short_name": "Top Class",
        "description": "",
        "academic_level": "Higher education at notified institutes",
        "scheme_type": None,
        "status": SchemeStatus.RESEARCH_PENDING.value,
        "display_order": 4,
        "catalogue_note": (
            "Research pending - official guideline package has not been sourced; "
            "not open for applications."
        ),
    },
    {
        "code": "MOTA_NOS_ST",
        "name": "National Overseas Scholarship (NOS)",
        "short_name": "NOS",
        "description": "",
        "academic_level": "Overseas Master's / Ph.D.",
        "scheme_type": None,
        "status": SchemeStatus.RESEARCH_PENDING.value,
        "display_order": 5,
        "catalogue_note": (
            "Research pending - official guideline package has not been sourced; "
            "not open for applications."
        ),
    },
)

INTEGRATION_DEFAULTS: tuple[tuple[str, str, bool], ...] = (
    (IntegrationProviderKey.DOCUMENT_PROVIDER.value, IntegrationMode.MANUAL.value, False),
    (IntegrationProviderKey.PAYMENT_PROVIDER.value, IntegrationMode.MOCK.value, False),
    (IntegrationProviderKey.IDENTITY_PROVIDER.value, IntegrationMode.MANUAL.value, False),
    (IntegrationProviderKey.INSTITUTION_REGISTRY_PROVIDER.value, IntegrationMode.MANUAL.value, False),
)


@dataclass
class SeedResult:
    states: int = 0
    roles: int = 0
    permissions: int = 0
    schemes: int = 0
    integrations: int = 0
    scheme_versions: int = 0
    created_users: list[str] = field(default_factory=list)


def _get_or_create(db: Session, model: type, defaults: dict | None = None, **filters) -> tuple[object, bool]:
    instance = db.scalars(select(model).filter_by(**filters)).first()
    if instance is not None:
        return instance, False
    instance = model(**filters, **(defaults or {}))
    db.add(instance)
    db.flush()
    return instance, True


def seed_reference(db: Session, *, seed_scheme_config: bool = True) -> SeedResult:
    """Seed states, roles, permissions, scheme catalogue identities, integration defaults and scheme configs."""

    result = SeedResult()

    for code, name in STATES:
        _, created = _get_or_create(db, State, {"name": name}, code=code)
        result.states += int(created)

    permissions: dict[str, Permission] = {}
    for code, description in ALL_PERMISSIONS.items():
        perm, created = _get_or_create(db, Permission, {"description": description}, code=code)
        permissions[code] = perm
        result.permissions += int(created)

    for role_code in RoleCode:
        role, created = _get_or_create(
            db, Role, {"name": ROLE_NAMES[role_code], "description": ROLE_NAMES[role_code]}, code=role_code.value
        )
        result.roles += int(created)
        existing_codes = {perm.code for perm in role.permissions}
        for perm_code in ROLE_PERMISSION_CODES[role_code]:
            if perm_code not in existing_codes:
                role.permissions.append(permissions[perm_code])
        db.flush()

    for item in SCHEMES:
        values = dict(item)
        code = str(values.pop("code"))
        _, created = _get_or_create(db, Scheme, values, code=code)
        result.schemes += int(created)

    for provider_key, mode, enabled in INTEGRATION_DEFAULTS:
        _, created = _get_or_create(
            db,
            IntegrationConfig,
            {"mode": mode, "enabled": enabled, "settings": {}},
            provider_key=provider_key,
        )
        result.integrations += int(created)

    db.flush()
    if seed_scheme_config:
        from app.seed.scheme_config import seed_scheme_configs

        config_result = seed_scheme_configs(db)
        result.scheme_versions += config_result.versions_created
    return result


def _role(db: Session, code: RoleCode) -> Role:
    role = db.scalars(select(Role).where(Role.code == code.value)).one()
    return role


def _user_by_email(db: Session, email: str) -> User | None:
    return db.scalars(select(User).where(User.email == email.strip().lower())).first()


def ensure_admin(db: Session, *, email: str, password: str, full_name: str = "Platform Administrator") -> User:
    """Create the administrator account if absent. Password policy is enforced."""

    normalized = email.strip().lower()
    existing = _user_by_email(db, normalized)
    if existing is not None:
        if not any(role.code == RoleCode.ADMIN.value for role in existing.roles):
            existing.roles.append(_role(db, RoleCode.ADMIN))
        return existing
    problems = validate_password_policy(password, email=normalized)
    if problems:
        raise ValueError("Admin password rejected: " + " ".join(problems))
    user = User(
        email=normalized,
        password_hash=hash_password(password),
        full_name=full_name,
        status=UserStatus.ACTIVE.value,
    )
    user.roles.append(_role(db, RoleCode.ADMIN))
    db.add(user)
    db.flush()
    return user


def ensure_demo_officers(db: Session, *, password: str) -> list[User]:
    """Create clearly fictional demo officers and assignments in a fictional district.

    Institution: SYN-INST-0001 in IN-AP, district "Fictional District". No real institution,
    officer or jurisdiction is represented. Safe to re-run.
    """

    problems = validate_password_policy(password, email="officer@example.test")
    if problems:
        raise ValueError("Demo officer password rejected: " + " ".join(problems))

    institution, _ = _get_or_create(
        db,
        Institution,
        {
            "name": "Synthetic Institute of Fictional Studies 001",
            "institution_type": InstitutionType.COLLEGE.value,
            "management_type": ManagementType.GOVERNMENT.value,
            "state_code": "IN-AP",
            "district": "Fictional District",
            "address": "1 Fictional Campus Road, Fictional District (synthetic)",
            "status": InstitutionStatus.ACTIVE.value,
            "notes": "Synthetic demo institution; not a real institution.",
        },
        code_type=InstitutionCodeType.SYNTHETIC.value,
        code="SYN-INST-0001",
    )

    scheme = db.scalars(select(Scheme).where(Scheme.code == "MOTA_NFST_ST")).one()

    specs = (
        (
            "institution.officer@example.test",
            "Synthetic Institution Nodal Officer",
            RoleCode.INSTITUTION_OFFICER,
            ScopeType.INSTITUTION,
        ),
        (
            "district.officer@example.test",
            "Synthetic District Nodal Officer",
            RoleCode.DISTRICT_OFFICER,
            ScopeType.DISTRICT,
        ),
        (
            "state.officer@example.test",
            "Synthetic State Nodal Officer",
            RoleCode.STATE_OFFICER,
            ScopeType.STATE,
        ),
        (
            "ministry.officer@example.test",
            "Synthetic Ministry Scheme Officer",
            RoleCode.CENTRAL_OFFICER,
            ScopeType.MINISTRY,
        ),
        (
            "committee.member@example.test",
            "Synthetic Selection Committee Member",
            RoleCode.SELECTION_COMMITTEE,
            ScopeType.COMMITTEE,
        ),
    )
    created_or_existing: list[User] = []
    for email, full_name, role_code, scope_type in specs:
        user = _user_by_email(db, email)
        if user is None:
            user = User(
                email=email,
                password_hash=hash_password(password),
                full_name=full_name,
                status=UserStatus.ACTIVE.value,
            )
            user.roles.append(_role(db, role_code))
            db.add(user)
            db.flush()
            db.add(
                OfficerProfile(
                    user_id=user.id,
                    designation=ROLE_NAMES[role_code],
                    official_ref=f"SYN-OFF-{user.id.hex[:6].upper()}",
                    phone=None,
                )
            )
        created_or_existing.append(user)

        assignment = db.scalars(
            select(OfficerAssignment).where(
                OfficerAssignment.user_id == user.id,
                OfficerAssignment.role_code == role_code.value,
                OfficerAssignment.scope_type == scope_type.value,
                OfficerAssignment.scheme_id == scheme.id,
            )
        ).first()
        if assignment is None:
            assignment_kwargs: dict[str, object] = {
                "user_id": user.id,
                "role_code": role_code.value,
                "scheme_id": scheme.id,
                "scope_type": scope_type.value,
                "appointment_reference": "SYNTHETIC-DEMO-ASSIGNMENT (not a real appointment)",
                "valid_from": date(2025, 1, 1),
                "status": AssignmentStatus.ACTIVE.value,
                "notes": "Synthetic demo assignment for NFST in Fictional District, IN-AP.",
                "created_by": None,
            }
            if scope_type == ScopeType.INSTITUTION:
                assignment_kwargs["institution_id"] = institution.id
            elif scope_type == ScopeType.DISTRICT:
                assignment_kwargs["state_code"] = "IN-AP"
                assignment_kwargs["district"] = "Fictional District"
            elif scope_type == ScopeType.STATE:
                assignment_kwargs["state_code"] = "IN-AP"
            db.add(OfficerAssignment(**assignment_kwargs))
    db.flush()
    return created_or_existing


# (code, name, kind, management, {scheme code: recognition status})
DEMO_INSTITUTIONS = (
    (
        "SYN-SCH-0001",
        "Synthetic Government High School 001",
        InstitutionType.SCHOOL,
        ManagementType.GOVERNMENT,
        {"MOTA_PRE_MATRIC_ST": "government_school"},
    ),
    (
        "SYN-SCH-0002",
        "Synthetic Recognised School 002 (still to be verified)",
        InstitutionType.SCHOOL,
        ManagementType.PRIVATE,
        {"MOTA_PRE_MATRIC_ST": None},
    ),
    (
        "SYN-COL-0001",
        "Synthetic Government Degree College 001",
        InstitutionType.COLLEGE,
        ManagementType.GOVERNMENT,
        {"MOTA_POST_MATRIC_ST": "government_funded"},
    ),
    (
        "SYN-COL-0002",
        "Synthetic Private Engineering College 002",
        InstitutionType.COLLEGE,
        ManagementType.PRIVATE,
        {"MOTA_POST_MATRIC_ST": None},
    ),
    (
        "SYN-UNI-0001",
        "Synthetic State University 001",
        InstitutionType.UNIVERSITY,
        ManagementType.GOVERNMENT,
        {"MOTA_POST_MATRIC_ST": "ugc_2f", "MOTA_NFST_ST": "ugc_2f"},
    ),
)


def ensure_demo_institutions(db: Session) -> int:
    """Fictional institutions a student can choose, for each year with an active version.

    A recognition of ``None`` stays pending, so officers have to check it. Re-runnable.
    """

    years: dict[str, list[tuple[Scheme, str]]] = {}
    for scheme, year in db.execute(
        select(Scheme, SchemeVersion.academic_year)
        .join(SchemeVersion, SchemeVersion.scheme_id == Scheme.id)
        .where(SchemeVersion.status == VersionStatus.ACTIVE.value)
    ).all():
        years.setdefault(scheme.code, []).append((scheme, year))

    for code, name, kind, management, schemes in DEMO_INSTITUTIONS:
        institution, _ = _get_or_create(
            db,
            Institution,
            {
                "name": name,
                "institution_type": kind.value,
                "management_type": management.value,
                "state_code": "IN-AP",
                "district": "Fictional District",
                "status": InstitutionStatus.ACTIVE.value,
                "notes": "Synthetic demo institution; not a real institution.",
            },
            code_type=InstitutionCodeType.SYNTHETIC.value,
            code=code,
        )
        db.flush()
        for scheme_code, recognition in schemes.items():
            for scheme, year in years.get(scheme_code, []):
                verified = recognition is not None
                _get_or_create(
                    db,
                    InstitutionSchemeEligibility,
                    {
                        "eligibility_status": (
                            SchemeEligibilityStatus.VERIFIED_ELIGIBLE.value
                            if verified
                            else SchemeEligibilityStatus.PENDING_VERIFICATION.value
                        ),
                        "recognition_status": recognition,
                        "recognition_reference": "SYNTHETIC-DEMO (not a real recognition)",
                        "notes": "Synthetic demo record.",
                    },
                    institution_id=institution.id,
                    scheme_id=scheme.id,
                    academic_year=year,
                )
    db.flush()
    return len(DEMO_INSTITUTIONS)


def ensure_demo_student(db: Session, *, email: str, password: str) -> User:
    """Create a fictional demo student account in the fictional district (re-runnable)."""

    normalized = email.strip().lower()
    existing = _user_by_email(db, normalized)
    if existing is not None:
        return existing
    problems = validate_password_policy(password, email=normalized)
    if problems:
        raise ValueError("Demo student password rejected: " + " ".join(problems))
    user = User(
        email=normalized,
        password_hash=hash_password(password),
        full_name="Fictional Demo Student",
        status=UserStatus.ACTIVE.value,
    )
    user.roles.append(_role(db, RoleCode.STUDENT))
    db.add(user)
    db.flush()
    db.add(
        StudentProfile(
            user_id=user.id,
            student_code=f"SIM-STU-{uuid.uuid4().hex[:8].upper()}",
            domicile_state_code="IN-AP",
            domicile_district="Fictional District",
        )
    )
    db.flush()
    return user
