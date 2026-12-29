"""Continuous visual motor execution for one high-level intent."""
from __future__ import annotations

from typing import Any

from .client import PlayerClient


FORWARD = "w"
BACK = "s"
STEER = ["a", "d"]


def steer_keys_for_target(cx: float) -> list[str] | None:
    if cx < 0.42:
        return ["w", "a"]
    if cx > 0.58:
        return ["w", "d"]
    return ["w"]


class MotorLayer:
    def __init__(self, client: PlayerClient) -> None:
        self.client = client
        self.recoveries = 0

    def travel(self, landmark: list[float] | None, duration_ms: int = 4000) -> dict[str, Any]:
        body: dict[str, Any] = {
            "keys": ["w"],
            "duration_ms": duration_ms,
            "sample_ms": 125,
            "stop_on_prompt": True,
            "include_base64": True,
        }
        if landmark is not None:
            body["landmark"] = [float(v) for v in landmark]
            body["steer"] = STEER
            body["stop_on_arrival"] = True
        elif duration_ms > 1800:
            # Ordinary traversal without a box is limited to the contract probe budget.
            body["duration_ms"] = 1600
        return self.client.motor(body)

    def unstick(self, landmark: list[float] | None = None) -> dict[str, Any]:
        self.recoveries += 1
        back_body: dict[str, Any] = {
            "keys": [BACK],
            "duration_ms": 800,
            "sample_ms": 125,
            "include_base64": False,
        }
        turn_body: dict[str, Any] = {
            "keys": ["d"],
            "duration_ms": 900,
            "sample_ms": 125,
            "include_base64": True,
        }
        if landmark is not None:
            back_body["landmark"] = [float(v) for v in landmark]
            back_body["steer"] = STEER
            turn_body["landmark"] = [float(v) for v in landmark]
        back = self.client.motor(back_body)
        turn = self.client.motor(turn_body)
        return {"back": back, "turn": turn, "recoveries": self.recoveries}
