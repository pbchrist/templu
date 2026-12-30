#!/usr/bin/env python3
"""Phase 1A Adversarial Isolation, Clock Separation, Judgment & Automated Git Publisher Tests.

Runs 100% locally in-process (mock browser backend + local bare git remote in /tmp).
Never touches Beastmaster's running Chrome or port 19876.
"""
from __future__ import annotations

import base64
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.qa_harness.isolated_daemon import (
    DualSurfaceDaemon,
    IsolatedPlaytestController,
    LEGACY_BLOCKED_PORT,
    MockBrowserBackend,
)
from tools.qa_harness.judgment import append_checkpoint, build_checkpoint, load_checkpoints
from tools.qa_harness.qa_publisher import ConsolidatedQAQueue, IncrementalQAPublisher
from tools.qa_harness.qa_queue import (
    build_baseline_reclassification,
    convert_human_ticket,
    cross_link_queues,
    render_unified_index_markdown,
    validate_qa_entry,
)


def http_post(url: str, body: dict, token: str | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


class TestPhase1AIsolation(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="templu-p1a-test-"))
        self.backend = MockBrowserBackend()
        self.ctrl = IsolatedPlaytestController(backend=self.backend, runs_dir=self.tmp / "runs")
        self.daemon = DualSurfaceDaemon(self.ctrl, player_port=0, observer_port=0)
        self.daemon.start()
        self.p_base = f"http://127.0.0.1:{self.daemon.player_port}"
        self.o_base = f"http://127.0.0.1:{self.daemon.observer_port}"
        self.p_tok = self.ctrl.player_token
        self.o_tok = self.ctrl.observer_token

        code, res = http_post(
            f"{self.o_base}/observer/new_session",
            {"run_tag": "door1", "lore_background": "Begin"},
            self.o_tok,
        )
        self.assertEqual(code, 200, res)
        code, res = http_post(
            f"{self.o_base}/observer/goto",
            {"url": "https://pbchrist.github.io/templu/"},
            self.o_tok,
        )
        self.assertEqual(code, 200, res)

    def tearDown(self) -> None:
        self.daemon.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_legacy_port_blocked(self) -> None:
        with self.assertRaises(ValueError):
            DualSurfaceDaemon(self.ctrl, player_port=LEGACY_BLOCKED_PORT, observer_port=0)
        with self.assertRaises(ValueError):
            DualSurfaceDaemon(self.ctrl, player_port=0, observer_port=LEGACY_BLOCKED_PORT)

    def test_adversarial_player_requests_denied_403(self) -> None:
        forbidden_ops = [
            "/player/storage",
            "/player/set_storage",
            "/player/fps",
            "/player/state",
            "/player/eval",
            "/player/console",
            "/player/click_text",
            "/player/new_session",
            "/player/goto",
            "/player/shutdown",
            "/player/telemetry",
            "/player/trace_log",
            "/observer/telemetry",
            "/state",
            "/storage",
            "/fps",
            "/",
        ]
        for route in forbidden_ops:
            code, body = http_post(f"{self.p_base}{route}", {"op": "state"}, self.p_tok)
            self.assertEqual(code, 403, f"Expected 403 for Player route {route}, got {code}: {body}")

        # Disallowed input sub-action (e.g. DOM click_text or eval)
        code, _ = http_post(
            f"{self.p_base}/player/input",
            {"action": "click_text", "text": "Begin"},
            self.p_tok,
        )
        self.assertEqual(code, 403)

    def test_token_and_surface_separation(self) -> None:
        # Observer token rejected on Player port
        code, _ = http_post(f"{self.p_base}/player/health", {}, self.o_tok)
        self.assertEqual(code, 403)
        # Player token rejected on Observer port
        code, _ = http_post(f"{self.o_base}/observer/telemetry", {}, self.p_tok)
        self.assertEqual(code, 403)
        # Missing token rejected on both
        code, _ = http_post(f"{self.p_base}/player/health", {}, None)
        self.assertEqual(code, 403)
        code, _ = http_post(f"{self.o_base}/observer/health", {}, None)
        self.assertEqual(code, 403)
        # Observer cannot drive gameplay inputs
        for op in ("input", "press", "drag", "screenshot"):
            code, _ = http_post(f"{self.o_base}/observer/{op}", {"action": "press", "key": "w"}, self.o_tok)
            self.assertEqual(code, 403, f"Observer must not allow {op}")

    def test_path_traversal_denied_403(self) -> None:
        for bad_name in ("../observer/leak.png", "/etc/passwd", "sub/shot.png", "..\\evil.png", "shot.txt"):
            code, _ = http_post(f"{self.p_base}/player/screenshot", {"name": bad_name}, self.p_tok)
            self.assertEqual(code, 403, f"Expected 403 for screenshot name {bad_name}")

    def test_valid_player_responses_have_zero_privileged_fields(self) -> None:
        forbidden_keys = {
            "visibleText", "ui", "buttons", "recent_errors", "storage",
            "ls", "ss", "fps", "url", "title", "console", "localStorage", "iframe_count",
        }
        code, shot = http_post(f"{self.p_base}/player/screenshot", {"name": "s1.png"}, self.p_tok)
        self.assertEqual(code, 200, shot)
        self.assertTrue(Path(shot["path"]).exists())
        self.assertTrue(forbidden_keys.isdisjoint(set(shot.keys())))
        self.assertNotIn("frame_times_ms", shot["timing"])

        code, inp = http_post(
            f"{self.p_base}/player/input",
            {"action": "press", "key": "w", "hold_ms": 50},
            self.p_tok,
        )
        self.assertEqual(code, 200, inp)
        self.assertTrue(forbidden_keys.isdisjoint(set(inp.keys())))

        # Verify Observer CAN read telemetry separately
        code, tel = http_post(f"{self.o_base}/observer/telemetry", {}, self.o_tok)
        self.assertEqual(code, 200, tel)
        self.assertIn("frame_times_ms", tel)
        self.assertIn("p50_ms", tel["frame_times_ms"])
        self.assertIn("derived_fps", tel["frame_times_ms"])
        self.assertIn("localStorage_diff", tel)

    def test_new_session_resets_player_context_cleanly(self) -> None:
        code, s1 = http_post(f"{self.p_base}/player/screenshot", {"name": "run1.png"}, self.p_tok)
        self.assertEqual(code, 200)
        run1_id = self.ctrl.run_id
        self.assertEqual(s1["step"], 1)

        # Start fresh Book One run
        code, n2 = http_post(
            f"{self.o_base}/observer/new_session",
            {"run_tag": "door2", "lore_background": "Book One"},
            self.o_tok,
        )
        self.assertEqual(code, 200, n2)
        self.assertNotEqual(n2["run_id"], run1_id)

        # Player step counter, lore background, storage, and directory are completely fresh
        code, h2 = http_post(f"{self.p_base}/player/health", {}, self.p_tok)
        self.assertEqual(code, 200)
        self.assertEqual(h2["step"], 0)
        self.assertEqual(h2["lore_background"], "Book One")
        self.assertEqual(len(self.backend.local_storage), 0)
        self.assertEqual(len(self.backend.input_history), 0)

        # Observer preserves archived run ID separately
        code, oh = http_post(f"{self.o_base}/observer/health", {}, self.o_tok)
        self.assertIn(run1_id, oh["archived_runs"])

    def test_trace_clock_separation_under_2000ms_inference_sleep(self) -> None:
        # Step 1 baseline
        code, r1 = http_post(f"{self.p_base}/player/input", {"action": "press", "key": "e"}, self.p_tok)
        self.assertEqual(code, 200)
        render_before = r1["timing"]["game_render_ms"]

        # Inject a real 2.0-second synthetic inference pause
        time.sleep(2.0)

        # Step 2 after inference sleep
        code, r2 = http_post(f"{self.p_base}/player/input", {"action": "press", "key": "w"}, self.p_tok)
        self.assertEqual(code, 200)
        self.assertGreaterEqual(r2["timing"]["inference_think_ms"], 1900.0)
        self.assertEqual(r2["timing"]["game_render_ms"], render_before)

        # Verify observer trace preserves exact frame_times_ms unchanged
        code, tr = http_post(f"{self.o_base}/observer/trace_log", {}, self.o_tok)
        self.assertEqual(code, 200)
        input_traces = [t for t in tr["traces"] if t.get("event") == "player_input"]
        self.assertEqual(len(input_traces), 2)
        self.assertEqual(
            input_traces[0]["timing"]["frame_times_ms"]["p50_ms"],
            input_traces[1]["timing"]["frame_times_ms"]["p50_ms"],
        )
        self.assertGreaterEqual(input_traces[1]["timing"]["inference_think_ms"], 1900.0)


