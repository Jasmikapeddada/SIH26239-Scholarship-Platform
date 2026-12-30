"""Import all ORM models so SQLAlchemy metadata is complete.

Models are added per roadmap phase. Phase 3 covers identity/access, profiles, institution
registry, assignments, the scheme catalogue identity and integration/settings tables.
"""

from app.db.base import Base
from app.models.application import (
    Application,
    ApplicationCounter,
    ApplicationRevision,
    CorrectionItem,
    CorrectionRequest,
    Notification,
    RuleEvaluation,
    StatusHistory,
)
from app.models.audit import AuditLog, State
from app.models.auth import (
    PasswordResetToken,
    Permission,
    RefreshToken,
    Role,
    User,
    role_permissions,
    user_roles,
)
from app.models.document import Document
from app.models.institution import (
    Institution,
    InstitutionSchemeEligibility,
    OfficerAssignment,
    Program,
    StateEmpanelment,
)
from app.models.integration import IntegrationConfig, SystemSetting
from app.models.profile import OfficerProfile, StudentProfile
from app.models.scheme import Scheme
from app.models.scheme_config import (
    BenefitComponent,
    DocumentRequirement,
    FormField,
    SchemeRule,
    SchemeVersion,
    WorkflowDefinition,
    WorkflowStage,
    WorkflowTransition,
)

__all__ = [
    "Application",
    "ApplicationCounter",
    "ApplicationRevision",
    "CorrectionItem",
    "CorrectionRequest",
    "Document",
    "Notification",
    "RuleEvaluation",
    "StatusHistory",
    "BenefitComponent",
    "DocumentRequirement",
    "FormField",
    "SchemeRule",
    "SchemeVersion",
    "WorkflowDefinition",
    "WorkflowStage",
    "WorkflowTransition",
    "AuditLog",
    "Base",
    "Institution",
    "InstitutionSchemeEligibility",
    "IntegrationConfig",
    "OfficerAssignment",
    "OfficerProfile",
    "PasswordResetToken",
    "Permission",
    "Program",
    "RefreshToken",
    "Role",
    "Scheme",
    "State",
    "StateEmpanelment",
    "StudentProfile",
    "SystemSetting",
    "User",
    "role_permissions",
    "user_roles",
]
