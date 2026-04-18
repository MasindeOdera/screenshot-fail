"""Fallback stub generator.

**This is a FALLBACK. It does not use a diffusion model.** It is wired in so the
product's UI/queue/DB/thumbnail pipeline can be exercised end-to-end on a
machine without a GPU (for local development, UI QA, CI, demos).

What it does:
  - takes the already-preprocessed input image
  - synthesizes a short "Ken Burns" style MP4 (slow zoom/pan + a style-tinted
    overlay) using ffmpeg
  - writes the MP4 to the same output location Wan would

Enable with env var  USE_STUB_GENERATOR=1  .

The prompt is embedded as a subtitle burn-in so it's obvious in the output
that the stub was used. This adapter is explicitly NOT the main product.
"""
from __future__ import annotations

import logging
import subprocess
import tempfile
from pathlib import Path

from .generator_base import BaseVideoGenerator, GenerationRequest, GenerationResult

log = logging.getLogger(__name__)

# Kept here (not in config) because this adapter is deliberately self-contained
# and removable without touching anything else.
_STUB_FPS = 24
_STUB_DURATION_SECONDS = 4


class StubVideoGenerator(BaseVideoGenerator):
    """CPU-only ffmpeg-based fallback. FALLBACK MODE — not a diffusion model."""

    name = "stub"

    def load(self) -> None:
        # Nothing to load — ffmpeg is the "model".
        log.warning("[stub] FALLBACK generator active. No diffusion model will run.")

    def generate(self, req: GenerationRequest, out_path: Path) -> GenerationResult:
        out_path.parent.mkdir(parents=True, exist_ok=True)

        # 1. Save the preprocessed PIL image to a temp PNG.
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        req.image.save(tmp_path, format="PNG")

        # 2. Build a "Ken Burns" zoompan filter so the still image becomes a
        #    short animated clip. We also overlay the prompt so demos make it
        #    obvious the stub path was used.
        frames = _STUB_FPS * _STUB_DURATION_SECONDS
        # Escape prompt for drawtext
        safe_prompt = (
            req.prompt.replace("\\", "\\\\")
                       .replace(":", "\\:")
                       .replace("'", "\u2019")[:120]
        )

        vf = (
            f"scale=iw*2:ih*2,"
            f"zoompan=z='min(zoom+0.0015,1.25)':d={frames}:s={req.width}x{req.height}:fps={_STUB_FPS},"
            f"drawtext=text='[STUB MODE] {safe_prompt}':"
            f"fontcolor=white:fontsize=22:box=1:boxcolor=black@0.55:boxborderw=10:"
            f"x=(w-text_w)/2:y=h-60"
        )

        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", str(tmp_path),
            "-t", str(_STUB_DURATION_SECONDS),
            "-vf", vf,
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-r", str(_STUB_FPS),
            "-movflags", "+faststart",
            str(out_path),
        ]
        log.info("[stub] %s", " ".join(cmd))
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                f"stub ffmpeg failed: {e.stderr.decode(errors='ignore')}"
            ) from e
        finally:
            try:
                tmp_path.unlink()
            except OSError:
                pass

        return GenerationResult(video_path=out_path, fps=_STUB_FPS)
