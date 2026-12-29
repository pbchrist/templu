#!/usr/bin/env python3
"""Replay gate on the Door 3 trace and real-frame tracker/OCR/place tests."""
from __future__ import annotations

import json
import sys
import time
import unittest
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.qa_harness.contract import load_contract
from tools.qa_harness.enforcement import LocomotionEnforcer
from tools.qa_harness.player_runtime.ocr import detect_prompt_text
from tools.qa_harness.player_runtime.places import fingerprint, same_place
from tools.qa_harness.player_runtime.tracker import LandmarkTracker, track_sequence
from tools.qa_harness.watchdog import load_jsonl, replay_trace

FRAMES = REPO_ROOT / "tools/qa_harness/fixtures/real-templu-frames"
LABELS = json.loads((FRAMES / "labels.json").read_text(encoding="utf-8"))
TRACE = REPO_ROOT / "tools/qa_harness/fixtures/door3-trace-run-1798523176.jsonl"


class TestReplayGate(unittest.TestCase):
    def test_door3_trace_suspends_within_ten_simulated_minutes(self) -> None:
        contract = load_contract()
        traces = load_jsonl(TRACE)
        result = replay_trace(traces, contract)
        self.assertTrue(result["suspended"], result)
        self.assertTrue(result["within_limit"], result)
        first = result["first_suspend"]
        self.assertLessEqual(first["elapsed_minutes"], 10.0)
        self.assertTrue(first["breaches"])
        # Named failure metrics must appear in the first suspend or the full-trace report.
        named = set(first["breaches"]) | set(result["final"]["breaches"])
        for metric in (
            "repeated_failed_maneuvers",
            "stall_stop_rate",
            "loco_time_vs_wall",
            "progress_stagnation",
        ):
            self.assertIn(metric, named, named)
        self.assertGreater(result["final"]["stall_stop_rate"], 0.12)
        self.assertLess(result["final"]["loco_time_vs_wall"], 0.25)
        self.assertGreater(result["final"]["median_footstep_think_ms"], 2000)
        self.assertEqual(result["final"]["progress_definition"], "scene_change|prompt|new_place|prompt_text")

    def test_enforcement_rejects_door3_short_motor_pattern(self) -> None:
        enf = LocomotionEnforcer(load_contract())
        traces = load_jsonl(TRACE)
        rejected = 0
        now = 0.0
        for i, event in enumerate(traces):
            now += 0.2
            if event.get("event") == "player_screenshot":
                enf.note_screenshot()
            elif event.get("event") == "player_motor":
                decision = enf.check_motor(int(event.get("requested_ms") or 0), now=now)
                if not decision.allowed:
                    rejected += 1
                    self.assertEqual(decision.violation, "screenshot_short_locomotion_pattern")
                    break
        self.assertGreaterEqual(rejected, 1)


class TestRealFrames(unittest.TestCase):
    def test_prompt_detection_accuracy(self) -> None:
        contract = load_contract()
        correct = 0
        rows = []
        for item in LABELS["prompts"]:
            image = Image.open(FRAMES / item["file"]).convert("RGB")
            pred = detect_prompt_text(image)
            ok = bool(pred["present"]) == bool(item["present"])
            correct += int(ok)
            rows.append({"file": item["file"], "truth": item["present"], "pred": pred["present"], "text": pred.get("text", "")[:80]})
        acc = correct / len(LABELS["prompts"])
        report = {"accuracy": acc, "n": len(LABELS["prompts"]), "correct": correct, "rows": rows}
        out = REPO_ROOT / "playtests/qualification/real-frames"
        out.mkdir(parents=True, exist_ok=True)
        (out / "prompt_accuracy.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print("PROMPT_ACCURACY", json.dumps({"accuracy": acc, "n": len(LABELS["prompts"]), "correct": correct}))
        self.assertGreaterEqual(acc, float(contract["thresholds"]["prompt_accuracy_min"]))

    def test_tracker_lock_and_latency_on_real_frames(self) -> None:
        contract = load_contract()
        locks = 0
        trials = 0
        timings = []
        details = []
        for item in LABELS["landmarks"]:
            image = Image.open(FRAMES / item["file"]).convert("RGB")
            tracker = LandmarkTracker(image, item["box"], item["label"])
            # Same-frame lock after a small translation simulates the next motor sample.
            shifted = image.transform(image.size, Image.AFFINE, (1, 0, -6, 0, 1, -3))
            t0 = time.perf_counter()
            result = tracker.update(shifted)
            timings.append((time.perf_counter() - t0) * 1000.0)
            trials += 1
            locked = result is not None and result["score"] >= 0.45
            locks += int(locked)
            details.append({"file": item["file"], "label": item["label"], "locked": locked, "result": result})
        lock_rate = locks / trials
        ordered = sorted(timings)
        p95 = ordered[max(0, int(round(0.95 * (len(ordered) - 1))))]
        report = {"lock_rate": lock_rate, "locks": locks, "trials": trials, "p95_ms": p95, "details": details}
        out = REPO_ROOT / "playtests/qualification/real-frames"
        out.mkdir(parents=True, exist_ok=True)
        (out / "tracker_lock.json").write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
        print("TRACKER_LOCK", json.dumps({"lock_rate": lock_rate, "p95_ms": p95, "trials": trials}))
        self.assertGreaterEqual(lock_rate, float(contract["thresholds"]["tracker_lock_min"]))
        self.assertLessEqual(p95, float(contract["thresholds"]["tracker_p95_ms_max"]))

    def test_place_recognition_revisit_and_new_place(self) -> None:
        hall_a = fingerprint(Image.open(FRAMES / "leg-hall.jpg").convert("RGB"))
        hall_b = fingerprint(Image.open(FRAMES / "cur.jpg").convert("RGB"))
        doors_a = fingerprint(Image.open(FRAMES / "door-approach-0122.jpg").convert("RGB"))
        doors_b = fingerprint(Image.open(FRAMES / "mv11.jpg").convert("RGB"))
        garden = fingerprint(Image.open(FRAMES / "mv1.jpg").convert("RGB"))
        self.assertTrue(same_place(hall_a, hall_b), "hall revisit should match")
        self.assertTrue(same_place(doors_a, doors_b), "front-door revisit should match")
        self.assertFalse(same_place(hall_a, garden), "hall vs garden must be a new place")
        seq = track_sequence(
            [
                Image.open(FRAMES / "door-approach-0122.jpg").convert("RGB"),
                Image.open(FRAMES / "mv11.jpg").convert("RGB"),
            ],
            [0.40, 0.20, 0.54, 0.48],
            "door",
        )
        self.assertGreaterEqual(seq["lock_rate"], 0.5)


if __name__ == "__main__":
    unittest.main()
