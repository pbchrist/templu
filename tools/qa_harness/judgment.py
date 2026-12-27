#!/usr/bin/env python3
"""Phase 1A Compact Cognitive Walkthrough Checkpoints & PXI Qualitative Tagging.

Records structured JSONL checkpoints at meaningful gameplay beats without
presenting simulated judgments as validated PXI scores.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

BEAT_TYPES = frozenset({
    "room_arrival",
    "new_objective",
    "consequential_choice",
    "puzzle_failure_retry",
    "hint_usage",
    "world_shift",
    "abandonment",
    "completion",
})

COGNITIVE_QUESTIONS = (
    "objective_understood",
    "actions_recognizable",
    "consequences_understandable",
    "feedback_sufficient",
    "narrative_choice_meaningful",
    "difficulty_source",
)

DIFFICULTY_SOURCES = frozenset({
    "intentional_challenge",
    "poor_communication",
    "technical_friction",
    "unknown",
    "not_applicable",
})

PXI_DIMENSIONS = frozenset({
    "ease_of_control",
    "clarity_of_goals",
    "progress_feedback",
    "challenge",
    "audiovisual_presentation",
    "curiosity",
    "immersion",
    "autonomy",
    "mastery",
    "meaning",
})

BEAT_RELEVANT_QUESTIONS: dict[str, tuple[str, ...]] = {
    "room_arrival": ("objective_understood", "actions_recognizable"),
    "new_objective": ("objective_understood", "actions_recognizable", "consequences_understandable"),
    "consequential_choice": ("consequences_understandable", "narrative_choice_meaningful", "feedback_sufficient"),
    "puzzle_failure_retry": ("objective_understood", "actions_recognizable", "feedback_sufficient", "difficulty_source"),
    "hint_usage": ("objective_understood", "difficulty_source"),
    "world_shift": ("consequences_understandable", "feedback_sufficient", "actions_recognizable"),
    "abandonment": ("objective_understood", "feedback_sufficient", "difficulty_source"),
    "completion": ("feedback_sufficient", "narrative_choice_meaningful", "difficulty_source"),
}


def build_checkpoint(
    *,
    run_id: str,
    step: int,
    beat_type: str,
    room: str,
    world: int | None,
    door: str,
    screenshot_path: str,
    answers: dict[str, Any],
    pxi_tags: list[dict[str, Any]] | None = None,
    unknown_modalities: dict[str, str] | None = None,
    notes: str = "",
) -> dict[str, Any]:
    """Build and validate a compact cognitive walkthrough checkpoint."""
    if beat_type not in BEAT_TYPES:
        raise ValueError(f"Unsupported beat_type '{beat_type}'; expected one of {sorted(BEAT_TYPES)}")
    if not answers:
        raise ValueError("At least one relevant cognitive walkthrough answer is required")

    for k, v in answers.items():
        if k not in COGNITIVE_QUESTIONS:
            raise ValueError(f"Unknown cognitive question '{k}'")
        if k == "difficulty_source" and v not in DIFFICULTY_SOURCES:
            raise ValueError(f"Invalid difficulty_source '{v}'")

    validated_pxi: list[dict[str, Any]] = []
    for tag in pxi_tags or []:
        dim = tag.get("dimension")
        if dim not in PXI_DIMENSIONS:
            raise ValueError(f"Unknown PXI dimension '{dim}'")
        polarity = tag.get("polarity")
        if polarity not in ("positive", "negative", "mixed"):
            raise ValueError(f"Invalid PXI polarity '{polarity}'")
        if not tag.get("evidence"):
            raise ValueError("Each PXI qualitative tag must include concrete gameplay evidence")
        validated_pxi.append({
            "dimension": dim,
            "polarity": polarity,
            "evidence": str(tag["evidence"]),
            "epistemic_basis": "simulated_judgment",
        })

    modalities = {"audio": "unknown"}
    if unknown_modalities:
        modalities.update(unknown_modalities)

    return {
        "schema": "templu.judgment.v1",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "run_id": run_id,
        "step": int(step),
        "beat_type": beat_type,
        "location": {"room": room, "world": world, "door": door},
        "screenshot_path": screenshot_path,
        "epistemic_basis": "simulated_judgment",
        "is_validated_pxi_score": False,
        "recommended_questions": list(BEAT_RELEVANT_QUESTIONS[beat_type]),
        "answers": answers,
        "pxi_qualitative_tags": validated_pxi,
        "unknown_modalities": modalities,
        "notes": notes,
    }


def append_checkpoint(jsonl_path: Path, checkpoint: dict[str, Any]) -> None:
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(checkpoint, ensure_ascii=False) + "\n")


def load_checkpoints(jsonl_path: Path) -> list[dict[str, Any]]:
    if not jsonl_path.exists():
        return []
    out = []
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out
