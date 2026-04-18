"""POST /uploads — accept an image, sanitize it, persist to /data/uploads."""
from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile
from sqlmodel import Session

from ..db import get_session
from ..models import ImageAsset
from ..schemas import UploadResponse
from ..storage import public_upload_url, save_upload

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...)) -> UploadResponse:
    contents = await file.read()
    try:
        stored_name, _path, width, height = await save_upload(
            contents, file.filename or "upload.png"
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    asset = ImageAsset(
        filename=stored_name,
        original_filename=file.filename,
        content_type=file.content_type,
        width=width,
        height=height,
        size_bytes=len(contents),
    )
    with get_session() as session:  # type: Session
        session.add(asset)
        session.commit()
        session.refresh(asset)

    return UploadResponse(
        imageId=asset.id,
        url=public_upload_url(stored_name),
        width=width,
        height=height,
    )
