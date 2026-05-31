"""Escrow / payout bookkeeping (FRONTEND.md §6).

No real payment gateway: amounts are derived from the deal's ``offer_price`` /
``commission`` and persisted as ledger rows so the outcome is auditable.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Deal, Payment


def _record(db: Session, deal: Deal, *, kind: str, status: str) -> Payment:
    """Append a ledger row for ``deal``; payout is the escrow net of commission."""
    payment = Payment(
        deal_id=deal.id,
        kind=kind,
        amount=deal.escrow_amount,
        commission=deal.commission,
        payout_amount=max(deal.escrow_amount - deal.commission, 0),
        status=status,
    )
    db.add(payment)
    return payment


def record_escrow_hold(db: Session, deal: Deal) -> Payment:
    """Funds locked when the client accepts an offer."""
    return _record(db, deal, kind="escrow_hold", status="held")


def record_release(db: Session, deal: Deal) -> Payment:
    """Payout released to the expert when the deal completes."""
    return _record(db, deal, kind="release", status="settled")
