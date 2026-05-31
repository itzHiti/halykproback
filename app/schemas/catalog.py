"""Catalog response schemas (FRONTEND.md §7).

JSON keys mirror ``lib/mock-data.ts``. The two camelCase keys (``borderColor``,
``categoryLabel``) are produced via aliases; FastAPI serializes responses with
``by_alias=True`` by default.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    label: str
    icon: str
    color: str
    border_color: str = Field(alias="borderColor")
    description: str


class ProblemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str = Field(validation_alias="category_id", serialization_alias="category")
    title: str
    description: str
    icon: str
    ai_can_answer: bool
    ai_answer: str | None = None


class ExpertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    name: str
    category: str
    category_label: str = Field(alias="categoryLabel")
    specializations: list[str] = []
    experience_years: int
    hourly_rate: int
    rating: float
    completed_deals: int
    bio: str
    avatar: str
    is_verified: bool
    response_time: str
    cases: list[Any] = []
    reviews: list[Any] = []
