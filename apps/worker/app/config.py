"""Centralised worker config.

All tunables live here so we can swap models, dtypes, resolutions, frame
counts, and so on without editing the generator code.
"""
from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    # --- Infra ---
    database_url: str = "sqlite:////data/app.db"
    redis_url: str = "redis://redis:6379/0"
    data_dir: str = "/data"
    job_queue_name: str = "video_generation_jobs"

    # --- Model selection (swappable via env) ---
    # Primary: Wan2.2 TI2V-5B, which supports text + image conditioning.
    wan_model_id: str = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
    # Fallback: a smaller/stable Wan I2V model that's historically easier to load.
    wan_fallback_model_id: str = "Wan-AI/Wan2.1-I2V-14B-480P-Diffusers"

    # Torch dtype used at pipeline load time. bfloat16 is safest on modern GPUs.
    wan_dtype: str = "bfloat16"

    # --- Generation tuning (centralised so future UI can expose them) ---
    # Frame count (final number depends on model; Wan generally uses 81 for ~5s@16fps).
    num_frames: int = 81
    # Output fps when we export to MP4.
    output_fps: int = 16
    # Classifier-free guidance scale for text conditioning.
    guidance_scale: float = 5.0
    # Number of diffusion steps.
    num_inference_steps: int = 40
    # Default resolution when aspect ratio / model doesn't force it.
    default_width: int = 704
    default_height: int = 480

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def uploads_dir(self) -> Path:
        return Path(self.data_dir) / "uploads"

    @property
    def outputs_dir(self) -> Path:
        return Path(self.data_dir) / "outputs"


settings = WorkerSettings()
settings.outputs_dir.mkdir(parents=True, exist_ok=True)
