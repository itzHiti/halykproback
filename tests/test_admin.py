from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import auth_headers

ADMIN_EMAIL = "admin@halyk.kz"
ADMIN_PASSWORD = "pass123123"


def admin_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/token", data={"username": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_seed_admin_login_requires_correct_password(client: TestClient) -> None:
    ok = client.post(
        "/api/v1/auth/token", data={"username": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    assert ok.status_code == 200

    bad = client.post(
        "/api/v1/auth/token", data={"username": ADMIN_EMAIL, "password": "wrong"}
    )
    assert bad.status_code == 401


def test_admin_has_admin_role(client: TestClient) -> None:
    me = client.get("/api/v1/users/me", headers=admin_headers(client)).json()
    assert me["role"] == "admin"


def test_login_requires_registration(client: TestClient) -> None:
    # full registration: an unknown user cannot get a token
    unknown = client.post(
        "/api/v1/auth/token", data={"username": "ghost", "password": "whatever"}
    )
    assert unknown.status_code == 401

    # after registering, the stored password is required (wrong one is rejected)
    registered = client.post(
        "/api/v1/auth/register", json={"username": "real-user", "password": "s3cret"}
    )
    assert registered.status_code == 201
    assert "access_token" in registered.json()

    bad = client.post(
        "/api/v1/auth/token", data={"username": "real-user", "password": "nope"}
    )
    assert bad.status_code == 401

    good = client.post(
        "/api/v1/auth/token", data={"username": "real-user", "password": "s3cret"}
    )
    assert good.status_code == 200


def test_register_conflict(client: TestClient) -> None:
    first = client.post(
        "/api/v1/auth/register", json={"username": "dup", "password": "s3cret"}
    )
    assert first.status_code == 201
    second = client.post(
        "/api/v1/auth/register", json={"username": "dup", "password": "other-pass"}
    )
    assert second.status_code == 409


def test_admin_reviews_documents_then_approves(client: TestClient) -> None:
    admin = admin_headers(client)
    applicant = auth_headers(client, "applicant-1")

    # applicant uploads a document, then applies with it attached
    upload = client.post(
        "/api/v1/uploads",
        headers=applicant,
        files={"file": ("diploma.pdf", b"%PDF-1.4 fake", "application/pdf")},
    ).json()

    expert_id = client.post(
        "/api/v1/users/me/become-expert",
        headers=applicant,
        json={
            "name": "Заявитель Один",
            "category": "tax",
            "documents": [upload["url"]],
        },
    ).json()["id"]

    # admin sees the pending application with its documents
    pending = client.get("/api/v1/admin/expert-applications", headers=admin).json()
    app = next(a for a in pending if a["id"] == expert_id)
    assert app["verification_status"] == "pending"
    assert app["documents"] == [upload["url"]]

    # approve
    approved = client.post(f"/api/v1/admin/experts/{expert_id}/approve", headers=admin)
    assert approved.status_code == 200
    assert approved.json()["verification_status"] == "approved"

    me = client.get("/api/v1/users/me", headers=applicant).json()
    assert me["is_verified_expert"] is True
    assert me["expert_status"] == "approved"


def test_admin_can_reject_with_reason(client: TestClient) -> None:
    admin = admin_headers(client)
    applicant = auth_headers(client, "applicant-2")

    expert_id = client.post(
        "/api/v1/users/me/become-expert",
        headers=applicant,
        json={"name": "Заявитель Два", "category": "lawyer"},
    ).json()["id"]

    rejected = client.post(
        f"/api/v1/admin/experts/{expert_id}/reject",
        headers=admin,
        json={"reason": "Документы нечитаемы"},
    )
    assert rejected.status_code == 200
    assert rejected.json()["verification_status"] == "rejected"
    assert rejected.json()["verification_note"] == "Документы нечитаемы"

    me = client.get("/api/v1/users/me", headers=applicant).json()
    assert me["is_verified_expert"] is False
    assert me["expert_status"] == "rejected"

    # rejected expert still cannot claim deals
    deal = client.post(
        "/api/v1/deals", headers=auth_headers(client, "client-x"), json={"description": "task"}
    ).json()
    blocked = client.post(
        f"/api/v1/deals/{deal['id']}/claim",
        headers=applicant,
        json={"expert_name": "Заявитель Два"},
    )
    assert blocked.status_code == 403


def test_applications_filter_lists_only_pending_by_default(client: TestClient) -> None:
    admin = admin_headers(client)
    # seeded experts are approved -> not in the default (pending) list
    pending = client.get("/api/v1/admin/expert-applications", headers=admin).json()
    assert all(a["verification_status"] == "pending" for a in pending)

    approved = client.get(
        "/api/v1/admin/expert-applications", headers=admin, params={"status": "approved"}
    ).json()
    assert len(approved) >= 6  # the six seeded experts
