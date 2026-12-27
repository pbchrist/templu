#!/usr/bin/env python3
"""Add Door 1 tickets QA-042..QA-052 from playtests/templu-2026-12-27.md to the consolidated queue.
Never overwrites existing tickets; uses ConsolidatedQAQueue.seed_existing (skips present IDs)."""
import json, re, sys
from pathlib import Path
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from tools.qa_harness.qa_publisher import ConsolidatedQAQueue
from tools.qa_harness.qa_queue import compute_fingerprint, validate_qa_entry

SRC = "playtests/templu-2026-12-27.md"
SHOT_DIR = Path("/workspace/playtests/door1-shots")
md = (ROOT / SRC).read_text()
sections = re.split(r"\n#### ", md)[1:]

def field(body, name):
    m = re.search(r"\*\*" + re.escape(name) + r":\*\*\s*(.+)", body)
    return m.group(1).strip() if m else ""

def clean(s):
    return re.sub(r"\s+", " ", s.replace("**", "").replace(chr(96), "")).strip()

ROOM = {
 "QA-042": ("archives", "The Archives", 2, "West shelf bays holding Hybridity & Elemental Alchemy; Map objective"),
 "QA-043": ("archives", "The Archives", None, "Rift void overlay at size 21"),
 "QA-044": ("b4", "Furbidden Stacks (b4)", None, "Center gap between bookcases"),
 "QA-045": ("b4", "Furbidden Stacks (b4)", 1, "Open-book white pedestal outside the gold cage"),
 "QA-046": ("b4", "Furbidden Stacks (b4)", None, "White open-book pedestal outside the gold cage"),
 "QA-047": ("b4", "Furbidden Stacks (b4)", None, "Perimeter wall pilasters"),
 "QA-048": ("b4", "Furbidden Stacks (b4)", None, "High bookcase aisle ends"),
 "QA-049": ("b4", "Furbidden Stacks (b4)", None, "Gold cage, unmarked lure alcove, drawer and Uncle's box"),
 "QA-050": ("global", "Global (all rooms)", None, "HUD / Map modal rift-turn count"),
 "QA-051": ("b4", "Furbidden Stacks (b4)", 2, "b4 entrance spiral stairs and HINT"),
 "QA-052": ("archives", "Archives / Furbidden Stacks (b4)", None, "TRY THIS PLACE AGAIN retry after ONE TURN TOO MANY"),
}
CLASS = {
 "QA-042": "probable_usability_issue", "QA-043": "player_experience_concern", "QA-044": "confirmed_technical_defect",
 "QA-045": "probable_usability_issue", "QA-046": "probable_usability_issue", "QA-047": "confirmed_technical_defect",
 "QA-048": "probable_usability_issue", "QA-049": "probable_usability_issue", "QA-050": "probable_usability_issue",
 "QA-051": "probable_usability_issue", "QA-052": "confirmed_technical_defect",
}
entries = []
for sec in sections:
    head, _, body = sec.partition("\n")
    m = re.match(r"(QA-\d{3}) — (.+)", head.strip())
    if not m: continue
    tid, title = m.group(1), clean(m.group(2))
    if tid not in ROOM: continue
    sev_raw = field(body, "Severity")
    sev = clean(sev_raw.split("|")[0])
    pri_raw = field(body, "Priority") or sev_raw
    pm = re.search(r"P\d", pri_raw); pri = pm.group(0) if pm else ""
    cm = re.search(r"\*\*Category:\*\*\s*([^|\n]+)", body)
    cat = clean(cm.group(1)) if cm else "Other"
    rm = re.search(r"\*\*Repro Rate:\*\*\s*([^|\n]+)", body)
    repro = clean(rm.group(1)) if rm else "Always"
    steps = []
    sm = re.search(r"\*\*Steps to Reproduce:\*\*\n((?:\s+\d+\..*\n?)+)", body)
    if sm:
        steps = [clean(re.sub(r"^\s*\d+\.\s*", "", l)) for l in sm.group(1).strip().split("\n")]
    exp = act = ""
    em = re.search(r"\*Expected:\*\s*(.*?)(?=\s*-\s*\*Actual:\*|\n)", body)
    am = re.search(r"\*Actual:\*\s*(.*)", body)
    if em: exp = clean(em.group(1))
    if am: act = clean(am.group(1))
    det = field(body, "Details")
    if not steps:
        steps = ["Play Door 1 (Begin) to " + ROOM[tid][1] + ".", "Observe: " + ROOM[tid][3] + "."]
    if not exp:
        exp = "See ticket in " + SRC
        act = clean(det) or act
    shots = list(dict.fromkeys(re.findall(r"d1_\d{4}(?:_[A-Za-z0-9_]+)?(?:\.png)?", body)))
    resolved = []
    for s in shots:
        if s.endswith(".png") and (SHOT_DIR / s).exists():
            resolved.append("playtests/door1-shots/" + s)
        elif not s.endswith(".png"):
            hits = sorted(SHOT_DIR.glob(s + "*.png"))
            resolved.append("playtests/door1-shots/" + hits[0].name if hits else s)
        else:
            resolved.append("playtests/door1-shots/" + s)
    if not resolved:
        resolved = [SRC]
    room, rtitle, world, precise = ROOM[tid]
    entry = {
        "id": tid, "title": title, "source_report": SRC, "origin": "automated_agent",
        "category": cat, "severity": sev, "priority": pri,
        "finding_class": CLASS[tid], "candidate_interpretations": [CLASS[tid]],
        "confidence": {"level": "high", "rationale": "Door 1 blind playthrough evidence; repro rate reported as " + repro + ".", "reproducibility": repro, "impact": sev},
        "location": {"room": room, "room_title": rtitle, "world": world, "door": "Begin", "precise_location": precise},
        "reproduction_steps": steps,
        "evidence": {"run_id": "door1-newcomer-2026-12-27", "room": room, "world": world, "door": "Begin",
                     "artifact_pointers": resolved, "observed_action": steps[-1],
                     "expected": exp or "See source report", "actual": act or "See source report",
                     "timestamp": "2026-12-27T00:00:00Z", "related_tickets": []},
        "epistemic_basis": {"verified_facts": [act or clean(det) or title], "simulated_judgments": [], "human_observations": []},
        "player_experience_dimension": [{"dimension": "N/A", "polarity": "negative", "note": "See source report."}],
        "human_validation": "pending", "status": "open",
        "defect_signature": title.lower(),
        "repro_count": 1,
        "supporting_evidence": [{"run_id": "door1-newcomer-2026-12-27", "agent": "Playtest Director", "persona": "Newcomer (Begin)", "door": "Begin", "artifact_pointers": resolved, "timestamp": "2026-12-27T00:00:00Z"}],
    }
    entry["fingerprint"] = compute_fingerprint(room, world, cat, entry["defect_signature"])
    errs = validate_qa_entry(entry)
    if errs:
        print("INVALID", tid, errs)
    entries.append(entry)

q = ConsolidatedQAQueue(ROOT)
before = [t["id"] for t in q.data["automated_tickets"]]
before_snapshot = json.dumps(q.data["automated_tickets"], sort_keys=True)
added = q.seed_existing(entries)
q2 = ConsolidatedQAQueue(ROOT)
after = [t["id"] for t in q2.data["automated_tickets"]]
kept = json.dumps([t for t in q2.data["automated_tickets"] if t["id"] in before], sort_keys=True)
print(json.dumps({"before": before, "added": added, "after": after, "existing_unchanged": kept == before_snapshot, "dupes": len(after) != len(set(after))}))
for e in entries:
    print(e["id"], "|", e["severity"], "|", e["priority"], "|", e["category"], "| shots", len(e["evidence"]["artifact_pointers"]), "|", e["evidence"]["expected"][:50], "|", e["reproduction_steps"][:1])
