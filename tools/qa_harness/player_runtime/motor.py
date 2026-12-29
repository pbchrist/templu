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
            body["landmark"] = landmark
            body["steer"] = STEER
            body["stop_on_arrival"] = True
        return self.client.motor(body)

    def unstick(self) -> dict[str, Any]:
        self.recoveries += 1
        back = self.client.motor({
            "keys": [BACK],
            "duration_ms": 800,
            "sample_ms": 125,
            "include_base64": False,
        })
        turn = self.client.motor({
            "keys": ["d"],
            "duration_ms": 900,
            "sample_ms": 125,
            "include_base64": True,
        })
        return {"back": back, "turn": turn, "recoveries": self.recoveries}
