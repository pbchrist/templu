#!/usr/bin/env python3
"""Independent playtest watchdog.

Runs outside any agent conversation. Loads contract.json at startup, reads the
observer trace and compliance logs, and suspends the player session on breach.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

try:
    from .contract import load_contract
    from .compliance import write_remediation_record
except ImportError:
    from contract import load_contract
    from compliance import write_remediation_record

LOCOMOTION_KEYS = {
    "w", "a", "s", "d", "W", "A", "S", "D",
    "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight",
}


def _percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    idx = max(0, math.ceil(len(ordered) * p) - 1)
    return ordered[idx]


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def analyze_trace(
    traces: list[dict[str, Any]],
    compliance: list[dict[str, Any]],
    contract: dict[str, Any] | Any,
    *,
    now_wall_ms: float | None = None,
    publish_history: list[dict[str, Any]] | None = None,
    security_audit: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    t = contract["thresholds"]
    motors = [e for e in traces if e.get("event") == "player_motor"]
    inputs = [e for e in traces if e.get("event") == "player_input"]
    shots = [e for e in traces if e.get("event") == "player_screenshot"]

    loco_presses = 0
    puzzle_inputs = 0
    for item in inputs:
        action = item.get("action")
        # Trace currently stores action but not always the key. Count press/key_down
        # as potential locomotion unless later traces include the key.
        key = item.get("key") or (item.get("payload") or {}).get("key")
        if action in {"press", "key_down"} and (key is None or key in LOCOMOTION_KEYS):
            # If key is missing, treat press as locomotion only when hold-like dispatch is long.
            dispatch = ((item.get("timing") or {}).get("input_dispatch_ms") or 0)
            if key in LOCOMOTION_KEYS or (key is None and dispatch >= 200):
                loco_presses += 1
            else:
                puzzle_inputs += 1
        else:
            puzzle_inputs += 1

    motor_n = len(motors)
    ordinary = motor_n + loco_presses
    motor_share = (motor_n / ordinary) if ordinary else 1.0

    gaps = [g for m in motors for g in (m.get("motor") or {}).get("sample_gaps_ms", [])]
    p95 = _percentile(gaps, 0.95)

    stalls = sum(1 for m in motors if (m.get("motor") or {}).get("reason") == "possible_stall")
    screenshot_short_motor = 0
    motor_thinks = []
    for i, e in enumerate(traces[:-1]):
        if e.get("event") == "player_screenshot" and traces[i + 1].get("event") == "player_motor":
            req = traces[i + 1].get("requested_ms") or 0
            if req <= int(t["short_motor_ms_max"]):
                screenshot_short_motor += 1
    for m in motors:
        if m.get("inference_think_ms") is not None:
            motor_thinks.append(float(m["inference_think_ms"]))

    think_calls = 0
    nav_ms = 0.0
    puzzle_ms = 0.0
    for e in traces:
        think = e.get("inference_think_ms")
        if think is None:
            think = (e.get("timing") or {}).get("inference_think_ms") or 0
        if float(think) >= float(t["reasoning_think_ms_counts_as_call"]):
            think_calls += 1
        if e.get("event") == "player_motor":
            nav_ms += float((e.get("motor") or {}).get("wall_ms") or 0)
        elif e.get("event") == "player_input":
            puzzle_ms += float((e.get("timing") or {}).get("input_dispatch_ms") or 0)

    last_progress_ms = 0.0
    last_sig = None
    for e in traces:
        wall = e.get("wall_elapsed_ms")
        if wall is None:
            wall = (e.get("timing") or {}).get("wall_elapsed_ms") or 0
        sig = None
        if e.get("event") == "player_motor":
            reason = (e.get("motor") or {}).get("reason")
            if reason in {"scene_change", "prompt", "arrival", "watch_change"}:
                last_progress_ms = float(wall)
            sig = ((e.get("evidence") or {}).get("final") or {}).get("sha256")
        elif e.get("event") == "player_screenshot":
            sig = e.get("sha256")
        if sig and sig != last_sig:
            last_progress_ms = float(wall)
            last_sig = sig

    elapsed_ms = 0.0
    if traces:
        last = traces[-1]
        elapsed_ms = float(last.get("wall_elapsed_ms") or (last.get("timing") or {}).get("wall_elapsed_ms") or 0)
    if now_wall_ms is not None:
        elapsed_ms = now_wall_ms
    stagnation_ms = max(0.0, elapsed_ms - last_progress_ms)
    stagnation_limit_ms = float(t["stagnation_suspend_minutes"]) * 60_000

    minutes = max(elapsed_ms / 60_000.0, 1 / 60.0)
    reasoning_rate = think_calls / minutes

    unauthorized = 0
    if security_audit:
        unauthorized = sum(1 for a in security_audit if a.get("reason") in {
            "disallowed_player_op", "invalid_bearer_token", "unknown_route",
        })
    unauthorized += sum(1 for c in compliance if c.get("event") == "violation")

    publish_failures = 0
    if publish_history:
        publish_failures = sum(1 for p in publish_history if not p.get("ok", True))

    breaches: list[str] = []
    if ordinary >= int(t["motor_share_min_samples"]) and motor_share < float(t["motor_share_min"]):
        breaches.append("motor_share")
    if p95 is not None and len(gaps) >= 30 and p95 > float(t["p95_visual_feedback_ms_max"]):
        breaches.append("p95_visual_feedback")
    if stalls >= int(t["repeated_failed_maneuvers_max"]):
        breaches.append("repeated_failed_maneuvers")
    if screenshot_short_motor >= int(t["screenshot_short_loco_reject_after"]):
        breaches.append("screenshot_short_locomotion_pattern")
    if elapsed_ms >= stagnation_limit_ms and stagnation_ms >= stagnation_limit_ms:
        breaches.append("progress_stagnation")
    if reasoning_rate > float(t["reasoning_calls_per_minute_max"]) and think_calls >= 8:
        breaches.append("reasoning_call_rate")
    if unauthorized >= int(t["violation_suspend_after"]):
        breaches.append("unauthorized_or_violations")
    if publish_failures:
        breaches.append("qa_publication_failures")

    return {
        "motor_share": round(motor_share, 4),
        "motor_calls": motor_n,
        "loco_presses": loco_presses,
        "p95_visual_feedback_ms": p95,
        "sample_count": len(gaps),
        "stalls": stalls,
        "screenshot_short_motor": screenshot_short_motor,
        "median_motor_think_ms": _percentile(motor_thinks, 0.50),
        "nav_ms": round(nav_ms, 1),
        "puzzle_ms": round(puzzle_ms, 1),
        "stagnation_ms": round(stagnation_ms, 1),
        "reasoning_calls": think_calls,
        "reasoning_calls_per_minute": round(reasoning_rate, 3),
        "unauthorized_or_violations": unauthorized,
        "qa_publication_failures": publish_failures,
        "screenshots": len(shots),
        "breaches": breaches,
        "suspend": bool(breaches),
    }


def observer_post(base: str, token: str, op: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    req = urllib.request.Request(
        f"{base.rstrip('/')}/observer/{op}",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def evaluate_run_dir(run_dir: Path, contract: Any) -> dict[str, Any]:
    observer = run_dir / "observer"
    traces = load_jsonl(observer / "trace.jsonl")
    compliance = load_jsonl(observer / "compliance.jsonl")
    audit = load_jsonl(observer / "security_audit.jsonl")
    publish = []
    pub_path = observer / "publish_history.json"
    if pub_path.exists():
        publish = json.loads(pub_path.read_text(encoding="utf-8"))
    return analyze_trace(traces, compliance, contract, security_audit=audit, publish_history=publish)


def latest_run(runs_dir: Path) -> Path | None:
    if not runs_dir.exists():
        return None
    dirs = [p for p in runs_dir.iterdir() if p.is_dir() and (p / "observer").exists()]
    if not dirs:
        return None
    return max(dirs, key=lambda p: p.stat().st_mtime)


def suspend_via_daemon(observer_url: str, token: str, reason: str) -> tuple[int, dict[str, Any]]:
    return observer_post(observer_url, token, "suspend", {"reason": reason, "source": "watchdog"})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", type=Path, default=Path("/tmp/templu-phase1-runs"))
    parser.add_argument("--observer-url", default="http://127.0.0.1:19882")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--ticket-dir", type=Path, default=None)
    args = parser.parse_args()

    contract = load_contract()
    token = os.environ.get("TEMPLU_OBSERVER_TOKEN")
    poll = float(contract["thresholds"]["watchdog_poll_s"])
    ticket_dir = args.ticket_dir or (args.runs_dir / "watchdog")

    while True:
        run = latest_run(args.runs_dir)
        if run is not None:
            report = evaluate_run_dir(run, contract)
            report_path = ticket_dir / "latest_watchdog_report.json"
            ticket_dir.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            if report["suspend"]:
                reason = "watchdog:" + ",".join(report["breaches"])
                write_remediation_record(ticket_dir, {
                    "run_id": run.name,
                    "reason": reason,
                    "source": "watchdog",
                    "metrics": report,
                    "action": "suspend_player_session",
                })
                if token:
                    suspend_via_daemon(args.observer_url, token, reason)
        if args.once:
            break
        time.sleep(poll)


if __name__ == "__main__":
    main()
