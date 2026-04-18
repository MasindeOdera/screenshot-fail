"""Disk storage helpers for uploads and generated outputs.

We:
  - sanitize filenames by generating a fresh UUID per upload
  - enforce extension + size constraints
  - expose helpers that return public URLs FastAPI will serve via StaticFiles
"""
from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Tuple

from PIL import Image

from .config import settings


def _ext_ok(filename: str) -> bool:
    return os.path.splitext(filename.lower())[1] in settings.allowed_image_extensions


async def save_upload(upload_bytes: bytes, original_filename: str) -> Tuple[str, Path, int, int]:
    """Persist an uploaded image to disk. Returns (stored_filename, full_path, width, height).

    Validates extension + size. Raises ValueError on any problem so the route
    handler can translate to a clean 4xx.
    """
    if not original_filename:
        raise ValueError("missing filename")
    if not _ext_ok(original_filename):
        raise ValueError(f"unsupported file extension (allowed: {settings.allowed_image_extensions})")
    if len(upload_bytes) > settings.max_upload_bytes:
        raise ValueError(f"file too large (> {settings.max_upload_bytes} bytes)")

    ext = os.path.splitext(original_filename.lower())[1]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    full_path = settings.uploads_dir / stored_name

    # Write bytes
    full_path.write_bytes(upload_bytes)

    # Validate it's actually a decodable image and capture dims.
    try:
        with Image.open(full_path) as im:
            im.verify()
        with Image.open(full_path) as im:
            width, height = im.size
    except Exception as e:
        # Clean up corrupt file
        try:
            full_path.unlink()
        except OSError:
            pass
        raise ValueError(f"uploaded file is not a valid image: {e}") from e

    return stored_name, full_path, width, height


def public_upload_url(stored_filename: str) -> str:
    """Return the public URL for an uploaded image."""
    return f"{settings.public_media_base}/media/uploads/{stored_filename}"


def public_output_url(filename: str) -> str:
    """Return the public URL for a generated asset (video or thumbnail)."""
    return f"{settings.public_media_base}/media/outputs/{filename}"
