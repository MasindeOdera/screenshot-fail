"""Abstract generator interface.

Every concrete model adapter (Wan, Wan-I2V, SVD, future models) implements
`BaseVideoGenerator`. The worker loop is adapter-agnostic.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from PIL import Image


@dataclass
class GenerationRequest:
    """Everything a model needs to generate one clip.

    Kept deliberately explicit so adapters don't reach back into DB rows.
    """

    prompt: str                      # already-composed prompt from the API side
    negative_prompt: str              # worker-side default, swappable
    image: Image.Image               # preprocessed PIL image
    width: int
    height: int
    num_frames: int
    num_inference_steps: int
    guidance_scale: float
    seed: Optional[int] = None
    extras: dict = field(default_factory=dict)  # model-specific knobs


@dataclass
class GenerationResult:
    """Adapter output.

    We return a path to an MP4 on disk so the worker can thumbnail it
    uniformly with ffmpeg regardless of adapter.
    """

    video_path: Path
    fps: int


class BaseVideoGenerator(ABC):
    """Interface all video model adapters must implement.

    Concrete adapters are expected to:
      - lazily load their model ONCE per process
      - reuse it across jobs
      - accept prompt + image as first-class conditioning
    """

    name: str = "base"

    @abstractmethod
    def load(self) -> None:
        """Load model weights into memory. Called once per process."""

    @abstractmethod
    def generate(self, req: GenerationRequest, out_path: Path) -> GenerationResult:
        """Run inference and write an MP4 to `out_path`."""
