"""AI provider plumbing shared by the consult and match services (FRONTEND.md §5).

When ``OPENAI_API_KEY`` is set, an OpenAI client is used (``gpt-4o-mini`` with a
JSON response format). Otherwise — or on any error — callers fall back to the
deterministic helpers in :mod:`app.services.ai.consult` / :mod:`app.services.ai.match`.
"""

from __future__ import annotations

from typing import Any

from app.core.config import Settings

# Appended to pre-baked answers (FRONTEND.md §5.1).
DISCLAIMER = (
    "\n\n---\n*Это предварительная AI-консультация и не заменяет работу "
    "специалиста. Для решения вашего вопроса рекомендуем обратиться к эксперту.*"
)

# Returned when the LLM call fails (FRONTEND.md §5.1 fallback).
FALLBACK_CONSULT_MESSAGE = (
    "К сожалению, по вашему вопросу потребуется работа специалиста. "
    "Рекомендуем подобрать подходящего эксперта."
)

CONSULT_CATEGORY_LABELS = {
    "accountant": "бухгалтерскому учёту",
    "tax": "налоговым вопросам",
    "lawyer": "юридическим вопросам",
    "advocate": "адвокатской защите",
}


def consult_system_prompt(category: str) -> str:
    topic = CONSULT_CATEGORY_LABELS.get(category, "вопросам бизнеса")
    return (
        "Ты — AI-консультант сервиса Halyk Pro для предпринимателей Казахстана. "
        f"Отвечай кратко и по делу по {topic}, на русском языке, в формате markdown, "
        "с учётом законодательства Республики Казахстан. "
        "Всегда возвращай строго JSON-объект вида "
        '{"message": "<ответ markdown>", "suggest_expert": <true|false>}. '
        "Поле suggest_expert=true, если вопрос требует участия живого специалиста."
    )


def get_openai_client(settings: Settings) -> Any | None:
    """Return an OpenAI client, or ``None`` if the SDK/key is unavailable."""
    if not settings.openai_api_key:
        return None
    try:
        from openai import OpenAI
    except ImportError:
        return None
    kwargs: dict[str, Any] = {"api_key": settings.openai_api_key}
    if settings.openai_base_url:
        kwargs["base_url"] = settings.openai_base_url
    return OpenAI(**kwargs)
