from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_consult_returns_prebaked_answer_on_first_turn(client: TestClient) -> None:
    headers = auth_headers(client, "client-demo")
    response = client.post(
        "/api/v1/ai/consult",
        headers=headers,
        json={
            "messages": [{"role": "user", "content": "Какую отчётность сдаёт ИП?"}],
            "category": "tax",
            "problemId": "tax-1",  # seeded with ai_can_answer + ai_answer
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "910.00" in body["message"]  # from the pre-baked answer
    assert "AI-консультация" in body["message"]  # disclaimer appended
    assert body["suggest_expert"] is True


def test_consult_deterministic_without_key(client: TestClient) -> None:
    headers = auth_headers(client, "client-demo")
    response = client.post(
        "/api/v1/ai/consult",
        headers=headers,
        json={
            "messages": [{"role": "user", "content": "Меня вызвали в суд по налоговой проверке"}],
            "category": "tax",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["message"]
    # risk keywords ("суд", "проверк", "налогов") -> expert suggested
    assert body["suggest_expert"] is True


def test_consult_requires_auth(client: TestClient) -> None:
    response = client.post(
        "/api/v1/ai/consult",
        json={"messages": [{"role": "user", "content": "hi"}], "category": "tax"},
    )
    assert response.status_code == 401


def test_match_ranks_experts(client: TestClient) -> None:
    headers = auth_headers(client, "client-demo")
    response = client.post(
        "/api/v1/ai/match",
        headers=headers,
        json={
            "category": "tax",
            "problemDescription": "Нужна помощь с налоговой проверкой",
            "allCategories": False,
        },
    )
    assert response.status_code == 200
    ranked = response.json()["ranked"]
    assert ranked
    scores = [item["score"] for item in ranked]
    assert scores == sorted(scores, reverse=True)
    assert all(item["reason"] for item in ranked)


def test_match_all_categories(client: TestClient) -> None:
    headers = auth_headers(client, "client-demo")
    response = client.post(
        "/api/v1/ai/match",
        headers=headers,
        json={
            "category": "tax",
            "problemDescription": "Юридический вопрос",
            "allCategories": True,
        },
    )
    assert response.status_code == 200
    categories = {item["id"] for item in response.json()["ranked"]}
    assert len(categories) >= 4  # experts from multiple categories
