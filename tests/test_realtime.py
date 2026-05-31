from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import auth_headers, create_pending_deal


def test_deal_channel_receives_updates(client: TestClient) -> None:
    client_h = auth_headers(client, "client-demo")
    expert_h = auth_headers(client, "exp-4")
    deal = create_pending_deal(client)

    with client.websocket_connect(f"/api/v1/ws/deals/{deal['room_code']}") as ws:
        client.post(
            f"/api/v1/deals/{deal['id']}/claim",
            headers=expert_h,
            json={"expert_name": "Айдана"},
        )
        event = ws.receive_json()
        assert event["type"] == "deal.updated"
        assert event["data"]["status"] == "claimed"

        # drive the deal to active so chat opens, then expect a message event
        client.post(
            f"/api/v1/deals/{deal['id']}/offer",
            headers=expert_h,
            json={"expert_name": "Айдана", "offer_price": 20000, "offer_deadline": "1 день"},
        )
        assert ws.receive_json()["type"] == "deal.updated"  # offered
        client.post(f"/api/v1/deals/{deal['id']}/accept", headers=client_h)
        assert ws.receive_json()["type"] == "deal.updated"  # active

        client.post(
            f"/api/v1/deals/{deal['id']}/messages",
            headers=client_h,
            json={"sender_role": "client", "sender_name": "Клиент", "content": "привет"},
        )
        msg_event = ws.receive_json()
        assert msg_event["type"] == "message.created"
        assert msg_event["data"]["content"] == "привет"


def test_expert_channel_receives_created(client: TestClient) -> None:
    with client.websocket_connect("/api/v1/ws/expert/deals") as ws:
        create_pending_deal(client)
        event = ws.receive_json()
        assert event["type"] == "deal.created"
        assert event["data"]["status"] == "pending"
