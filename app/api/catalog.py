"""Public reference-data endpoints (FRONTEND.md §7)."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.api.deps import DbSession
from app.schemas.catalog import CategoryRead, ExpertRead, ProblemRead
from app.services import catalog as catalog_service
from app.services.errors import NotFoundError

router = APIRouter(tags=["Catalog"])


@router.get("/categories", response_model=list[CategoryRead])
def list_categories(db: DbSession) -> list[CategoryRead]:
    return [CategoryRead.model_validate(c) for c in catalog_service.list_categories(db)]


@router.get("/categories/{category_id}/problems", response_model=list[ProblemRead])
def list_category_problems(category_id: str, db: DbSession) -> list[ProblemRead]:
    if catalog_service.get_category(db, category_id) is None:
        raise NotFoundError("Category not found")
    return [ProblemRead.model_validate(p) for p in catalog_service.list_problems(db, category_id)]


@router.get("/problems", response_model=list[ProblemRead])
def list_problems(
    db: DbSession, category: str | None = Query(default=None)
) -> list[ProblemRead]:
    return [ProblemRead.model_validate(p) for p in catalog_service.list_problems(db, category)]


@router.get("/experts", response_model=list[ExpertRead])
def list_experts(db: DbSession, category: str | None = Query(default=None)) -> list[ExpertRead]:
    return [ExpertRead.model_validate(e) for e in catalog_service.list_experts(db, category)]


@router.get("/experts/{expert_id}", response_model=ExpertRead)
def get_expert(expert_id: str, db: DbSession) -> ExpertRead:
    expert = catalog_service.get_expert(db, expert_id)
    if expert is None or not expert.is_verified:
        raise NotFoundError("Expert not found")
    return ExpertRead.model_validate(expert)
