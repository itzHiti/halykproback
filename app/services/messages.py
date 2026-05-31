"""Message service (FRONTEND.md §3.8). Chat is available while a deal is
``active`` or ``completed`` (mirrors the frontend gate at ``page.tsx:421``)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Deal, Message
from app.schemas.message import MessageCreate
from app.services.errors import ConflictError

_CHAT_STATUSES = {"active", "completed"}


def list_messages(db: Session, deal_id: str) -> list[Message]:
    return list(
        db.scalars(
            select(Message).where(Message.deal_id == deal_id).order_by(Message.created_at.asc())
        )
    )


def create_message(db: Session, deal: Deal, payload: MessageCreate) -> Message:
    if deal.status not in _CHAT_STATUSES:
        raise ConflictError(f"Chat is not available for status '{deal.status}'")
    message = Message(
        deal_id=deal.id,
        sender_role=payload.sender_role,
        sender_name=payload.sender_name,
        content=payload.content,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message
