"""POST /generate — create a job row, build the final prompt, enqueue on Redis."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from sqlmodel import Session

from ..db import get_session
from ..models import GenerationJob, ImageAsset, JobStatus
from ..prompt_builder import build_prompt
from ..queue import enqueue_job
from ..schemas import CreateJobRequest, CreateJobResponse
from ..storage import public_upload_url

router = APIRouter(prefix="/generate", tags=["generate"])


@router.post("", response_model=CreateJobResponse)
def create_generation_job(payload: CreateJobRequest) -> CreateJobResponse:
    with get_session() as session:  # type: Session
        image = session.get(ImageAsset, payload.imageId)
        if image is None:
            raise HTTPException(status_code=404, detail="image not found")

        built = build_prompt(
            user_prompt=payload.prompt,
            style_preset=payload.stylePreset,
            motion_preset=payload.motionPreset,
            user_negative_prompt=payload.negativePrompt,
        )

        job = GenerationJob(
            image_id=image.id,
            prompt=built.prompt,
            style_preset=payload.stylePreset,
            motion_preset=payload.motionPreset,
            aspect_ratio=payload.aspectRatio,
            duration_seconds=payload.durationSeconds,
            seed=payload.seed,
            # advanced knobs
            negative_prompt=built.negative_prompt,
            guidance_scale=payload.guidanceScale,
            num_inference_steps=payload.numInferenceSteps,
            num_frames=payload.numFrames,
            status=JobStatus.QUEUED,
            input_image_url=public_upload_url(image.filename),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        session.add(job)
        session.commit()
        session.refresh(job)
        job_id = job.id

    try:
        enqueue_job(job_id)
    except Exception as e:
        with get_session() as session:
            j = session.get(GenerationJob, job_id)
            if j:
                j.status = JobStatus.FAILED
                j.error_message = f"failed to enqueue job: {e}"
                j.updated_at = datetime.utcnow()
                session.add(j)
                session.commit()
        raise HTTPException(status_code=503, detail="queue unavailable") from e

    return CreateJobResponse(jobId=job_id, status=JobStatus.QUEUED)
