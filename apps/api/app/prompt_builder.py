"""Compose the final prompt string sent to the video model.

Unlike an SVD-style product where the prompt is mostly cosmetic metadata,
here the final prompt is a first-class input to the Wan pipeline. So we:
  - keep it compact (no long prompt-stuffing)
  - structure it as: <user prompt> + <style hint> + <motion hint>
  - also return a sensible default negative prompt (overridable by the caller)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


STYLE_HINTS: dict[str, str] = {
    "cinematic": "cinematic lighting, filmic composition, dramatic atmosphere",
    "realistic": "natural realism, detailed textures, believable environment",
    "anime": "anime-inspired visual style, stylized motion, expressive framing",
    "dreamy": "soft lighting, surreal mood, ethereal atmosphere",
}

MOTION_HINTS: dict[str, str] = {
    "static_push": "slow push-in, subtle camera movement",
    "slow_pan": "gentle lateral camera pan",
    "orbit": "light orbit motion, mild parallax",
    "dramatic_motion": "stronger motion, more dynamic camera energy",
}

DEFAULT_NEGATIVE_PROMPT = (
    "low quality, blurry, distorted, deformed, extra limbs, bad anatomy, "
    "text watermark, static image, flickering, washed out"
)


@dataclass
class BuiltPrompt:
    prompt: str
    negative_prompt: str


def build_prompt(
    user_prompt: str,
    style_preset: Optional[str] = None,
    motion_preset: Optional[str] = None,
    user_negative_prompt: Optional[str] = None,
) -> BuiltPrompt:
    """Combine the raw user prompt with compact style + motion hints.

    If `user_negative_prompt` is provided, it overrides the default negative prompt.
    """
    parts: list[str] = [user_prompt.strip().rstrip(".")]

    if style_preset and style_preset in STYLE_HINTS:
        parts.append(STYLE_HINTS[style_preset])
    if motion_preset and motion_preset in MOTION_HINTS:
        parts.append(MOTION_HINTS[motion_preset])

    final = ". ".join(p for p in parts if p) + "."
    negative = user_negative_prompt.strip() if user_negative_prompt and user_negative_prompt.strip() else DEFAULT_NEGATIVE_PROMPT
    return BuiltPrompt(prompt=final, negative_prompt=negative)
