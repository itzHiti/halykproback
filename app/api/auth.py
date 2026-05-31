"""Auth endpoints: registration + token issuance (full registration model)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import DbSession
from app.core.security import create_access_token
from app.schemas.common import TokenResponse
from app.schemas.user import RegisterRequest
from app.services import users as users_service
from app.services.errors import ValidationError

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: DbSession) -> TokenResponse:
    """Create an account (default role ``client``) and return a Bearer JWT.

    ``username`` becomes the user id / JWT subject; ``password`` is hashed and
    stored. Returns ``409`` if the username is already taken. The returned token
    logs the new user in immediately. Send it as ``Authorization: Bearer <token>``.
    """
    user = users_service.register(
        db, payload.username.strip(), payload.password, payload.display_name
    )
    return TokenResponse(access_token=create_access_token(subject=user.id))


@router.post("/token", response_model=TokenResponse)
def issue_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession
) -> TokenResponse:
    """Log in and issue a Bearer JWT.

    Submit the ``user_id`` in the ``username`` field and the password set at
    registration. The password is verified against the stored hash — unknown users
    or wrong passwords get ``401``. Register first via ``POST /auth/register``.
    Send the returned token as ``Authorization: Bearer <token>`` on protected
    endpoints (in Swagger, click **Authorize**).
    """
    user_id = form_data.username.strip()
    if not user_id:
        raise ValidationError("username (user_id) is required")
    users_service.authenticate(db, user_id, form_data.password)
    return TokenResponse(access_token=create_access_token(subject=user_id))
