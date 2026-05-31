"""AI endpoints (FRONTEND.md §5). Request/response contracts are unchanged."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUserDep, DbSession
from app.schemas.ai import ConsultRequest, ConsultResponse, MatchRequest, MatchResponse
from app.services import ai as ai_service

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post("/consult", response_model=ConsultResponse)
def ai_consult(
    payload: ConsultRequest, current_user: CurrentUserDep, db: DbSession
) -> ConsultResponse:
    """AI consultation (§5.1). Returns ``{message, suggest_expert}``."""
    return ai_service.consult(db, payload)


@router.post("/match", response_model=MatchResponse)
def ai_match(payload: MatchRequest, current_user: CurrentUserDep, db: DbSession) -> MatchResponse:
    """AI expert matching (§5.2). Returns ranked experts."""
    return ai_service.match(db, payload)
