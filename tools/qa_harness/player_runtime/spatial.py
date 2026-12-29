"""Persistent per-run spatial memory with visual place recognition."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from PIL import Image

from .places import fingerprint, same_place


class SpatialMemory:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data: dict[str, Any] = {
            "schema": "templu.player-spatial-memory.v2",
            "places": [],
            "landmarks": [],
            "rooms_visited": [],
            "routes": [],
            "obstacles": [],
            "failed_approaches": [],
            "updated_at": None,
        }
        if self.path.exists():
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            self.data.update(loaded)
            self.data.setdefault("places", [])

    def save(self) -> None:
        self.data["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def recognize(self, image: Image.Image, label: str = "") -> dict[str, Any]:
        fp = fingerprint(image)
        for place in self.data["places"]:
            if same_place(fp, place["fingerprint"]):
                place["visits"] = int(place.get("visits") or 1) + 1
                place["last_seen"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                self.save()
                return {"place_id": place["place_id"], "new": False, "revisit": True, "label": place.get("label")}
        place_id = f"place-{len(self.data['places']) + 1:03d}"
        rec = {
            "place_id": place_id,
            "label": label or place_id,
            "fingerprint": fp,
            "visits": 1,
            "landmarks": [],
            "obstacles": [],
            "failed_approaches": [],
            "first_seen": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "last_seen": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.data["places"].append(rec)
        self.data["rooms_visited"].append({"place_id": place_id, "label": rec["label"]})
        self.save()
        return {"place_id": place_id, "new": True, "revisit": False, "label": rec["label"]}

    def note_room(self, signature: str, label: str) -> None:
        if not any(r.get("signature") == signature for r in self.data["rooms_visited"] if "signature" in r):
            self.data["rooms_visited"].append({
                "signature": signature,
                "label": label,
                "seen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            })
            self.save()

    def note_landmark(self, name: str, box: list[float], signature: str, place_id: str | None = None) -> None:
        rec = {
            "name": name,
            "box": box,
            "signature": signature,
            "place_id": place_id,
            "seen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.data["landmarks"].append(rec)
        if place_id:
            for place in self.data["places"]:
                if place["place_id"] == place_id:
                    place.setdefault("landmarks", []).append(rec)
        self.save()

    def note_route(self, intent: str, stop_reason: str) -> None:
        self.data["routes"].append({
            "intent": intent,
            "stop_reason": stop_reason,
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        self.save()

    def note_obstacle(self, signature: str, reason: str, place_id: str | None = None) -> None:
        rec = {"signature": signature, "reason": reason, "place_id": place_id}
        self.data["obstacles"].append(rec)
        if place_id:
            for place in self.data["places"]:
                if place["place_id"] == place_id:
                    place.setdefault("obstacles", []).append(rec)
        self.save()

    def note_failed_approach(self, intent: str, reason: str, place_id: str | None = None) -> None:
        rec = {"intent": intent, "reason": reason, "place_id": place_id}
        self.data["failed_approaches"].append(rec)
        if place_id:
            for place in self.data["places"]:
                if place["place_id"] == place_id:
                    place.setdefault("failed_approaches", []).append(rec)
        self.save()

    def unexplored_openings(self) -> list[dict[str, Any]]:
        seen = {(lm.get("place_id"), lm.get("name")) for lm in self.data["landmarks"]}
        out = []
        for place in self.data["places"]:
            for lm in place.get("landmarks") or []:
                key = (place["place_id"], lm.get("name"))
                if key in seen and int(place.get("visits") or 1) <= 1:
                    out.append(lm)
        return out
