"""AI endpoint schemas (FRONTEND.md §5). Request/response contracts are kept
byte-for-byte compatible with the original Next.js routes."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ConsultMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class ConsultRequest(BaseModel):
    messages: list[ConsultMessage] = Field(min_length=1)
    category: str = Field(min_length=1, max_length=40)
    # Optional; absent for "custom" problems (FRONTEND.md §5.1).
    problemId: str | None = Field(default=None, max_length=40)  # noqa: N815 (frontend contract)


class ConsultResponse(BaseModel):
    message: str
    suggest_expert: bool


class MatchRequest(BaseModel):
    category: str = Field(min_length=1, max_length=40)
    problemDescription: str = Field(min_length=1, max_length=8000)  # noqa: N815
    allCategories: bool = False  # noqa: N815


class MatchRankedItem(BaseModel):
    id: str
    score: int
    reason: str


class MatchResponse(BaseModel):
    ranked: list[MatchRankedItem]
