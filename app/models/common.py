"""Shared helpers for ORM models."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime
from uuid import uuid4

_ROOM_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def new_id() -> str:
    return str(uuid4())


def now_utc() -> datetime:
    return datetime.now(UTC)


def generate_room_code(length: int = 6) -> str:
    """6-char [A-Z0-9] join code, matching the frontend's format."""
    return "".join(secrets.choice(_ROOM_ALPHABET) for _ in range(length))
