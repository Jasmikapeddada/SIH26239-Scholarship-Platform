from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.errors import AppError
from app.main import create_app


def test_not_found_returns_error_envelope(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    error = body["error"]
    assert error["code"] == "NOT_FOUND"
    assert error["message"]
    assert error["details"] == []
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_method_not_allowed_returns_error_envelope(client):
    response = client.delete("/health")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_app_error_envelope():
    app = create_app()

    @app.get("/_test_app_error")
    def _raise() -> None:
        raise AppError(
            "INVALID_STATE",
            "Application cannot be submitted from its current status.",
            status_code=409,
            details=[{"field": "status", "issue": "DRAFT required"}],
        )

    with TestClient(app, raise_server_exceptions=False) as test_client:
        response = test_client.get("/_test_app_error")
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "INVALID_STATE"
    assert error["details"] == [{"field": "status", "issue": "DRAFT required"}]
    assert error["request_id"]


def test_validation_error_envelope():
    app = FastAPI()

    @app.get("/items")
    def items(limit: int) -> dict[str, int]:
        return {"limit": limit}

    from app.core.errors import register_exception_handlers

    register_exception_handlers(app)
    with TestClient(app) as test_client:
        response = test_client.get("/items?limit=abc")
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"][0]["field"] == "query.limit"


def test_internal_error_does_not_leak_details(settings):
    app = create_app(settings)

    @app.get("/_test_crash")
    def _crash() -> None:
        raise RuntimeError("secret database password in message")

    with TestClient(app, raise_server_exceptions=False) as test_client:
        response = test_client.get("/_test_crash")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret" not in response.text


def test_cors_headers_for_allowed_origin(client):
    response = client.get("/health", headers={"Origin": "http://testserver"})
    assert response.headers.get("access-control-allow-origin") == "http://testserver"
