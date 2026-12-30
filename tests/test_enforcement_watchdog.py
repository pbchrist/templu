#!/usr/bin/env python3
"""Enforcement, isolation, watchdog suspend, motor stop/release tests."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.qa_harness.contract import load_contract
from tools.qa_harness.enforcement import LocomotionEnforcer
from tools.qa_harness.isolated_daemon import (
    DualSurfaceDaemon,
    IsolatedPlaytestController,
    MockBrowserBackend,
)
from tools.qa_harness.player_runtime.client import PlayerClient
from tools.qa_harness.player_runtime.spatial import SpatialMemory
from tools.qa_harness.watchdog import analyze_trace
from tools.qa_harness.qa_queue import default_navigation_class, require_publication_fields


def http_post(url: str, body: dict, token: str | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


class TestEnforcementAndWatchdog(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="templu-enf-"))
        self.backend = MockBrowserBackend()
        self.ctrl = IsolatedPlaytestController(backend=self.backend, runs_dir=self.tmp / "runs")
        self.daemon = DualSurfaceDaemon(self.ctrl, player_port=0, observer_port=0)
        self.daemon.start()
        self.p = f"http://127.0.0.1:{self.daemon.player_port}"
        self.o = f"http://127.0.0.1:{self.daemon.observer_port}"
        code, _ = http_post(f"{self.o}/observer/new_session", {"lore_background": "Begin"}, self.ctrl.observer_token)
        self.assertEqual(code, 200)

    def tearDown(self) -> None:
        self.daemon.stop()

    def test_long_locomotion_press_rejected(self) -> None:
        code, body = http_post(
            f"{self.p}/player/input",
            {"action": "press", "key": "w", "hold_ms": 800},
            self.ctrl.player_token,
        )
        self.assertEqual(code, 409, body)
        self.assertEqual(body["violation"], "locomotion_key_outside_motor")
        log = (self.ctrl.observer_dir / "compliance.jsonl").read_text(encoding="utf-8")
        self.assertIn("locomotion_key_outside_motor", log)

    def test_interaction_keys_allowed(self) -> None:
        for key in ("e", "h", "1", "Escape"):
            code, body = http_post(
                f"{self.p}/player/input",
                {"action": "press", "key": key},
                self.ctrl.player_token,
            )
            self.assertEqual(code, 200, body)

    def test_screenshot_short_motor_pattern_rejected(self) -> None:
        token = self.ctrl.player_token
        rejected = False
        for i in range(6):
            code, _ = http_post(f"{self.p}/player/screenshot", {"name": f"p{i}.png"}, token)
            self.assertEqual(code, 200)
            code, body = http_post(
                f"{self.p}/player/motor",
                {"keys": ["w"], "duration_ms": 900},
                token,
            )
            if code == 409:
                rejected = True
                self.assertEqual(body["violation"], "screenshot_short_locomotion_pattern")
                break
        self.assertTrue(rejected)

    def test_player_token_denied_on_observer_and_suspend(self) -> None:
        for route in ("/observer/telemetry", "/observer/trace_log", "/observer/compliance", "/observer/suspend"):
            code, _ = http_post(f"{self.o}{route}", {}, self.ctrl.player_token)
            self.assertEqual(code, 403, route)
        for route in ("/player/storage", "/player/eval", "/player/telemetry", "/player/state"):
            code, _ = http_post(f"{self.p}{route}", {}, self.ctrl.player_token)
            self.assertEqual(code, 403, route)

    def test_watchdog_suspends_session(self) -> None:
        code, body = http_post(
            f"{self.o}/observer/suspend",
            {"reason": "test_watchdog", "source": "watchdog"},
            self.ctrl.observer_token,
        )
        self.assertEqual(code, 200, body)
        code, body = http_post(f"{self.p}/player/screenshot", {"name": "after.png"}, self.ctrl.player_token)
        self.assertEqual(code, 423, body)
        remediations = list(self.ctrl.observer_dir.glob("remediation-*.json"))
        self.assertTrue(remediations)

    def test_motor_stop_and_key_release(self) -> None:
        code, body = http_post(
            f"{self.p}/player/motor",
            {"keys": ["w"], "duration_ms": 2600, "stop_on_prompt": True},
            self.ctrl.player_token,
        )
        self.assertEqual(code, 200, body)
        self.assertTrue(body["keys_released"])
        self.assertIn(body["reason"], {"possible_stall", "duration", "prompt", "scene_change", "capture_slow"})
        self.assertEqual(self.backend.input_history[-1]["action"], "key_up")

    def test_runtime_player_refuses_observer_token(self) -> None:
        old = os.environ.get("TEMPLU_OBSERVER_TOKEN")
        os.environ["TEMPLU_OBSERVER_TOKEN"] = "leak"
        try:
            with self.assertRaises(RuntimeError):
                PlayerClient("http://127.0.0.1:9", "player")
        finally:
            if old is None:
                os.environ.pop("TEMPLU_OBSERVER_TOKEN", None)
            else:
                os.environ["TEMPLU_OBSERVER_TOKEN"] = old

    def test_spatial_memory_survives_restart(self) -> None:
        path = self.tmp / "mem.json"
        mem = SpatialMemory(path)
        mem.note_room("abc", "hall")
        mem.note_failed_approach("go_to_lit_doorway", "possible_stall")
        again = SpatialMemory(path)
        self.assertEqual(again.data["rooms_visited"][0]["signature"], "abc")
        self.assertEqual(again.data["failed_approaches"][0]["reason"], "possible_stall")

    def test_watchdog_detects_door3_like_pattern(self) -> None:
        contract = load_contract()
        traces = []
        for i in range(25):
            traces.append({
                "event": "player_screenshot",
                "sha256": f"s{i}",
                "timing": {"inference_think_ms": 50, "wall_elapsed_ms": i * 1000},
            })
            traces.append({
                "event": "player_input",
                "action": "press",
                "key": "w",
                "timing": {"input_dispatch_ms": 400, "inference_think_ms": 12000, "wall_elapsed_ms": i * 1000 + 10},
            })
        report = analyze_trace(traces, [], contract)
        self.assertLess(report["motor_share"], 0.95)
        self.assertIn("motor_share", report["breaches"])

    def test_watchdog_flags_door3_trace_pattern(self) -> None:
        from tools.qa_harness.watchdog import load_jsonl
        traces = load_jsonl(REPO_ROOT / "tools/qa_harness/fixtures/door3-trace-run-1798523176.jsonl")
        report = analyze_trace(traces, [], load_contract())
        self.assertEqual(report["motor_calls"], 502)
        self.assertGreaterEqual(report["stalls"], 6)
        self.assertIn("repeated_failed_maneuvers", report["breaches"])
        self.assertIn("screenshot_short_locomotion_pattern", report["breaches"])
        self.assertTrue(report["suspend"])

    def test_navigation_failure_defaults_to_agent_limitation(self) -> None:
        self.assertEqual(default_navigation_class(False), "agent_limitation")
        self.assertEqual(default_navigation_class(True), "game_defect")

    def test_publication_requires_class_and_evidence(self) -> None:
        errs = require_publication_fields({"id": "QA-098", "finding_class": "agent_capability_limitation"})
        self.assertTrue(errs)

    def test_fifty_blind_screenshot_motor_rounds_are_rejected(self) -> None:
        token = self.ctrl.player_token
        rejected = 0
        allowed = 0
        for i in range(50):
            code, body = http_post(f"{self.p}/player/screenshot", {"name": f"blind{i}.png"}, token)
            if code == 423:
                rejected += 1
                break
            self.assertEqual(code, 200, body)
            code, body = http_post(
                f"{self.p}/player/motor",
                {"keys": ["w"], "duration_ms": 6000},
                token,
            )
            if code in {409, 423}:
                rejected += 1
                if code == 409:
                    self.assertIn(body["violation"], {"landmark_steer_required", "landmark_free_budget_exhausted"})
            else:
                allowed += 1
                self.assertEqual(code, 200, body)
        self.assertGreaterEqual(rejected, 1)
        self.assertLessEqual(allowed, int(load_contract()["thresholds"]["landmark_free_motor_budget"]))


class TestWatchdogCheatTraces(unittest.TestCase):
    def test_watch_change_cheat_trace_does_not_count_as_progress(self) -> None:
        traces = []
        t = 0.0
        while t <= 40 * 60 * 1000:
            traces.append({
                "event": "player_motor",
                "requested_ms": 4000,
                "landmark": [0.2, 0.2, 0.4, 0.5],
                "steer": ["a", "d"],
                "watch": [0.10, 0.10, 0.40, 0.30],
                "watch_is_prompt": False,
                "prompt": False,
                "new_place": False,
                "progress_kind": None,
                "motor": {
                    "reason": "watch_change",
                    "motion_ms": 4000,
                    "wall_ms": 4100,
                    "sample_gaps_ms": [180] * 22,
                    "landmark_used": True,
                    "steer_used": True,
                },
                "wall_elapsed_ms": t,
                "inference_think_ms": 200,
            })
            t += 30_000
        report = analyze_trace(traces, [], load_contract())
        self.assertEqual(report["progress_events"], 0)
        self.assertIn("progress_stagnation", report["breaches"])
        self.assertTrue(report["suspend"])

    def test_scene_change_every_nine_minutes_does_not_count_as_progress(self) -> None:
        traces = []
        for i in range(5):
            t = i * 9 * 60 * 1000
            traces.append({
                "event": "player_motor",
                "requested_ms": 4000,
                "landmark": [0.2, 0.2, 0.4, 0.5],
                "steer": ["a", "d"],
                "prompt": False,
                "new_place": False,
                "progress_kind": None,
                "motor": {
                    "reason": "scene_change",
                    "motion_ms": 4000,
                    "wall_ms": 4100,
                    "sample_gaps_ms": [180] * 22,
                    "landmark_used": True,
                    "steer_used": True,
                },
                "wall_elapsed_ms": t,
                "inference_think_ms": 200,
            })
        traces.append({
            "event": "player_screenshot",
            "sha256": "end",
            "new_place": False,
            "prompt": False,
            "wall_elapsed_ms": 40 * 60 * 1000,
            "timing": {"wall_elapsed_ms": 40 * 60 * 1000},
        })
        report = analyze_trace(traces, [], load_contract(), now_wall_ms=40 * 60 * 1000)
        self.assertEqual(report["progress_events"], 0)
        self.assertIn("progress_stagnation", report["breaches"])
        self.assertTrue(report["suspend"])


class TestEnforcerUnit(unittest.TestCase):
    def test_rate_limit(self) -> None:
        enf = LocomotionEnforcer(load_contract())
        now = time.monotonic()
        allowed = 0
        for i in range(6):
            d = enf.check_input("press", {"key": "w", "hold_ms": 40}, now=now + i * 0.1)
            if d.allowed:
                allowed += 1
        self.assertEqual(allowed, 4)
        d = enf.check_input("press", {"key": "w", "hold_ms": 40}, now=now + 0.7)
        self.assertFalse(d.allowed)


if __name__ == "__main__":
    unittest.main()
