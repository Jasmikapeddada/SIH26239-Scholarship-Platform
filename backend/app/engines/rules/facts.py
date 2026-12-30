"""Fact resolution, the ``MISSING`` sentinel and the derived-fact registry (doc 04 §2-§4).

Pure Python: this package must never import FastAPI or SQLAlchemy models.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from typing import Any


class ConfigError(ValueError):
    """Raised when a rule/condition references an unknown field, operator or derived fact."""


class _Missing:
    """Sentinel distinct from ``None``, ``False`` and ``0``."""

    _instance: _Missing | None = None

    def __new__(cls) -> _Missing:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "MISSING"

    def __bool__(self) -> bool:
        return False


MISSING = _Missing()


def is_missing(value: Any) -> bool:
    """True for the sentinel, ``None`` and empty/whitespace-only strings."""

    if value is MISSING or value is None:
        return True
    return isinstance(value, str) and value.strip() == ""


def resolve_path(context: Mapping[str, Any], path: str) -> Any:
    """Resolve a dotted path in a nested mapping. Absent segments return ``MISSING``."""

    current: Any = context
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return MISSING
        current = current[part]
    return current


def parse_iso_date(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError:
            return None
    return None


class FactResolver:
    """Resolves base facts from the evaluation context and ``derived.*`` facts from code."""

    def __init__(self, context: Mapping[str, Any]) -> None:
        self.context = context
        self._derived_cache: dict[str, Any] = {}
        self._resolving: set[str] = set()

    def resolve(self, path: str) -> Any:
        if path.startswith("derived."):
            return self.resolve_derived(path)
        return resolve_path(self.context, path)

    def resolve_derived(self, path: str) -> Any:
        from app.engines.rules.derived import DERIVED_FACTS

        if path not in DERIVED_FACTS:
            raise ConfigError(f"Unknown derived fact '{path}'.")
        if path in self._derived_cache:
            return self._derived_cache[path]
        if path in self._resolving:
            raise ConfigError(f"Circular derived fact reference: '{path}'.")
        self._resolving.add(path)
        try:
            value = DERIVED_FACTS[path](self)
        finally:
            self._resolving.discard(path)
        self._derived_cache[path] = value
        return value
