"""SQLModel tables for images and generation jobs."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


def _new_id() -> str:
    return str(uuid.uuid4())


class ImageAsset(SQLModel, table=True):
    """An uploaded source image that can be referenced by one or more jobs."""

    id: str = Field(default_factory=_new_id, primary_key=True)
    filename: str
    original_filename: Optional[str] = None
    content_type: Optional[str] = None
    width: int
    height: int
    size_bytes: int
    created_at: datetime = Field(default_factory=datetime.utcnow)


class JobStatus(str):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class GenerationJob(SQLModel, table=True):
    """A single video-generation request tracked through the queue."""

    id: str = Field(default_factory=_new_id, primary_key=True)

    image_id: str = Field(foreign_key="imageasset.id", index=True)

    # Prompting
    prompt: str
    style_preset: Optional[str] = None
    motion_preset: Optional[str] = None
    aspect_ratio: Optional[str] = None          # e.g. "16:9", "9:16", "1:1"
    duration_seconds: Optional[float] = None
    seed: Optional[int] = None

    # Advanced knobs — all optional; None means "use worker defaults from config".
    negative_prompt: Optional[str] = None
    guidance_scale: Optional[float] = None
    num_inference_steps: Optional[int] = None
    num_frames: Optional[int] = None

    # Lifecycle
    status: str = Field(default=JobStatus.QUEUED, index=True)

    input_image_url: Optional[str] = None
    output_video_url: Optional[str] = None
    thumbnail_url: Optional[str] = None

    error_message: Optional[str] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
