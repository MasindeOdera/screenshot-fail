"""Wan video generator adapter.

Implementation strategy (per the product spec):
  1. Try the Wan TI2V pipeline from Hugging Face Diffusers. That's the family
     that treats BOTH text prompt and input image as conditioning — which is
     exactly what this product needs.
  2. If the installed Diffusers version doesn't expose a straightforward
     TI2V pipeline for the configured model, fall back to `WanImageToVideoPipeline`
     on a currently supported Wan I2V model.
  3. Model id is controlled by env vars (see worker/app/config.py) so it can be
     swapped without code changes.

Honest note:
   The prompt is a meaningful generation input, not metadata. We do not claim
   exact prompt obedience — diffusion is probabilistic — but prompt is forwarded
   to the pipeline as a first-class argument, together with the input image.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Optional

import torch
from diffusers.utils import export_to_video

from .config import settings
from .generator_base import BaseVideoGenerator, GenerationRequest, GenerationResult

log = logging.getLogger(__name__)


_DTYPE_MAP = {
    "float16": torch.float16,
    "bfloat16": torch.bfloat16,
    "float32": torch.float32,
}


def _resolve_dtype(name: str) -> torch.dtype:
    return _DTYPE_MAP.get(name.lower(), torch.bfloat16)


class WanVideoGenerator(BaseVideoGenerator):
    """Adapter around Diffusers' Wan pipelines.

    Supports two loading paths:
      - primary: whichever Wan pipeline cleanly matches `settings.wan_model_id`
      - fallback: `WanImageToVideoPipeline` on `settings.wan_fallback_model_id`
    """

    name = "wan"

    def __init__(self) -> None:
        self._pipe: Optional[Any] = None
        self._loaded_model_id: Optional[str] = None
        self._dtype: torch.dtype = _resolve_dtype(settings.wan_dtype)

    # ---------- load ----------

    def load(self) -> None:
        """Lazily load the Wan pipeline. Called once per worker process."""
        if self._pipe is not None:
            return

        primary = settings.wan_model_id
        fallback = settings.wan_fallback_model_id

        # Try primary first, then fallback. We do NOT catch import errors only;
        # model download / init errors are also caught so we can degrade.
        last_err: Optional[Exception] = None
        for candidate in (primary, fallback):
            if not candidate:
                continue
            try:
                log.info("[wan] attempting to load %s", candidate)
                self._pipe = self._load_pipeline_for(candidate)
                self._loaded_model_id = candidate
                log.info("[wan] loaded %s successfully", candidate)
                return
            except Exception as e:  # noqa: BLE001
                log.warning("[wan] failed to load %s: %s", candidate, e)
                last_err = e

        raise RuntimeError(
            f"could not load any Wan model (primary={primary}, fallback={fallback}): {last_err}"
        )

    def _load_pipeline_for(self, model_id: str):
        """Pick the best Diffusers pipeline class available for this model id.

        We prefer the image-to-video pipeline because the whole point of this
        product is image + prompt conditioning.
        """
        # Imported lazily so the worker can still start even if diffusers is
        # slow to import.
        from diffusers import DiffusionPipeline  # type: ignore

        # Try the explicit image-to-video pipeline first (best for our use case).
        try:
            from diffusers import WanImageToVideoPipeline  # type: ignore
        except ImportError:
            WanImageToVideoPipeline = None  # type: ignore

        try:
            # Newer Diffusers also exposes WanPipeline for T2V-only — not ideal here.
            from diffusers import WanPipeline  # type: ignore
        except ImportError:
            WanPipeline = None  # type: ignore

        device = "cuda" if torch.cuda.is_available() else "cpu"

        # Preference order:
        #   1. WanImageToVideoPipeline (best match: image + text)
        #   2. DiffusionPipeline.from_pretrained auto-detect
        #   3. WanPipeline (text-only; last resort, we'd lose image conditioning)
        if WanImageToVideoPipeline is not None:
            try:
                pipe = WanImageToVideoPipeline.from_pretrained(
                    model_id, torch_dtype=self._dtype
                )
                pipe = pipe.to(device)
                self._maybe_enable_memory_opts(pipe)
                return pipe
            except Exception as e:  # noqa: BLE001
                log.warning("[wan] WanImageToVideoPipeline failed for %s: %s", model_id, e)

        # Auto-detect from model config
        try:
            pipe = DiffusionPipeline.from_pretrained(model_id, torch_dtype=self._dtype)
            pipe = pipe.to(device)
            self._maybe_enable_memory_opts(pipe)
            return pipe
        except Exception as e:  # noqa: BLE001
            log.warning("[wan] DiffusionPipeline auto-detect failed for %s: %s", model_id, e)

        if WanPipeline is not None:
            # Last resort: text-only. We'll still send the prompt; the image
            # can't be used here. This path is marked as degraded.
            log.warning("[wan] falling back to text-only WanPipeline; image will be ignored")
            pipe = WanPipeline.from_pretrained(model_id, torch_dtype=self._dtype)
            pipe = pipe.to(device)
            self._maybe_enable_memory_opts(pipe)
            return pipe

        raise RuntimeError(f"no compatible Diffusers pipeline for model id {model_id!r}")

    @staticmethod
    def _maybe_enable_memory_opts(pipe) -> None:
        """Turn on memory-saving helpers where the pipeline supports them."""
        for fn_name in ("enable_model_cpu_offload", "enable_vae_slicing", "enable_vae_tiling"):
            fn = getattr(pipe, fn_name, None)
            if callable(fn):
                try:
                    fn()
                except Exception:  # noqa: BLE001
                    pass

    # ---------- generate ----------

    def generate(self, req: GenerationRequest, out_path: Path) -> GenerationResult:
        assert self._pipe is not None, "call load() before generate()"

        # Set up a deterministic generator if a seed was supplied.
        device = "cuda" if torch.cuda.is_available() else "cpu"
        generator = None
        if req.seed is not None:
            generator = torch.Generator(device=device).manual_seed(int(req.seed))

        # Build pipeline kwargs. We pass BOTH the prompt and the image so Wan
        # treats both as conditioning — this is the core product requirement.
        kwargs: dict[str, Any] = {
            "prompt": req.prompt,
            "negative_prompt": req.negative_prompt,
            "image": req.image,
            "height": req.height,
            "width": req.width,
            "num_frames": req.num_frames,
            "num_inference_steps": req.num_inference_steps,
            "guidance_scale": req.guidance_scale,
            "generator": generator,
        }
        # Some pipelines don't accept `image` (e.g. text-only fallback). Strip
        # kwargs the loaded pipeline doesn't know about to keep us robust.
        kwargs = self._filter_supported_kwargs(self._pipe, kwargs)

        log.info(
            "[wan] generating (model=%s, frames=%s, steps=%s, size=%sx%s)",
            self._loaded_model_id, req.num_frames, req.num_inference_steps,
            req.width, req.height,
        )

        with torch.inference_mode():
            result = self._pipe(**kwargs)

        # Diffusers returns either `.frames` (list of frames) or a list of video frames.
        frames = getattr(result, "frames", None)
        if frames is None:
            # Some pipelines return a dict-like
            frames = result["frames"] if isinstance(result, dict) else None
        if frames is None:
            raise RuntimeError("pipeline returned no frames")

        # Some pipelines wrap frames in an extra list: [[frame0, frame1, ...]]
        if isinstance(frames, list) and len(frames) == 1 and isinstance(frames[0], list):
            frames = frames[0]

        out_path.parent.mkdir(parents=True, exist_ok=True)
        export_to_video(frames, str(out_path), fps=settings.output_fps)
        return GenerationResult(video_path=out_path, fps=settings.output_fps)

    @staticmethod
    def _filter_supported_kwargs(pipe, kwargs: dict) -> dict:
        """Drop kwargs the specific pipeline's __call__ does not accept.

        This protects us from adapter-specific signature drift without needing
        a version matrix.
        """
        import inspect

        try:
            sig = inspect.signature(pipe.__call__)
            allowed = set(sig.parameters.keys())
        except (TypeError, ValueError):
            return kwargs
        return {k: v for k, v in kwargs.items() if k in allowed or k == "generator"}
