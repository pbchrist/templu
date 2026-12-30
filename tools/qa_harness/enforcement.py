"""Runtime locomotion enforcement. Prompt compliance is not sufficient."""
from __future__ import annotations

import time
from collections import deque
from typing import Any, Mapping


def _norm_key(key: Any) -> str:
    return str(key or "")


class EnforcementDecision:
    def __init__(self, allowed: bool, reason: str = "", violation: str | None = None) -> None:
        self.allowed = allowed
        self.reason = reason
        self.violation = violation


class LocomotionEnforcer:
    """Reject screenshot-reason-tap locomotion and unbounded single-press walking."""

    def __init__(self, contract: Mapping[str, Any]) -> None:
        controls = contract["controls"]
        thresholds = contract["thresholds"]
        self.locomotion_keys = frozenset(str(k) for k in controls["locomotion_keys"])
        self.interaction_keys = frozenset(str(k) for k in controls["interaction_keys"])
        self.number_keys = frozenset(str(k) for k in controls["number_keys"])
        self.camera_keys = frozenset(str(k) for k in controls["camera_keys"])
        self.t = thresholds
        self._press_times: deque[float] = deque()
        self._camera_times: deque[float] = deque()
        self._pattern_times: deque[float] = deque()
        self._last_player_event: str | None = None
        self.violation_count = 0
        self.landmark_free_used = 0

    def is_locomotion_key(self, key: Any) -> bool:
        raw = _norm_key(key)
        return raw in self.locomotion_keys or raw.lower() in {k.lower() for k in self.locomotion_keys}

    def is_interaction_key(self, key: Any) -> bool:
        raw = _norm_key(key)
        if raw in self.interaction_keys or raw in self.number_keys:
            return True
        if raw.lower() in {k.lower() for k in self.interaction_keys}:
            return True
        return False

    def note_screenshot(self) -> None:
        self._last_player_event = "screenshot"

    def note_motor(self, duration_ms: int) -> None:
        self._last_player_event = "motor"
        if duration_ms >= int(self.t["ordinary_motor_duration_ms_min"]):
            self._pattern_times.clear()

    def note_non_loco_input(self) -> None:
        self._last_player_event = "input"

    def _prune(self, bucket: deque[float], window_s: float, now: float) -> None:
        while bucket and (now - bucket[0]) > window_s:
            bucket.popleft()

    def check_input(self, action: str, payload: Mapping[str, Any], now: float | None = None) -> EnforcementDecision:
        now = time.monotonic() if now is None else now
        key = payload.get("key")
        hold_ms = int(payload.get("hold_ms", 0) or 0)

        if action in {"drag", "hold_drag", "click_xy", "mouse_move", "mouse_down", "mouse_up",
                      "wheel", "touch_tap", "touch_drag", "wait_ms", "key_up"}:
            if action == "hold_drag" and self.is_locomotion_key(key):
                return EnforcementDecision(
                    False,
                    "Locomotion keys cannot be held through hold_drag; use /player/motor",
                    "locomotion_hold_drag",
                )
            self.note_non_loco_input()
            return EnforcementDecision(True)

        if action in {"press", "key_down"} and self.is_locomotion_key(key):
            if action == "key_down" or hold_ms > int(self.t["locomotion_press_hold_ms_max"]):
                return EnforcementDecision(
                    False,
                    "Locomotion keys are accepted only via /player/motor, except rate-limited short presses",
                    "locomotion_key_outside_motor",
                )
            self._prune(self._press_times, 10.0, now)
            if len(self._press_times) >= int(self.t["locomotion_press_max_per_10s"]):
                return EnforcementDecision(
                    False,
                    "Single-press locomotion is rate-limited",
                    "locomotion_press_rate_limited",
                )
            pattern = self._check_screenshot_short_pattern(now, short=True)
            if not pattern.allowed:
                return pattern
            self._press_times.append(now)
            self._last_player_event = "short_loco"
            return EnforcementDecision(True)

        if action in {"press", "key_down"} and _norm_key(key) in self.camera_keys:
            self._prune(self._camera_times, 60.0, now)
            if len(self._camera_times) >= int(self.t["camera_adjust_max_per_60s"]):
                return EnforcementDecision(
                    False,
                    "Camera adjustment budget exhausted",
                    "camera_budget_exhausted",
                )
            self._camera_times.append(now)
            self.note_non_loco_input()
            return EnforcementDecision(True)

        self.note_non_loco_input()
        return EnforcementDecision(True)

    def check_motor(
        self,
        duration_ms: int,
        now: float | None = None,
        landmark: Any = None,
        steer: Any = None,
        keys: Any = None,
    ) -> EnforcementDecision:
        now = time.monotonic() if now is None else now
        max_ms = int(self.t["motor_duration_ms_max"])
        min_ms = int(self.t["motor_duration_ms_min"])
        if duration_ms < min_ms or duration_ms > max_ms:
            return EnforcementDecision(
                False,
                f"duration_ms must be {min_ms}–{max_ms}",
                "motor_duration_out_of_range",
            )
        short = duration_ms <= int(self.t["short_motor_ms_max"])
        has_landmark_steer = landmark is not None and steer is not None
        turn_only = False
        if isinstance(keys, (list, tuple)) and keys:
            turn_keys = {"a", "d", "A", "D", "ArrowLeft", "ArrowRight"}
            turn_only = all(str(k) in turn_keys for k in keys)
        ordinary = (not short) and (not turn_only)
        if ordinary and not has_landmark_steer:
            budget = int(self.t["landmark_free_motor_budget"])
            if self.landmark_free_used >= budget:
                return EnforcementDecision(
                    False,
                    "Ordinary traversal requires a landmark box and steering keys",
                    "landmark_steer_required",
                )
            self.landmark_free_used += 1
        elif (short or turn_only) and not has_landmark_steer:
            if turn_only and landmark is not None:
                pass
            else:
                budget = int(self.t["landmark_free_motor_budget"])
                if self.landmark_free_used >= budget:
                    return EnforcementDecision(
                        False,
                        "Landmark-free turns and short probes exceeded the bounded budget",
                        "landmark_free_budget_exhausted",
                    )
                self.landmark_free_used += 1
        if short:
            pattern = self._check_screenshot_short_pattern(now, short=True)
            if not pattern.allowed:
                return pattern
        else:
            self._pattern_times.clear()
        self.note_motor(duration_ms)
        return EnforcementDecision(True)

    def _check_screenshot_short_pattern(self, now: float, short: bool) -> EnforcementDecision:
        if not short:
            return EnforcementDecision(True)
        if self._last_player_event != "screenshot":
            return EnforcementDecision(True)
        window = float(self.t["screenshot_short_loco_window_s"])
        self._prune(self._pattern_times, window, now)
        self._pattern_times.append(now)
        limit = int(self.t["screenshot_short_loco_reject_after"])
        if len(self._pattern_times) >= limit:
            return EnforcementDecision(
                False,
                "Repeated screenshot then short locomotion is rejected; use continuous /player/motor",
                "screenshot_short_locomotion_pattern",
            )
        return EnforcementDecision(True)

    def record_violation(self) -> int:
        self.violation_count += 1
        return self.violation_count
