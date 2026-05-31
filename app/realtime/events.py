"""Helpers that serialize ORM rows and publish realtime events (FRONTEND.md §4).

Payloads always carry the *full* row (the frontend stores it in state as-is).
"""

from __future__ import annotations

from typing import Any

from app.models import Deal, Message
from app.realtime.manager import manager
from app.schemas.deal import DealRead
from app.schemas.message import MessageRead


def serialize_deal(deal: Deal) -> dict[str, Any]:
    return DealRead.model_validate(deal).model_dump(mode="json")


def serialize_message(message: Message) -> dict[str, Any]:
    return MessageRead.model_validate(message).model_dump(mode="json")


async def publish_deal_updated(deal: Deal) -> None:
    payload = {"type": "deal.updated", "data": serialize_deal(deal)}
    await manager.broadcast_deal(deal.room_code, payload)
    await manager.broadcast_expert(payload)


async def publish_deal_created(deal: Deal) -> None:
    await manager.broadcast_expert({"type": "deal.created", "data": serialize_deal(deal)})


async def publish_message_created(deal: Deal, message: Message) -> None:
    await manager.broadcast_deal(
        deal.room_code,
        {"type": "message.created", "data": serialize_message(message)},
    )
