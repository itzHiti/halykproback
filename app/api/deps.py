"""Shared FastAPI dependencies."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, get_optional_user
from app.services.errors import ForbiddenError

DbSession = Annotated[Session, Depends(get_db)]
CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]
OptionalUserDep = Annotated["CurrentUser | None", Depends(get_optional_user)]


def require_admin(current_user: CurrentUserDep, db: DbSession) -> CurrentUser:
    """Allow only admins: users with role ``admin`` (seeded) or listed in
    ``ADMIN_USER_IDS`` (ops override)."""
    from app.models import User

    user = db.get(User, current_user.id)
    is_admin = (user is not None and user.role == "admin") or (
        current_user.id in get_settings().admin_user_ids
    )
    if not is_admin:
        raise ForbiddenError("Admin access required")
    return current_user


AdminUserDep = Annotated[CurrentUser, Depends(require_admin)]
