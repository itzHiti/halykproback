from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_health_and_openapi(client: TestClient) -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "service": "halyk-pro-backend"}

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert openapi.json()["info"]["title"] == "Halyk Pro API"


def test_protected_endpoint_requires_token(client: TestClient) -> None:
    response = client.post("/api/v1/deals", json={"description": "hello"})
    assert response.status_code == 401


def test_token_roundtrip(client: TestClient) -> None:
    headers = auth_headers(client, "client-demo")
    assert headers["Authorization"].startswith("Bearer ")


def test_empty_username_rejected(client: TestClient) -> None:
    response = client.post("/api/v1/auth/token", data={"username": "  ", "password": "x"})
    assert response.status_code == 422
