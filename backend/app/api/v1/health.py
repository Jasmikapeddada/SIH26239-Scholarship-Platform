"""Health endpoints.

- ``GET /health`` (mounted at root): liveness only.
- ``GET /api/v1/health``: readiness, checks database and storage writability.
"""

import logging
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.db.session import check_database

logger = logging.getLogger("app.health")

liveness_router = APIRouter(tags=["health"])
readiness_router = APIRouter(tags=["health"])


@liveness_router.get("/health")
def liveness(request: Request) -> dict[str, str]:
    settings = request.app.state.settings
    return {"status": "ok", "service": settings.app_name, "version": settings.version}


def _storage_writable(root: str) -> bool:
    try:
        base = Path(root)
        base.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".health-", dir=base)
        os.close(fd)
        os.unlink(name)
        return True
    except OSError:
        return False


@readiness_router.get("/health")
def readiness(request: Request) -> JSONResponse:
    settings = request.app.state.settings
    db_ok = check_database(settings.database_url)
    storage_ok = _storage_writable(settings.storage_root)
    ok = db_ok and storage_ok
    body = {
        "status": "ok" if ok else "degraded",
        "version": settings.version,
        "checks": {
            "database": "ok" if db_ok else "error",
            "storage": "ok" if storage_ok else "error",
        },
    }
    return JSONResponse(status_code=200 if ok else 503, content=body)
