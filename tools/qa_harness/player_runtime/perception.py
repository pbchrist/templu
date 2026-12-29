"""Fast screen-only perception. No DOM, storage, or hidden coordinates."""
from __future__ import annotations

import base64
import io
import time
from typing import Any

from PIL import Image, ImageStat


def decode_image(shot: dict[str, Any]) -> Image.Image:
    raw = base64.b64decode(shot["image_base64"])
    return Image.open(io.BytesIO(raw)).convert("RGB")


def sample_luminance_grid(image: Image.Image, cols: int = 8, rows: int = 6) -> list[list[float]]:
    gray = image.convert("L")
    w, h = gray.size
    grid: list[list[float]] = []
    for r in range(rows):
        row: list[float] = []
        for c in range(cols):
            box = (int(c * w / cols), int(r * h / rows), int((c + 1) * w / cols), int((r + 1) * h / rows))
            row.append(ImageStat.Stat(gray.crop(box)).mean[0])
        grid.append(row)
    return grid


def find_bright_opening(image: Image.Image) -> dict[str, Any] | None:
    """Locate a brighter doorway-like region in the upper-middle of the frame."""
    gray = image.convert("L")
    w, h = gray.size
    best = None
    for y0 in range(int(h * 0.12), int(h * 0.55), max(4, h // 30)):
        for x0 in range(int(w * 0.15), int(w * 0.75), max(4, w // 30)):
            x1 = min(w - 1, x0 + max(12, w // 10))
            y1 = min(h - 1, y0 + max(16, h // 8))
            patch = gray.crop((x0, y0, x1, y1))
            mean = ImageStat.Stat(patch).mean[0]
            if best is None or mean > best["mean"]:
                best = {
                    "mean": mean,
                    "box": [x0 / w, y0 / h, x1 / w, y1 / h],
                    "cx": ((x0 + x1) / 2) / w,
                    "cy": ((y0 + y1) / 2) / h,
                }
    if not best or best["mean"] < 90:
        return None
    return best


def find_road_center(image: Image.Image) -> dict[str, Any] | None:
    """Follow a lighter road band toward the lower center of an outdoor frame."""
    gray = image.convert("L")
    w, h = gray.size
    band = gray.crop((0, int(h * 0.55), w, int(h * 0.92)))
    bw, bh = band.size
    col_means = []
    step = max(1, bw // 24)
    for x in range(0, bw, step):
        sl = band.crop((x, 0, min(bw, x + step), bh))
        col_means.append((x + step / 2, ImageStat.Stat(sl).mean[0]))
    if not col_means:
        return None
    cx, mean = max(col_means, key=lambda item: item[1])
    if mean < 70:
        return None
    nx = cx / w
    return {"cx": nx, "mean": mean, "box": [max(0.05, nx - 0.08), 0.58, min(0.95, nx + 0.08), 0.88]}


def detect_prompt_band(image: Image.Image) -> bool:
    """Heuristic: a high-contrast HUD band near the bottom often carries [E] prompts."""
    gray = image.convert("L")
    w, h = gray.size
    band = gray.crop((int(w * 0.1), int(h * 0.80), int(w * 0.9), int(h * 0.97)))
    stat = ImageStat.Stat(band)
    return stat.stddev[0] > 28 and stat.mean[0] > 40


def frame_signature(image: Image.Image) -> str:
    small = image.convert("L").resize((16, 10))
    return "".join(f"{p:02x}" for p in small.tobytes())


class Perception:
    def __init__(self) -> None:
        self.sample_intervals_ms: list[float] = []
        self._last_sample_at: float | None = None

    def observe(self, image: Image.Image) -> dict[str, Any]:
        now = time.perf_counter()
        if self._last_sample_at is not None:
            self.sample_intervals_ms.append((now - self._last_sample_at) * 1000.0)
        self._last_sample_at = now
        opening = find_bright_opening(image)
        road = find_road_center(image)
        return {
            "opening": opening,
            "road": road,
            "prompt": detect_prompt_band(image),
            "signature": frame_signature(image),
            "grid": sample_luminance_grid(image),
        }
