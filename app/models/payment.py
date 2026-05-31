"""Escrow / payout ledger entries (FRONTEND.md §6).

This records the money movements of a deal. There is no real payment gateway in
the MVP — entries are computed from ``offer_price`` / ``commission`` and persisted
so the outcome is auditable.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import new_id, now_utc

if TYPE_CHECKING:
    from app.models.deal import Deal

# kind: escrow_hold (client funds locked on accept) | release (payout on complete)
PAYMENT_KINDS = ("escrow_hold", "release")


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    deal_id: Mapped[str] = mapped_column(
        ForeignKey("deals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    commission: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    payout_amount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="settled")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    deal: Mapped[Deal] = relationship(back_populates="payments")
