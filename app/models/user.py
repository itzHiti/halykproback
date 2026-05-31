"""Application user.

Every JWT subject (``user_id``) maps to a ``User`` row, created on first login.
Default role is ``client``. A user may apply to become an ``expert`` (which creates
an unverified :class:`~app.models.catalog.Expert` profile); the role flips to
``expert`` only after an admin verifies that profile. Accepting deals (claim/offer)
requires a *verified* expert profile — see ``app/services/deals.py``.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.common import now_utc

USER_ROLES = ("client", "expert", "admin")


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)  # = JWT subject / user_id
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="client")
    # PBKDF2-SHA256 credential set at registration. Login (POST /auth/token) always
    # verifies it — there is no passwordless access. Nullable only for the dev
    # AUTH_REQUIRED=false anonymous user. See app/core/security.py / services/users.py.
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
