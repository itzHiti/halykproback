"""Reference catalog: categories, problems and expert profiles.

Field names mirror ``lib/mock-data.ts`` (FRONTEND.md §7) so the API can serve the
data the frontend already expects. List-shaped fields are stored as JSON.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Category(Base):
    __tablename__ = "categories"

    # id ∈ {accountant, tax, lawyer, advocate}
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    icon: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    color: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    border_color: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    problems: Mapped[list[Problem]] = relationship(back_populates="category")


class Problem(Base):
    __tablename__ = "problems"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # e.g. acc-1
    category_id: Mapped[str] = mapped_column(ForeignKey("categories.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    icon: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    ai_can_answer: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ai_answer: Mapped[str | None] = mapped_column(Text, nullable=True)

    category: Mapped[Category] = relationship(back_populates="problems")


class Expert(Base):
    __tablename__ = "experts"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # e.g. exp-5
    # Auth linkage: the JWT subject that owns this profile (defaults to id in seed).
    user_id: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(ForeignKey("categories.id"), nullable=False)
    category_label: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    specializations: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    experience_years: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hourly_rate: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rating: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    # Internal running count used to recompute ``rating`` on each new review.
    reviews_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_deals: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bio: Mapped[str] = mapped_column(Text, nullable=False, default="")
    avatar: Mapped[str] = mapped_column(String(400), nullable=False, default="")
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # Admin verification workflow: pending | approved | rejected.
    verification_status: Mapped[str] = mapped_column(String(20), nullable=False, default="approved")
    verification_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Submitted verification documents (list of uploaded file URLs).
    documents: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    response_time: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    cases: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    reviews: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
