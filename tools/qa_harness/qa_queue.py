#!/usr/bin/env python3
"""Phase 1A Evidence-First 6-Class QA Schema, Reclassification & Cross-Linker.

Preserves all existing QA-* and HQA-* IDs without renumbering or overwriting.
Separates verified facts, simulated judgments, and human observations.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

FINDING_CLASSES = frozenset({
    "confirmed_technical_defect",
    "probable_usability_issue",
    "narrative_comprehension_issue",
    "player_experience_concern",
    "agent_capability_limitation",
    "requires_human_validation",
})

# Directive 2026-12-29 field. Distinct from the Phase 1A six-class taxonomy.
FINDING_DEFECT_CLASS = frozenset({
    "game_defect",
    "agent_limitation",
})

CONFIDENCE_LEVELS = frozenset({"high", "medium", "low"})

HUMAN_VALIDATION_STATES = frozenset({
    "not_required",
    "pending",
    "confirmed",
    "contradicted",
})

TICKET_STATUSES = frozenset({
    "open",
    "investigated",
    "fixed",
    "verified",
    "wont_fix",
})

SEVERITIES = frozenset({
    "Blocker",
    "Critical",
    "Major",
    "Minor",
    "Minor-Cosmetic",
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
    "N/A",
})


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", value.lower())).strip()


def compute_fingerprint(room: str, world: int | None, category: str, defect_signature: str) -> str:
    """Canonical fingerprint for deduplicating findings across runs/personas/agents."""
    key_parts = [
        normalize_text(room or "unknown"),
        str(world) if world is not None else "none",
        normalize_text(category or "other"),
        normalize_text(defect_signature or ""),
    ]
    return hashlib.sha256("|".join(key_parts).encode("utf-8")).hexdigest()[:16]


def validate_qa_entry(entry: dict[str, Any]) -> list[str]:
    """Validate a Phase 1A QA finding against all required schema fields. Returns error list."""
    errors: list[str] = []
    tid = entry.get("id", "")
    if not re.match(r"^(QA|HQA)-\d{3,}$", str(tid)):
        errors.append(f"Invalid ticket id {tid!r} (expected QA-NNN or HQA-NNN)")

    if entry.get("finding_class") not in FINDING_CLASSES:
        errors.append(f"Invalid finding_class {entry.get('finding_class')!r}")

    if entry.get("severity") not in SEVERITIES:
        errors.append(f"Invalid severity {entry.get('severity')!r}")

    conf = entry.get("confidence")
    if not isinstance(conf, dict) or conf.get("level") not in CONFIDENCE_LEVELS or not conf.get("rationale"):
        errors.append("confidence must be {level: high|medium|low, rationale: non-empty, ...}")

    ev = entry.get("evidence")
    if not isinstance(ev, dict):
        errors.append("evidence must be a dict")
    else:
        for req in ("run_id", "room", "observed_action", "expected", "actual", "timestamp"):
            if not ev.get(req):
                errors.append(f"evidence.{req} is required")
        if not isinstance(ev.get("artifact_pointers"), list) or len(ev["artifact_pointers"]) == 0:
            errors.append("evidence.artifact_pointers must be a non-empty list")

    ep = entry.get("epistemic_basis")
    if not isinstance(ep, dict):
        errors.append("epistemic_basis must be a dict separating verified_facts, simulated_judgments, human_observations")
    else:
        for key in ("verified_facts", "simulated_judgments", "human_observations"):
            if not isinstance(ep.get(key), list):
                errors.append(f"epistemic_basis.{key} must be a list")

    pxi = entry.get("player_experience_dimension")
    if not isinstance(pxi, list) or len(pxi) == 0:
        errors.append("player_experience_dimension must be a non-empty list (N/A is valid)")
    else:
        for item in pxi:
            dim = item["dimension"] if isinstance(item, dict) else item
            if dim not in PXI_DIMENSIONS:
                errors.append(f"Invalid player_experience_dimension {dim!r}")

    if entry.get("human_validation") not in HUMAN_VALIDATION_STATES:
        errors.append(f"Invalid human_validation {entry.get('human_validation')!r}")

    if entry.get("status") not in TICKET_STATUSES:
        errors.append(f"Invalid status {entry.get('status')!r}")

    if not entry.get("reproduction_steps"):
        errors.append("reproduction_steps is required")

    defect_class = entry.get("class")
    if defect_class is not None and defect_class not in FINDING_DEFECT_CLASS:
        errors.append("class must be game_defect or agent_limitation")

    return errors


def require_publication_fields(entry: dict[str, Any]) -> list[str]:
    """Fields required for findings published after the 2026-12-29 contract."""
    errors = validate_qa_entry(entry)
    if entry.get("class") not in FINDING_DEFECT_CLASS:
        errors.append("class must be game_defect or agent_limitation")
    impact = entry.get("player_impact")
    if not impact:
        conf = entry.get("confidence") if isinstance(entry.get("confidence"), dict) else {}
        impact = conf.get("impact")
    if not impact:
        errors.append("player_impact is required")
    loc = entry.get("location") if isinstance(entry.get("location"), dict) else {}
    if not (loc.get("precise_location") or loc.get("room")):
        errors.append("annotated location is required")
    ev = entry.get("evidence") if isinstance(entry.get("evidence"), dict) else {}
    pointers = ev.get("artifact_pointers") if isinstance(ev, dict) else None
    if not pointers:
        errors.append("screenshot evidence is required")
    return errors


def default_navigation_class(independent_game_evidence: bool) -> str:
    """Agent navigation failures stay agent_limitation unless independently shown otherwise."""
    return "game_defect" if independent_game_evidence else "agent_limitation"


def build_baseline_reclassification() -> list[dict[str, Any]]:
    """Non-destructive Phase 1A reclassification of QA-001..QA-007 from playtests/templu-2026-12-26.md."""
    entries: list[dict[str, Any]] = [
        {
            "id": "QA-001",
            "title": "Backroom collision snags around Uncle P'taxx's stool, main table, and far-table aisle",
            "source_report": "playtests/templu-2026-12-26.md",
            "origin": "automated_agent",
            "category": "Controls/3D",
            "severity": "Major",
            "priority": "P2",
            "finding_class": "confirmed_technical_defect",
            "candidate_interpretations": ["confirmed_technical_defect", "probable_usability_issue"],
            "confidence": {
                "level": "high",
                "rationale": "Reproduced consistently across multiple navigation passes around P'taxx's stool and tables with 3 screenshots.",
                "reproducibility": "Always",
                "impact": "Interrupts movement right before a key story dialogue beat.",
            },
            "location": {"room": "bookshop", "room_title": "Uncle P'taxx's Bookshop Backroom", "world": 1, "door": "Begin", "precise_location": "Stool, main table corner, and far-table aisle"},
            "reproduction_steps": [
                "Enter Uncle P'taxx's backroom in Room 1 (Begin door).",
                "Walk around the wooden stool near the main table and down the far-table aisle using WASD.",
                "Observe movement snagging on furniture corners.",
            ],
            "evidence": {
                "run_id": "playtest-2026-12-26-room1",
                "room": "bookshop",
                "world": 1,
                "door": "Begin",
                "artifact_pointers": [
                    "/workspace/playtests/templu-2026-12-26-screens/r1_76_around_table.png",
                    "/workspace/playtests/templu-2026-12-26-screens/r1_77_unstuck.png",
                    "/workspace/playtests/templu-2026-12-26-screens/r1_95_far_table4.png",
                ],
                "observed_action": "WASD traversal around stool and table perimeter",
                "expected": "Sory'n slides cleanly past furniture corners without snagging.",
                "actual": "Sory'n catches on the stool/table collision corners and requires backing out to unstick.",
                "timestamp": "2026-12-26T00:00:00Z",
                "related_tickets": [],
            },
            "epistemic_basis": {
                "verified_facts": [
                    "Player avatar halted against stool/table corners in r1_76_around_table.png and r1_95_far_table4.png despite open visual clearance.",
                ],
                "simulated_judgments": [
                    "Snagging interrupts immersion immediately before Uncle P'taxx's dialogue beat.",
                ],
                "human_observations": [],
            },
            "player_experience_dimension": [
                {"dimension": "ease_of_control", "polarity": "negative", "note": "Avatar snags on tight furniture colliders."},
                {"dimension": "immersion", "polarity": "negative", "note": "Navigation friction breaks narrative flow."},
            ],
            "human_validation": "pending",
            "status": "open",
            "defect_signature": "backroom furniture collision snag around stool and tables",
        },
        {
            "id": "QA-002",
            "title": "Apple crates hiding prompt fails directly behind the front crate",
            "source_report": "playtests/templu-2026-12-26.md",
            "origin": "automated_agent",
            "category": "Puzzle/Signposting",
            "severity": "Major",
            "priority": "P2",
            "finding_class": "probable_usability_issue",
            "candidate_interpretations": ["probable_usability_issue", "agent_capability_limitation"],
            "confidence": {
                "level": "medium",
                "rationale": "Visual position directly behind front crate did not trigger interact prompt, while left-side pocket did; discrete move-then-look positioning may amplify pixel-hunting.",
                "reproducibility": "Always",
                "impact": "Player feels like they are pixel-hunting when visually behind the intended hiding spot.",
            },
            "location": {"room": "market-street", "room_title": "Market Street", "world": 1, "door": "Begin", "precise_location": "Directly behind front apple crate"},
            "reproduction_steps": [
                "Reach Market Street in Room 1 (Begin door).",
                "Walk directly behind the front apple crate.",
                "Observe absence of hide/interact prompt until shifting into the left-side pocket.",
            ],
            "evidence": {
                "run_id": "playtest-2026-12-26-room1",
                "room": "market-street",
                "world": 1,
                "door": "Begin",
                "artifact_pointers": [
                    "/workspace/playtests/templu-2026-12-26-screens/r1_59_behind_crates3.png",
                ],
                "observed_action": "Positioned directly behind front apple crate expecting hide prompt",
                "expected": "Hide interact prompt appears across the full rear footprint behind the crates.",
                "actual": "Prompt fails directly behind front crate and only triggers in the left-side pocket.",
                "timestamp": "2026-12-26T00:00:00Z",
                "related_tickets": [],
            },
            "epistemic_basis": {
                "verified_facts": [
                    "No interact prompt rendered in r1_59_behind_crates3.png while avatar stood behind the front crate.",
                ],
                "simulated_judgments": [
                    "Feels like pixel-hunting when visually behind the crates; needs human test to separate trigger-volume tightness from discrete-steering imprecision.",
                ],
                "human_observations": [],
            },
            "player_experience_dimension": [
                {"dimension": "clarity_of_goals", "polarity": "negative", "note": "Visual hiding spot does not match active interact trigger zone."},
                {"dimension": "progress_feedback", "polarity": "negative", "note": "No prompt feedback when standing directly behind front crate."},
            ],
            "human_validation": "pending",
            "status": "open",
            "defect_signature": "apple crates interact prompt missing behind front crate",
        },
        {
            "id": "QA-003",
            "title": "Holding Space in free-walk outside the bookshop floats Sory'n to windowsill height",
            "source_report": "playtests/templu-2026-12-26.md",
            "origin": "automated_agent",
            "category": "Controls/3D",
            "severity": "Minor-Cosmetic",
            "priority": "P3",
            "finding_class": "confirmed_technical_defect",
            "candidate_interpretations": ["confirmed_technical_defect"],
            "confidence": {
                "level": "high",
                "rationale": "Reproduced on held Space input in Market Street free-walk with screenshot proof.",
                "reproducibility": "Always",
                "impact": "Breaks physical grounding when Space is held outside dialogue.",
            },
            "location": {"room": "market-street", "room_title": "Market Street", "world": 1, "door": "Begin", "precise_location": "Outside Uncle P'taxx's bookshop window"},
            "reproduction_steps": [
                "Enter Market Street free-walk outside the bookshop.",
                "Hold Space continuously.",
                "Observe Sory'n floating upward to windowsill height.",
            ],
            "evidence": {
                "run_id": "playtest-2026-12-26-room1",
                "room": "market-street",
                "world": 1,
                "door": "Begin",
                "artifact_pointers": [
                    "/workspace/playtests/templu-2026-12-26-screens/r1_54_bookshop_enter.png",
                ],
                "observed_action": "Held Space key in Market Street free-walk",
                "expected": "Discrete grounded jump or no vertical float while Space is held.",
                "actual": "Avatar repeatedly ascends/floats to windowsill height while Space remains held.",
                "timestamp": "2026-12-26T00:00:00Z",
                "related_tickets": [],
            },
            "epistemic_basis": {
                "verified_facts": [
                    "Avatar elevated to windowsill height in r1_54_bookshop_enter.png during held Space input.",
                ],
                "simulated_judgments": [],
                "human_observations": [],
            },
            "player_experience_dimension": [
                {"dimension": "ease_of_control", "polarity": "negative", "note": "Unintended vertical hover on held Space."},
            ],
            "human_validation": "not_required",
            "status": "open",
            "defect_signature": "holding space floats avatar vertically in free-walk",
        },
        {
            "id": "QA-004",
            "title": "Missing space in 'Spaceto go on.' HUD prompt text",
            "source_report": "playtests/templu-2026-12-26.md",
            "origin": "automated_agent",
            "category": "UI/Mobile",
            "severity": "Minor-Cosmetic",
            "priority": "P3",
            "finding_class": "confirmed_technical_defect",
            "candidate_interpretations": ["confirmed_technical_defect"],
            "confidence": {
                "level": "high",
                "rationale": "Directly observable text spacing defect in rendered screenshot.",
                "reproducibility": "Always",
                "impact": "Minor UI polish issue visible on opening HUD prompt.",
            },
            "location": {"room": "proving-ground", "room_title": "Proving Ground", "world": 1, "door": "Begin", "precise_location": "Bottom HUD keycap prompt"},
            "reproduction_steps": [
                "Start Newcomer (Begin) playthrough and enter the Proving Ground.",
                "Inspect the bottom HUD continue prompt.",
            ],
            "evidence": {
                "run_id": "playtest-2026-12-26-room1",
                "room": "proving-ground",
                "world": 1,
                "door": "Begin",
                "artifact_pointers": [
                    "/workspace/playtests/templu-2026-12-26-screens/r1_01_proving_ground.png",
                ],
                "observed_action": "Viewed initial HUD continue prompt",
                "expected": "'Space to go on.' with clear spacing after the keycap.",
                "actual": "Renders concatenated as 'Spaceto go on.'.",
                "timestamp": "2026-12-26T00:00:00Z",
                "related_tickets": [],
            },
            "epistemic_basis": {
                "verified_facts": [
                    "Rendered HUD prompt in r1_01_proving_ground.png reads 'Spaceto go on.' without spacing.",
                ],
                "simulated_judgments": [],
                "human_observations": [],
            },
            "player_experience_dimension": [
                {"dimension": "audiovisual_presentation", "polarity": "negative", "note": "Minor HUD typography spacing glitch."},
            ],
            "human_validation": "not_required",
            "status": "open",
            "defect_signature": "missing space in hud prompt spaceto go on",
        },
        {
            "id": "QA-005",
            "title": "Tiny white untextured strip/gap under Market Street brick wall",
            "source_report": "playtests/templu-2026-12-26.md",
            "origin": "automated_agent",
            "category": "Audio/Visual",
            "severity": "Minor-Cosmetic",
            "priority": "P3",
            "finding_class": "confirmed_technical_defect",
            "candidate_interpretations": ["confirmed_technical_defect"],
            "confidence": {
                "level": "high",
                "rationale": "Geometry seam visibly rendered along base of Market Street brick wall.",
                "reproducibility": "Always",
                "impact": "Minor visual seam in 3D environment.",
            },
            "location": {"room": "market-street", "room_title": "Market Street", "world": 1, "door": "Begin", "precise_location": "Base of brick wall on arrival"},
            "reproduction_steps": [
                "Arrive in Market Street.",
                "Look at the base of the brick wall where it meets the ground plane.",
            ],
            "evidence": {
                "run_id": "playtest-2026-12-26-room1",
                "room": "market-street",
                "world": 1,
                "door": "Begin",
                "artifact_pointers": [
                    "/workspace/playtests/templu-2026-12-26-screens/r1_46_room2_arrived.png",
                ],
                "observed_action": "Inspected Market Street brick wall seam on arrival",
                "expected": "Brick wall sits flush with the ground with no bright gap underneath.",
                "actual": "Thin white untextured strip bleeds through under the brick wall base.",
                "timestamp": "2026-12-26T00:00:00Z",
                "related_tickets": [],
            },
            "epistemic_basis": {
                "verified_facts": [
                    "White gap visible along brick wall base in r1_46_room2_arrived.png.",
                ],
                "simulated_judgments": [],
                "human_observations": [],
            },
            "player_experience_dimension": [
                {"dimension": "audiovisual_presentation", "polarity": "negative", "note": "Minor mesh seam at wall base."},
            ],
            "human_validation": "not_required",
            "status": "open",
            "defect_signature": "white untextured gap under market street brick wall",
        },
        {
            "id": "QA-006",
            "title": "Sackcloth cat's tail clips through back of robe",
            "source_report": "playtests/templu-2026-12-26.md",
            "origin": "automated_agent",
            "category": "Audio/Visual",
            "severity": "Minor-Cosmetic",
            "priority": "P3",
            "finding_class": "confirmed_technical_defect",
            "candidate_interpretations": ["confirmed_technical_defect"],
            "confidence": {
                "level": "high",
                "rationale": "Tail geometry visibly intersects robe mesh in screenshot.",
                "reproducibility": "Always",
                "impact": "Cosmetic character clipping.",
            },
            "location": {"room": "market-street", "room_title": "Market Street", "world": 1, "door": "Begin", "precise_location": "Near bookshop door"},
            "reproduction_steps": [
                "Walk near the bookshop door in Market Street where the sackcloth cat NPC stands.",
                "Observe the back of the NPC's robe.",
            ],
            "evidence": {
                "run_id": "playtest-2026-12-26-room1",
                "room": "market-street",
                "world": 1,
                "door": "Begin",
                "artifact_pointers": [
                    "/workspace/playtests/templu-2026-12-26-screens/r1_53_bookshop_door.png",
                ],
                "observed_action": "Viewed sackcloth cat NPC from behind near bookshop door",
                "expected": "Tail clears the back of the robe cleanly.",
                "actual": "Tail clips through the cloth robe mesh.",
                "timestamp": "2026-12-26T00:00:00Z",
                "related_tickets": [],
            },
            "epistemic_basis": {
                "verified_facts": [
                    "Tail mesh intersects robe mesh in r1_53_bookshop_door.png.",
                ],
                "simulated_judgments": [],
                "human_observations": [],
            },
            "player_experience_dimension": [
                {"dimension": "audiovisual_presentation", "polarity": "negative", "note": "NPC mesh clipping."},
            ],
            "human_validation": "not_required",
            "status": "open",
            "defect_signature": "sackcloth cat tail clips through back of robe",
        },
        {
            "id": "QA-007",
            "title": "favicon.ico returns HTTP 404 twice on load",
            "source_report": "playtests/templu-2026-12-26.md",
            "origin": "automated_agent",
            "category": "Console/JS",
            "severity": "Minor-Cosmetic",
            "priority": "P4",
            "finding_class": "confirmed_technical_defect",
            "candidate_interpretations": ["confirmed_technical_defect"],
            "confidence": {
                "level": "high",
                "rationale": "Confirmed in browser network/console log on initial page load.",
                "reproducibility": "Always",
                "impact": "No gameplay impact; produces noisy 404 console errors.",
            },
            "location": {"room": "global", "room_title": "Global / Shell", "world": None, "door": "Begin", "precise_location": "Initial page load /favicon.ico"},
            "reproduction_steps": [
                "Open https://pbchrist.github.io/templu/ in a clean browser session.",
                "Inspect browser console / network log.",
            ],
            "evidence": {
                "run_id": "playtest-2026-12-26-room1",
                "room": "global",
                "world": None,
                "door": "Begin",
                "artifact_pointers": [
                    "/workspace/playtests/templu-2026-12-26-console.log",
                ],
                "observed_action": "Loaded game shell URL",
                "expected": "Zero 404 errors on initial load.",
                "actual": "Browser requests /favicon.ico and receives HTTP 404 twice.",
                "timestamp": "2026-12-26T00:00:00Z",
                "related_tickets": [],
            },
            "epistemic_basis": {
                "verified_facts": [
                    "Two HTTP 404 responses for /favicon.ico logged in templu-2026-12-26-console.log.",
                ],
                "simulated_judgments": [],
                "human_observations": [],
            },
            "player_experience_dimension": ["N/A"],
            "human_validation": "not_required",
            "status": "open",
            "defect_signature": "favicon ico returns http 404 on load",
        },
    ]
    for e in entries:
        e["fingerprint"] = compute_fingerprint(
            e["location"]["room"],
            e["location"]["world"],
            e["category"],
            e["defect_signature"],
        )
        e["repro_count"] = 1
        e["supporting_evidence"] = [
            {
                "run_id": e["evidence"]["run_id"],
                "agent": "Playtest Director",
                "persona": "Newcomer (Begin)",
                "door": e["evidence"]["door"],
                "artifact_pointers": list(e["evidence"]["artifact_pointers"]),
                "timestamp": e["evidence"]["timestamp"],
            }
        ]
    return entries


def convert_human_ticket(raw: dict[str, Any]) -> dict[str, Any]:
    """Wrap an imported HQA-* ticket from playtests/human-qa/tickets.json into the unified schema."""
    ctx = raw.get("context", {})
    pt = raw.get("point", {"x": 0.0, "y": 0.0})
    room = str(ctx.get("room") or "unknown")
    world = ctx.get("world")
    cat = str(raw.get("category") or "Other")
    sev = str(raw.get("severity") or "Major")
    if sev not in SEVERITIES:
        sev = "Major"
    note = str(raw.get("note") or "")
    return {
        "id": str(raw["id"]),
        "title": note[:120] if note else f"Human report in {room}",
        "source_report": "playtests/human-qa/tickets.json",
        "origin": "human_reporter",
        "category": cat,
        "severity": sev,
        "priority": "P1" if sev in ("Blocker", "Critical") else ("P2" if sev == "Major" else "P3"),
        "finding_class": "requires_human_validation",
        "class": "game_defect",
        "candidate_interpretations": ["requires_human_validation"],
        "confidence": {
            "level": "medium",
            "rationale": "Direct human observation from ?qa=1 manual screenshot reporter; independent technical reproduction pending.",
            "reproducibility": "Reported Once",
            "impact": f"Reported as {sev} by human tester.",
        },
        "location": {
            "room": room,
            "room_title": str(ctx.get("room_title") or room),
            "world": world,
            "door": str(ctx.get("door") or ""),
            "precise_location": f"Pinned at ({float(pt.get('x', 0)):.1%}, {float(pt.get('y', 0)):.1%})",
        },
        "reproduction_steps": [
            f"Navigate to room {room!r} (world={world}, door={ctx.get('door', '')!r}).",
            f"Inspect pinned region ({float(pt.get('x', 0)):.1%}, {float(pt.get('y', 0)):.1%}): {note}",
        ],
        "evidence": {
            "run_id": f"human-qa-{raw.get('snapshot_key', 'manual')}",
            "room": room,
            "world": world,
            "door": str(ctx.get("door") or ""),
            "artifact_pointers": [f"playtests/human-qa/{raw.get('evidence', '')}"],
            "observed_action": "Manual human playtest observation via ?qa=1 reporter",
            "expected": "No visual/interaction defect at pinned location.",
            "actual": note,
            "timestamp": str(raw.get("created_at") or ctx.get("recorded_at") or ""),
            "related_tickets": [],
        },
        "epistemic_basis": {
            "verified_facts": [],
            "simulated_judgments": [],
            "human_observations": [note],
        },
        "player_experience_dimension": ["N/A"],
        "human_validation": "confirmed",
        "status": "open" if str(raw.get("status", "open")).lower() == "open" else "investigated",
        "defect_signature": normalize_text(note[:80]),
        "fingerprint": compute_fingerprint(room, world, cat, note[:80]),
        "repro_count": 1,
        "supporting_evidence": [
            {
                "run_id": f"human-qa-{raw.get('snapshot_key', 'manual')}",
                "agent": "human_tester",
                "persona": "human",
                "door": str(ctx.get("door") or ""),
                "artifact_pointers": [f"playtests/human-qa/{raw.get('evidence', '')}"],
                "timestamp": str(raw.get("created_at") or ""),
            }
        ],
    }


def cross_link_queues(
    auto_entries: list[dict[str, Any]],
    human_entries: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Cross-link QA-* and HQA-* entries by room/world without colliding IDs or overwriting either."""
    links: list[dict[str, Any]] = []
    for a in auto_entries:
        a_room = normalize_text(a["location"]["room"])
        a_world = a["location"]["world"]
        for h in human_entries:
            h_room = normalize_text(h["location"]["room"])
            h_world = h["location"]["world"]
            if a_room and a_room == h_room and (a_world == h_world or a_world is None or h_world is None):
                links.append({
                    "auto_id": a["id"],
                    "human_id": h["id"],
                    "room": a["location"]["room"],
                    "world": a_world if a_world is not None else h_world,
                    "basis": "same_room_world",
                })
                if h["id"] not in a["evidence"]["related_tickets"]:
                    a["evidence"]["related_tickets"].append(h["id"])
                if a["id"] not in h["evidence"]["related_tickets"]:
                    h["evidence"]["related_tickets"].append(a["id"])
    return links


