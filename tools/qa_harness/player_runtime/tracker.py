"""OpenCV landmark tracker. CPU is enough; GPU is optional.

The box is the tracked landmark region. ORB is never used as a full-frame
bounding box of matches. Local ORB/flow updates must pass RANSAC on the
landmark neighbourhood, and a lock is scored by IoU against labels.
"""
from __future__ import annotations

import time
from typing import Any

import cv2
import numpy as np
from PIL import Image


def pil_to_bgr(image: Image.Image) -> np.ndarray:
    rgb = np.array(image.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def iou(a: list[float], b: list[float]) -> float:
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax1, bx1), min(ay1, by1)
    inter = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0)
    area = max(0.0, ax1 - ax0) * max(0.0, ay1 - ay0) + max(0.0, bx1 - bx0) * max(0.0, by1 - by0) - inter
    return float(inter / area) if area > 0 else 0.0


def _clip_box(box: list[float]) -> list[float]:
    l, t, r, b = [float(v) for v in box]
    l = min(max(l, 0.0), 0.98)
    t = min(max(t, 0.0), 0.98)
    r = min(max(r, l + 0.03), 1.0)
    b = min(max(b, t + 0.03), 1.0)
    return [l, t, r, b]


def _box_area(box: list[float]) -> float:
    return max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])


