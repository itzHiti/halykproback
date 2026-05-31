"""Bearer JWT authentication.

The MVP keeps no credential store: the ``username`` submitted to
``POST /api/v1/auth/token`` becomes the JWT subject (the ``user_id``). Protected
endpoints resolve that subject into a :class:`CurrentUser`.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.core.config import get_settings

_PBKDF2_ITERATIONS = 100_000


@dataclass(frozen=True)
class CurrentUser:
    id: str


def hash_password(password: str) -> str:
    """PBKDF2-SHA256 hash (stdlib, no external deps): ``algo$iters$salt$hash``."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ITERATIONS)
    return (
        f"pbkdf2_sha256${_PBKDF2_ITERATIONS}$"
        f"{base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt_b64, hash_b64 = stored.split("$")
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, int(iters))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(dk, expected)


# Powers the Swagger "Authorize" dialog: enter a user_id once, every request after
# is sent with "Authorization: Bearer <token>".
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/token", auto_error=False)

BearerToken = Annotated[str | None, Depends(oauth2_scheme)]

_CREDENTIALS_ERROR = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid or expired token",
    headers={"WWW-Authenticate": "Bearer"},
)


def create_access_token(subject: str) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expires_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _decode(token: str) -> CurrentUser:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        raise _CREDENTIALS_ERROR from None
    subject = payload.get("sub")
    if not subject or not str(subject).strip():
        raise _CREDENTIALS_ERROR
    return CurrentUser(id=str(subject).strip())


def get_current_user(token: BearerToken) -> CurrentUser:
    """Require a valid Bearer token (unless ``AUTH_REQUIRED=false``)."""
    settings = get_settings()
    if token is None:
        if not settings.auth_required:
            return CurrentUser(id="anonymous")
        raise _CREDENTIALS_ERROR
    return _decode(token)


def get_optional_user(token: BearerToken) -> CurrentUser | None:
    """Resolve a user if a token is present, otherwise ``None`` (never raises)."""
    if token is None:
        return None
    try:
        return _decode(token)
    except HTTPException:
        return None
