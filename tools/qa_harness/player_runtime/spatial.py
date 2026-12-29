"""Persistent per-run spatial memory built only from player-visible evidence."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class SpatialMemory:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data: dict[str, Any] = {
            "schema": "templu.player-spatial-memory.v1",
            "landmarks": [],
            "rooms_visited": [],
            "routes": [],
            "obstacles": [],
            "failed_approaches": [],
            "updated_at": None,
        }
        if self.path.exists():
            self.data.update(json.loads(self.path.read_text(encoding="utf-8")))

    def save(self) -> None:
        self.data["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def note_room(self, signature: str, label: str) -> None:
        if not any(r.get("signature") == signature for r in self.data["rooms_visited"]):
            self.data["rooms_visited"].append({
                "signature": signature,
                "label": label,
                "seen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            })
            self.save()

    def note_landmark(self, name: str, box: list[float], signature: str) -> None:
        self.data["landmarks"].append({
            "name": name,
            "box": box,
            "signature": signature,
            "seen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        self.save()

    def note_route(self, intent: str, stop_reason: str) -> None:
        self.data["routes"].append({
            "intent": intent,
            "stop_reason": stop_reason,
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        self.save()

    def note_obstacle(self, signature: str, reason: str) -> None:
        self.data["obstacles"].append({"signature": signature, "reason": reason})
        self.save()

    def note_failed_approach(self, intent: str, reason: str) -> None:
        self.data["failed_approaches"].append({"intent": intent, "reason": reason})
        self.save()
