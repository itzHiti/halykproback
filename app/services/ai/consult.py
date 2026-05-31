"""AI consultation service (FRONTEND.md §5.1).

Behaviour, in order:

1. First user turn + a problem that has a pre-baked ``ai_answer`` → return it
   immediately (no LLM call) with the disclaimer appended.
2. ``OPENAI_API_KEY`` set → call the LLM; on any error use the standard fallback.
3. No key → a deterministic, useful Russian stub.
"""

from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.schemas.ai import ConsultRequest, ConsultResponse
from app.services import catalog
from app.services.ai.provider import (
    DISCLAIMER,
    FALLBACK_CONSULT_MESSAGE,
    consult_system_prompt,
    get_openai_client,
)

_RISK_WORDS = ("суд", "штраф", "провер", "налогов", "иск", "долг", "договор")


def consult(db: Session, payload: ConsultRequest) -> ConsultResponse:
    problem = catalog.get_problem(db, payload.problemId) if payload.problemId else None

    # 1) Pre-baked answer for the very first turn.
    if (
        len(payload.messages) == 1
        and problem is not None
        and problem.ai_can_answer
        and problem.ai_answer
    ):
        return ConsultResponse(message=problem.ai_answer + DISCLAIMER, suggest_expert=True)

    settings = get_settings()
    client = get_openai_client(settings)

    # 2) Real LLM call.
    if client is not None:
        try:
            completion = client.chat.completions.create(
                model=settings.openai_model,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": consult_system_prompt(payload.category)},
                    *[{"role": m.role, "content": m.content} for m in payload.messages],
                ],
            )
            raw = completion.choices[0].message.content or "{}"
            data = json.loads(raw)
            return ConsultResponse(
                message=str(data["message"]),
                suggest_expert=bool(data.get("suggest_expert", True)),
            )
        except Exception:  # noqa: BLE001 — any failure degrades to the contract fallback
            return ConsultResponse(message=FALLBACK_CONSULT_MESSAGE, suggest_expert=True)

    # 3) Deterministic stub (no API key configured).
    return _deterministic_consult(payload)


def _deterministic_consult(payload: ConsultRequest) -> ConsultResponse:
    last_user = next(
        (m.content for m in reversed(payload.messages) if m.role == "user"),
        payload.messages[-1].content,
    )
    lowered = last_user.lower()
    risky = any(word in lowered for word in _RISK_WORDS)
    suggest_expert = risky or len(payload.messages) >= 3

    message = (
        f"**Кратко по вашему вопросу.** {last_user.strip()[:280]}\n\n"
        "Вот что стоит учесть:\n\n"
        "1. Зафиксируйте все факты и сохраните подтверждающие документы.\n"
        "2. Сверьтесь с актуальными требованиями законодательства РК по вашей теме.\n"
        "3. Подготовьте перечень вопросов и желаемый результат.\n"
    )
    if suggest_expert:
        message += (
            "\nВаш случай выглядит нетривиально — рекомендуем подключить профильного "
            "эксперта Halyk Pro, чтобы избежать рисков."
        )
    return ConsultResponse(message=message, suggest_expert=suggest_expert)
