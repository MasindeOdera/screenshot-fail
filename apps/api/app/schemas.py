"""Request/response schemas. Strictly typed so the Next.js client can trust them."""
from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


# ---------- Uploads ----------


class UploadResponse(BaseModel):
    imageId: str
    url: str
    width: int
    height: int


# ---------- Generate ----------


class CreateJobRequest(BaseModel):
    imageId: str
    prompt: str = Field(min_length=1, max_length=2000)
    stylePreset: Optional[str] = None
    motionPreset: Optional[str] = None
    aspectRatio: Optional[str] = "16:9"
    durationSeconds: Optional[float] = 4.0
    seed: Optional[int] = None

    # Advanced (optional) — surfaced in the UI via an "Advanced" drawer.
    negativePrompt: Optional[str] = Field(default=None, max_length=2000)
    guidanceScale: Optional[float] = Field(default=None, ge=0, le=30)
    numInferenceSteps: Optional[int] = Field(default=None, ge=1, le=200)
    numFrames: Optional[int] = Field(default=None, ge=8, le=256)


class CreateJobResponse(BaseModel):
    jobId: str
    status: str


# ---------- Jobs ----------


class JobResponse(BaseModel):
    id: str
    status: str
    prompt: str
    inputImageUrl: Optional[str] = None
    outputVideoUrl: Optional[str] = None
    thumbnailUrl: Optional[str] = None
    errorMessage: Optional[str] = None
