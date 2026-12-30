"""Seeded RBAC permission codes and the default role -> permission matrix.

Mirrors docs/design/09-security-design.md section 4.1. These are seeded defaults;
authorisation is always enforced server-side from the database rows.
"""

from app.core.enums import RoleCode

STUDENT_PERMISSIONS = (
    "profile:read_own",
    "profile:update_own",
    "application:create_own",
    "application:read_own",
    "application:update_own",
    "application:submit_own",
    "application:resubmit_own",
    "application:withdraw_own",
    "document:upload_own",
    "document:read_own",
    "document:delete_own_draft",
    "payment:read_own",
    "notification:read_own",
)

OFFICER_SCOPED_PERMISSIONS = (
    "application:read_scoped",
    "document:view_scoped",
    "report:read_scoped",
    "application:review_scoped",
    "finding:override_scoped",
    "ai:rerun_scoped",
)

ADMIN_PERMISSIONS = (
    "admin:users",
    "admin:institutions",
    "admin:assignments",
    "admin:schemes",
    "admin:applications",
    "admin:finance_simulate",
    "admin:audit_read",
    "admin:settings",
    "admin:integrations",
    "admin:reports",
)

ALL_PERMISSIONS: dict[str, str] = {
    "profile:read_own": "Read own student profile.",
    "profile:update_own": "Update own student profile.",
    "application:create_own": "Create a draft application for self.",
    "application:read_own": "Read own applications, timeline, report summary and payment summary.",
    "application:update_own": "Edit own draft or correction-required application.",
    "application:submit_own": "Submit own draft application.",
    "application:resubmit_own": "Resubmit own application after corrections.",
    "application:withdraw_own": "Withdraw own application when the workflow permits.",
    "document:upload_own": "Upload documents to own application.",
    "document:read_own": "View/download own documents.",
    "document:delete_own_draft": "Delete a document from own draft application.",
    "payment:read_own": "Read own simulated sanction/payment status.",
    "notification:read_own": "Read own notifications.",
    "application:read_scoped": "Read applications within active officer assignments.",
    "document:view_scoped": "View/download documents of applications within active officer assignments.",
    "report:read_scoped": "Read scoped workload/processing reports.",
    "application:review_scoped": "Perform workflow actions on scoped applications at permitted stages.",
    "finding:override_scoped": "Override (with reason) AI findings on scoped applications.",
    "ai:rerun_scoped": "Request AI re-run for scoped applications when no job is active.",
    "admin:users": "Manage users and officer accounts.",
    "admin:institutions": "Manage institution registry, programs and empanelments.",
    "admin:assignments": "Create and revoke officer assignments.",
    "admin:schemes": "Manage scheme configuration and draft/active versions.",
    "admin:applications": "Monitor applications and recover routing/AI state.",
    "admin:finance_simulate": "Create sanctions and simulate payment outcomes.",
    "admin:audit_read": "Read and export audit logs.",
    "admin:settings": "Update allow-listed system settings.",
    "admin:integrations": "Configure manual/mock integration modes.",
    "admin:reports": "Read platform-wide analytics.",
}

ROLE_PERMISSION_CODES: dict[RoleCode, tuple[str, ...]] = {
    RoleCode.STUDENT: STUDENT_PERMISSIONS,
    RoleCode.INSTITUTION_OFFICER: OFFICER_SCOPED_PERMISSIONS,
    RoleCode.DISTRICT_OFFICER: OFFICER_SCOPED_PERMISSIONS,
    RoleCode.STATE_OFFICER: OFFICER_SCOPED_PERMISSIONS,
    RoleCode.CENTRAL_OFFICER: OFFICER_SCOPED_PERMISSIONS,
    RoleCode.SELECTION_COMMITTEE: tuple(
        code for code in OFFICER_SCOPED_PERMISSIONS if code != "ai:rerun_scoped"
    ),
    RoleCode.ADMIN: ADMIN_PERMISSIONS,
}

ROLE_NAMES: dict[RoleCode, str] = {
    RoleCode.STUDENT: "Student / Applicant",
    RoleCode.INSTITUTION_OFFICER: "Institution Nodal Officer",
    RoleCode.DISTRICT_OFFICER: "District Nodal Officer",
    RoleCode.STATE_OFFICER: "State Nodal Officer",
    RoleCode.CENTRAL_OFFICER: "Ministry / Scheme Officer",
    RoleCode.SELECTION_COMMITTEE: "Selection Committee Member",
    RoleCode.ADMIN: "Platform Administrator",
}

OFFICER_ROLE_CODE_VALUES = frozenset(
    {
        RoleCode.INSTITUTION_OFFICER.value,
        RoleCode.DISTRICT_OFFICER.value,
        RoleCode.STATE_OFFICER.value,
        RoleCode.CENTRAL_OFFICER.value,
        RoleCode.SELECTION_COMMITTEE.value,
    }
)
