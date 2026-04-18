"""Worker entrypoint.

Responsibilities:
  - subscribe to the shared Redis queue (`video_generation_jobs`)
  - load the Wan generator once (lazy, then reused)
  - on each job: preprocess → infer → thumbnail → write DB status
  - store error messages for failed jobs so the UI can show them

This process is intentionally single-threaded: a video model holds a lot of
VRAM and running two at once on one GPU is usually slower than sequential.
"""
from __future__ import annotations

import json
import logging
import os
import signal
import traceback
from datetime import datetime
from pathlib import Path

import redis
from sqlmodel import Session, SQLModel, create_engine

from .config import settings
from .ffmpeg_service import extract_thumbnail
from .generator_base import BaseVideoGenerator, GenerationRequest
from .generator_stub import StubVideoGenerator
from .image_preprocess import load_and_preprocess, pick_resolution


def _make_generator() -> BaseVideoGenerator:
    """Pick the adapter based on env.

    Resolution order (first match wins):
      USE_STUB_GENERATOR=1    -> CPU-only ffmpeg Ken-Burns fallback (no GPU)
      USE_SVD_GENERATOR=1     -> Stable Video Diffusion FALLBACK (image animation,
                                 prompt is ignored \u2014 see generator_svd.py)
      (default)               -> WanVideoGenerator (diffusion, prompt+image, GPU)
    """
    log_ = logging.getLogger("worker")
    if os.environ.get("USE_STUB_GENERATOR", "").strip() in ("1", "true", "yes"):
        log_.warning("USE_STUB_GENERATOR is set \u2014 using StubVideoGenerator fallback")
        return StubVideoGenerator()
    if os.environ.get("USE_SVD_GENERATOR", "").strip() in ("1", "true", "yes"):
        log_.warning(
            "USE_SVD_GENERATOR is set \u2014 using Stable Video Diffusion FALLBACK. "
            "Note: prompt is NOT meaningfully used by SVD."
        )
        from .generator_svd import StableVideoDiffusionGenerator
        return StableVideoDiffusionGenerator()
    # Imported lazily so the stub path doesn't need torch/diffusers installed.
    from .generator_wan import WanVideoGenerator
    return WanVideoGenerator()

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
log = logging.getLogger("worker")


# ----- DB -----
# We reuse the same SQLite file the API writes to (shared /data volume).
# We import the API's model module by re-declaring compatible SQLModel rows
# here would be awkward — instead we just talk raw SQL via SQLModel.
_engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)


# We import the API's models lazily because they live in a sibling package that
# isn't on this container's path. Instead we copy a minimal SQLModel here that
# maps to the same table. Keeping columns in sync with apps/api/app/models.py.
from typing import Optional
from sqlmodel import Field


class GenerationJob(SQLModel, table=True):
    __tablename__ = "generationjob"

    id: str = Field(primary_key=True)
    image_id: str
    prompt: str
    style_preset: Optional[str] = None
    motion_preset: Optional[str] = None
    aspect_ratio: Optional[str] = None
    duration_seconds: Optional[float] = None
    seed: Optional[int] = None
    # Advanced knobs \u2014 may be None (fall back to worker config defaults).
    negative_prompt: Optional[str] = None
    guidance_scale: Optional[float] = None
    num_inference_steps: Optional[int] = None
    num_frames: Optional[int] = None
    status: str = "queued"
    input_image_url: Optional[str] = None
    output_video_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ImageAsset(SQLModel, table=True):
    __tablename__ = "imageasset"

    id: str = Field(primary_key=True)
    filename: str
    original_filename: Optional[str] = None
    content_type: Optional[str] = None
    width: int
    height: int
    size_bytes: int
    created_at: datetime = Field(default_factory=datetime.utcnow)


def _public_output_url(filename: str) -> str:
    # The API is responsible for making URLs public; the worker just writes
    # files into /data/outputs and stores the relative filename-based URL.
    # We default to a path the API's StaticFiles mount will resolve.
    base = os.environ.get("PUBLIC_MEDIA_BASE", "http://localhost:8000")
    return f"{base}/media/outputs/{filename}"


def _update_job(job_id: str, **fields) -> None:
    fields["updated_at"] = datetime.utcnow()
    with Session(_engine) as session:
        job = session.get(GenerationJob, job_id)
        if job is None:
            log.warning("job %s disappeared while processing", job_id)
            return
        for k, v in fields.items():
            setattr(job, k, v)
        session.add(job)
        session.commit()


