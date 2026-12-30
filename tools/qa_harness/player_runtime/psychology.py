"""Evidence-grounded player psychology log. Not a simulated emotion score."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class PsychologyLog:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.stalls = 0
        self.hint_reads = 0

    def _append(self, kind: str, evidence: dict[str, Any]) -> dict[str, Any]:
        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "kind": kind,
            "evidence": evidence,
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
        return entry

    def curiosity(self, evidence: dict[str, Any]) -> dict[str, Any]:
        return self._append("curiosity", evidence)

    def uncertainty(self, evidence: dict[str, Any]) -> dict[str, Any]:
        return self._append("uncertainty", evidence)

    def frustration(self, evidence: dict[str, Any]) -> dict[str, Any]:
        return self._append("frustration", evidence)

    def recovery(self, evidence: dict[str, Any]) -> dict[str, Any]:
        return self._append("recovery", evidence)

    def note_stall(self, reason: str) -> None:
        self.stalls += 1
        if self.stalls >= 2:
            self.frustration({"repeated_stalls": self.stalls, "reason": reason})

    def note_hint(self) -> None:
        self.hint_reads += 1
        if self.hint_reads >= 2:
            self.uncertainty({"re_read_hints": self.hint_reads})
