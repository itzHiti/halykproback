"""Message request/response schemas (FRONTEND.md §2.2 / §3.8)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class MessageCreate(BaseModel):
    sender_role: Literal["client", "expert"]
    sender_name: str = Field(min_length=1, max_length=160)
    content: str = Field(min_length=1, max_length=8000)


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    deal_id: str
    sender_role: str
    sender_name: str
    content: str
    created_at: datetime
