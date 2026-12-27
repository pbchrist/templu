# Human QA reporter

Adapted from Cranbrook's Report a Problem pins and ticket workflow
(pbchrist/cranbrook-rpg, commit 0083d26e2ee1be399570150ef25716c72902b5b6).

Open Templu with ?qa=1 added to its URL (use &qa=1 if there's already a query).
The normal game has no reporter, and no gameplay scripts or saves are changed.
The reporter can be used by a human while walking through rooms.

1. Click **Report a problem**.
2. Click **Capture game tab**, select the actual Templu tab and share it.
   Capture ends immediately after one frame. If tab capture is unavailable,
   take a normal screenshot and paste or upload it instead.
3. Click an exact location on the frozen screenshot. Enter a description,
   select category and severity, and save. Repeat for multiple spots.
4. Use **Back to game** to continue playing.
5. Export JSON for evidence, or Copy list for a fast QA punch list.

Tickets persist in IndexedDB on that browser/origin/profile. Export often:
clearing browser data or switching origin/profile will not transfer tickets.
Screenshots are compressed JPEGs stored with each ticket. Coordinates are
normalized to the screenshot, not world coordinates (camera/scene state isn't
modified). Room/world/door are captured from the visible room and current game
save; no hidden solutions or full save are exported. Uploaded/pasted screenshots
are labeled with the context at reporter opening, which may not match an old
screenshot. Capture uses a browser permission dialog, and requires HTTPS or localhost.
Only choose the Templu tab; do not share other tabs or windows.

JSON schema: templu.qa.v1; each ticket includes an integer id, ticket_id
(QA-001 etc.), timestamps, note, severity, category, status, room context,
normalized/pixel point, and image data. IDs are local to a browser profile,
not globally unique across playtesters. Export before importing into the
existing repository queue; deduplicate using source session/export + ID.
No automatic GitHub writes, no tokens in the browser, and no new paid service.

## Import into the repository QA queue

From the Templu repository, run:

```sh
python3 tools/import_human_qa.py /path/to/templu-qa-YYYY-MM-DD.json
```

This generates playtests/human-qa/README.md, tickets.json and evidence JPEGs
with stable HQA ticket numbers and deduplication across repeat exports.
The separate human QA queue avoids colliding with existing agent QA IDs.
Review and commit the output. This repository is public: do not commit
screenshots that expose private information, other tabs, or confidential content.
