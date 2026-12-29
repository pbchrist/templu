#!/usr/bin/env python3
"""Independent playtest watchdog.

Runs outside any agent conversation. Loads contract.json at startup, reads the
observer trace and compliance logs, and suspends the player session on breach.
Progress is scene change, new on-screen prompt/text, or visual recognition of a
NEW place. A changed screenshot hash is not progress.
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
PROGRESS_KINDS = frozenset({"prompt", "prompt_text", "new_place"})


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


def _wall(event: dict[str, Any]) -> float:
    if event.get("wall_elapsed_ms") is not None:
        return float(event["wall_elapsed_ms"])
    return float((event.get("timing") or {}).get("wall_elapsed_ms") or 0)


def _is_progress(event: dict[str, Any]) -> bool:
    """Progress is observer-measured, not a player-chosen motor stop reason.

    watch_change counts only when the watched region is a detected prompt/dialogue.
    scene_change counts only when place recognition reports a NEW place or new prompt text.
    """
    kind = event.get("progress_kind")
    if kind in PROGRESS_KINDS:
        return True
    if event.get("new_place") is True:
        return True
    prompt_text = event.get("prompt_text") or event.get("ocr_text")
    prompt_detected = event.get("prompt") is True or (
        isinstance(prompt_text, str) and bool(prompt_text.strip()) and event.get("prompt") is not False
    )
    if event.get("prompt") is True and isinstance(prompt_text, str) and prompt_text.strip():
        return True
    motor = event.get("motor") or {}
    reason = motor.get("reason")
    if reason == "watch_change" and event.get("watch_is_prompt") is True and prompt_detected:
        return True
    if reason in {"scene_change", "arrival"} and event.get("new_place") is True:
        return True
    if reason == "prompt" and prompt_detected:
        return True
    return False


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
        key = item.get("key") or (item.get("payload") or {}).get("key")
        if action in {"press", "key_down"} and (key is None or key in LOCOMOTION_KEYS):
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
    stall_rate = (stalls / motor_n) if motor_n else 0.0
    holds = [float(m.get("requested_ms") or (m.get("motor") or {}).get("motion_ms") or 0) for m in motors]
    mean_hold = (sum(holds) / len(holds)) if holds else None
    loco_ms = sum(float((m.get("motor") or {}).get("motion_ms") or 0) for m in motors)

    screenshot_short_motor = 0
    footstep_thinks: list[float] = []
    prev_motor = None
    for i, e in enumerate(traces):
        if e.get("event") == "player_motor":
            if i > 0 and traces[i - 1].get("event") == "player_screenshot":
                req = e.get("requested_ms") or 0
                if req <= int(t["short_motor_ms_max"]):
                    screenshot_short_motor += 1
            if prev_motor is not None:
                footstep_thinks.append(float(e.get("inference_think_ms") or 0))
            prev_motor = e
    median_footstep_think = _percentile(footstep_thinks, 0.50)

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
    progress_events = 0
    for e in traces:
        if _is_progress(e):
            last_progress_ms = _wall(e)
            progress_events += 1

    ordinary_motors = [
        m for m in motors
        if float(m.get("requested_ms") or (m.get("motor") or {}).get("motion_ms") or 0) > float(t["short_motor_ms_max"])
    ]
    landmark_steer_n = 0
    for m in ordinary_motors:
        motor = m.get("motor") or {}
        landmark = m.get("landmark") if "landmark" in m else motor.get("landmark_used")
        steer = m.get("steer") if "steer" in m else motor.get("steer_used")
        if landmark and steer:
            landmark_steer_n += 1
    landmark_steer_share = (landmark_steer_n / len(ordinary_motors)) if ordinary_motors else 1.0
    drop_rates = [
        float((m.get("motor") or {}).get("tracker_drop_rate"))
        for m in motors
        if (m.get("motor") or {}).get("tracker_drop_rate") is not None
    ]
    mean_drop_rate = (sum(drop_rates) / len(drop_rates)) if drop_rates else None

    elapsed_ms = _wall(traces[-1]) if traces else 0.0
    if now_wall_ms is not None:
        elapsed_ms = now_wall_ms
    stagnation_ms = max(0.0, elapsed_ms - last_progress_ms)
    stagnation_limit_ms = float(t["stagnation_suspend_minutes"]) * 60_000
    loco_vs_wall = (loco_ms / elapsed_ms) if elapsed_ms > 0 else 0.0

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
    sample_floor = int(t["motor_share_min_samples"])
    if ordinary >= sample_floor and motor_share < float(t["motor_share_min"]):
        breaches.append("motor_share")
    if p95 is not None and len(gaps) >= 30 and p95 > float(t["p95_visual_feedback_ms_max"]):
        breaches.append("p95_visual_feedback")
    if stalls >= int(t["repeated_failed_maneuvers_max"]):
        breaches.append("repeated_failed_maneuvers")
    if screenshot_short_motor >= int(t["screenshot_short_loco_reject_after"]):
        breaches.append("screenshot_short_locomotion_pattern")
    if motor_n >= sample_floor and mean_hold is not None and mean_hold < float(t["ordinary_loco_mean_hold_ms_min"]):
        breaches.append("ordinary_loco_mean_hold")
    if motor_n >= sample_floor and elapsed_ms >= 60_000 and loco_vs_wall < float(t["loco_time_vs_wall_min"]):
        breaches.append("loco_time_vs_wall")
    if len(footstep_thinks) >= 8 and median_footstep_think is not None and median_footstep_think > float(t["footstep_think_ms_median_max"]):
        breaches.append("footstep_reasoning")
    if motor_n >= sample_floor and stall_rate > float(t["stall_stop_rate_max"]):
        breaches.append("stall_stop_rate")
    if elapsed_ms >= stagnation_limit_ms and stagnation_ms >= stagnation_limit_ms:
        breaches.append("progress_stagnation")
    if len(ordinary_motors) >= sample_floor and landmark_steer_share < float(t["landmark_steer_share_min"]):
        breaches.append("landmark_steer_share")
    if mean_drop_rate is not None and len(drop_rates) >= 4 and mean_drop_rate > float(t["tracker_drop_rate_max"]):
        breaches.append("tracker_drop_rate")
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
        "stall_stop_rate": round(stall_rate, 4),
        "ordinary_loco_mean_hold_ms": None if mean_hold is None else round(mean_hold, 1),
        "loco_time_ms": round(loco_ms, 1),
        "loco_time_vs_wall": round(loco_vs_wall, 4),
        "screenshot_short_motor": screenshot_short_motor,
        "median_footstep_think_ms": median_footstep_think,
        "median_motor_think_ms": median_footstep_think,
        "nav_ms": round(nav_ms, 1),
        "puzzle_ms": round(puzzle_ms, 1),
        "stagnation_ms": round(stagnation_ms, 1),
        "progress_events": progress_events,
        "progress_definition": "prompt|new_place|prompt_text",
        "landmark_steer_share": round(landmark_steer_share, 4),
        "ordinary_landmark_motors": len(ordinary_motors),
        "tracker_drop_rate": None if mean_drop_rate is None else round(mean_drop_rate, 4),
        "reasoning_calls": think_calls,
        "reasoning_calls_per_minute": round(reasoning_rate, 3),
        "unauthorized_or_violations": unauthorized,
        "qa_publication_failures": publish_failures,
        "screenshots": len(shots),
        "elapsed_ms": round(elapsed_ms, 1),
        "breaches": breaches,
        "suspend": bool(breaches),
    }


def replay_trace(
    traces: list[dict[str, Any]],
    contract: dict[str, Any] | Any,
    compliance: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Replay a trace in simulated time and return the first suspend point."""
    compliance = compliance or []
    first = None
    timeline = []
    for i, event in enumerate(traces):
        prefix = traces[: i + 1]
        report = analyze_trace(prefix, compliance, contract, now_wall_ms=_wall(event))
        if report["suspend"]:
            first = {
                "index": i,
                "event": event.get("event"),
                "elapsed_ms": report["elapsed_ms"],
                "elapsed_minutes": round(report["elapsed_ms"] / 60000.0, 3),
                "breaches": list(report["breaches"]),
                "metrics": report,
            }
            timeline.append(first)
            break
    limit_min = float(contract["thresholds"]["replay_suspend_within_minutes"])
    return {
        "suspended": first is not None,
        "first_suspend": first,
        "within_limit": bool(first) and first["elapsed_minutes"] <= limit_min,
        "limit_minutes": limit_min,
        "final": analyze_trace(traces, compliance, contract),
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
    parser.add_argument("--run-id", default=os.environ.get("TEMPLU_QA_RUN_ID") or None)
    parser.add_argument("--run-dir", type=Path, default=None)
    parser.add_argument("--observer-url", default="http://127.0.0.1:19882")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--ticket-dir", type=Path, default=None)
    parser.add_argument("--replay-trace", type=Path, default=None)
    parser.add_argument(
        "--allow-latest",
        action="store_true",
        help="Unsafe: pick the newest run dir. Production deploys must pin --run-id or --run-dir.",
    )
    args = parser.parse_args()

    contract = load_contract()
    if args.replay_trace:
        traces = load_jsonl(args.replay_trace)
        print(json.dumps(replay_trace(traces, contract), indent=2))
        return

    token = os.environ.get("TEMPLU_OBSERVER_TOKEN")
    poll = float(contract["thresholds"]["watchdog_poll_s"])
    ticket_dir = args.ticket_dir or (args.runs_dir / "watchdog")
    if args.run_dir is None and not args.run_id and not args.allow_latest:
        raise SystemExit("watchdog requires --run-id or --run-dir so it cannot suspend an unrelated session")

    while True:
        if args.run_dir is not None:
            run = args.run_dir
        elif args.run_id:
            run = args.runs_dir / args.run_id
        else:
            run = latest_run(args.runs_dir)
        if run is not None and run.exists():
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
