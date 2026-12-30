"""Document file storage. Files are private: only authorised API endpoints read them."""

from __future__ import annotations

import os
import re
import uuid
from pathlib import Path
from typing import Protocol

from app.db.base import utcnow

_KEY = re.compile(r"\d{4}/\d{2}/[0-9a-f]{32}\.(pdf|jpg|png)")


class StorageService(Protocol):
    def save(self, data: bytes, extension: str) -> str: ...

    def read(self, key: str) -> bytes: ...

    def delete(self, key: str) -> None: ...


class LocalFileStorage:
    """Keeps files under one folder. Names are generated here, never taken from the user."""

    def __init__(self, root: str | Path) -> None:
        self._root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        if not _KEY.fullmatch(key):
            raise ValueError("Invalid storage key.")
        path = (self._root / key).resolve()
        if not path.is_relative_to(self._root):
            raise ValueError("Invalid storage key.")
        return path

    def save(self, data: bytes, extension: str) -> str:
        key = f"{utcnow():%Y/%m}/{uuid.uuid4().hex}.{extension}"
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part")
        try:
            with open(partial, "xb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(partial, 0o600)
            os.replace(partial, path)
        except BaseException:
            partial.unlink(missing_ok=True)
            raise
        return key

    def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)
