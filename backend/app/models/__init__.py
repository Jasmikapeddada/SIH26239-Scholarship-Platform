"""Import all ORM models so SQLAlchemy metadata is complete.

Models are added per roadmap phase. Phase 3 covers identity/access, profiles, institution
registry, assignments, the scheme catalogue identity and integration/settings tables.
"""

from app.db.base import Base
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

__all__ = [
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