class LandmarkTracker:
    """Track a reasoning-selected box with template matching and local RANSAC."""

    def __init__(self, image: Image.Image, box: list[float], label: str = "landmark") -> None:
        self.label = label
        self.box = _clip_box(box)
        self.bgr = pil_to_bgr(image)
        self.gray = cv2.cvtColor(self.bgr, cv2.COLOR_BGR2GRAY)
        self.h, self.w = self.gray.shape
        self.template = self._crop(self.gray, self.box)
        if self.template.size < 64 or float(self.template.std()) < 8:
            raise ValueError("Landmark box lacks distinctive pixels")
        self.init_box = list(self.box)
        self.init_area = max(1e-6, _box_area(self.box))
        self.orb = cv2.ORB_create(500)
        self.kp, self.des = self.orb.detectAndCompute(self.template, None)
        self.prev_pts = self._features_in_box(self.gray, self.box)
        self.last_gray = self.gray
        self.lock_scores: list[float] = []
        self.timings_ms: list[float] = []
        self.drops = 0
        self.updates = 0
        self.lost = False

    def _crop(self, gray: np.ndarray, box: list[float]) -> np.ndarray:
        h, w = gray.shape
        x0, y0 = int(box[0] * w), int(box[1] * h)
        x1, y1 = max(x0 + 8, int(box[2] * w)), max(y0 + 8, int(box[3] * h))
        x1, y1 = min(w, x1), min(h, y1)
        return gray[y0:y1, x0:x1]

    def _features_in_box(self, gray: np.ndarray, box: list[float]) -> np.ndarray | None:
        crop = self._crop(gray, box)
        if crop.size < 64:
            return None
        pts = cv2.goodFeaturesToTrack(crop, maxCorners=60, qualityLevel=0.01, minDistance=4)
        if pts is None:
            return None
        x0 = int(box[0] * gray.shape[1])
        y0 = int(box[1] * gray.shape[0])
        return pts + np.array([[[x0, y0]]], dtype=np.float32)

    def _accept_box(self, box: list[float]) -> list[float] | None:
        clipped = _clip_box(box)
        area = _box_area(clipped)
        if area <= 0:
            return None
        ratio = area / self.init_area
        if ratio > 2.4 or ratio < 0.28:
            return None
        # A small/medium landmark must not inflate into a near-full-frame box.
        if area > 0.82 and self.init_area < 0.50:
            return None
        return clipped

    def update(self, image: Image.Image) -> dict[str, Any] | None:
        t0 = time.perf_counter()
        self.updates += 1
        if self.lost:
            self.drops += 1
            self.timings_ms.append((time.perf_counter() - t0) * 1000.0)
            return None
        bgr = pil_to_bgr(image)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        match = self._template_lock(gray)
        flow = self._flow_lock(gray)
        orb = self._orb_ransac_lock(gray)
        self.timings_ms.append((time.perf_counter() - t0) * 1000.0)
        chosen = None
        if match is not None and match["score"] >= 0.55:
            chosen = match
        else:
            for cand in (flow, orb, match):
                if cand is not None and cand["score"] >= 0.45:
                    chosen = cand
                    break
        if chosen is None:
            self.drops += 1
            self.lost = True
            self.last_gray = gray
            return None
        box = self._accept_box(chosen["box"])
        if box is None:
            self.drops += 1
            self.lost = True
            self.last_gray = gray
            return None
        self.box = box
        self.lock_scores.append(float(chosen["score"]))
        self.last_gray = gray
        refreshed = self._features_in_box(gray, self.box)
        if refreshed is not None:
            self.prev_pts = refreshed
        area = _box_area(self.box)
        cx = (self.box[0] + self.box[2]) / 2
        cy = (self.box[1] + self.box[3]) / 2
        return {
            "box": self.box,
            "cx": cx,
            "cy": cy,
            "score": float(chosen["score"]),
            "method": chosen["method"],
            "scale": area / self.init_area,
            "arrived": area / self.init_area >= 1.28 and 0.38 <= cx <= 0.62,
        }

    def _template_lock(self, gray: np.ndarray) -> dict[str, Any] | None:
        th, tw = self.template.shape[:2]
        H, W = gray.shape
        best = None
        for scale in (0.82, 0.90, 1.0, 1.10, 1.20, 1.32):
            tws, ths = max(8, int(tw * scale)), max(8, int(th * scale))
            if ths >= H or tws >= W:
                continue
            tmpl = cv2.resize(self.template, (tws, ths), interpolation=cv2.INTER_AREA)
            pad_x = int(0.22 * W)
            pad_y = int(0.22 * H)
            x0 = max(0, int(self.box[0] * W) - pad_x)
            y0 = max(0, int(self.box[1] * H) - pad_y)
            x1 = min(W, int(self.box[2] * W) + pad_x)
            y1 = min(H, int(self.box[3] * H) + pad_y)
            roi = gray[y0:y1, x0:x1]
            if roi.shape[0] < ths or roi.shape[1] < tws:
                roi = gray
                x0 = y0 = 0
            res = cv2.matchTemplate(roi, tmpl, cv2.TM_CCOEFF_NORMED)
            _, score, _, loc = cv2.minMaxLoc(res)
            cand = {
                "box": [
                    (x0 + loc[0]) / W,
                    (y0 + loc[1]) / H,
                    (x0 + loc[0] + tws) / W,
                    (y0 + loc[1] + ths) / H,
                ],
                "score": float(score),
                "method": "template",
            }
            if best is None or cand["score"] > best["score"]:
                best = cand
        if best is None or best["score"] < 0.50:
            return None
        return best

    def _flow_lock(self, gray: np.ndarray) -> dict[str, Any] | None:
        if self.prev_pts is None or len(self.prev_pts) < 6:
            return None
        if gray.shape != self.last_gray.shape:
            return None
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(self.last_gray, gray, self.prev_pts, None)
        if nxt is None or st is None:
            return None
        mask = st.reshape(-1) == 1
        old = self.prev_pts.reshape(-1, 2)[mask]
        new = nxt.reshape(-1, 2)[mask]
        if len(new) < 6:
            return None
        matrix, inliers = cv2.estimateAffinePartial2D(
            old, new, method=cv2.RANSAC, ransacReprojThreshold=3.0
        )
        if matrix is None or inliers is None or int(inliers.sum()) < 5:
            return None
        h, w = gray.shape
        corners = np.float32([
            [self.box[0] * w, self.box[1] * h],
            [self.box[2] * w, self.box[1] * h],
            [self.box[2] * w, self.box[3] * h],
            [self.box[0] * w, self.box[3] * h],
        ])
        ones = np.ones((4, 1), np.float32)
        warped = (matrix @ np.hstack([corners, ones]).T).T
        xs, ys = warped[:, 0], warped[:, 1]
        box = [float(xs.min() / w), float(ys.min() / h), float(xs.max() / w), float(ys.max() / h)]
        if self._accept_box(box) is None:
            return None
        self.prev_pts = new.reshape(-1, 1, 2).astype("float32")
        return {
            "box": box,
            "score": min(1.0, int(inliers.sum()) / 12.0),
            "method": "flow_ransac",
        }

    def _orb_ransac_lock(self, gray: np.ndarray) -> dict[str, Any] | None:
        """Local ORB + homography. Never returns the bbox of unfiltered matches."""
        if self.des is None or len(self.des) < 8 or self.kp is None:
            return None
        h, w = gray.shape
        pad_x = int(0.22 * w)
        pad_y = int(0.22 * h)
        x0 = max(0, int(self.box[0] * w) - pad_x)
        y0 = max(0, int(self.box[1] * h) - pad_y)
        x1 = min(w, int(self.box[2] * w) + pad_x)
        y1 = min(h, int(self.box[3] * h) + pad_y)
        roi = gray[y0:y1, x0:x1]
        kp, des = self.orb.detectAndCompute(roi, None)
        if des is None or len(des) < 8:
            return None
        matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        matches = matcher.match(self.des, des)
        if len(matches) < 8:
            return None
        matches = sorted(matches, key=lambda m: m.distance)[:30]
        src = np.float32([self.kp[m.queryIdx].pt for m in matches])
        dst = np.float32([kp[m.trainIdx].pt for m in matches])
        homography, mask = cv2.findHomography(src, dst, cv2.RANSAC, 4.0)
        if homography is None or mask is None or int(mask.sum()) < 6:
            return None
        th, tw = self.template.shape[:2]
        corners = np.float32([[0, 0], [tw, 0], [tw, th], [0, th]]).reshape(-1, 1, 2)
        warped = cv2.perspectiveTransform(corners, homography).reshape(-1, 2)
        xs, ys = warped[:, 0] + x0, warped[:, 1] + y0
        box = [float(xs.min() / w), float(ys.min() / h), float(xs.max() / w), float(ys.max() / h)]
        if self._accept_box(box) is None:
            return None
        return {
            "box": box,
            "score": min(1.0, int(mask.sum()) / 16.0),
            "method": "orb_ransac",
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
        "drops": tracker.drops,
        "lock_rate": (locks / updates) if updates else 1.0,
        "drop_rate": (tracker.drops / updates) if updates else 0.0,
        "p95_ms": p95,
        "last": last,
        "timings_ms": tracker.timings_ms,
    }
