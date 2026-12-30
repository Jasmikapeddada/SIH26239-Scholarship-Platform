"""FastAPI application factory."""

import logging
import re
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.health import liveness_router
from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.errors import error_payload, register_exception_handlers
from app.core.logging import configure_logging, request_id_var
from app.db.session import build_session_factory

logger = logging.getLogger("app.request")

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{8,64}$")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def _refuse_body(request: Request, limit: int) -> JSONResponse | None:
    if "transfer-encoding" in request.headers:
        return JSONResponse(
            status_code=411, content=error_payload("LENGTH_REQUIRED", "The request must state its size.")
        )
    length = request.headers.get("content-length", "0")
    if length.isdigit() and int(length) <= limit:
        return None
    return JSONResponse(status_code=413, content=error_payload("FILE_TOO_LARGE", "The file is too large."))


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    if settings.env != "test":
        configure_logging()

    docs_enabled = settings.docs_enabled and not settings.is_production
    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    app.state.settings = settings
    app.state.session_factory = build_session_factory(settings.database_url)

    # Applies before a body is read, so an oversized upload is refused without being stored.
    body_limit = (settings.max_upload_mb + 1) * 1024 * 1024

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        incoming = request.headers.get("X-Request-ID", "")
        request_id = incoming if REQUEST_ID_PATTERN.match(incoming) else uuid.uuid4().hex
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        status_code = 500
        try:
            response = _refuse_body(request, body_limit) or await call_next(request)
            status_code = response.status_code
        except Exception as exc:
            # Starlette exception handlers normally catch errors before this point;
            # this is the final safety net.
            logger.exception("Unhandled error in request", exc_info=exc)
            response = JSONResponse(
                status_code=500,
                content=error_payload("INTERNAL_ERROR", "An unexpected error occurred."),
            )
            status_code = 500
        finally:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            logger.info(
                "request",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": status_code,
                    "duration_ms": duration_ms,
                },
            )
            request_id_var.reset(token)

        for header, value in SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        response.headers["X-Request-ID"] = request_id
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Requested-With"],
        expose_headers=["X-Request-ID"],
    )

    register_exception_handlers(app)
    app.include_router(liveness_router)
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
