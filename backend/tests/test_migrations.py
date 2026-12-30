"""Migration smoke tests.

The real deployment migration is exercised against PostgreSQL in the Phase 3
verification notes; these tests run the same revision on a temporary SQLite file so
that CI (which has no PostgreSQL service in Phase 3) still detects broken revisions.
"""

from __future__ import annotations

from pathlib import Path

from alembic.config import Config
from sqlalchemy import create_engine, inspect

from alembic import command

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _alembic_config(db_url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", db_url)
    return config


def test_upgrade_downgrade_upgrade_round_trip(tmp_path):
    db_path = tmp_path / "migration_test.db"
    url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    config = _alembic_config(url)

    command.upgrade(config, "head")
    engine = create_engine(url)
    tables = set(inspect(engine).get_table_names())
    assert {
        "users",
        "roles",
        "permissions",
        "role_permissions",
        "user_roles",
        "refresh_tokens",
        "password_reset_tokens",
        "student_profiles",
        "officer_profiles",
        "states",
        "institutions",
        "institution_scheme_eligibility",
        "programs",
        "state_empanelments",
        "officer_assignments",
        "schemes",
        "integration_configs",
        "system_settings",
        "audit_logs",
        "scheme_versions",
        "scheme_rules",
        "form_fields",
        "documents",
        "document_requirements",
        "benefit_components",
        "workflow_definitions",
        "workflow_stages",
        "workflow_transitions",
        "applications",
        "application_revisions",
        "status_history",
        "rule_evaluations",
        "correction_requests",
        "correction_items",
        "notifications",
    } <= tables
    assert "alembic_version" in tables
    engine.dispose()

    command.downgrade(config, "base")
    engine = create_engine(url)
    remaining = set(inspect(engine).get_table_names()) - {"alembic_version"}
    assert remaining == set()
    engine.dispose()

    command.upgrade(config, "head")
    engine = create_engine(url)
    assert "users" in set(inspect(engine).get_table_names())
    engine.dispose()
