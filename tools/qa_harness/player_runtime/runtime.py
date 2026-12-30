"""Executive runtime: go_to(box) is primary; hard-coded intents are fallbacks."""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path
from typing import Any

from .client import PlayerClient
from .motor import MotorLayer
from .perception import Perception, decode_image
from .psychology import PsychologyLog
from .spatial import SpatialMemory
from .tracker import LandmarkTracker

FALLBACK_INTENTS = frozenset({
    "go_to_lit_doorway",
    "explore_unexplored_exits",
    "explore",
    "follow_road_downhill",
    "recover_from_stall",
})


class LayeredPlayerRuntime:
    """Local free locomotion runtime. Optional vision URL may propose boxes only."""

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

    def go_to(self, box: list[float], label: str, max_cycles: int = 8) -> dict[str, Any]:
        """Track a reasoning-selected box on the current frame until arrival or stop."""
        self.reasoning_calls += 1
        shot = self.client.screenshot(f"goto_{label}_00.png", include_base64=True)
        image = decode_image(shot)
        place = self.spatial.recognize(image, label=label)
        tracker = LandmarkTracker(image, box, label)
        self.spatial.note_landmark(label, box, place["place_id"], place_id=place["place_id"])
        last: dict[str, Any] = {}
        for cycle in range(max_cycles):
            obs = self.perception.observe(image)
            if obs["prompt"]:
                last = {"status": "prompt", "prompt_text": obs["prompt_text"], "place": place, "cycle": cycle}
                self.spatial.note_route(f"go_to:{label}", "prompt")
                self.intent_log.append(last)
                return last
            tracked = tracker.update(image) if cycle else {"box": tracker.box, "cx": (box[0] + box[2]) / 2, "arrived": False, "scale": 1.0}
            if tracked is None:
                self.psychology.uncertainty({"landmark_lost": label, "cycle": cycle})
                last = {"status": "landmark_lost", "place": place, "cycle": cycle}
                break
            if tracked.get("arrived"):
                last = {"status": "arrival", "track": tracked, "place": place, "cycle": cycle}
                self.spatial.note_route(f"go_to:{label}", "arrival")
                self.intent_log.append(last)
                return last
            motor = self.motor.travel(tracked["box"], duration_ms=4000)
            reason = motor.get("reason")
            self.spatial.note_route(f"go_to:{label}", str(reason))
            if reason in {"arrival", "prompt", "scene_change", "watch_change"}:
                last = {"status": reason, "motor": _public_motor(motor), "place": place, "cycle": cycle}
                self.intent_log.append(last)
                return last
            if reason in {"possible_stall", "landmark_lost", "landmark_untrackable"}:
                self.psychology.note_stall(str(reason))
                self.spatial.note_obstacle(place["place_id"], str(reason), place_id=place["place_id"])
                self.spatial.note_failed_approach(f"go_to:{label}", str(reason), place_id=place["place_id"])
                self.motor.unstick(tracked.get("box") if isinstance(tracked, dict) else box)
                self.psychology.recovery({"after": reason, "cycle": cycle})
            shot = self.client.screenshot(f"goto_{label}_{cycle + 1:02d}.png", include_base64=True)
            image = decode_image(shot)
            place = self.spatial.recognize(image, label=label)
            last = {"status": reason or "duration", "motor": _public_motor(motor), "place": place, "cycle": cycle}
        last = last or {"status": "max_cycles"}
        self.intent_log.append(last)
        return last

    def execute_intent(self, intent: str, max_cycles: int = 8, box: list[float] | None = None, label: str | None = None) -> dict[str, Any]:
        if intent == "go_to":
            if not box:
                raise ValueError("go_to requires a box chosen on the current frame")
            return self.go_to(box, label or "landmark", max_cycles=max_cycles)
        if intent not in FALLBACK_INTENTS:
            raise ValueError(f"Unknown intent {intent}")
        self.reasoning_calls += 1
        last: dict[str, Any] = {}
        for cycle in range(max_cycles):
            shot = self.client.screenshot(f"intent_{intent}_{cycle:02d}.png", include_base64=True)
            image = decode_image(shot)
            obs = self.perception.observe(image)
            place = self.spatial.recognize(image, label=intent)
            if obs["prompt"]:
                last = {"status": "prompt", "prompt_text": obs["prompt_text"], "place": place, "cycle": cycle}
                self.spatial.note_route(intent, "prompt")
                self.intent_log.append(last)
                return last
            landmark = None
            if intent in {"explore", "explore_unexplored_exits"}:
                proposed = self._optional_vision_box(image)
                if proposed:
                    return self.go_to(proposed, "vision_opening", max_cycles=max_cycles)
                unexplored = self.spatial.unexplored_openings()
                if unexplored:
                    landmark = unexplored[0].get("box")
                elif obs["opening"]:
                    landmark = obs["opening"]["box"]
                    self.spatial.note_landmark("opening", landmark, obs["signature"], place_id=place["place_id"])
                    self.psychology.curiosity({"opening": True, "place": place["place_id"]})
            elif intent == "follow_road_downhill" and obs["road"]:
                landmark = obs["road"]["box"]
                self.spatial.note_landmark("road", landmark, obs["signature"], place_id=place["place_id"])
            elif intent == "go_to_lit_doorway" and obs["opening"]:
                landmark = obs["opening"]["box"]
            if landmark is None:
                from .perception import distinctive_box
                landmark = distinctive_box(image)
            if intent == "recover_from_stall":
                recovered = self.motor.unstick(landmark)
                self.psychology.recovery({"unstick": True, "cycle": cycle})
                last = {"status": "recovered", "motor": recovered, "cycle": cycle}
                self.intent_log.append(last)
                return last
            motor = self.motor.travel(landmark, duration_ms=4000)
            reason = motor.get("reason")
            self.spatial.note_route(intent, str(reason))
            if reason in {"arrival", "prompt", "scene_change", "watch_change"}:
                last = {"status": reason, "motor": _public_motor(motor), "place": place, "cycle": cycle}
                self.intent_log.append(last)
                return last
            if reason in {"possible_stall", "landmark_lost", "landmark_untrackable"}:
                self.psychology.note_stall(str(reason))
                self.spatial.note_obstacle(obs["signature"], str(reason), place_id=place["place_id"])
                self.spatial.note_failed_approach(intent, str(reason), place_id=place["place_id"])
                self.motor.unstick(landmark)
                self.psychology.recovery({"after": reason, "cycle": cycle})
                continue
            last = {"status": reason or "duration", "motor": _public_motor(motor), "place": place, "cycle": cycle}
        last = last or {"status": "max_cycles"}
        last["status"] = last.get("status") or "max_cycles"
        self.intent_log.append(last)
        return last

    def _optional_vision_box(self, image) -> list[float] | None:
        if not self.optional_vision_url:
            return None
        try:
            req = urllib.request.Request(
                self.optional_vision_url,
                data=json.dumps({"task": "propose_landmark"}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=2) as resp:
                body = json.loads(resp.read().decode())
            box = body.get("box")
            if isinstance(box, list) and len(box) == 4:
                return [float(x) for x in box]
        except Exception:
            return None
        return None


def _public_motor(motor: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in motor.items() if k != "evidence"}
