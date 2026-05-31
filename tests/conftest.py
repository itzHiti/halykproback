from __future__ import annotations

import os
import tempfile
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: object) -> Generator[TestClient, None, None]:
    db_file = tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False)
    db_file.close()
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file.name}"
    os.environ["UPLOADS_DIR"] = tempfile.mkdtemp(prefix="halyk-uploads-")
    os.environ["ADMIN_USER_IDS"] = "admin-1"
    os.environ.pop("OPENAI_API_KEY", None)  # tests must run without network

    from app.core.database import reset_engine
    from app.main import create_app

    reset_engine()
    app = create_app()

    with TestClient(app) as test_client:
        yield test_client

    reset_engine()
    os.unlink(db_file.name)


# Credentials of accounts created by the seeder (cannot be re-registered).
SEED_CREDENTIALS = {
    "admin@halyk.kz": "pass123123",
    **{f"exp-{i}": "expert123" for i in range(1, 7)},
}
_TEST_PASSWORD = "test-pass"


def auth_headers(client: TestClient, user_id: str) -> dict[str, str]:
    """Register (or log in, if seeded) and return a Bearer auth header.

    Goes through the real full-registration flow: fresh users are registered and
    use the token returned by registration; seeded accounts (admin / exp-*) log in
    with their documented seed password."""
    registration = client.post(
        "/api/v1/auth/register", json={"username": user_id, "password": _TEST_PASSWORD}
    )
    if registration.status_code == 201:
        token = registration.json()["access_token"]
    else:
        assert registration.status_code == 409, registration.text
        password = SEED_CREDENTIALS.get(user_id, _TEST_PASSWORD)
        login = client.post(
            "/api/v1/auth/token", data={"username": user_id, "password": password}
        )
        assert login.status_code == 200, login.text
        token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_pending_deal(client: TestClient, *, client_user: str = "client-demo") -> dict:
    headers = auth_headers(client, client_user)
    response = client.post(
        "/api/v1/deals",
        headers=headers,
        json={"description": "Нужна проверка договора поставки", "client_name": "Клиент"},
    )
    assert response.status_code == 201, response.text
    return response.json()
