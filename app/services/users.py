"""User lifecycle: auth, expert onboarding, admin verification workflow."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models import Expert, User, new_id
from app.schemas.user import BecomeExpertRequest
from app.services import catalog
from app.services.errors import ConflictError, NotFoundError, UnauthorizedError


def get_or_create(db: Session, user_id: str, display_name: str | None = None) -> User:
    """Return an existing user, creating a passwordless placeholder if missing.

    Used only by *already authenticated* paths (the subject is guaranteed to exist
    after registration) and by the dev ``AUTH_REQUIRED=false`` anonymous user. It is
    NOT a login path — ``authenticate`` never creates users (see full-registration).
    """
    user = db.get(User, user_id)
    if user is None:
        user = User(id=user_id, display_name=display_name or user_id, role="client")
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def register(db: Session, user_id: str, password: str, display_name: str | None = None) -> User:
    """Create a new account with a hashed password. Fails if the id is taken."""
    if db.get(User, user_id) is not None:
        raise ConflictError("User already exists")
    user = User(
        id=user_id,
        display_name=display_name or user_id,
        role="client",
        password_hash=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, user_id: str, password: str) -> User:
    """Verify credentials. Every account must exist and have a stored password
    (full registration) — there is no passwordless login and no auto-provisioning."""
    user = db.get(User, user_id)
    if user is None or user.password_hash is None:
        raise UnauthorizedError("Invalid credentials")
    if not verify_password(password, user.password_hash):
        raise UnauthorizedError("Invalid credentials")
    return user


def become_expert(db: Session, user: User, payload: BecomeExpertRequest) -> Expert:
    """Create a PENDING expert profile for the user (no deal access until approved)."""
    if catalog.get_expert_by_user(db, user.id) is not None:
        raise ConflictError("Expert profile already exists")

    category = catalog.get_category(db, payload.category)
    if category is None:
        raise NotFoundError("Category not found")

    expert = Expert(
        id=new_id(),
        user_id=user.id,
        name=payload.name,
        category=category.id,
        category_label=payload.category_label or category.label,
        specializations=payload.specializations,
        experience_years=payload.experience_years,
        hourly_rate=payload.hourly_rate,
        rating=0.0,
        reviews_count=0,
        completed_deals=0,
        bio=payload.bio,
        avatar=payload.avatar,
        is_verified=False,
        verification_status="pending",
        documents=list(payload.documents),
        response_time=payload.response_time,
        cases=[],
        reviews=[],
    )
    db.add(expert)
    db.commit()
    db.refresh(expert)
    return expert


def add_documents(db: Session, user_id: str, documents: list[str]) -> Expert:
    """Append verification documents and re-queue the application for review."""
    expert = catalog.get_expert_by_user(db, user_id)
    if expert is None:
        raise NotFoundError("Expert profile not found")
    expert.documents = [*expert.documents, *documents]
    expert.verification_status = "pending"
    expert.is_verified = False
    db.commit()
    db.refresh(expert)
    return expert


def list_applications(db: Session, status: str | None = "pending") -> list[Expert]:
    """Admin: list expert profiles by verification status (default pending)."""
    stmt = select(Expert).order_by(Expert.name)
    if status is not None:
        stmt = stmt.where(Expert.verification_status == status)
    return list(db.scalars(stmt))


def verify_expert(db: Session, expert_id: str) -> Expert:
    """Admin: approve an expert profile and promote the user's role."""
    expert = _require_expert(db, expert_id)
    expert.is_verified = True
    expert.verification_status = "approved"
    expert.verification_note = None
    user = get_or_create(db, expert.user_id)
    if user.role != "admin":
        user.role = "expert"
    db.commit()
    db.refresh(expert)
    return expert


def reject_expert(db: Session, expert_id: str, reason: str = "") -> Expert:
    """Admin: reject an expert application with an optional reason."""
    expert = _require_expert(db, expert_id)
    expert.is_verified = False
    expert.verification_status = "rejected"
    expert.verification_note = reason or None
    db.commit()
    db.refresh(expert)
    return expert


def _require_expert(db: Session, expert_id: str) -> Expert:
    expert = db.get(Expert, expert_id)
    if expert is None:
        raise NotFoundError("Expert not found")
    return expert