def render_unified_index_markdown(
    auto_entries: list[dict[str, Any]],
    human_entries: list[dict[str, Any]],
    links: list[dict[str, Any]],
) -> str:
    """Render unified QA queue Markdown preserving separate QA-* and HQA-* IDs."""
    def esc(v: Any) -> str:
        return str(v).replace("|", "\\|").replace("\n", " ")

    lines = [
        "# Templu — Consolidated QA Queue & Evidence Index (Phase 1A)",
        "",
        "Preserves automated `QA-*` and human `HQA-*` ticket IDs independently without overwriting or renumbering.",
        "Separates verified technical facts, simulated judgments, and human observations.",
        "",
        "## Automated QA Queue (`QA-*`)",
        "",
        "| ID | Class | Severity | Confidence | Room / World | Repro Count | Human Validation | Status | Related | Title |",
        "|---|---|---|---|---|---:|---|---|---|---|",
    ]
    for e in auto_entries:
        w = e["location"]["world"]
        loc = f"{e['location']['room']} (W{w})" if w is not None else e["location"]["room"]
        rel = ", ".join(e["evidence"].get("related_tickets", [])) or "—"
        lines.append(
            f"| {e['id']} | `{e['finding_class']}` | {esc(e['severity'])} | {e['confidence']['level']} "
            f"| {esc(loc)} | {e.get('repro_count', 1)} | {e['human_validation']} | {e['status']} | {esc(rel)} | {esc(e['title'])} |"
        )

    lines.extend(["", "## Human QA Queue (`HQA-*`)", ""])
    if not human_entries:
        lines.append("_No imported human QA tickets yet (`playtests/human-qa/tickets.json` not present or empty). Run `python3 tools/import_human_qa.py <export.json>` after Phase 1B live verification._")
    else:
        lines.extend([
            "| ID | Class | Severity | Room / World | Pin / Location | Related | Report |",
            "|---|---|---|---|---|---|---|",
        ])
        for h in human_entries:
            w = h["location"]["world"]
            loc = f"{h['location']['room']} (W{w})" if w is not None else h["location"]["room"]
            rel = ", ".join(h["evidence"].get("related_tickets", [])) or "—"
            lines.append(
                f"| {h['id']} | `{h['finding_class']}` | {esc(h['severity'])} | {esc(loc)} "
                f"| {esc(h['location'].get('precise_location', ''))} | {esc(rel)} | {esc(h['title'])} |"
            )

    lines.extend(["", "## Cross-Links (`QA-*` ↔ `HQA-*`)", ""])
    if not links:
        lines.append("_No cross-links yet._")
    else:
        for lk in links:
            lines.append(f"- `{lk['auto_id']}` ↔ `{lk['human_id']}` (room `{lk['room']}`, world `{lk['world']}`, basis `{lk['basis']}`)")

    lines.append("")
    return "\n".join(lines)
