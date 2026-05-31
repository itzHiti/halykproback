"""Deal lifecycle service — the finite-state machine from FRONTEND.md §2.3.

    pending ──claim──► claimed ──offer──► offered ──accept──► active ──complete──► completed
       │                                     │
       └───────── offer (direct) ────────────┘
                                             └──decline──► cancelled

All transitions validate the current status and the acting user's role, then
persist. Realtime publishing happens in the API layer after commit.
"""

from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Deal, generate_room_code, now_utc
from app.schemas.deal import DealCreate, OfferRequest, ReviewRequest
from app.services import catalog, payments, reviews
from app.services.errors import ConflictError, ForbiddenError, NotFoundError

# Statuses an expert may send an offer from (FRONTEND.md §2.3 note).
_OFFERABLE_STATUSES = {"pending", "claimed"}


def _unique_room_code(db: Session) -> str:
    for _ in range(20):
        code = generate_room_code()
        if db.scalar(select(Deal.id).where(Deal.room_code == code)) is None:
            return code
    raise ConflictError("Could not allocate a unique room code")


def get_by_id(db: Session, deal_id: str) -> Deal | None:
    return db.get(Deal, deal_id)


def get_by_room_code(db: Session, room_code: str) -> Deal | None:
    return db.scalar(select(Deal).where(Deal.room_code == room_code))


def require_by_id(db: Session, deal_id: str) -> Deal:
    deal = get_by_id(db, deal_id)
    if deal is None:
        raise NotFoundError("Deal not found")
    return deal


def list_deals(
    db: Session,
    statuses: list[str] | None = None,
    order_desc: bool = True,
) -> list[Deal]:
    stmt = select(Deal)
    if statuses:
        stmt = stmt.where(Deal.status.in_(statuses))
    stmt = stmt.order_by(Deal.created_at.desc() if order_desc else Deal.created_at.asc())
    return list(db.scalars(stmt))


def create_deal(db: Session, *, client_id: str, payload: DealCreate) -> Deal:
    room_code = payload.room_code
    if room_code is None:
        room_code = _unique_room_code(db)
    elif db.scalar(select(Deal.id).where(Deal.room_code == room_code)) is not None:
        raise ConflictError("room_code already exists")

    deal = Deal(
        room_code=room_code,
        client_id=client_id,
        client_name=payload.client_name,
        description=payload.description,
        status="pending",
    )
    db.add(deal)
    db.commit()
    db.refresh(deal)
    return deal


def _require_verified_expert(db: Session, user_id: str) -> None:
    """Gate for accepting deals: only a verified expert may claim/offer."""
    expert = catalog.get_expert_by_user(db, user_id)
    if expert is None:
        raise ForbiddenError("Expert profile required to accept deals")
    if not expert.is_verified:
        raise ForbiddenError("Expert profile is not verified yet")


def claim_deal(db: Session, deal_id: str, *, expert_user_id: str, expert_name: str) -> Deal:
    """Atomic claim: ``UPDATE ... WHERE id=? AND status='pending'`` (FRONTEND.md §3.4)."""
    _require_verified_expert(db, expert_user_id)
    deal = require_by_id(db, deal_id)
    if deal.client_id == expert_user_id:
        raise ForbiddenError("Cannot claim your own deal")

    result = db.execute(
        update(Deal)
        .where(Deal.id == deal_id, Deal.status == "pending")
        .values(status="claimed", expert_user_id=expert_user_id, expert_name=expert_name)
    )
    db.commit()
    if result.rowcount == 0:
        raise ConflictError("Deal is no longer available")
    db.refresh(deal)
    return deal


def submit_offer(
    db: Session, deal_id: str, *, expert_user_id: str, expert_name: str, payload: OfferRequest
) -> Deal:
    _require_verified_expert(db, expert_user_id)
    deal = require_by_id(db, deal_id)
    if deal.status not in _OFFERABLE_STATUSES:
        raise ConflictError(f"Cannot send an offer from status '{deal.status}'")
    if deal.expert_user_id is not None and deal.expert_user_id != expert_user_id:
        raise ForbiddenError("Deal claimed by another expert")

    commission = round(payload.offer_price * payload.commission_pct / 100)
    deal.expert_user_id = expert_user_id
    deal.expert_name = expert_name
    deal.offer_price = payload.offer_price
    deal.offer_deadline = payload.offer_deadline
    deal.offer_comment = payload.offer_comment
    deal.commission_pct = payload.commission_pct
    deal.commission = commission
    deal.escrow_amount = payload.offer_price
    deal.status = "offered"
    db.commit()
    db.refresh(deal)
    return deal


def accept_offer(db: Session, deal_id: str, *, client_id: str) -> Deal:
    deal = _require_client_deal(db, deal_id, client_id)
    _require_status(deal, "offered", action="accept")
    deal.status = "active"
    payments.record_escrow_hold(db, deal)
    db.commit()
    db.refresh(deal)
    return deal


def decline_offer(db: Session, deal_id: str, *, client_id: str) -> Deal:
    deal = _require_client_deal(db, deal_id, client_id)
    _require_status(deal, "offered", action="decline")
    deal.status = "cancelled"
    db.commit()
    db.refresh(deal)
    return deal


def complete_deal(db: Session, deal_id: str, *, client_id: str) -> Deal:
    deal = _require_client_deal(db, deal_id, client_id)
    if deal.status == "completed":
        raise ConflictError("Deal already completed")
    _require_status(deal, "active", action="complete")
    deal.status = "completed"
    deal.completed_at = now_utc()
    payments.record_release(db, deal)
    db.commit()
    db.refresh(deal)
    return deal


def review_deal(db: Session, deal_id: str, *, client_id: str, payload: ReviewRequest) -> Deal:
    """Client leaves a review on a completed deal; recomputes the expert's rating."""
    deal = _require_client_deal(db, deal_id, client_id)
    if deal.status != "completed":
        raise ConflictError("Deal must be completed before a review")
    reviews.add_review(db, deal, payload)
    db.commit()
    db.refresh(deal)
    return deal


def _require_client_deal(db: Session, deal_id: str, client_id: str) -> Deal:
    deal = require_by_id(db, deal_id)
    if deal.client_id != client_id:
        raise ForbiddenError("Only the deal client can perform this action")
    return deal


def _require_status(deal: Deal, expected: str, *, action: str) -> None:
    if deal.status != expected:
        raise ConflictError(f"Cannot {action} from status '{deal.status}'")
