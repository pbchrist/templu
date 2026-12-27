#!/usr/bin/env python3
"""Import the browser reporter's exported JSON into a reviewable QA punch list."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("export", type=Path)
    p.add_argument("--out", type=Path, default=Path("playtests/human-qa"))
    args = p.parse_args()
    data = json.loads(args.export.read_text())
    if data.get("schema") != "templu.qa.v1" or not isinstance(data.get("tickets"), list):
        p.error("Expected a templu.qa.v1 export")
    dest = args.out
    manifest = dest / "tickets.json"
    old = json.loads(manifest.read_text()) if manifest.exists() else []
    by_key = {t["key"]: t for t in old}
    new = []
    for t in data["tickets"]:
        shot = t["screenshot"]
        prefix = "data:image/jpeg;base64,"
        if not shot["data"].startswith(prefix):
            p.error("Expected JPEG screenshot data")
        raw = base64.b64decode(shot["data"][len(prefix):], validate=True)
        if len(raw) > 8_000_000 or not raw.startswith(b"\xff\xd8") or not raw.endswith(b"\xff\xd9"):
            p.error("Invalid or oversized screenshot")
        point = t["point"]
        if not all(0 <= float(point[k]) <= 1 for k in ("x", "y")):
            p.error("Invalid marker coordinate")
        # Stable across repeat exports; identical screenshots share one evidence file.
        shot_hash = hashlib.sha256(raw).hexdigest()
        key = hashlib.sha256(json.dumps([t.get("snapshot_key"),t["id"],t["created_at"],point,shot_hash],sort_keys=True).encode()).hexdigest()
        if key in by_key:
            continue
        item = {k:v for k,v in t.items() if k != "screenshot"}
        item.update(key=key, source_ticket=t.get("ticket_id"), evidence=f"evidence/{shot_hash}.jpg", image_width=shot["width"], image_height=shot["height"], capture_source=shot["source"])
        item["id"] = f"HQA-{len(old)+len(new)+1:03d}"
        new.append((item, raw))
        by_key[key] = item
    dest.mkdir(parents=True, exist_ok=True)
    (dest/"evidence").mkdir(exist_ok=True)
    for item,raw in new:
        (dest/item["evidence"]).write_bytes(raw)
    records=old+[item for item,_ in new]
    manifest.write_text(json.dumps(records,indent=2,ensure_ascii=False)+"\n")
    def esc(value):
        return str(value).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("\n"," ").replace("|","\\|")
    lines=["# Human QA queue","","| Ticket | Status | Severity | Category | Room | Marker | Report | Evidence |","|---|---|---|---|---|---|---|---|"]
    for t in records:
        c=t["context"]; q=t["point"]
        lines.append(f'| {t["id"]} | {esc(t["status"])} | {esc(t["severity"])} | {esc(t["category"])} | {esc(c.get("room_title") or c["room"])} | {q["x"]:.1%}, {q["y"]:.1%} | {esc(t["note"])} | [Screenshot]({t["evidence"]}) |')
    (dest/"README.md").write_text("\n".join(lines)+"\n")
    print(f"Imported {len(new)} new tickets; {len(records)} total -> {dest/'README.md'}")

if __name__ == "__main__":
    main()
