"""Read access to the reference catalog (categories, problems, experts)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category, Expert, Problem


def list_categories(db: Session) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.label)))


def get_category(db: Session, category_id: str) -> Category | None:
    return db.get(Category, category_id)


def list_problems(db: Session, category_id: str | None = None) -> list[Problem]:
    stmt = select(Problem).order_by(Problem.id)
    if category_id is not None:
        stmt = stmt.where(Problem.category_id == category_id)
    return list(db.scalars(stmt))


def get_problem(db: Session, problem_id: str) -> Problem | None:
    return db.get(Problem, problem_id)


def list_experts(db: Session, category_id: str | None = None) -> list[Expert]:
    stmt = select(Expert).where(Expert.is_verified.is_(True))
    if category_id is not None:
        stmt = stmt.where(Expert.category == category_id)
    return list(db.scalars(stmt.order_by(Expert.rating.desc(), Expert.completed_deals.desc())))


def get_expert(db: Session, expert_id: str) -> Expert | None:
    return db.get(Expert, expert_id)


def get_expert_by_user(db: Session, user_id: str) -> Expert | None:
    return db.scalar(select(Expert).where(Expert.user_id == user_id))
