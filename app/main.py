"""FastAPI application factory for the Halyk Pro backend.

Swagger UI: /docs · ReDoc: /redoc · OpenAPI JSON: /openapi.json
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import api_router
from app.core.config import get_settings
from app.core.database import init_db
from app.services.errors import ServiceError

API_DESCRIPTION = """
Backend for the **Halyk Pro** marketplace (deals, realtime chat, AI consultation).

* Auth: `POST /api/v1/auth/token` → send `Authorization: Bearer <token>`.
* Realtime: WebSocket `/api/v1/ws/deals/{room_code}` and `/api/v1/ws/expert/deals`.
* See `BACKEND.md` for the full frontend integration contract.
""".strip()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    Path(settings.uploads_dir).mkdir(parents=True, exist_ok=True)
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=API_DESCRIPTION,
        lifespan=lifespan,
        openapi_tags=[
            {"name": "Deals", "description": "Deal lifecycle, messages and reviews."},
            {"name": "AI", "description": "AI consultation and expert matching."},
            {"name": "Catalog", "description": "Categories, problems and experts."},
            {"name": "Realtime", "description": "WebSocket channels for live updates."},
            {"name": "Uploads", "description": "File uploads."},
            {"name": "Auth", "description": "Bearer JWT issuance."},
            {"name": "System", "description": "Health checks."},
        ],
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(ServiceError)
    async def _service_error_handler(_: Request, exc: ServiceError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    app.include_router(api_router)

    # Serve uploaded files (FRONTEND.md §6). Created here so the mount exists even
    # before the first upload.
    uploads_dir = Path(settings.uploads_dir)
    uploads_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/files", StaticFiles(directory=str(uploads_dir)), name="files")

    return app


app = create_app()
