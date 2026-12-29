"""Executive runtime: one reasoning-level intent, then autonomous visual travel."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .client import PlayerClient
from .motor import MotorLayer
from .perception import Perception, decode_image
from .psychology import PsychologyLog
from .spatial import SpatialMemory

ALLOWED_INTENTS = frozenset({
    "go_to_lit_doorway",
    "explore_unexplored_exits",
    "follow_road_downhill",
    "recover_from_stall",
})


class LayeredPlayerRuntime:
    """Local free locomotion runtime. Optional vision URL is unused unless set."""

    def __init__(
        self,
        client: PlayerClient,
        memory_dir: Path,
        run_id: str,
    ) -> None:
        if os.environ.get("TEMPLU_OBSERVER_TOKEN"):
            raise RuntimeError("Runtime Player must not receive the observer token")
        self.client = client
        self.memory_dir = Path(memory_dir)
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.run_id = run_id
        self.perception = Perception()
        self.motor = MotorLayer(client)
        self.spatial = SpatialMemory(self.memory_dir / f"{run_id}-spatial.json")
        self.psychology = PsychologyLog(self.memory_dir / f"{run_id}-psychology.jsonl")
        self.reasoning_calls = 0
        self.intent_log: list[dict[str, Any]] = []
        self.optional_vision_url = os.environ.get("TEMPLU_LOCAL_VISION_URL", "").strip() or None

    def execute_intent(self, intent: str, max_cycles: int = 8) -> dict[str, Any]:
        if intent not in ALLOWED_INTENTS:
            raise ValueError(f"Unknown intent {intent}")
        self.reasoning_calls += 1
        last: dict[str, Any] = {}
        for cycle in range(max_cycles):
            shot = self.client.screenshot(f"intent_{intent}_{cycle:02d}.png", include_base64=True)
            image = decode_image(shot)
            obs = self.perception.observe(image)
            self.spatial.note_room(obs["signature"], label=intent)
            if obs["prompt"]:
                last = {"status": "prompt", "observation": _public_obs(obs), "cycle": cycle}
                self.spatial.note_route(intent, "prompt")
                self.intent_log.append(last)
                return last
            landmark = None
            if intent == "follow_road_downhill" and obs["road"]:
                landmark = obs["road"]["box"]
                self.spatial.note_landmark("road", landmark, obs["signature"])
            elif obs["opening"]:
                landmark = obs["opening"]["box"]
                self.spatial.note_landmark("opening", landmark, obs["signature"])
                self.psychology.curiosity({"opening_cx": obs["opening"]["cx"], "intent": intent})
            if intent == "recover_from_stall":
                recovered = self.motor.unstick()
                self.psychology.recovery({"unstick": True, "cycle": cycle})
                last = {"status": "recovered", "motor": recovered, "cycle": cycle}
                self.intent_log.append(last)
                return last
            motor = self.motor.travel(landmark, duration_ms=4000)
            reason = motor.get("reason")
            self.spatial.note_route(intent, str(reason))
            if reason in {"arrival", "prompt", "scene_change", "watch_change"}:
                last = {"status": reason, "motor": _public_motor(motor), "cycle": cycle}
                self.intent_log.append(last)
                return last
            if reason in {"possible_stall", "landmark_lost", "landmark_untrackable"}:
                self.psychology.note_stall(str(reason))
                self.spatial.note_obstacle(obs["signature"], str(reason))
                self.spatial.note_failed_approach(intent, str(reason))
                self.motor.unstick()
                self.psychology.recovery({"after": reason, "cycle": cycle})
                continue
            last = {"status": reason or "duration", "motor": _public_motor(motor), "cycle": cycle}
        last = last or {"status": "max_cycles"}
        last["status"] = last.get("status") or "max_cycles"
        self.intent_log.append(last)
        return last


def _public_obs(obs: dict[str, Any]) -> dict[str, Any]:
    return {
        "prompt": obs.get("prompt"),
        "signature": obs.get("signature"),
        "opening": obs.get("opening"),
        "road": obs.get("road"),
    }


def _public_motor(motor: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in motor.items() if k != "evidence"}
