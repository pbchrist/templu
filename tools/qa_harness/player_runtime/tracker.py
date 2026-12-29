"""OpenCV landmark tracker. CPU is enough; GPU is optional."""
from __future__ import annotations

import time
from typing import Any

import cv2
import numpy as np
from PIL import Image


def pil_to_bgr(image: Image.Image) -> np.ndarray:
    rgb = np.array(image.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def _clip_box(box: list[float]) -> list[float]:
    l, t, r, b = box
    l = min(max(l, 0.0), 0.98)
    t = min(max(t, 0.0), 0.98)
    r = min(max(r, l + 0.04), 1.0)
    b = min(max(b, t + 0.04), 1.0)
    return [l, t, r, b]


class LandmarkTracker:
    """Track a reasoning-selected box with template matching, ORB, and optical flow."""

    def __init__(self, image: Image.Image, box: list[float], label: str = "landmark") -> None:
        self.label = label
        self.box = _clip_box(box)
        self.bgr = pil_to_bgr(image)
        self.gray = cv2.cvtColor(self.bgr, cv2.COLOR_BGR2GRAY)
        self.h, self.w = self.gray.shape
        self.template = self._crop(self.gray, self.box)
        if self.template.size < 64 or float(self.template.std()) < 8:
            raise ValueError("Landmark box lacks distinctive pixels")
        self.init_area = max(1.0, (self.box[2] - self.box[0]) * (self.box[3] - self.box[1]))
        self.orb = cv2.ORB_create(400)
        self.kp, self.des = self.orb.detectAndCompute(self.template, None)
        self.prev_pts = cv2.goodFeaturesToTrack(self.template, maxCorners=40, qualityLevel=0.01, minDistance=4)
        if self.prev_pts is not None:
            x0 = int(self.box[0] * self.w)
            y0 = int(self.box[1] * self.h)
            self.prev_pts = self.prev_pts + np.array([[[x0, y0]]], dtype=np.float32)
        self.last_gray = self.gray
        self.lock_scores: list[float] = []
        self.timings_ms: list[float] = []

    def _crop(self, gray: np.ndarray, box: list[float]) -> np.ndarray:
        h, w = gray.shape
        x0, y0 = int(box[0] * w), int(box[1] * h)
        x1, y1 = max(x0 + 8, int(box[2] * w)), max(y0 + 8, int(box[3] * h))
        return gray[y0:y1, x0:x1]

    def update(self, image: Image.Image) -> dict[str, Any] | None:
        t0 = time.perf_counter()
        bgr = pil_to_bgr(image)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        match = self._template_lock(gray)
        orb = self._orb_lock(gray)
        flow = self._flow_lock(gray)
        candidates = [c for c in (match, orb, flow) if c is not None]
        self.timings_ms.append((time.perf_counter() - t0) * 1000.0)
        if not candidates:
            return None
        best = max(candidates, key=lambda c: c["score"])
        if best["score"] < 0.45:
            return None
        self.box = _clip_box(best["box"])
        self.lock_scores.append(best["score"])
        self.last_gray = gray
        area = (self.box[2] - self.box[0]) * (self.box[3] - self.box[1])
        cx = (self.box[0] + self.box[2]) / 2
        cy = (self.box[1] + self.box[3]) / 2
        return {
            "box": self.box,
            "cx": cx,
            "cy": cy,
            "score": best["score"],
            "method": best["method"],
            "scale": area / self.init_area,
            "arrived": area / self.init_area >= 1.28 and 0.38 <= cx <= 0.62,
        }

    def _template_lock(self, gray: np.ndarray) -> dict[str, Any] | None:
        th, tw = self.template.shape
        if gray.shape[0] < th or gray.shape[1] < tw:
            return None
        # Search around last box, with a fallback full-frame search.
        pad_x = int(0.18 * gray.shape[1])
        pad_y = int(0.18 * gray.shape[0])
        x0 = max(0, int(self.box[0] * gray.shape[1]) - pad_x)
        y0 = max(0, int(self.box[1] * gray.shape[0]) - pad_y)
        x1 = min(gray.shape[1], int(self.box[2] * gray.shape[1]) + pad_x)
        y1 = min(gray.shape[0], int(self.box[3] * gray.shape[0]) + pad_y)
        roi = gray[y0:y1, x0:x1]
        if roi.shape[0] < th or roi.shape[1] < tw:
            roi = gray
            x0 = y0 = 0
        res = cv2.matchTemplate(roi, self.template, cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(res)
        if score < 0.45:
            res = cv2.matchTemplate(gray, self.template, cv2.TM_CCOEFF_NORMED)
            _, score, _, loc = cv2.minMaxLoc(res)
            x0 = y0 = 0
        if score < 0.45:
            return None
        nx0 = (x0 + loc[0]) / gray.shape[1]
        ny0 = (y0 + loc[1]) / gray.shape[0]
        nx1 = (x0 + loc[0] + tw) / gray.shape[1]
        ny1 = (y0 + loc[1] + th) / gray.shape[0]
        return {"box": [nx0, ny0, nx1, ny1], "score": float(score), "method": "template"}

    def _orb_lock(self, gray: np.ndarray) -> dict[str, Any] | None:
        if self.des is None or len(self.des) < 8:
            return None
        kp, des = self.orb.detectAndCompute(gray, None)
        if des is None or len(des) < 8:
            return None
        matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        matches = matcher.match(self.des, des)
        if len(matches) < 8:
            return None
        matches = sorted(matches, key=lambda m: m.distance)[:24]
        pts = np.float32([kp[m.trainIdx].pt for m in matches])
        x0, y0 = pts.min(axis=0)
        x1, y1 = pts.max(axis=0)
        score = min(1.0, len(matches) / 20.0)
        return {
            "box": [x0 / gray.shape[1], y0 / gray.shape[0], x1 / gray.shape[1], y1 / gray.shape[0]],
            "score": float(score),
            "method": "orb",
        }

    def _flow_lock(self, gray: np.ndarray) -> dict[str, Any] | None:
        if self.prev_pts is None or len(self.prev_pts) < 4:
            return None
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(self.last_gray, gray, self.prev_pts, None)
        if nxt is None or st is None:
            return None
        good_new = nxt[st.reshape(-1) == 1]
        if good_new.ndim == 3:
            good_new = good_new.reshape(-1, 2)
        if len(good_new) < 4:
            return None
        self.prev_pts = good_new.reshape(-1, 1, 2).astype("float32")
        x0, y0 = good_new.min(axis=0)
        x1, y1 = good_new.max(axis=0)
        return {
            "box": [x0 / gray.shape[1], y0 / gray.shape[0], x1 / gray.shape[1], y1 / gray.shape[0]],
            "score": min(1.0, len(good_new) / 12.0),
            "method": "flow",
        }


def track_sequence(frames: list[Image.Image], box: list[float], label: str = "landmark") -> dict[str, Any]:
    tracker = LandmarkTracker(frames[0], box, label)
    locks = 0
    updates = 0
    last = None
    for frame in frames[1:]:
        updates += 1
        last = tracker.update(frame)
        if last is not None:
            locks += 1
    p95 = None
    if tracker.timings_ms:
        ordered = sorted(tracker.timings_ms)
        p95 = ordered[max(0, int(round(0.95 * (len(ordered) - 1))))]
    return {
        "label": label,
        "updates": updates,
        "locks": locks,
        "lock_rate": (locks / updates) if updates else 1.0,
        "p95_ms": p95,
        "last": last,
        "timings_ms": tracker.timings_ms,
    }
