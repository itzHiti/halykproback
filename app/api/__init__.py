"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api import admin, ai, auth, catalog, deals, system, uploads, users, ws

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(system.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(admin.router)
api_router.include_router(catalog.router)
api_router.include_router(ai.router)
api_router.include_router(deals.router)
api_router.include_router(uploads.router)
api_router.include_router(ws.router)

__all__ = ["api_router"]
