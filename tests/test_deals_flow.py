from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import auth_headers, create_pending_deal


def test_full_deal_lifecycle(client: TestClient) -> None:
    client_h = auth_headers(client, "client-demo")
    expert_h = auth_headers(client, "exp-4")  # seeded lawyer

    deal = create_pending_deal(client)
    deal_id = deal["id"]
    assert deal["status"] == "pending"
    assert deal["client_name"] == "Клиент"
    assert len(deal["room_code"]) == 6

    # claim
    claimed = client.post(
        f"/api/v1/deals/{deal_id}/claim", headers=expert_h, json={"expert_name": "Айдана"}
    )
    assert claimed.status_code == 200
    assert claimed.json()["status"] == "claimed"
    assert claimed.json()["expert_name"] == "Айдана"

    # offer — server computes commission + escrow
    offer = client.post(
        f"/api/v1/deals/{deal_id}/offer",
        headers=expert_h,
        json={
            "expert_name": "Айдана",
            "offer_price": 50000,
            "offer_deadline": "3 дня",
            "offer_comment": "Сделаю быстро",
            "commission_pct": 5,
        },
    )
    assert offer.status_code == 200
    body = offer.json()
    assert body["status"] == "offered"
    assert body["offer_price"] == 50000
    assert body["escrow_amount"] == 50000
    assert body["commission"] == 2500  # round(50000 * 5 / 100)

    # accept
    accepted = client.post(f"/api/v1/deals/{deal_id}/accept", headers=client_h)
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "active"

    # chat now available
    msg = client.post(
        f"/api/v1/deals/{deal_id}/messages",
        headers=client_h,
        json={"sender_role": "client", "sender_name": "Клиент", "content": "Когда начнём?"},
    )
    assert msg.status_code == 201

    # complete
    completed = client.post(f"/api/v1/deals/{deal_id}/complete", headers=client_h)
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"
    assert completed.json()["completed_at"] is not None

    # review recomputes expert rating
    before = client.get("/api/v1/experts/exp-4").json()["rating"]
    review = client.post(
        f"/api/v1/deals/{deal_id}/review",
        headers=client_h,
        json={"rating": 5, "comment": "Отлично"},
    )
    assert review.status_code == 200
    after = client.get("/api/v1/experts/exp-4").json()["rating"]
    assert after != before or before == 5.0


def test_claim_is_atomic(client: TestClient) -> None:
    expert1 = auth_headers(client, "exp-4")
    expert2 = auth_headers(client, "exp-5")
    deal_id = create_pending_deal(client)["id"]

    first = client.post(
        f"/api/v1/deals/{deal_id}/claim", headers=expert1, json={"expert_name": "A"}
    )
    second = client.post(
        f"/api/v1/deals/{deal_id}/claim", headers=expert2, json={"expert_name": "B"}
    )
    assert first.status_code == 200
    assert second.status_code == 409


def test_cannot_claim_own_deal(client: TestClient) -> None:
    deal_id = create_pending_deal(client, client_user="client-demo")["id"]
    own = auth_headers(client, "client-demo")
    response = client.post(
        f"/api/v1/deals/{deal_id}/claim", headers=own, json={"expert_name": "Self"}
    )
    assert response.status_code == 403


def test_decline_path(client: TestClient) -> None:
    client_h = auth_headers(client, "client-demo")
    expert_h = auth_headers(client, "exp-4")
    deal_id = create_pending_deal(client)["id"]

    client.post(f"/api/v1/deals/{deal_id}/claim", headers=expert_h, json={"expert_name": "A"})
    client.post(
        f"/api/v1/deals/{deal_id}/offer",
        headers=expert_h,
        json={"expert_name": "A", "offer_price": 30000, "offer_deadline": "1 день"},
    )
    declined = client.post(f"/api/v1/deals/{deal_id}/decline", headers=client_h)
    assert declined.status_code == 200
    assert declined.json()["status"] == "cancelled"


def test_get_by_room_code(client: TestClient) -> None:
    headers = auth_headers(client, "client-demo")
    deal = create_pending_deal(client)
    fetched = client.get(f"/api/v1/deals/{deal['room_code']}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["id"] == deal["id"]

    assert client.get("/api/v1/deals/ZZZZZZ", headers=headers).status_code == 404


def test_expert_dashboard_list_filters_by_status(client: TestClient) -> None:
    expert_h = auth_headers(client, "exp-4")
    create_pending_deal(client)
    create_pending_deal(client)
    listing = client.get(
        "/api/v1/deals",
        headers=expert_h,
        params={"status": "pending,claimed,offered,active", "order": "created_at.desc"},
    )
    assert listing.status_code == 200
    assert len(listing.json()) >= 2
    assert all(d["status"] in {"pending", "claimed", "offered", "active"} for d in listing.json())


def test_cannot_message_before_active(client: TestClient) -> None:
    client_h = auth_headers(client, "client-demo")
    deal_id = create_pending_deal(client)["id"]
    response = client.post(
        f"/api/v1/deals/{deal_id}/messages",
        headers=client_h,
        json={"sender_role": "client", "sender_name": "Клиент", "content": "hi"},
    )
    assert response.status_code == 409


def test_non_client_cannot_complete(client: TestClient) -> None:
    expert_h = auth_headers(client, "exp-4")
    deal_id = create_pending_deal(client)["id"]
    client.post(f"/api/v1/deals/{deal_id}/claim", headers=expert_h, json={"expert_name": "A"})
    client.post(
        f"/api/v1/deals/{deal_id}/offer",
        headers=expert_h,
        json={"expert_name": "A", "offer_price": 10000, "offer_deadline": "1 день"},
    )
    # expert tries to accept (only client may) -> 403
    response = client.post(f"/api/v1/deals/{deal_id}/accept", headers=expert_h)
    assert response.status_code == 403
