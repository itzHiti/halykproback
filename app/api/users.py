"""User profile + expert onboarding (FRONTEND.md §6).

Flow:
1. Every authenticated subject is a ``client`` by default.
2. ``POST /users/me/become-expert`` creates a PENDING expert profile with the
   submitted documents — it does NOT grant access to accept deals.
3. An admin approves the application (see ``app/api/admin.py``); only then can the
   user claim/offer deals (enforced in the deals service).
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUserDep, DbSession
from app.schemas.user import (
    BecomeExpertRequest,
    ExpertApplicationRead,
    ExpertDocumentsRequest,
    UserRead,
)
from app.services import catalog as catalog_service
from app.services import users as users_service

router = APIRouter(tags=["Users"])


def _to_user_read(db: DbSession, user_id: str) -> UserRead:
    user = users_service.get_or_create(db, user_id)
    expert = catalog_service.get_expert_by_user(db, user_id)
    return UserRead(
        id=user.id,
        display_name=user.display_name,
        role=user.role,
        is_expert=expert is not None,
        is_verified_expert=bool(expert and expert.is_verified),
        expert_id=expert.id if expert else None,
        expert_status=expert.verification_status if expert else None,
        created_at=user.created_at,
    )


@router.get("/users/me", response_model=UserRead)
def get_me(current_user: CurrentUserDep, db: DbSession) -> UserRead:
    """Current user's profile, role and expert/verification status."""
    return _to_user_read(db, current_user.id)


@router.post("/users/me/become-expert", response_model=ExpertApplicationRead, status_code=201)
def become_expert(
    payload: BecomeExpertRequest, current_user: CurrentUserDep, db: DbSession
) -> ExpertApplicationRead:
    """Apply to become an expert. Creates a PENDING profile (no deal access yet)."""
    user = users_service.get_or_create(db, current_user.id)
    expert = users_service.become_expert(db, user, payload)
    return ExpertApplicationRead.model_validate(expert)


@router.post("/users/me/expert-documents", response_model=ExpertApplicationRead)
def add_expert_documents(
    payload: ExpertDocumentsRequest, current_user: CurrentUserDep, db: DbSession
) -> ExpertApplicationRead:
    """Attach more verification documents and re-queue for admin review."""
    expert = users_service.add_documents(db, current_user.id, payload.documents)
    return ExpertApplicationRead.model_validate(expert)
