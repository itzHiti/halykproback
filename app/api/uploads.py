"""File upload endpoint (FRONTEND.md §6)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile, status

from app.api.deps import CurrentUserDep, DbSession
from app.schemas.upload import UploadRead
from app.services import uploads as uploads_service

router = APIRouter(prefix="/uploads", tags=["Uploads"])


@router.post("", response_model=UploadRead, status_code=status.HTTP_201_CREATED)
async def upload_file(
    current_user: CurrentUserDep,
    db: DbSession,
    file: Annotated[UploadFile, File()],
    deal_id: Annotated[str | None, Form()] = None,
    message_id: Annotated[str | None, Form()] = None,
) -> UploadRead:
    """Upload a file and link it to a deal/message. Returns metadata + a `url`."""
    data = await file.read()
    upload = uploads_service.save_upload(
        db,
        filename=file.filename or "file",
        content_type=file.content_type or "application/octet-stream",
        data=data,
        deal_id=deal_id,
        message_id=message_id,
    )
    return UploadRead(
        id=upload.id,
        deal_id=upload.deal_id,
        message_id=upload.message_id,
        filename=upload.filename,
        content_type=upload.content_type,
        size=upload.size,
        url=uploads_service.file_url(upload.stored_path),
        created_at=upload.created_at,
    )