class TestPhase1AJudgmentAndSchema(unittest.TestCase):
    def test_cognitive_walkthrough_checkpoint_jsonl(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "checkpoints.jsonl"
            cp = build_checkpoint(
                run_id="run-001",
                step=12,
                beat_type="puzzle_failure_retry",
                room="market-street",
                world=1,
                door="Begin",
                screenshot_path="runs/run-001/player/step_0012.png",
                answers={
                    "objective_understood": "yes",
                    "actions_recognizable": "partial",
                    "feedback_sufficient": "no",
                    "difficulty_source": "poor_communication",
                },
                pxi_tags=[
                    {
                        "dimension": "clarity_of_goals",
                        "polarity": "negative",
                        "evidence": "Standing directly behind front apple crate showed no [E] prompt.",
                    }
                ],
            )
            self.assertEqual(cp["epistemic_basis"], "simulated_judgment")
            self.assertFalse(cp["is_validated_pxi_score"])
            self.assertEqual(cp["unknown_modalities"]["audio"], "unknown")
            append_checkpoint(p, cp)
            loaded = load_checkpoints(p)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0]["beat_type"], "puzzle_failure_retry")

    def test_reclassification_and_human_cross_link_no_id_collisions(self) -> None:
        baseline = build_baseline_reclassification()
        self.assertGreaterEqual(len(baseline), 5)
        for entry in baseline:
            self.assertEqual(validate_qa_entry(entry), [], f"Validation failed for {entry['id']}")

        # Distinguish confirmed technical defect vs probable usability issue
        by_id = {e["id"]: e for e in baseline}
        self.assertEqual(by_id["QA-001"]["finding_class"], "confirmed_technical_defect")
        self.assertEqual(by_id["QA-002"]["finding_class"], "probable_usability_issue")
        self.assertIn("agent_capability_limitation", by_id["QA-002"]["candidate_interpretations"])

        # Cross-link with a human HQA-001 ticket in market-street without colliding IDs
        human_raw = {
            "id": "HQA-001",
            "status": "open",
            "severity": "Major",
            "category": "Interaction / puzzle",
            "note": "No prompt behind apple crates on market street",
            "point": {"x": 0.42, "y": 0.61},
            "context": {"room": "market-street", "room_title": "Market Street", "world": 1, "door": "Begin"},
            "evidence": "evidence/fake.jpg",
            "created_at": "2026-12-27T12:00:00Z",
            "snapshot_key": "snap1",
        }
        h_entry = convert_human_ticket(human_raw)
        self.assertEqual(validate_qa_entry(h_entry), [])
        links = cross_link_queues(baseline, [h_entry])
        self.assertTrue(any(lk["auto_id"] == "QA-002" and lk["human_id"] == "HQA-001" for lk in links))
        md = render_unified_index_markdown(baseline, [h_entry], links)
        self.assertIn("QA-002", md)
        self.assertIn("HQA-001", md)


