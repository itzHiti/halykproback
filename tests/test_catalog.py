from __future__ import annotations

from fastapi.testclient import TestClient


def test_categories_have_frontend_shape(client: TestClient) -> None:
    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    categories = response.json()
    ids = {c["id"] for c in categories}
    assert {"accountant", "tax", "lawyer", "advocate"} <= ids
    sample = categories[0]
    # camelCase key required by the frontend (FRONTEND.md §7)
    assert "borderColor" in sample
    assert "border_color" not in sample


def test_problems_by_category(client: TestClient) -> None:
    response = client.get("/api/v1/categories/tax/problems")
    assert response.status_code == 200
    problems = response.json()
    assert problems
    assert all(p["category"] == "tax" for p in problems)


def test_unknown_category_problems_404(client: TestClient) -> None:
    response = client.get("/api/v1/categories/missing/problems")
    assert response.status_code == 404


def test_experts_list_and_detail(client: TestClient) -> None:
    listing = client.get("/api/v1/experts", params={"category": "lawyer"})
    assert listing.status_code == 200
    experts = listing.json()
    assert experts
    assert all(e["category"] == "lawyer" for e in experts)
    assert "categoryLabel" in experts[0]

    detail = client.get(f"/api/v1/experts/{experts[0]['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == experts[0]["id"]


def test_unknown_expert_404(client: TestClient) -> None:
    assert client.get("/api/v1/experts/nope").status_code == 404
