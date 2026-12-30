"""Screen-only perception: OCR prompts, optional opening fallback, place fingerprints."""
from __future__ import annotations

import base64
import io
import time
from typing import Any

from PIL import Image, ImageStat

from .ocr import detect_prompt_text
from .places import fingerprint


def decode_image(shot: dict[str, Any]) -> Image.Image:
    raw = base64.b64decode(shot["image_base64"])
    return Image.open(io.BytesIO(raw)).convert("RGB")


def find_dark_opening(image: Image.Image) -> dict[str, Any] | None:
    """Fallback opening finder: a darker rectangular recess, not the brightest patch."""
    gray = image.convert("L")
    w, h = gray.size
    best = None
    for y0 in range(int(h * 0.12), int(h * 0.55), max(6, h // 24)):
        for x0 in range(int(w * 0.18), int(w * 0.72), max(6, w // 24)):
            x1 = min(w - 1, x0 + max(16, w // 9))
            y1 = min(h - 1, y0 + max(20, h // 6))
            patch = gray.crop((x0, y0, x1, y1))
            mean = ImageStat.Stat(patch).mean[0]
            # Prefer darker recesses framed by brighter surround.
            surround = gray.crop((max(0, x0 - 8), max(0, y0 - 8), min(w, x1 + 8), min(h, y1 + 8)))
            smean = ImageStat.Stat(surround).mean[0]
            score = (smean - mean)
            if best is None or score > best["score"]:
                best = {
                    "score": score,
                    "mean": mean,
                    "box": [x0 / w, y0 / h, x1 / w, y1 / h],
                    "cx": ((x0 + x1) / 2) / w,
                    "cy": ((y0 + y1) / 2) / h,
                }
    if not best or best["score"] < 12:
        return None
    return best


def distinctive_box(image: Image.Image) -> list[float]:
    """Pick a textured on-screen rectangle when no named landmark is available."""
    gray = image.convert("L")
    w, h = gray.size
    best = None
    win_w, win_h = max(16, w // 8), max(16, h // 6)
    for y0 in range(int(h * 0.18), int(h * 0.70), max(8, h // 16)):
        for x0 in range(int(w * 0.12), int(w * 0.78), max(8, w // 16)):
            x1, y1 = min(w - 1, x0 + win_w), min(h - 1, y0 + win_h)
            patch = gray.crop((x0, y0, x1, y1))
            score = ImageStat.Stat(patch).stddev[0]
            if best is None or score > best[0]:
                best = (score, [x0 / w, y0 / h, x1 / w, y1 / h])
    if best is None:
        return [0.35, 0.30, 0.55, 0.55]
    return best[1]


def find_road_center(image: Image.Image) -> dict[str, Any] | None:
    """Fallback road: a lower-center textured band, not merely the brightest column."""
    gray = image.convert("L")
    w, h = gray.size
    band = gray.crop((int(w * 0.15), int(h * 0.55), int(w * 0.85), int(h * 0.95)))
    bw, bh = band.size
    best = None
    step = max(1, bw // 16)
    for x in range(0, max(1, bw - step), step):
        sl = band.crop((x, 0, min(bw, x + step * 2), bh))
        stat = ImageStat.Stat(sl)
        # Roads are mid-luminance and textured, not sun glare.
        if 40 <= stat.mean[0] <= 170 and stat.stddev[0] > 12:
            score = stat.stddev[0]
            if best is None or score > best["score"]:
                cx = (int(w * 0.15) + x + step) / w
                best = {"cx": cx, "score": score, "box": [max(0.05, cx - 0.10), 0.58, min(0.95, cx + 0.10), 0.90]}
    return best


class Perception:
    def __init__(self) -> None:
        self.sample_intervals_ms: list[float] = []
        self._last_sample_at: float | None = None

    def observe(self, image: Image.Image) -> dict[str, Any]:
        now = time.perf_counter()
        if self._last_sample_at is not None:
            self.sample_intervals_ms.append((now - self._last_sample_at) * 1000.0)
        self._last_sample_at = now
        prompt = detect_prompt_text(image)
        opening = find_dark_opening(image)
        road = find_road_center(image)
        fp = fingerprint(image)
        return {
            "opening": opening,
            "road": road,
            "prompt": prompt["present"],
            "prompt_text": prompt.get("text") or "",
            "prompt_detail": prompt,
            "signature": fp["dhash"],
            "fingerprint": fp,
        }
