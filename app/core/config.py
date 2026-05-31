"""Application configuration loaded from environment variables.

All settings have safe development defaults so the API runs with zero config.
Override any of them via environment variables (see ``.env.example``).
"""

from __future__ import annotations

import os
from functools import lru_cache

from pydantic import BaseModel


def _split_csv(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    app_name: str = "Halyk Pro API"

    # Persistence
    database_url: str = "sqlite:///./halyk_pro.sqlite"

    # CORS — must include the frontend origin, also used for WebSocket origin.
    cors_origins: list[str] = ["http://localhost:3000"]

    # Auth (Bearer JWT). auth_required gates protected endpoints; keep True in prod.
    auth_required: bool = True
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 60 * 24

    # AI provider. When openai_api_key is empty the deterministic provider is used.
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str | None = None

    # Users allowed to verify expert applications (admin). Empty = nobody.
    admin_user_ids: list[str] = []

    # Platform economics
    default_commission_pct: int = 5

    # File uploads
    uploads_dir: str = "./uploads"
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB


@lru_cache
def get_settings() -> Settings:
    defaults = Settings()
    origins = os.getenv("CORS_ORIGINS")
    admins = os.getenv("ADMIN_USER_IDS")
    return Settings(
        database_url=os.getenv("DATABASE_URL", defaults.database_url),
        cors_origins=_split_csv(origins) if origins else defaults.cors_origins,
        admin_user_ids=_split_csv(admins) if admins else defaults.admin_user_ids,
        auth_required=_env_bool("AUTH_REQUIRED", defaults.auth_required),
        jwt_secret=os.getenv("JWT_SECRET", defaults.jwt_secret),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", defaults.jwt_algorithm),
        jwt_expires_minutes=int(os.getenv("JWT_EXPIRES_MINUTES", defaults.jwt_expires_minutes)),
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
        openai_model=os.getenv("OPENAI_MODEL", defaults.openai_model),
        openai_base_url=os.getenv("OPENAI_BASE_URL") or None,
        default_commission_pct=int(
            os.getenv("DEFAULT_COMMISSION_PCT", defaults.default_commission_pct)
        ),
        uploads_dir=os.getenv("UPLOADS_DIR", defaults.uploads_dir),
        max_upload_bytes=int(os.getenv("MAX_UPLOAD_BYTES", defaults.max_upload_bytes)),
    )
