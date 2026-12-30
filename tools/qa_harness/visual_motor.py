"""Bounded, screen-only movement primitives. No DOM, game state or model calls."""
from __future__ import annotations

import io
import math
import time
from dataclasses import dataclass

from PIL import Image, ImageChops, ImageStat

try:
    from .contract import load_contract
except ImportError:
    from contract import load_contract

KEYS = frozenset(("w", "a", "s", "d", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"))
SIZE = (160, 100)
DURATION_MS_MIN = 250
DURATION_MS_MAX = 12000
PROMPT_WATCH = (0.08, 0.78, 0.92, 0.98)


def _landmark_limits():
    t = load_contract()["thresholds"]
    return (
        float(t["landmark_width_min"]),
        float(t["landmark_width_max"]),
        float(t["landmark_height_min"]),
        float(t["landmark_height_max"]),
    )


@dataclass(frozen=True)
class Drive:
    keys: tuple[str, ...]
    duration_ms: int
    sample_ms: int
    watch: tuple[float, float, float, float] | None
    landmark: tuple[float, float, float, float] | None = None
    steer: tuple[str, str] | None = None
    stop_on_prompt: bool = False
    stop_on_arrival: bool = False

    @classmethod
    def parse(cls, body):
        allowed = {"keys", "duration_ms", "sample_ms", "watch", "include_base64", "inference_think_ms", "op", "landmark", "steer", "stop_on_prompt", "stop_on_arrival"}
        if set(body) - allowed:
            raise ValueError("Unexpected motor argument")
        keys = body.get("keys")
        if (not isinstance(keys, list) or not 1 <= len(keys) <= 2
                or any(not isinstance(k, str) or k not in KEYS for k in keys)
                or len(set(keys)) != len(keys)):
            raise ValueError("Specify one or two movement keys")
        if any(a in keys and b in keys for a, b in (
            ("w", "s"), ("a", "d"), ("ArrowUp", "ArrowDown"), ("ArrowLeft", "ArrowRight")
        )):
            raise ValueError("Opposed keys")
        duration = body.get("duration_ms", 2000)
        sample = body.get("sample_ms", 125)
        if type(duration) is not int or not DURATION_MS_MIN <= duration <= DURATION_MS_MAX:
            raise ValueError(f"duration_ms must be {DURATION_MS_MIN}–{DURATION_MS_MAX}")
        if type(sample) is not int or not 80 <= sample <= 400:
            raise ValueError("sample_ms must be 80–400")
        watch = body.get("watch")
        if watch is not None:
            if (not isinstance(watch, list) or len(watch) != 4
                    or any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1 for v in watch)
                    or watch[2] - watch[0] < .05 or watch[3] - watch[1] < .05):
                raise ValueError("watch must be normalized [left, top, right, bottom], at least 5% in each dimension")
            watch = tuple(watch)
        landmark, steer = body.get("landmark"), body.get("steer")
        if landmark is not None or steer is not None:
            wmin, wmax, hmin, hmax = _landmark_limits()
            if (not isinstance(landmark, list) or len(landmark) != 4
                    or any(type(v) not in (int,float) or not math.isfinite(v) or not 0 <= v <= 1 for v in landmark)
                    or not wmin <= landmark[2]-landmark[0] <= wmax or not hmin <= landmark[3]-landmark[1] <= hmax):
                raise ValueError("landmark needs a distinctive normalized screen rectangle")
            turn_keys = {"a", "d", "A", "D", "ArrowLeft", "ArrowRight"}
            turn_only = len(keys) == 1 and keys[0] in turn_keys
            if turn_only and steer is None:
                landmark, steer = tuple(landmark), None
            elif (len(keys) != 1 or not isinstance(steer,list) or len(steer)!=2
                    or any(not isinstance(v,str) or v not in KEYS or v in keys for v in steer)
                    or steer[0]==steer[1]):
                raise ValueError("Landmark steering requires one forward key and two distinct calibrated steering keys")
            else:
                landmark, steer = tuple(landmark), tuple(steer)
        stop_on_prompt = bool(body.get("stop_on_prompt", False))
        stop_on_arrival = bool(body.get("stop_on_arrival", False))
        if stop_on_arrival and landmark is None:
            raise ValueError("stop_on_arrival requires a landmark")
        return cls(tuple(keys), duration, sample, watch, landmark, steer, stop_on_prompt, stop_on_arrival)


def thumbnail(raw):
    with Image.open(io.BytesIO(raw)) as image:
        return image.convert("L").resize(SIZE, Image.Resampling.BILINEAR)


def rgb_image(raw):
    with Image.open(io.BytesIO(raw)) as image:
        return image.convert("RGB")


def region(image, box):
    w, h = image.size
    return image.crop(tuple(round(v * (w if i % 2 == 0 else h)) for i, v in enumerate(box)))


def difference(before, after, box):
    a, b = region(before, box), region(after, box)
    delta = ImageChops.difference(a, b)
    # Fraction of pixels changing substantially; resistant to compression jitter.
    hist = delta.histogram()
    return sum(hist[20:]) / (delta.width * delta.height), ImageStat.Stat(delta).mean[0]


def histogram_shift(before, after):
    # Coarse luminance distribution changes differentiate many hard cuts from
    # ordinary camera translation across high-contrast scenery.
    def bins(img):
        h = region(img, (.05,.08,.95,.92)).histogram()
        total = sum(h)
        return [sum(h[i:i+16])/total for i in range(0,256,16)]
    return sum(abs(a-b) for a,b in zip(bins(before),bins(after)))/2


def spatial_motion(before, after):
    # Exclude screen margins; require distributed motion instead of one animated sprite.
    scores = []
    for y in range(3):
        for x in range(4):
            box = (.10 + x*.20, .15 + y*.23, .30 + x*.20, .38 + y*.23)
            frac, mean = difference(before, after, box)
            scores.append(frac >= .07 and mean >= 3)
    return sum(scores) / len(scores)


def drive(command, capture, down, up, wait, clock=time.perf_counter, sample_capture=None, abort_check=None):
    """Run on the browser owner thread. capture() returns only rendered image bytes.
    Stop on possible stalls, abrupt scene changes, watched-region changes, prompts,
    landmark arrival, abort, or budget. Image motion is not proof of traversal;
    callers must interpret final evidence.
    """
    start = clock()
    first_raw = capture()
    first = previous = thumbnail(first_raw)
    previous_time = clock()
    tracker = None
    try:
        if command.landmark:
            try:
                from .player_runtime.tracker import LandmarkTracker
            except ImportError:
                from player_runtime.tracker import LandmarkTracker
            tracker = LandmarkTracker(rgb_image(first_raw), list(command.landmark), "motor")
    except ValueError:
        return {"reason": "landmark_untrackable", "keys_released": True, "motion_ms": 0,
                "wall_ms": round((clock()-start)*1000,1), "sample_count": 0, "p95_sample_gap_ms": None,
                "sample_gaps_ms": [], "samples": [], "first_raw": first_raw, "final_raw": first_raw,
                "landmark_used": bool(command.landmark), "steer_used": bool(command.steer),
                "tracker_updates": 0, "tracker_drops": 0, "tracker_drop_rate": None}
    steering_key = None
    tracker_updates = 0
    tracker_drops = 0
    movement_start = clock()
    last_progress = movement_start
    intervals = []
    records = []
    held = []
    reason = "duration"
    keys_released = False
    try:
        for key in command.keys:
            held.append(key)
            down(key)
        deadline = movement_start + command.duration_ms / 1000
        while clock() < deadline:
            wait(max(0, min(command.sample_ms / 1000, deadline - clock(),
                            command.sample_ms / 1000 - (clock() - previous_time))))
            if clock() >= deadline:
                break
            raw = (sample_capture or capture)()
            current = thumbnail(raw)
            now = clock()
            gap = (now - previous_time) * 1000
            intervals.append(round(gap, 1))
            distributed = spatial_motion(previous, current)
            changed, mean = difference(previous, current, (.05, .08, .95, .92))
            watched = difference(first, current, command.watch)[0] if command.watch else 0
            records.append({"ms": round((now-movement_start)*1000, 1), "motion_tiles": round(distributed, 3),
                            "changed_fraction": round(changed, 3), "watch_changed": round(watched, 3)})
            if gap > max(500, 3*command.sample_ms):
                reason = "capture_slow"
                break
            if changed > .72 and mean > 24 and histogram_shift(previous, current) > .30:
                reason = "scene_change"
                break
            if command.watch and watched > .24:
                reason = "watch_change"
                break
            if command.stop_on_prompt:
                prompt_changed = difference(first, current, PROMPT_WATCH)[0]
                first_std = ImageStat.Stat(region(first, PROMPT_WATCH)).stddev[0]
                current_std = ImageStat.Stat(region(current, PROMPT_WATCH)).stddev[0]
                records[-1]["prompt_changed"] = round(prompt_changed, 3)
                # Floor/camera motion also changes the HUD band. Require a contrast
                # jump consistent with newly drawn prompt text, not texture scroll.
                if prompt_changed > .18 and current_std > first_std + 8:
                    reason = "prompt"
                    break
            if abort_check and abort_check():
                reason = "aborted"
                break
            if tracker is not None:
                tracker_updates += 1
                tracked = tracker.update(rgb_image(raw))
                if tracked is None:
                    tracker_drops += 1
                    reason = "landmark_lost"
                    break
                point = (tracked["cx"], tracked["cy"])
                records[-1]["landmark_x"] = round(point[0], 3)
                records[-1]["landmark_y"] = round(point[1], 3)
                records[-1]["landmark_box"] = [round(v, 4) for v in tracked["box"]]
                records[-1]["tracker_method"] = tracked["method"]
                records[-1]["tracker_score"] = round(float(tracked["score"]), 3)
                if command.stop_on_arrival and (
                    tracked.get("arrived") or (.42 <= point[0] <= .58 and point[1] >= .48)
                ):
                    reason = "arrival"
                    break
                # The agent must first verify which keys move the landmark toward center.
                desired = None
                if command.steer:
                    desired = command.steer[0] if point[0] < .42 else command.steer[1] if point[0] > .58 else None
                if desired != steering_key:
                    if steering_key:
                        up(steering_key)
                        held.remove(steering_key)
                    if desired:
                        held.append(desired)
                        down(desired)
                    steering_key = desired
            if distributed >= .25:
                last_progress = now
            if now - last_progress >= .65:
                reason = "possible_stall"
                break
            previous, previous_time = current, now
    finally:
        errors = []
        for key in reversed(held):
            try:
                up(key)
            except Exception as exc:
                errors.append(exc)
        if errors:
            raise RuntimeError("Motor key release failed") from errors[0]
        keys_released = True
    movement_ms = round((clock()-movement_start)*1000, 1)
    final_raw = capture()
    total_ms = round((clock()-start)*1000, 1)
    ordered = sorted(intervals)
    p95 = ordered[max(0, math.ceil(len(ordered)*.95)-1)] if ordered else None
    drop_rate = (tracker_drops / tracker_updates) if tracker_updates else None
    return {"reason": reason, "keys_released": keys_released, "motion_ms": movement_ms,
            "wall_ms": total_ms, "sample_count": len(intervals), "p95_sample_gap_ms": p95,
            "sample_gaps_ms": intervals, "samples": records,
            "first_raw": first_raw, "final_raw": final_raw,
            "landmark_used": bool(command.landmark), "steer_used": bool(command.steer),
            "tracker_updates": tracker_updates, "tracker_drops": tracker_drops,
            "tracker_drop_rate": None if drop_rate is None else round(drop_rate, 4)}

class Landmark:
    """Track a distinctive, player-selected visible patch, not a world coordinate.

    Multiscale normalized correlation; stop rather than guess on poor or ambiguous match.
    Does not claim semantic object identity, depth, or arrival.
    """
    def __init__(self, image, box):
        import numpy as np
        self.np = np
        patch = region(image, box)
        self.patch = patch
        self.center = ((box[0]+box[2])/2, (box[1]+box[3])/2)
        if min(patch.size) < 8 or max(patch.size) > 60:
            raise ValueError("Landmark must be 8–60 pixels in the reduced image")
        if np.asarray(patch, dtype=np.float32).std() < 12:
            raise ValueError("Landmark lacks distinctive texture")

    def locate(self, image):
        np = self.np
        arr = np.asarray(image, dtype=np.float32)
        best = []
        # Search around last visible location; permit moderate scale variation.
        cx, cy = self.center
        for scale in (.8, 1., 1.25, 1.5):
            w, h = [max(6, round(i*scale)) for i in self.patch.size]
            x0 = max(0, round(cx*SIZE[0])-42-w//2)
            y0 = max(0, round(cy*SIZE[1])-30-h//2)
            x1 = min(SIZE[0], round(cx*SIZE[0])+42+w//2+1)
            y1 = min(SIZE[1], round(cy*SIZE[1])+30+h//2+1)
            search = arr[y0:y1, x0:x1]
            if search.shape[0] < h or search.shape[1] < w:
                continue
            tmpl = np.asarray(self.patch.resize((w,h), Image.Resampling.BILINEAR), dtype=np.float32)
            # Sparse samples of the template bound CPU/memory cost.
            stride = max(2, math.ceil(max(w,h)/18))
            windows = np.lib.stride_tricks.sliding_window_view(search, (h,w))[:,:,::stride,::stride]
            tmpl = tmpl[::stride,::stride]
            tmpl = tmpl - tmpl.mean()
            centered = windows - windows.mean(axis=(-2,-1), keepdims=True)
            denom = np.sqrt((centered**2).sum(axis=(-2,-1))*(tmpl**2).sum())
            scores = (centered*tmpl).sum(axis=(-2,-1))/np.maximum(denom, 1e-6)
            iy, ix = np.unravel_index(scores.argmax(), scores.shape)
            score = float(scores[iy,ix])
            pos = ((x0+ix+w/2)/SIZE[0], (y0+iy+h/2)/SIZE[1])
            # Second peak spatially distinct, not merely the adjacent pixel.
            ys, xs = np.indices(scores.shape)
            other = (abs(xs-ix) > w*.6) | (abs(ys-iy) > h*.6)
            runner = float(scores[other].max()) if other.any() else -1.
            best.append((score, pos, runner))
        if not best:
            return None
        score, pos, runner = max(best, key=lambda item: item[0])
        competitor = max([runner]+[s for s,p,_ in best if abs(p[0]-pos[0])>.10 or abs(p[1]-pos[1])>.10])
        if score < .77 or score-competitor < .055:
            return None
        self.center = pos
        return pos