def _load_job(job_id: str) -> Optional[GenerationJob]:
    with Session(_engine) as session:
        return session.get(GenerationJob, job_id)


def _load_image(image_id: str) -> Optional[ImageAsset]:
    with Session(_engine) as session:
        return session.get(ImageAsset, image_id)


# ----- Main loop -----

def run() -> None:
    log.info("worker starting. queue=%s redis=%s", settings.job_queue_name, settings.redis_url)

    # Ensure tables exist — the API creates them but in case the worker starts
    # first, this is safe and idempotent.
    SQLModel.metadata.create_all(_engine)

    r = redis.Redis.from_url(settings.redis_url, decode_responses=True)

    # Lazy-load the generator. Loading happens on the first job so worker
    # startup stays fast and failures bubble up per-job rather than on boot.
    generator: Optional[BaseVideoGenerator] = None

    stop = False

    def _handle_signal(signum, _frame):  # noqa: ANN001
        nonlocal stop
        log.info("received signal %s, shutting down after current job", signum)
        stop = True

    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    while not stop:
        # BLPOP blocks until a job is enqueued (5 second poll so we can exit).
        popped = r.blpop(settings.job_queue_name, timeout=5)
        if popped is None:
            continue
        _, raw = popped

        try:
            payload = json.loads(raw)
            job_id = payload["jobId"]
        except Exception:  # noqa: BLE001
            log.exception("invalid payload %r; dropping", raw)
            continue

        log.info("picked up job %s", job_id)
        try:
            if generator is None:
                log.info("lazy-loading generator (first job)")
                generator = _make_generator()
                generator.load()

            _process_job(generator, job_id)
        except Exception as e:  # noqa: BLE001
            tb = traceback.format_exc()
            log.exception("job %s failed: %s", job_id, e)
            _update_job(
                job_id,
                status="failed",
                error_message=f"{e}\n\n{tb}",
            )


def _process_job(generator: BaseVideoGenerator, job_id: str) -> None:
    job = _load_job(job_id)
    if job is None:
        log.warning("job %s not found in DB; skipping", job_id)
        return

    _update_job(job_id, status="processing", error_message=None)

    image_row = _load_image(job.image_id)
    if image_row is None:
        raise RuntimeError(f"image {job.image_id} referenced by job {job_id} not found")

    # 1. Preprocess the source image to the right target resolution.
    src_path = Path(settings.uploads_dir) / image_row.filename
    w, h = pick_resolution(
        job.aspect_ratio,
        default=(settings.default_width, settings.default_height),
    )
    image = load_and_preprocess(str(src_path), target_size=(w, h))

    # 2. Build the generation request.
    # Fall back to worker config defaults when per-job values weren't provided.
    worker_default_negative = (
        "low quality, blurry, distorted, deformed, extra limbs, bad anatomy, "
        "text watermark, static image, flickering, washed out"
    )
    negative_prompt = job.negative_prompt or worker_default_negative
    num_frames = int(job.num_frames) if job.num_frames else settings.num_frames
    num_inference_steps = (
        int(job.num_inference_steps) if job.num_inference_steps else settings.num_inference_steps
    )
    guidance_scale = (
        float(job.guidance_scale) if job.guidance_scale is not None else settings.guidance_scale
    )

    req = GenerationRequest(
        prompt=job.prompt,
        negative_prompt=negative_prompt,
        image=image,
        width=w,
        height=h,
        num_frames=num_frames,
        num_inference_steps=num_inference_steps,
        guidance_scale=guidance_scale,
        seed=job.seed,
    )

    # 3. Run inference.
    video_filename = f"{job_id}.mp4"
    video_path = Path(settings.outputs_dir) / video_filename
    generator.generate(req, video_path)

    # 4. Thumbnail.
    thumb_filename = f"{job_id}.jpg"
    thumb_path = Path(settings.outputs_dir) / thumb_filename
    try:
        extract_thumbnail(video_path, thumb_path, at_seconds=0.5)
    except Exception as e:  # noqa: BLE001
        log.warning("thumbnail generation failed, continuing without: %s", e)
        thumb_filename = None  # type: ignore

    # 5. Mark completed and persist output URLs.
    _update_job(
        job_id,
        status="completed",
        output_video_url=_public_output_url(video_filename),
        thumbnail_url=_public_output_url(thumb_filename) if thumb_filename else None,
    )
    log.info("job %s completed", job_id)


if __name__ == "__main__":
    run()
