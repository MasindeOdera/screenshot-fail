"""Centralised configuration for the API service.

All env vars live here so they aren't scattered across route handlers.
"""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Connection strings
    database_url: str = "sqlite:////data/app.db"
    redis_url: str = "redis://redis:6379/0"

    # Local disk storage
    data_dir: str = "/data"

    # Public base URL used when constructing media URLs returned to the client.
    # In docker-compose this is http://localhost:8000 by default.
    public_media_base: str = "http://localhost:8000"

    # Upload validation
    allowed_image_extensions: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".webp")
    max_upload_bytes: int = 15 * 1024 * 1024  # 15 MB

    # Redis queue name (must match the worker's subscription).
    job_queue_name: str = "video_generation_jobs"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def uploads_dir(self) -> Path:
        return Path(self.data_dir) / "uploads"

    @property
    def outputs_dir(self) -> Path:
        return Path(self.data_dir) / "outputs"


settings = Settings()

# Make sure data directories exist early so FastAPI.StaticFiles can mount them.
settings.uploads_dir.mkdir(parents=True, exist_ok=True)
settings.outputs_dir.mkdir(parents=True, exist_ok=True)
