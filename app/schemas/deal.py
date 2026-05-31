"""Deal request/response schemas. Field names match FRONTEND.md §2.1."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DealCreate(BaseModel):
    """POST /deals (FRONTEND.md §3.1). ``room_code`` is optional — the server
    generates one when it is omitted."""

    description: str | None = Field(default=None, max_length=8000)
    client_name: str = Field(default="Клиент", min_length=1, max_length=160)
    room_code: str | None = Field(default=None, min_length=4, max_length=12)


class ClaimRequest(BaseModel):
    """POST /deals/{id}/claim (FRONTEND.md §3.4)."""

    expert_name: str = Field(min_length=1, max_length=160)


class OfferRequest(BaseModel):
    """POST /deals/{id}/offer (FRONTEND.md §3.5)."""

    expert_name: str = Field(min_length=1, max_length=160)
    offer_price: int = Field(ge=0, le=1_000_000_000)
    offer_deadline: str = Field(min_length=1, max_length=40)
    offer_comment: str | None = Field(default=None, max_length=4000)
    commission_pct: int = Field(default=5, ge=0, le=100)


class ReviewRequest(BaseModel):
    """POST /deals/{id}/review (FRONTEND.md §6)."""

    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=4000)


class DealRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    room_code: str
    client_id: str
    expert_user_id: str | None = None
    client_name: str
    expert_name: str | None = None
    description: str | None = None
    status: str
    offer_price: int | None = None
    offer_deadline: str | None = None
    offer_comment: str | None = None
    escrow_amount: int
    commission: int
    commission_pct: int
    created_at: datetime
    completed_at: datetime | None = None
