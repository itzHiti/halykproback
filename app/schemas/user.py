"""User + expert-onboarding + admin-verification schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RegisterRequest(BaseModel):
    """Create an account with a password (full registration).

    ``username`` becomes the user id and the JWT subject. The password is hashed
    (PBKDF2-SHA256) and stored — ``POST /auth/token`` then verifies it on every
    login. There is no passwordless access.
    """

    username: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=4, max_length=200)
    display_name: str | None = Field(default=None, max_length=160)


class UserRead(BaseModel):
    id: str
    display_name: str
    role: str  # client | expert | admin
    is_expert: bool  # has an expert profile (verified or not)
    is_verified_expert: bool  # may accept deals
    expert_id: str | None = None
    expert_status: str | None = None  # pending | approved | rejected | None
    created_at: datetime


class BecomeExpertRequest(BaseModel):
    """Apply to become an expert (FRONTEND.md §6). Creates a PENDING profile.

    ``category_label`` is optional — when omitted it is taken from the category.
    ``documents`` are URLs of files uploaded via ``POST /uploads`` (passport,
    diploma, licence, etc.) that the admin reviews before verifying.
    """

    name: str = Field(min_length=2, max_length=160)
    category: str = Field(min_length=1, max_length=40)
    category_label: str | None = Field(default=None, max_length=120)
    specializations: list[str] = Field(default_factory=list)
    experience_years: int = Field(default=0, ge=0, le=80)
    hourly_rate: int = Field(default=0, ge=0, le=100_000_000)
    bio: str = Field(default="", max_length=4000)
    response_time: str = Field(default="", max_length=80)
    avatar: str = Field(default="", max_length=400)
    documents: list[str] = Field(default_factory=list, max_length=20)


class ExpertDocumentsRequest(BaseModel):
    """Attach more verification documents; resets status to ``pending``."""

    documents: list[str] = Field(min_length=1, max_length=20)


class RejectRequest(BaseModel):
    reason: str = Field(default="", max_length=2000)


class ExpertApplicationRead(BaseModel):
    """Admin view of an expert profile / verification application."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    name: str
    category: str
    category_label: str
    verification_status: str
    verification_note: str | None = None
    documents: list[Any] = []
    specializations: list[Any] = []
    experience_years: int
    hourly_rate: int
    bio: str
    is_verified: bool
