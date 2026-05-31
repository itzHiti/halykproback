"""File upload service (FRONTEND.md §6).

Binaries are written to ``settings.uploads_dir`` and served as static files under
``/files/{stored_name}``; the row keeps the metadata and optional deal/message link.
"""

from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Upload, new_id
from app.services.errors import ValidationError


def _safe_name(filename: str) -> str:
    base = os.path.basename(filename or "file")
    return base.replace("\\", "_").replace("/", "_").strip() or "file"


def file_url(stored_name: str) -> str:
    return f"/files/{stored_name}"


def save_upload(
    db: Session,
    *,
    filename: str,
    content_type: str,
    data: bytes,
    deal_id: str | None = None,
    message_id: str | None = None,
) -> Upload:
    settings = get_settings()
    if len(data) > settings.max_upload_bytes:
        raise ValidationError("File exceeds the maximum allowed size")
    if not data:
        raise ValidationError("Empty file")

    uploads_dir = Path(settings.uploads_dir)
    uploads_dir.mkdir(parents=True, exist_ok=True)

    upload_id = new_id()
    safe_name = _safe_name(filename)
    stored_name = f"{upload_id}_{safe_name}"
    (uploads_dir / stored_name).write_bytes(data)

    upload = Upload(
        id=upload_id,
        deal_id=deal_id,
        message_id=message_id,
        filename=safe_name,
        content_type=content_type or "application/octet-stream",
        size=len(data),
        stored_path=stored_name,
    )
    db.add(upload)
    db.commit()
    db.refresh(upload)
    return upload
