"""Upload response schema (FRONTEND.md §6)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UploadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    deal_id: str | None = None
    message_id: str | None = None
    filename: str
    content_type: str
    size: int
    url: str
    created_at: datetime
