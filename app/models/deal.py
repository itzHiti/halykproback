"""Deal aggregate — the core entity of the marketplace.

Column names match FRONTEND.md §2.1 exactly (the frontend reads them directly).
``client_id`` / ``expert_user_id`` are auth-internal (the JWT subjects) and are
additive: the frontend simply ignores fields it does not use.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import new_id, now_utc

if TYPE_CHECKING:
    from app.models.message import Message
    from app.models.payment import Payment
    from app.models.review import Review

# Finite-state machine for deal.status (FRONTEND.md §2.3).
DEAL_STATUSES = ("pending", "claimed", "offered", "active", "completed", "cancelled")


class Deal(Base):
    __tablename__ = "deals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    room_code: Mapped[str] = mapped_column(String(12), unique=True, nullable=False, index=True)

    # Auth identities (not part of the frontend contract, kept for authorization).
    client_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    expert_user_id: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)

    client_name: Mapped[str] = mapped_column(String(160), nullable=False, default="Клиент")
    expert_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", index=True)

    offer_price: Mapped[int | None] = mapped_column(Integer, nullable=True)
    offer_deadline: Mapped[str | None] = mapped_column(String(40), nullable=True)
    offer_comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    escrow_amount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    commission: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    commission_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=5)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    messages: Mapped[list[Message]] = relationship(
        back_populates="deal",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )
    review: Mapped[Review | None] = relationship(
        back_populates="deal",
        cascade="all, delete-orphan",
        uselist=False,
    )
    payments: Mapped[list[Payment]] = relationship(
        back_populates="deal",
        cascade="all, delete-orphan",
        order_by="Payment.created_at",
    )
