"""Load the immutable QA execution contract.

The daemon and watchdog load this at startup. Thresholds cannot be changed at
runtime. Changing contract.json requires a reviewed commit that also updates
CONTRACT_SHA256. CI fails if thresholds are loosened even if the checksum pin
is updated, because the test also asserts the numeric floors and ceilings.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

CONTRACT_PATH = Path(__file__).resolve().parent / "contract.json"
CONTRACT_SHA256 = "32a4dc7bb51379d3254e54d8a36b091928ef383186beed2d4f6481c1f62c55c0"

# Numeric gates that must never be loosened. Tightening is allowed only with a
# reviewed commit that updates both contract.json and CONTRACT_SHA256.
THRESHOLD_FLOORS = {
    "motor_share_min": 0.95,
    "motor_duration_ms_min": 250,
    "ordinary_motor_duration_ms_min": 2500,
    "motor_share_min_samples": 20,
    "ordinary_loco_mean_hold_ms_min": 2200,
    "loco_time_vs_wall_min": 0.25,
    "tracker_lock_min": 0.75,
    "prompt_accuracy_min": 0.85,
    "tracker_iou_min": 0.5,
    "tracker_consecutive_iou_pass_rate_min": 0.80,
    "landmark_width_min": 0.05,
    "landmark_width_max": 0.85,
    "landmark_height_min": 0.08,
    "landmark_height_max": 0.90,
    "landmark_steer_share_min": 0.70,
}
THRESHOLD_CEILINGS = {
    "p95_visual_feedback_ms_max": 250,
    "stagnation_suspend_minutes": 10,
    "short_motor_ms_max": 1800,
    "locomotion_press_max_per_10s": 4,
    "locomotion_press_hold_ms_max": 180,
    "screenshot_short_loco_window_s": 20,
    "screenshot_short_loco_reject_after": 3,
    "camera_adjust_max_per_60s": 12,
    "repeated_failed_maneuvers_max": 6,
    "reasoning_calls_per_minute_max": 8,
    "reasoning_think_ms_counts_as_call": 1500,
    "violation_suspend_after": 5,
    "perception_sample_ms_target": 125,
    "watchdog_poll_s": 2,
    "motor_duration_ms_max": 12000,
    "footstep_think_ms_median_max": 2000,
    "stall_stop_rate_max": 0.12,
    "replay_suspend_within_minutes": 10,
    "tracker_p95_ms_max": 250,
    "tracker_drop_rate_max": 0.25,
    "landmark_free_motor_budget": 8,
}


class ContractError(RuntimeError):
    """Raised when the contract is missing, tampered with, or loosened."""


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(v) for v in value)
    return value


def contract_bytes(path: Path | None = None) -> bytes:
    target = Path(path) if path is not None else CONTRACT_PATH
    return target.read_bytes()


def contract_digest(path: Path | None = None) -> str:
    return hashlib.sha256(contract_bytes(path)).hexdigest()


def assert_thresholds_not_loosened(thresholds: Mapping[str, Any]) -> None:
    for key, floor in THRESHOLD_FLOORS.items():
        if key not in thresholds:
            raise ContractError(f"Missing threshold {key}")
        if float(thresholds[key]) < float(floor):
            raise ContractError(f"Threshold {key}={thresholds[key]} is below floor {floor}")
    for key, ceiling in THRESHOLD_CEILINGS.items():
        if key not in thresholds:
            raise ContractError(f"Missing threshold {key}")
        if float(thresholds[key]) > float(ceiling):
            raise ContractError(f"Threshold {key}={thresholds[key]} is above ceiling {ceiling}")


def load_contract(path: Path | None = None, *, expected_sha256: str | None = None) -> Mapping[str, Any]:
    """Load, checksum, freeze, and return the contract. Safe to call at process start."""
    target = Path(path) if path is not None else CONTRACT_PATH
    if not target.is_file():
        raise ContractError(f"Contract file missing: {target}")
    raw = target.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    pin = expected_sha256 if expected_sha256 is not None else CONTRACT_SHA256
    if digest != pin:
        raise ContractError(
            f"Contract checksum mismatch: got {digest}, expected {pin}. "
            "Thresholds may change only through a reviewed commit."
        )
    data = json.loads(raw.decode("utf-8"))
    if data.get("schema") != "templu.qa-execution-contract.v1":
        raise ContractError("Unexpected contract schema")
    thresholds = data.get("thresholds")
    if not isinstance(thresholds, dict):
        raise ContractError("Contract thresholds missing")
    assert_thresholds_not_loosened(thresholds)
    frozen = _freeze(data)
    return frozen


def thresholds_of(contract: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
    loaded = contract if contract is not None else load_contract()
    return loaded["thresholds"]
