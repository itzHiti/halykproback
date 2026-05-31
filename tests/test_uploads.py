from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import auth_headers, create_pending_deal


def test_upload_file(client: TestClient) -> None:
    headers = auth_headers(client, "client-demo")
    deal = create_pending_deal(client)
    response = client.post(
        "/api/v1/uploads",
        headers=headers,
        files={"file": ("report.txt", b"hello world", "text/plain")},
        data={"deal_id": deal["id"]},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "report.txt"
    assert body["size"] == 11
    assert body["deal_id"] == deal["id"]
    assert body["url"].startswith("/files/")

    # the file is served back as static content
    served = client.get(body["url"])
    assert served.status_code == 200
    assert served.content == b"hello world"


def test_upload_requires_auth(client: TestClient) -> None:
    response = client.post(
        "/api/v1/uploads", files={"file": ("a.txt", b"x", "text/plain")}
    )
    assert response.status_code == 401
