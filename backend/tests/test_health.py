from pathlib import Path

from app.core.config import Settings


def test_liveness_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == "0.1.0"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Request-ID"]


def test_readiness_ok(client, tmp_path):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"] == {"database": "ok", "storage": "ok"}
    assert (tmp_path / "storage").is_dir()


def test_readiness_echoes_valid_request_id(client):
    response = client.get("/api/v1/health", headers={"X-Request-ID": "test-request-12345"})
    assert response.headers["X-Request-ID"] == "test-request-12345"


def test_request_id_rejects_unsafe_value(client):
    response = client.get("/health", headers={"X-Request-ID": "<script>alert(1)</script>"})
    assert response.headers["X-Request-ID"] != "<script>alert(1)</script>"
    assert len(response.headers["X-Request-ID"]) >= 8


def test_readiness_degraded_when_storage_not_writable(tmp_path):
    from fastapi.testclient import TestClient

    from app.main import create_app

    blocked = tmp_path / "not_a_dir"
    blocked.write_text("file", encoding="utf-8")
    bad_settings = Settings(
        env="test",
        database_url="sqlite+pysqlite:///:memory:",
        storage_root=str(blocked / "storage"),
    )
    with TestClient(create_app(bad_settings)) as test_client:
        response = test_client.get("/api/v1/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"]["storage"] == "error"
    assert body["checks"]["database"] == "ok"


def test_openapi_available_in_test(settings, tmp_path):
    from fastapi.testclient import TestClient

    from app.main import create_app

    test_settings = settings.model_copy(update={"storage_root": str(Path(tmp_path) / "s2")})
    with TestClient(create_app(test_settings)) as test_client:
        response = test_client.get("/openapi.json")
    assert response.status_code == 200
    assert "/health" in response.json()["paths"]
    assert "/api/v1/health" in response.json()["paths"]
