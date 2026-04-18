"""Stable Video Diffusion adapter. FALLBACK / SIMPLE MODE.

This adapter is intentionally a **fallback**. The main product is Wan
(see generator_wan.py). SVD is wired in because:
  - it's a solid image-animation baseline when Wan weights aren't available,
  - it's helpful for A/B comparisons,
  - it documents, by code, why SVD isn't the main architecture (see README).

Honest caveats:
  - SVD does NOT take a text prompt as meaningful conditioning. It animates an
    input image with some implicit camera/motion controls. We expose `motion
    bucket id` and `fps` as knobs; the `prompt` field is accepted but mostly
    ignored by the model. That is exactly why it is not our primary adapter.

Enable with:
    USE_SVD_GENERATOR=1
(If BOTH USE_STUB_GENERATOR and USE_SVD_GENERATOR are set, the stub wins.)
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Optional

from .generator_base import BaseVideoGenerator, GenerationRequest, GenerationResult

log = logging.getLogger(__name__)

# Default SVD model. Overridable via env so the user can swap to svd-xt etc.
_DEFAULT_SVD_MODEL_ID = "stabilityai/stable-video-diffusion-img2vid-xt"


class StableVideoDiffusionGenerator(BaseVideoGenerator):
    """Stable Video Diffusion Img2Vid. Marked as fallback/simple mode."""

    name = "svd"

    def __init__(self) -> None:
        self._pipe: Optional[Any] = None
        self._model_id = os.environ.get("SVD_MODEL_ID", _DEFAULT_SVD_MODEL_ID)

    def load(self) -> None:
        if self._pipe is not None:
            return
        # Lazy imports — avoid pulling torch for users who only run the stub.
        import torch
        from diffusers import StableVideoDiffusionPipeline

        dtype = torch.float16 if torch.cuda.is_available() else torch.float32
        device = "cuda" if torch.cuda.is_available() else "cpu"
        log.info("[svd] loading %s (dtype=%s, device=%s)", self._model_id, dtype, device)

        pipe = StableVideoDiffusionPipeline.from_pretrained(
            self._model_id, torch_dtype=dtype, variant="fp16" if dtype == torch.float16 else None
        )
        pipe = pipe.to(device)
        for fn_name in ("enable_model_cpu_offload", "enable_vae_slicing", "enable_vae_tiling"):
            fn = getattr(pipe, fn_name, None)
            if callable(fn):
                try:
                    fn()
                except Exception:  # noqa: BLE001
                    pass
        self._pipe = pipe
        log.info("[svd] loaded")

    def generate(self, req: GenerationRequest, out_path: Path) -> GenerationResult:
        assert self._pipe is not None
        import torch
        from diffusers.utils import export_to_video

        device = "cuda" if torch.cuda.is_available() else "cpu"
        generator = None
        if req.seed is not None:
            generator = torch.Generator(device=device).manual_seed(int(req.seed))

        # SVD params. Prompt is intentionally NOT passed — SVD does not use it.
        kwargs = dict(
            image=req.image,
            height=req.height,
            width=req.width,
            num_frames=req.num_frames,
            num_inference_steps=req.num_inference_steps,
            motion_bucket_id=req.extras.get("motion_bucket_id", 127),
            noise_aug_strength=req.extras.get("noise_aug_strength", 0.02),
            fps=req.extras.get("fps", 7),
            generator=generator,
        )
        log.info("[svd] generating (frames=%s, steps=%s, size=%sx%s)",
                 req.num_frames, req.num_inference_steps, req.width, req.height)

        with torch.inference_mode():
            frames = self._pipe(**kwargs).frames[0]

        out_path.parent.mkdir(parents=True, exist_ok=True)
        export_to_video(frames, str(out_path), fps=kwargs["fps"])
        return GenerationResult(video_path=out_path, fps=kwargs["fps"])
