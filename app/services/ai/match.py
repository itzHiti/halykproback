"""AI expert matching service (FRONTEND.md §5.2).

Ranks experts for a problem. Uses the LLM when a key is configured; otherwise (and
on any error) falls back to the deterministic ``score = 90 - i*5`` ranking from the
original Next.js route, weighting the expert's first case in the reason.
"""

from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Expert
from app.schemas.ai import MatchRankedItem, MatchRequest, MatchResponse
from app.services import catalog
from app.services.ai.provider import get_openai_client


def match(db: Session, payload: MatchRequest) -> MatchResponse:
    category = None if payload.allCategories else payload.category
    experts = catalog.list_experts(db, category)
    if not experts:
        return MatchResponse(ranked=[])

    settings = get_settings()
    client = get_openai_client(settings)
    if client is not None:
        try:
            return _openai_match(client, settings.openai_model, payload, experts)
        except Exception:  # noqa: BLE001 — degrade to deterministic ranking
            pass
    return _deterministic_match(experts)


def _reason_for(expert: Expert) -> str:
    if expert.cases:
        first = expert.cases[0]
        case_text = first if isinstance(first, str) else str(first.get("title", first))
        return f"Релевантный опыт: {case_text}"
    if expert.specializations:
        return f"Специализация: {', '.join(expert.specializations[:3])}"
    return f"Рейтинг {expert.rating}, завершено сделок: {expert.completed_deals}"


def _deterministic_match(experts: list[Expert]) -> MatchResponse:
    # experts arrive pre-sorted by rating desc, completed_deals desc.
    ranked = [
        MatchRankedItem(id=expert.id, score=max(90 - index * 5, 10), reason=_reason_for(expert))
        for index, expert in enumerate(experts)
    ]
    return MatchResponse(ranked=ranked)


def _openai_match(
    client: object, model: str, payload: MatchRequest, experts: list[Expert]
) -> MatchResponse:
    catalog_text = "\n".join(
        f"- {e.id}: {e.name}, рейтинг {e.rating}, сделок {e.completed_deals}, "
        f"специализации: {', '.join(e.specializations)}; кейсы: {e.cases}"
        for e in experts
    )
    prompt = (
        "Ты подбираешь экспертов Halyk Pro. Задача клиента: "
        f"{payload.problemDescription}\n\nЭксперты:\n{catalog_text}\n\n"
        "Верни строго JSON: {\"ranked\": [{\"id\": str, \"score\": int (0-100), "
        "\"reason\": str со ссылкой на конкретный кейс}]}. Отсортируй по убыванию score."
    )
    completion = client.chat.completions.create(  # type: ignore[attr-defined]
        model=model,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}],
    )
    raw = completion.choices[0].message.content or "{}"
    data = json.loads(raw)
    valid_ids = {e.id for e in experts}
    ranked = [
        MatchRankedItem(id=item["id"], score=int(item["score"]), reason=str(item["reason"]))
        for item in data.get("ranked", [])
        if item.get("id") in valid_ids
    ]
    if not ranked:
        return _deterministic_match(experts)
    return MatchResponse(ranked=ranked)
