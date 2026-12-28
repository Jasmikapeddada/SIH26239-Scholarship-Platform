"""Integration configuration and system settings (prototype: manual/mock only)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtColumn, json_type, utcnow


class IntegrationConfig(Base):
    __tablename__ = "integration_configs"
    __table_args__ = (
        CheckConstraint("mode IN ('manual', 'mock')", name="mode_manual_or_mock_only"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    provider_key: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    mode: Mapped[str] = mapped_column(
        String(16), nullable=False, default="manual", server_default="manual"
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    settings: Mapped[dict] = mapped_column(
        json_type(), nullable=False, default=dict, server_default="{}"
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT")
    )
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now()
    )


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[dict | list | str | int | float | bool | None] = mapped_column(
        json_type(), nullable=False
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT")
    )
    updated_at: Mapped[datetime] = mapped_column(
        CreatedAtColumn, nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now()
    )


__all__ = ["IntegrationConfig", "SystemSetting", "Text"]
