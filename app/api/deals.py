"""Deal + message endpoints (FRONTEND.md §3, §6).

Every mutation publishes the full updated row over WebSocket (§4) after commit.
"""

from __future__ import annotations

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUserDep, DbSession
from app.realtime import events
from app.schemas.deal import (
    ClaimRequest,
    DealCreate,
    DealRead,
    OfferRequest,
    ReviewRequest,
)
from app.schemas.message import MessageCreate, MessageRead
from app.services import deals as deals_service
from app.services import messages as messages_service
from app.services.errors import NotFoundError

router = APIRouter(prefix="/deals", tags=["Deals"])


def _read(deal: object) -> DealRead:
    return DealRead.model_validate(deal)


@router.post("", response_model=DealRead, status_code=status.HTTP_201_CREATED)
async def create_deal(
    payload: DealCreate, current_user: CurrentUserDep, db: DbSession
) -> DealRead:
    """Create a deal (FRONTEND.md §3.1). Returns the full row with ``status='pending'``."""
    deal = deals_service.create_deal(db, client_id=current_user.id, payload=payload)
    await events.publish_deal_created(deal)
    return _read(deal)


@router.get("", response_model=list[DealRead])
def list_deals(
    current_user: CurrentUserDep,
    db: DbSession,
    status_filter: str | None = Query(
        default=None,
        alias="status",
        description="Comma-separated statuses, e.g. pending,claimed,offered,active",
    ),
    order: str = Query(default="created_at.desc", description="created_at.desc | created_at.asc"),
) -> list[DealRead]:
    """Expert dashboard list (FRONTEND.md §3.3)."""
    statuses = [s.strip() for s in status_filter.split(",") if s.strip()] if status_filter else None
    rows = deals_service.list_deals(db, statuses, order_desc=not order.endswith(".asc"))
    return [_read(d) for d in rows]


@router.get("/{room_code}", response_model=DealRead)
def get_deal(room_code: str, current_user: CurrentUserDep, db: DbSession) -> DealRead:
    """Fetch a deal by its ``room_code`` (FRONTEND.md §3.2)."""
    deal = deals_service.get_by_room_code(db, room_code)
    if deal is None:
        raise NotFoundError("Deal not found")
    return _read(deal)


@router.post("/{deal_id}/claim", response_model=DealRead)
async def claim_deal(
    deal_id: str, payload: ClaimRequest, current_user: CurrentUserDep, db: DbSession
) -> DealRead:
    """Expert claims a pending deal — atomic, returns 409 if already taken (§3.4)."""
    deal = deals_service.claim_deal(
        db, deal_id, expert_user_id=current_user.id, expert_name=payload.expert_name
    )
    await events.publish_deal_updated(deal)
    return _read(deal)


@router.post("/{deal_id}/offer", response_model=DealRead)
async def submit_offer(
    deal_id: str, payload: OfferRequest, current_user: CurrentUserDep, db: DbSession
) -> DealRead:
    """Expert submits an offer; server computes commission/escrow (§3.5)."""
    deal = deals_service.submit_offer(
        db,
        deal_id,
        expert_user_id=current_user.id,
        expert_name=payload.expert_name,
        payload=payload,
    )
    await events.publish_deal_updated(deal)
    return _read(deal)


@router.post("/{deal_id}/accept", response_model=DealRead)
async def accept_offer(
    deal_id: str, current_user: CurrentUserDep, db: DbSession
) -> DealRead:
    """Client accepts the offer and funds escrow (§3.6)."""
    deal = deals_service.accept_offer(db, deal_id, client_id=current_user.id)
    await events.publish_deal_updated(deal)
    return _read(deal)


@router.post("/{deal_id}/decline", response_model=DealRead)
async def decline_offer(
    deal_id: str, current_user: CurrentUserDep, db: DbSession
) -> DealRead:
    """Client declines the offer (§3.6)."""
    deal = deals_service.decline_offer(db, deal_id, client_id=current_user.id)
    await events.publish_deal_updated(deal)
    return _read(deal)


@router.post("/{deal_id}/complete", response_model=DealRead)
async def complete_deal(
    deal_id: str, current_user: CurrentUserDep, db: DbSession
) -> DealRead:
    """Client confirms the work; escrow is released to the expert (§3.7, §6)."""
    deal = deals_service.complete_deal(db, deal_id, client_id=current_user.id)
    await events.publish_deal_updated(deal)
    return _read(deal)


@router.post("/{deal_id}/review", response_model=DealRead)
async def review_deal(
    deal_id: str, payload: ReviewRequest, current_user: CurrentUserDep, db: DbSession
) -> DealRead:
    """Client leaves a review; the expert's rating is recomputed (§6)."""
    deal = deals_service.review_deal(db, deal_id, client_id=current_user.id, payload=payload)
    await events.publish_deal_updated(deal)
    return _read(deal)


@router.get("/{deal_id}/messages", response_model=list[MessageRead])
def list_messages(deal_id: str, current_user: CurrentUserDep, db: DbSession) -> list[MessageRead]:
    """List the deal's messages, oldest first (§3.8)."""
    if deals_service.get_by_id(db, deal_id) is None:
        raise NotFoundError("Deal not found")
    return [MessageRead.model_validate(m) for m in messages_service.list_messages(db, deal_id)]


@router.post(
    "/{deal_id}/messages",
    response_model=MessageRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_message(
    deal_id: str, payload: MessageCreate, current_user: CurrentUserDep, db: DbSession
) -> MessageRead:
    """Send a message into the deal room (§3.8)."""
    deal = deals_service.require_by_id(db, deal_id)
    message = messages_service.create_message(db, deal, payload)
    await events.publish_message_created(deal, message)
    return MessageRead.model_validate(message)
