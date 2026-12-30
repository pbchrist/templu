#!/usr/bin/env python3
"""Real Chromium fixture for layered runtime + motor. Not a live Tol Manor run."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


@unittest.skipUnless(os.getenv("TEMPLU_TEST_CHROMIUM"), "set TEMPLU_TEST_CHROMIUM to a Chromium executable or auto")
class TestLayeredRuntimeChromium(unittest.TestCase):
    def test_synthetic_fixture_motor_and_intent(self) -> None:
        from tools.qa_harness.isolated_daemon import (
            DualSurfaceDaemon,
            IsolatedPlaytestController,
            PlaywrightBrowserBackend,
        )
        from tools.qa_harness.player_runtime.client import PlayerClient
        from tools.qa_harness.player_runtime.runtime import LayeredPlayerRuntime
        from tools.qa_harness.visual_motor import Drive, drive

        chrome = None if os.environ["TEMPLU_TEST_CHROMIUM"] == "auto" else os.environ["TEMPLU_TEST_CHROMIUM"]
        fixture = REPO_ROOT / "tools" / "qa_harness" / "fixtures" / "tol_manor_synthetic.html"
        runs = Path(tempfile.mkdtemp(prefix="templu-chromefixture-"))
        backend = PlaywrightBrowserBackend(chrome_path=chrome)
        ctrl = IsolatedPlaytestController(backend=backend, runs_dir=runs)
        daemon = DualSurfaceDaemon(ctrl, player_port=0, observer_port=0)
        daemon.start()
        try:
            def obs(op, body):
                req = urllib.request.Request(
                    f"http://127.0.0.1:{daemon.observer_port}/observer/{op}",
                    data=json.dumps(body).encode(),
                    headers={
                        "Authorization": f"Bearer {ctrl.observer_token}",
                        "Content-Type": "application/json",
                    },
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=20) as resp:
                    return json.loads(resp.read().decode())

            obs("new_session", {"run_tag": "fixture", "lore_background": "Begin", "width": 800, "height": 500})
            obs("goto", {"url": fixture.resolve().as_uri(), "wait": "load", "sleep": 0.3})
            client = PlayerClient(f"http://127.0.0.1:{daemon.player_port}", ctrl.player_token, timeout_s=30)
            shot = client.screenshot("fixture.png", include_base64=True)
            self.assertIn("image_base64", shot)
            self.assertNotIn("localStorage", shot)
            motor = client.motor({
                "keys": ["w"],
                "duration_ms": 2600,
                "sample_ms": 125,
                "stop_on_prompt": True,
                "include_base64": True,
            })
            print("CHROMIUM_FIXTURE_MOTOR", json.dumps({k: motor[k] for k in motor if k != "evidence"}))
            self.assertTrue(motor["keys_released"])
            self.assertGreaterEqual(motor["sample_count"], 3)
            self.assertNotEqual(motor["reason"], "prompt")
            runtime = LayeredPlayerRuntime(client, runs / "memory", ctrl.run_id or "fixture")
            result = runtime.execute_intent("go_to_lit_doorway", max_cycles=4)
            print("CHROMIUM_FIXTURE_INTENT", json.dumps(result, default=str)[:1000])
            self.assertIn(result.get("status"), {"arrival", "prompt", "scene_change", "duration", "possible_stall", "landmark_lost", "max_cycles"})
            mem = runs / "memory" / f"{ctrl.run_id}-spatial.json"
            self.assertTrue(mem.exists())
        finally:
            daemon.stop()
            backend.close()


if __name__ == "__main__":
    unittest.main()
