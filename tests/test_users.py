from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import auth_headers, create_pending_deal


def test_new_user_defaults_to_client(client: TestClient) -> None:
    headers = auth_headers(client, "client-demo")
    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    body = me.json()
    assert body["id"] == "client-demo"
    assert body["role"] == "client"
    assert body["is_expert"] is False
    assert body["is_verified_expert"] is False


def test_become_expert_is_unverified_and_cannot_claim(client: TestClient) -> None:
    deal_id = create_pending_deal(client)["id"]
    newbie = auth_headers(client, "newbie")

    application = client.post(
        "/api/v1/users/me/become-expert",
        headers=newbie,
        json={"name": "Новый Эксперт", "category": "lawyer"},
    )
    assert application.status_code == 201
    assert application.json()["is_verified"] is False

    me = client.get("/api/v1/users/me", headers=newbie).json()
    assert me["is_expert"] is True
    assert me["is_verified_expert"] is False
    assert me["role"] == "client"  # not promoted until verified

    # unverified expert cannot accept deals
    blocked = client.post(
        f"/api/v1/deals/{deal_id}/claim", headers=newbie, json={"expert_name": "Новый Эксперт"}
    )
    assert blocked.status_code == 403


def test_admin_verifies_then_expert_can_claim(client: TestClient) -> None:
    deal_id = create_pending_deal(client)["id"]
    newbie = auth_headers(client, "newbie")
    admin = auth_headers(client, "admin-1")

    expert_id = client.post(
        "/api/v1/users/me/become-expert",
        headers=newbie,
        json={"name": "Новый Эксперт", "category": "lawyer", "hourly_rate": 20000},
    ).json()["id"]

    verified = client.post(f"/api/v1/admin/experts/{expert_id}/approve", headers=admin)
    assert verified.status_code == 200
    assert verified.json()["is_verified"] is True

    # role promoted, and the expert now shows up in the public catalog
    me = client.get("/api/v1/users/me", headers=newbie).json()
    assert me["role"] == "expert"
    assert me["is_verified_expert"] is True
    assert client.get(f"/api/v1/experts/{expert_id}").status_code == 200

    claimed = client.post(
        f"/api/v1/deals/{deal_id}/claim", headers=newbie, json={"expert_name": "Новый Эксперт"}
    )
    assert claimed.status_code == 200
    assert claimed.json()["status"] == "claimed"


def test_non_admin_cannot_verify(client: TestClient) -> None:
    newbie = auth_headers(client, "newbie")
    expert_id = client.post(
        "/api/v1/users/me/become-expert",
        headers=newbie,
        json={"name": "Тестовый Эксперт", "category": "tax"},
    ).json()["id"]

    forbidden = client.post(f"/api/v1/admin/experts/{expert_id}/approve", headers=newbie)
    assert forbidden.status_code == 403


def test_become_expert_twice_conflicts(client: TestClient) -> None:
    newbie = auth_headers(client, "newbie")
    payload = {"name": "Тестовый Эксперт", "category": "tax"}
    first = client.post("/api/v1/users/me/become-expert", headers=newbie, json=payload)
    assert first.status_code == 201
    second = client.post("/api/v1/users/me/become-expert", headers=newbie, json=payload)
    assert second.status_code == 409


def test_become_expert_unknown_category_404(client: TestClient) -> None:
    newbie = auth_headers(client, "newbie")
    response = client.post(
        "/api/v1/users/me/become-expert",
        headers=newbie,
        json={"name": "Тестовый Эксперт", "category": "nope"},
    )
    assert response.status_code == 404
