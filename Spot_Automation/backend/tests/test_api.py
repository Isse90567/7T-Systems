import pytest
from fastapi.testclient import TestClient

from app.core.config import parse_cors_origins
from app.main import app, settings

client = TestClient(app)


def test_health_uses_success_envelope() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["data"]["status"] == "OK"


def test_protected_endpoint_uses_error_envelope() -> None:
    response = client.get("/api/v2/trading/dashboard")
    assert response.status_code == 401
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "UNAUTHENTICATED"


def test_metrics_accepts_bearer_authorization(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "metrics_token", "test-token")

    response = client.get("/metrics", headers={"Authorization": "Bearer test-token"})

    assert response.status_code == 200


def test_metrics_rejects_invalid_bearer_authorization(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "metrics_token", "test-token")

    response = client.get("/metrics", headers={"Authorization": "Bearer wrong-token"})

    assert response.status_code == 401


def test_parse_cors_origins_trims_and_ignores_empty_entries() -> None:
    assert parse_cors_origins(" https://7t.example/ , ,http://localhost:3000") == [
        "https://7t.example",
        "http://localhost:3000",
    ]
