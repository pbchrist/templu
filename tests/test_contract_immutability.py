#!/usr/bin/env python3
"""Contract checksum pin and threshold floor/ceiling tests."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.qa_harness.contract import (
    CONTRACT_SHA256,
    THRESHOLD_CEILINGS,
    THRESHOLD_FLOORS,
    ContractError,
    assert_thresholds_not_loosened,
    load_contract,
)

CONTRACT_PATH = REPO_ROOT / "tools" / "qa_harness" / "contract.json"


class TestContractImmutability(unittest.TestCase):
    def test_checksum_pinned(self) -> None:
        digest = hashlib.sha256(CONTRACT_PATH.read_bytes()).hexdigest()
        self.assertEqual(digest, CONTRACT_SHA256)

    def test_load_freezes_thresholds(self) -> None:
        contract = load_contract()
        with self.assertRaises(TypeError):
            contract["thresholds"]["motor_share_min"] = 0.5  # type: ignore[index]

    def test_thresholds_not_loosened(self) -> None:
        data = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
        th = data["thresholds"]
        self.assertGreaterEqual(th["motor_share_min"], 0.95)
        self.assertLessEqual(th["p95_visual_feedback_ms_max"], 250)
        self.assertLessEqual(th["stagnation_suspend_minutes"], 10)
        self.assertGreaterEqual(th["tracker_iou_min"], 0.5)
        self.assertGreaterEqual(th["tracker_consecutive_iou_pass_rate_min"], 0.80)
        self.assertGreaterEqual(th["landmark_steer_share_min"], 0.70)
        self.assertLessEqual(th["landmark_free_motor_budget"], 8)
        self.assertGreaterEqual(th["landmark_width_max"], 0.85)
        self.assertGreaterEqual(th["landmark_height_max"], 0.90)
        assert_thresholds_not_loosened(th)
        for key, floor in THRESHOLD_FLOORS.items():
            self.assertGreaterEqual(th[key], floor)
        for key, ceiling in THRESHOLD_CEILINGS.items():
            self.assertLessEqual(th[key], ceiling)

    def test_loosened_copy_fails_even_if_parsed(self) -> None:
        data = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
        data["thresholds"]["motor_share_min"] = 0.50
        with self.assertRaises(ContractError):
            assert_thresholds_not_loosened(data["thresholds"])
        data = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
        data["thresholds"]["p95_visual_feedback_ms_max"] = 400
        with self.assertRaises(ContractError):
            assert_thresholds_not_loosened(data["thresholds"])
        data = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
        data["thresholds"]["stagnation_suspend_minutes"] = 30
        with self.assertRaises(ContractError):
            assert_thresholds_not_loosened(data["thresholds"])

    def test_tampered_file_fails_checksum(self) -> None:
        raw = CONTRACT_PATH.read_text(encoding="utf-8").replace("0.95", "0.50", 1)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "contract.json"
            path.write_text(raw, encoding="utf-8")
            with self.assertRaises(ContractError):
                load_contract(path)


if __name__ == "__main__":
    unittest.main()
