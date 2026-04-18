"""ffmpeg helpers.

Only responsibility: given a generated MP4, write a JPG thumbnail next to it.
Isolated here so the rest of the worker doesn't shell out to ffmpeg directly.
"""
from __future__ import annotations

import logging
import subprocess
from pathlib import Path

log = logging.getLogger(__name__)


def extract_thumbnail(video_path: Path, thumbnail_path: Path, at_seconds: float = 0.5) -> Path:
    """Capture a single JPG frame from the video and save it as the thumbnail.

    `at_seconds` picks a time offset that usually looks better than frame 0
    (which tends to look static on image-anchored video models).
    """
    thumbnail_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{at_seconds:.2f}",
        "-i", str(video_path),
        "-frames:v", "1",
        "-q:v", "3",
        str(thumbnail_path),
    ]
    log.info("[ffmpeg] %s", " ".join(cmd))
    try:
        subprocess.run(cmd, check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        log.warning("[ffmpeg] failed: %s", e.stderr.decode(errors="ignore"))
        # As a last resort, copy the first frame via imageio rather than crash the job.
        try:
            import imageio.v3 as iio
            frame = iio.imread(str(video_path), index=0)
            iio.imwrite(str(thumbnail_path), frame)
        except Exception as e2:  # noqa: BLE001
            raise RuntimeError(f"thumbnail extraction failed: {e}; {e2}") from e2
    return thumbnail_path
