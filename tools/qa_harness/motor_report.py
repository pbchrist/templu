"""Report actual observer trace metrics; never confound browser FPS with agent speed."""
from __future__ import annotations
import argparse
from collections import Counter
import json
import math
from pathlib import Path

def percentile(data,p):
    if not data: return None
    return sorted(data)[max(0,math.ceil(len(data)*p)-1)]

def report(trace):
    items=[e for e in trace if e.get("event")=="player_motor"]
    motors=[e["motor"] for e in items]
    gaps=[g for m in motors for g in m.get("sample_gaps_ms",[])]
    active=sum(m["motion_ms"] for m in motors)
    wall=sum(m["wall_ms"] for m in motors)
    think=sum(e.get("inference_think_ms",0) for e in items)
    p95=percentile(gaps,.95)
    return {
        "commands":len(items),"local_samples":len(gaps),
        "sample_gap_p50_ms":percentile(gaps,.5),"sample_gap_p95_ms":p95,
        "motion_ms":round(active,1),"motor_wall_ms":round(wall,1),
        "between_request_ms":round(think,1),
        "estimated_local_samples_per_active_second":round(len(gaps)*1000/active,2) if active else None,
        "end_reasons":dict(Counter(m["reason"] for m in motors)),
        "all_released":bool(motors) and all(m["keys_released"] for m in motors),
        "candidate_latency_gate": "insufficient samples" if len(gaps)<30 else "pass" if p95<=250 else "fail",
        "human_like_navigation_verified":False,
        "qualification_note":"Latency gate alone does not establish arrival, judgment, or human parity. Match a recorded human route and review evidence separately."
    }

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace",type=Path)
    f=p.parse_args().trace
    entries=[json.loads(line) for line in f.read_text().splitlines() if line.strip()]
    print(json.dumps(report(entries),indent=2))
if __name__=="__main__": main()