class TestPhase1AAutomatedGitPublisher(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="templu-gitpub-"))
        self.bare = self.tmp / "remote.git"
        self.work = self.tmp / "work"
        subprocess.run(["git", "init", "--bare", str(self.bare)], check=True, capture_output=True)
        subprocess.run(["git", "clone", str(self.bare), str(self.work)], check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Templu QA Bot"], cwd=self.work, check=True)
        subprocess.run(["git", "config", "user.email", "qa@templu.local"], cwd=self.work, check=True)
        (self.work / "README.md").write_text("# test\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.work, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=self.work, check=True, capture_output=True)
        subprocess.run(["git", "push", "origin", "HEAD"], cwd=self.work, check=True, capture_output=True)
        self.branch = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=self.work, check=True, capture_output=True, text=True
        ).stdout.strip()

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _sample_finding(
        self,
        *,
        severity: str,
        room: str,
        world: int,
        sig: str,
        run_id: str,
        shot: str,
    ) -> dict:
        return {
            "title": sig,
            "origin": "automated_agent",
            "category": "Controls/3D",
            "severity": severity,
            "priority": "P1" if severity in ("Critical", "Blocker") else "P2",
            "finding_class": "confirmed_technical_defect",
            "class": "game_defect",
            "player_impact": severity,
            "confidence": {
                "level": "high",
                "rationale": "Deterministic reproduction in mock/live test.",
                "reproducibility": "Always",
                "impact": severity,
            },
            "location": {
                "room": room,
                "room_title": room,
                "world": world,
                "door": "Begin",
                "precise_location": "Center plinth",
            },
            "reproduction_steps": [f"Enter {room} W{world}", f"Observe {sig}"],
            "evidence": {
                "run_id": run_id,
                "room": room,
                "world": world,
                "door": "Begin",
                "artifact_pointers": [shot],
                "observed_action": "WASD movement",
                "expected": "Normal traversal",
                "actual": sig,
                "timestamp": "2026-12-27T13:00:00Z",
                "related_tickets": [],
            },
            "epistemic_basis": {
                "verified_facts": [sig],
                "simulated_judgments": [],
                "human_observations": [],
            },
            "player_experience_dimension": ["ease_of_control"],
            "human_validation": "not_required",
            "status": "open",
            "defect_signature": sig,
        }

    def test_observer_auth_required_for_publisher(self) -> None:
        q = ConsolidatedQAQueue(self.work)
        with self.assertRaises(PermissionError):
            IncrementalQAPublisher(
                q,
                observer_token="wrong-player-token",
                expected_observer_token="real-observer-token",
            )

    def test_batching_critical_immediate_flush_dedup_and_human_integration(self) -> None:
        q = ConsolidatedQAQueue(self.work)
        seeded = q.seed_existing(build_baseline_reclassification())
        self.assertEqual(seeded, 7)

        tok = secrets.token_urlsafe(16)
        pub = IncrementalQAPublisher(
            q,
            observer_token=tok,
            expected_observer_token=tok,
            batch_size=3,
            batch_interval_s=30.0,
            remote="origin",
            branch=self.branch,
            auto_push=True,
        )
        try:
            # 1. Minor finding stays buffered (below batch_size=3, not Critical)
            r1 = pub.record_finding(
                self._sample_finding(
                    severity="Minor",
                    room="street",
                    world=1,
                    sig="street lamp shadow flicker",
                    run_id="run-a",
                    shot="runs/run-a/player/s1.png",
                ),
                agent="Agent-A",
                persona="First-time casual",
            )
            self.assertEqual(r1["action"], "created")
            self.assertEqual(r1["ticket_id"], "QA-008")
            self.assertFalse(r1["urgent_flush"])
            time.sleep(0.35)
            self.assertEqual(len(pub.publish_history), 0, "Minor finding should stay batched")

            # 2. Same defect reported by a DIFFERENT agent & persona -> deduplicated, evidence appended!
            r2 = pub.record_finding(
                self._sample_finding(
                    severity="Minor",
                    room="street",
                    world=1,
                    sig="street lamp shadow flicker",
                    run_id="run-b",
                    shot="runs/run-b/player/s9.png",
                ),
                agent="Agent-B",
                persona="Methodical completionist",
            )
            self.assertEqual(r2["action"], "deduplicated")
            self.assertEqual(r2["ticket_id"], "QA-008")
            self.assertEqual(r2["repro_count"], 2)

            # 3. Critical finding triggers IMMEDIATE commit + push!
            r3 = pub.record_finding(
                self._sample_finding(
                    severity="Critical",
                    room="archives",
                    world=2,
                    sig="archives world 2 spawn movement lock",
                    run_id="run-c",
                    shot="runs/run-c/player/arch.png",
                ),
                agent="Agent-A",
                persona="Experienced adventure gamer",
            )
            self.assertEqual(r3["ticket_id"], "QA-009")
            self.assertTrue(r3["urgent_flush"])

            deadline = time.time() + 5.0
            while len(pub.publish_history) == 0 and time.time() < deadline:
                time.sleep(0.05)
            self.assertGreaterEqual(len(pub.publish_history), 1)
            self.assertTrue(pub.publish_history[0]["ok"], pub.publish_history[0])
            self.assertTrue(pub.publish_history[0]["pushed"])
            self.assertEqual(pub.publish_history[0]["reason"], "critical_immediate")

            # 4. Integrate human HQA-001 ticket from tools/import_human_qa.py without overwriting QA-*
            human_dir = self.work / "playtests" / "human-qa"
            human_dir.mkdir(parents=True, exist_ok=True)
            (human_dir / "tickets.json").write_text(
                json.dumps([
                    {
                        "id": "HQA-001",
                        "status": "open",
                        "severity": "Major",
                        "category": "Visual / clipping",
                        "note": "Flicker on Sable Street lamp",
                        "point": {"x": 0.5, "y": 0.5},
                        "context": {"room": "street", "room_title": "Sable Street", "world": 1, "door": "Begin"},
                        "evidence": "evidence/test.jpg",
                        "created_at": "2026-12-27T13:05:00Z",
                        "snapshot_key": "s1",
                    }
                ]),
                encoding="utf-8",
            )
            added_h = pub.sync_human_and_schedule()
            self.assertEqual(added_h, 1)
            flush_rec = pub.flush(reason="post_human_sync")
            self.assertIsNotNone(flush_rec)
            self.assertTrue(flush_rec["pushed"])
        finally:
            pub.stop(flush=True)

        # Verify remote bare repo actually received the commits & consolidated queue
        log_out = subprocess.run(
            ["git", "--git-dir", str(self.bare), "log", "--oneline", "-n", "5"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        self.assertIn("qa(critical):", log_out)
        self.assertIn("QA-009", log_out)

        saved = json.loads((self.work / "playtests/qa-queue.json").read_text(encoding="utf-8"))
        qa8 = next(t for t in saved["automated_tickets"] if t["id"] == "QA-008")
        self.assertEqual(qa8["repro_count"], 2)
        self.assertEqual(len(qa8["supporting_evidence"]), 2)
        self.assertEqual({e["persona"] for e in qa8["supporting_evidence"]}, {"First-time casual", "Methodical completionist"})
        self.assertEqual(len(saved["human_tickets"]), 1)
        self.assertEqual(saved["human_tickets"][0]["id"], "HQA-001")
        self.assertTrue(any(lk["auto_id"] == "QA-008" and lk["human_id"] == "HQA-001" for lk in saved["cross_links"]))


    def test_offline_disconnect_and_reconnect_retry_push(self) -> None:
        q = ConsolidatedQAQueue(self.work)
        pub = IncrementalQAPublisher(
            q,
            observer_token="obs-tok",
            expected_observer_token="obs-tok",
            batch_size=1,
            batch_interval_s=60.0,
            remote="origin",
            branch=self.branch,
            auto_push=True,
        )
        try:
            # 1. Online publish + dedupe check
            f1 = self._sample_finding(severity="Major", room="grand-hall", world=1, sig="gate5-dedupe", run_id="r1", shot="s1.png")
            r1 = pub.record_finding(f1)
            self.assertEqual(r1["action"], "created")
            r1_dup = pub.record_finding(f1)
            self.assertEqual(r1_dup["action"], "deduplicated")
            self.assertEqual(r1_dup["ticket_id"], r1["ticket_id"])
            self.assertEqual(r1_dup["repro_count"], 2)
            time.sleep(0.5)

            # 2. Simulate network disconnect
            subprocess.run(["git", "remote", "set-url", "origin", str(self.tmp / "unreachable.git")], cwd=self.work, check=True)
            f2 = self._sample_finding(severity="Major", room="grand-hall", world=1, sig="gate5-offline", run_id="r2", shot="s2.png")
            r2 = pub.record_finding(f2)
            self.assertEqual(r2["action"], "created")
            time.sleep(0.5)
            self.assertTrue(pub._needs_push)
            self.assertFalse(pub.publish_history[-1]["pushed"])

            # 3. Restore remote and flush -> retry push succeeds without losing local commit
            subprocess.run(["git", "remote", "set-url", "origin", str(self.bare)], cwd=self.work, check=True)
            retry_rec = pub.flush(reason="reconnect")
            self.assertIsNotNone(retry_rec)
            self.assertTrue(retry_rec["pushed"])
            self.assertFalse(pub._needs_push)
        finally:
            pub.stop(flush=False)

        local_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.work, text=True).strip()
        remote_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.bare, text=True).strip()
        self.assertEqual(local_head, remote_head)
        data = json.loads((self.work / "playtests/qa-queue.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["automated_tickets"]), 2)
        self.assertEqual(data["automated_tickets"][0]["repro_count"], 2)


class TestImportHumanQAStatic(unittest.TestCase):
    def test_import_human_qa_cli_and_dedup(self) -> None:
        # Build minimal valid JPEG bytes (SOI + EOI)
        fake_jpg = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
        b64 = base64.b64encode(fake_jpg).decode("ascii")
        export_obj = {
            "schema": "templu.qa.v1",
            "tickets": [
                {
                    "id": 1,
                    "ticket_id": "QA-001",
                    "status": "open",
                    "severity": "Major",
                    "category": "Visual / clipping",
                    "note": "Test pin",
                    "point": {"x": 0.25, "y": 0.75},
                    "context": {"room": "street", "room_title": "Sable Street", "world": 1, "door": "Begin"},
                    "created_at": "2026-12-27T12:00:00Z",
                    "snapshot_key": "snap-1",
                    "screenshot": {"data": f"data:image/jpeg;base64,{b64}", "width": 800, "height": 450, "source": "upload"},
                }
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            exp = Path(td) / "export.json"
            out = Path(td) / "human-qa"
            exp.write_text(json.dumps(export_obj), encoding="utf-8")
            r1 = subprocess.run(
                [sys.executable, str(REPO_ROOT / "tools/import_human_qa.py"), str(exp), "--out", str(out)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertIn("Imported 1 new tickets; 1 total", r1.stdout)
            r2 = subprocess.run(
                [sys.executable, str(REPO_ROOT / "tools/import_human_qa.py"), str(exp), "--out", str(out)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertIn("Imported 0 new tickets; 1 total", r2.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class PlaywrightOwnerThreadSafetyTest(unittest.TestCase):
    """Playwright ops submitted from many HTTP-style worker threads run on ONE owner thread."""

    def test_owner_thread_serializes_calls_from_worker_threads(self) -> None:
        from tools.qa_harness.isolated_daemon import PlaywrightOwnerThread, build_launch_config

        owner = PlaywrightOwnerThread()
        try:
            seen: list[int] = []
            lock = threading.Lock()

            def record() -> int:
                ident = threading.get_ident()
                with lock:
                    seen.append(ident)
                return ident

            results: list[int] = []
            workers = [threading.Thread(target=lambda: results.append(owner.call(record))) for _ in range(8)]
            for w in workers:
                w.start()
            for w in workers:
                w.join(10)
            self.assertEqual(len(results), 8)
            self.assertEqual(set(seen), {owner.ident})
            self.assertNotIn(threading.get_ident(), seen)

            def boom() -> None:
                raise RuntimeError("propagated")

            with self.assertRaises(RuntimeError):
                owner.call(boom)
            # owner thread survives an exception and keeps serving
            self.assertEqual(owner.call(record), owner.ident)
        finally:
            owner.stop()

        old = os.environ.get("TEMPLU_GPU")
        try:
            os.environ["TEMPLU_GPU"] = "1"
            args = build_launch_config()["args"]
            for flag in ("--use-gl=angle", "--use-angle=gl-egl",
                         "--render-node-override=/dev/dri/renderD129", "--enable-gpu-rasterization"):
                self.assertIn(flag, args)
            self.assertEqual(build_launch_config()["env"].get("DRI_PRIME"), "1")
            self.assertEqual(build_launch_config()["env"].get("EGL_PLATFORM"), "gbm")
            os.environ["TEMPLU_GPU"] = "0"
            self.assertIn("--use-angle=gl-egl", build_launch_config()["args"])
        finally:
            if old is None:
                os.environ.pop("TEMPLU_GPU", None)
            else:
                os.environ["TEMPLU_GPU"] = old

class ObserverStorageStateHandoffTest(unittest.TestCase):
    """Observer-only storage_state_path restores save on new_session; Player cannot call it."""

    def test_storage_state_restore_and_player_rejection(self) -> None:
        from tools.qa_harness.isolated_daemon import (
            IsolatedPlaytestController,
            MockBrowserBackend,
        )

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ss_file = td_path / "door2-storage-state.json"
            saved_val = json.dumps({"now": {"book": "fv", "solved": ["before", "rock"], "rooms": {"manor": {"at": "window", "honey": True}}}})
            ss_file.write_text(json.dumps({
                "cookies": [],
                "origins": [{"origin": "https://pbchrist.github.io", "localStorage": [{"name": "nyandor-game", "value": saved_val}]}],
            }), encoding="utf-8")

            ctrl = IsolatedPlaytestController(
                backend=MockBrowserBackend(),
                runs_dir=td_path / "runs",
                player_token="p-tok",
                observer_token="o-tok",
            )
            # Missing file -> 400
            code, body = ctrl.observer_do("new_session", {"lore_background": "Begin", "storage_state_path": str(td_path / "nope.json")})
            self.assertEqual(code, 400)
            # Valid storage_state_path -> restores localStorage and keeps it across goto
            code, body = ctrl.observer_do("new_session", {"lore_background": "Begin", "storage_state_path": str(ss_file)})
            self.assertEqual(code, 200)
            code, _ = ctrl.observer_do("goto", {"url": "https://pbchrist.github.io/templu/"})
            self.assertEqual(code, 200)
            code, tel = ctrl.observer_do("telemetry", {})
            self.assertEqual(code, 200)
            self.assertEqual(tel["localStorage"]["nyandor-game"], saved_val)
            # Player port strictly rejects new_session / storage_state_path
            p_code, _ = ctrl.player_do("new_session", {"storage_state_path": str(ss_file)})
            self.assertEqual(p_code, 403)
