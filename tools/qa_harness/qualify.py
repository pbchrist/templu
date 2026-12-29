#!/usr/bin/env python3
"""Qualify the layered Runtime Player against a representative route set.

Synthetic VM runs must be labelled synthetic. This script never invents human
timings. Live Tol Manor qualification on Beastmaster is a Director gate.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

try:
    from .contract import load_contract
    from .motor_report import report as motor_report
    from .watchdog import analyze_trace, load_jsonl
except ImportError:
    from contract import load_contract
    from motor_report import report as motor_report
    from watchdog import analyze_trace, load_jsonl

ROUTE_SET = [
    "stairs",
    "corridors",
    "doorways",
    "furnished_rooms",
    "outdoor_road",
    "hill",
]


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * p) - 1)]


def baseline_metrics(trace_path: Path) -> dict[str, Any]:
    traces = load_jsonl(trace_path)
    motors = [e for e in traces if e.get("event") == "player_motor"]
    shots = [e for e in traces if e.get("event") == "player_screenshot"]
    gaps = [g for m in motors for g in (m.get("motor") or {}).get("sample_gaps_ms", [])]
    thinks = []
    for e in traces:
        think = e.get("inference_think_ms")
        if think is None:
            think = (e.get("timing") or {}).get("inference_think_ms")
        if think is not None:
            thinks.append(float(think))
    landmark_used = sum(
        1 for m in motors
        if any("landmark_x" in s for s in (m.get("motor") or {}).get("samples") or [])
    )
    wall = 0.0
    if traces:
        last = traces[-1]
        wall = float(last.get("wall_elapsed_ms") or (last.get("timing") or {}).get("wall_elapsed_ms") or 0)
    return {
        "trace": str(trace_path),
        "motor_calls": len(motors),
        "screenshots": len(shots),
        "landmark_motor_calls": landmark_used,
        "steer_field_present": any("steer" in e for e in motors),
        "p95_sample_gap_ms": percentile(gaps, 0.95),
        "p50_sample_gap_ms": percentile(gaps, 0.50),
        "mean_inference_think_ms": round(sum(thinks) / len(thinks), 1) if thinks else None,
        "wall_ms": wall,
        "motor_report": motor_report(traces),
    }


def empty_human_benchmark() -> dict[str, Any]:
    return {
        "status": "unmeasured",
        "note": "Human traversal timings must be measured from a recorded human run. No human run was available, so these fields are empty.",
        "completion": None,
        "wall_time_s": None,
        "route_times_s": {name: None for name in ROUTE_SET},
    }


def write_reports(out_dir: Path, payload: dict[str, Any]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "qualification.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"# Qualification report ({payload['label']})",
        "",
        f"- Mode: `{payload['mode']}`",
        f"- Host: `{payload['host']}`",
        f"- Synthetic: **{payload['synthetic']}**",
        f"- Beastmaster live Tol Manor: **not claimed**",
        f"- Completion: {payload['completion']}",
        f"- Wall time s: {payload['wall_time_s']}",
        f"- Motor share: {payload['motor_share']}",
        f"- p50 feedback ms: {payload['p50_feedback_ms']}",
        f"- p95 feedback ms: {payload['p95_feedback_ms']}",
        f"- Reasoning calls: {payload['reasoning_calls']}",
        f"- Stall recoveries: {payload['stall_recoveries']}",
        f"- Violations: {payload['violations']}",
        "",
        "## Human benchmark",
        "",
        payload["human_benchmark"]["note"],
        "",
        "## Baseline Door 3 trace",
        "",
        "```json",
        json.dumps(payload["baseline"], indent=2),
        "```",
        "",
        "## Limitations",
        "",
    ]
    for item in payload.get("limitations", []):
        lines.append(f"- {item}")
    (out_dir / "qualification.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_synthetic(out_dir: Path, baseline: Path) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright

    try:
        from .isolated_daemon import DualSurfaceDaemon, IsolatedPlaytestController, PlaywrightBrowserBackend
        from .player_runtime.client import PlayerClient
        from .player_runtime.runtime import LayeredPlayerRuntime
    except ImportError:
        from isolated_daemon import DualSurfaceDaemon, IsolatedPlaytestController, PlaywrightBrowserBackend
        from player_runtime.client import PlayerClient
        from player_runtime.runtime import LayeredPlayerRuntime

    contract = load_contract()
    fixture = Path(__file__).resolve().parent / "fixtures" / "tol_manor_synthetic.html"
    runs = Path(tempfile.mkdtemp(prefix="templu-qual-"))
    chrome_env = os.environ.get("TEMPLU_TEST_CHROMIUM", "").strip()
    chrome_path = None if chrome_env in ("", "auto") else chrome_env
    backend = PlaywrightBrowserBackend(chrome_path=chrome_path)
    ctrl = IsolatedPlaytestController(backend=backend, runs_dir=runs)
    daemon = DualSurfaceDaemon(ctrl, player_port=0, observer_port=0)
    daemon.start()
    t0 = time.perf_counter()
    limitations = [
        "This is a synthetic headless fixture on the engineering VM, not Beastmaster and not live Tol Manor.",
        "Human benchmark slots are empty because no recorded human run was provided.",
    ]
    intents_done = []
    recoveries = 0
    try:
        import urllib.request
        def obs(op, body):
            req = urllib.request.Request(
                f"http://127.0.0.1:{daemon.observer_port}/observer/{op}",
                data=json.dumps(body).encode(),
                headers={"Authorization": f"Bearer {ctrl.observer_token}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode())
        obs("new_session", {"run_tag": "qual-synth", "lore_background": "Begin", "width": 800, "height": 500})
        obs("goto", {"url": fixture.resolve().as_uri(), "wait": "load", "sleep": 0.2})
        client = PlayerClient(f"http://127.0.0.1:{daemon.player_port}", ctrl.player_token, timeout_s=30)
        runtime = LayeredPlayerRuntime(client, runs / "memory", ctrl.run_id or "synth")
        for intent in ("go_to_lit_doorway", "explore_unexplored_exits", "follow_road_downhill"):
            result = runtime.execute_intent(intent, max_cycles=6)
            intents_done.append({"intent": intent, "result": result})
            recoveries += runtime.motor.recoveries
        traces = load_jsonl(Path(ctrl.observer_dir) / "trace.jsonl")
        compliance = load_jsonl(Path(ctrl.observer_dir) / "compliance.jsonl")
        metrics = analyze_trace(traces, compliance, contract)
        motors = [e for e in traces if e.get("event") == "player_motor"]
        gaps = [g for m in motors for g in (m.get("motor") or {}).get("sample_gaps_ms", [])]
        wall = time.perf_counter() - t0
        completion = any(item["result"].get("status") in {"arrival", "prompt", "scene_change"} for item in intents_done)
        payload = {
            "label": "SYNTHETIC — not Beastmaster, not live Tol Manor",
            "mode": "synthetic",
            "host": os.uname().nodename,
            "synthetic": True,
            "beastmaster_live_claimed": False,
            "completion": completion,
            "wall_time_s": round(wall, 3),
            "motor_share": metrics["motor_share"],
            "p50_feedback_ms": percentile(gaps, 0.50),
            "p95_feedback_ms": percentile(gaps, 0.95),
            "reasoning_calls": runtime.reasoning_calls,
            "stall_recoveries": recoveries,
            "violations": ctrl.enforcer.violation_count,
            "intents": intents_done,
            "watchdog_metrics": metrics,
            "baseline": baseline_metrics(baseline),
            "human_benchmark": empty_human_benchmark(),
            "route_set": ROUTE_SET,
            "contract_sha256": __import__("hashlib").sha256(
                Path(__file__).resolve().parent.joinpath("contract.json").read_bytes()
            ).hexdigest(),
            "limitations": limitations + [
            "Door 3 audit verification: 502 motor calls, 417 screenshots, 90 press, 76 drag, 66 click_xy. Landmark tracking appeared in 1 of 502 motor calls; steer was used in 0. Overall motor sample-gap p95 was 199.1 ms, not 211 ms; 211.5 ms was the last call's p95. Mean motion_ms was 1860. Mean inference_think_ms across player ops was 4408.7, not 12000; 85 of 1182 player ops exceeded 10000 ms think.",
            "A 95% motor-share gate alone would not have failed the Door 3 trace, because locomotion already went through /player/motor. The failure was short holds plus reasoning between footsteps, unused steer, and 79 stall stops.",
            "Watchdog progress is a detected prompt/dialogue or visual recognition of a new place. A changed screenshot hash, a player-chosen watch_change, or a scene_change without a new place is not progress.",
            "Human traversal benchmarks are unmeasured.",
            "Live Tol Manor qualification on Beastmaster was not run in this engineering pass.",
        ],
            "run_id": ctrl.run_id,
        }
        write_reports(out_dir, payload)
        return payload
    finally:
        daemon.stop()
        try:
            backend.close()
        except Exception:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("synthetic", "live"), default="synthetic")
    parser.add_argument("--out-dir", type=Path, default=Path("playtests/qualification"))
    parser.add_argument(
        "--baseline-trace",
        type=Path,
        default=Path(__file__).resolve().parent / "fixtures" / "door3-trace-run-1798523176.jsonl",
    )
    args = parser.parse_args()
    if args.mode == "live":
        payload = {
            "label": "LIVE Tol Manor qualification is a Director gate and was not run by this invocation",
            "mode": "live",
            "host": os.uname().nodename,
            "synthetic": False,
            "beastmaster_live_claimed": False,
            "completion": None,
            "wall_time_s": None,
            "motor_share": None,
            "p50_feedback_ms": None,
            "p95_feedback_ms": None,
            "reasoning_calls": None,
            "stall_recoveries": None,
            "violations": None,
            "baseline": baseline_metrics(args.baseline_trace),
            "human_benchmark": empty_human_benchmark(),
            "route_set": ROUTE_SET,
            "limitations": [
                "Live qualification requires Beastmaster GPU1, the isolated daemon, and Director verification.",
                "This command refuses to claim a live pass.",
            ],
        }
        write_reports(args.out_dir, payload)
        print(json.dumps(payload, indent=2))
        return
    payload = run_synthetic(args.out_dir, args.baseline_trace)
    print(json.dumps({k: payload[k] for k in payload if k != "intents"}, indent=2))


if __name__ == "__main__":
    main()
