"""Admin endpoints: manual expert verification (FRONTEND.md §6).

Guarded by :func:`app.api.deps.require_admin` — only users with role ``admin``
(seeded ``admin@halyk.kz``) or listed in ``ADMIN_USER_IDS`` may call these.
"""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.api.deps import AdminUserDep, DbSession
from app.schemas.user import ExpertApplicationRead, RejectRequest
from app.services import users as users_service

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/expert-applications", response_model=list[ExpertApplicationRead])
def list_expert_applications(
    admin: AdminUserDep,
    db: DbSession,
    status: str | None = Query(
        default="pending", description="pending | approved | rejected | (empty for all)"
    ),
) -> list[ExpertApplicationRead]:
    """List expert profiles by verification status (with submitted documents)."""
    normalized = status or None
    experts = users_service.list_applications(db, normalized)
    return [ExpertApplicationRead.model_validate(e) for e in experts]


@router.post("/experts/{expert_id}/approve", response_model=ExpertApplicationRead)
def approve_expert(expert_id: str, admin: AdminUserDep, db: DbSession) -> ExpertApplicationRead:
    """Approve an application: verify the expert and promote the user's role."""
    expert = users_service.verify_expert(db, expert_id)
    return ExpertApplicationRead.model_validate(expert)


@router.post("/experts/{expert_id}/reject", response_model=ExpertApplicationRead)
def reject_expert(
    expert_id: str, payload: RejectRequest, admin: AdminUserDep, db: DbSession
) -> ExpertApplicationRead:
    """Reject an application with an optional reason; the expert stays unverified."""
    expert = users_service.reject_expert(db, expert_id, payload.reason)
    return ExpertApplicationRead.model_validate(expert)
