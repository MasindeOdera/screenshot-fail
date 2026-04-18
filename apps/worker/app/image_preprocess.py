"""Image preprocessing before inference.

Kept in its own module so:
  - aspect-ratio / resize rules are explicit and auditable
  - swapping models later (different required input size) is a one-file change
"""
from __future__ import annotations

from typing import Tuple

from PIL import Image

# Aspect ratio string -> (w, h) bucket. These are conservative, GPU-friendly
# bucket sizes that Wan-family pipelines handle well.
ASPECT_BUCKETS: dict[str, Tuple[int, int]] = {
    "16:9": (704, 400),
    "9:16": (400, 704),
    "1:1": (512, 512),
    "4:3": (640, 480),
    "3:4": (480, 640),
}


def pick_resolution(aspect_ratio: str | None, default: Tuple[int, int]) -> Tuple[int, int]:
    """Return the (w, h) bucket for the requested aspect ratio."""
    if aspect_ratio and aspect_ratio in ASPECT_BUCKETS:
        return ASPECT_BUCKETS[aspect_ratio]
    return default


def _round_to_multiple(x: int, m: int = 16) -> int:
    return max(m, (x // m) * m)


def load_and_preprocess(
    image_path: str,
    target_size: Tuple[int, int],
) -> Image.Image:
    """Load an image from disk, convert to RGB, center-crop to target aspect,
    then resize to `target_size`.

    Center-cropping (instead of squishing) preserves the subject's proportions.
    """
    img = Image.open(image_path).convert("RGB")

    tw, th = target_size
    tw, th = _round_to_multiple(tw), _round_to_multiple(th)

    # Center-crop to target aspect ratio, then resize.
    src_w, src_h = img.size
    src_aspect = src_w / src_h
    tgt_aspect = tw / th

    if src_aspect > tgt_aspect:
        # source is too wide → crop horizontally
        new_w = int(src_h * tgt_aspect)
        left = (src_w - new_w) // 2
        img = img.crop((left, 0, left + new_w, src_h))
    elif src_aspect < tgt_aspect:
        # source is too tall → crop vertically
        new_h = int(src_w / tgt_aspect)
        top = (src_h - new_h) // 2
        img = img.crop((0, top, src_w, top + new_h))

    img = img.resize((tw, th), Image.LANCZOS)
    return img
