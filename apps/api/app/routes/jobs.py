"""GET /jobs/{job_id} — status polling endpoint consumed by the web app."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlmodel import Session

from ..db import get_session
from ..models import GenerationJob
from ..schemas import JobResponse

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: str) -> JobResponse:
    with get_session() as session:  # type: Session
        job = session.get(GenerationJob, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="job not found")

        return JobResponse(
            id=job.id,
            status=job.status,
            prompt=job.prompt,
            inputImageUrl=job.input_image_url,
            outputVideoUrl=job.output_video_url,
            thumbnailUrl=job.thumbnail_url,
            errorMessage=job.error_message,
        )
