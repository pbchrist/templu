# Templu QA Evidence Archive — 2026-12-29

Final evidence-preservation handoff from Playtest Director. Nothing here overwrites earlier findings.

## Contents
| What | Where |
|---|---|
| Early conflicting QA-001..007 reports (verbatim) | https://github.com/pbchrist/templu/blob/main/playtests/archive-2026-12-29/early-conflicting-QA-001-007.md |
| Recovered Door 1 QA-008..041 (verbatim) | https://github.com/pbchrist/templu/blob/main/playtests/recovered-door1-QA-008-041.md |
| Referenced screenshots (207) + where each came from | https://github.com/pbchrist/templu/tree/main/playtests/archive-2026-12-29/screens and https://github.com/pbchrist/templu/blob/main/playtests/archive-2026-12-29/screens/SOURCES.tsv |
| Door 3 latest save + 36 backups + storage states | https://github.com/pbchrist/templu/tree/main/playtests/archive-2026-12-29/door3-saves |
| Door 1 logs (running log, stuck log, run notes, console logs) | https://github.com/pbchrist/templu/tree/main/playtests/archive-2026-12-29/door1-logs |
| Door 2 handoff (saves, traces, telemetry, shots) | https://github.com/pbchrist/templu/tree/main/playtests/archive-2026-12-29/door2-handoff |
| Transcript extracts + run index | https://github.com/pbchrist/templu/tree/main/playtests/archive-2026-12-29/transcript-extracts |
| Private qualification test set (held-out pairs + labels), dev set, real frames, audit | https://github.com/pbchrist/templu/tree/main/playtests/archive-2026-12-29/qualification-private |
| Master punch list (new sections 5b, 5c) | https://github.com/pbchrist/templu/blob/main/playtests/templu-2026-12-28.md |
| Plain next steps | https://github.com/pbchrist/templu/blob/main/playtests/START-HERE.md |
| Full handoff | https://github.com/pbchrist/templu/blob/main/playtests/HANDOFF-2026-12-29.md |

## Verified facts vs. claims
- **Verified:** the ticket text in the recovered files matches the cited run logs word for word; every screenshot file here exists and its original path is in SOURCES.tsv; the save files are byte copies from Beastmaster.
- **Claims (not re-tested):** every bug described in the early and recovered tickets. None has been re-played on the current build. Duplicate mappings are judgment calls.

## Could not be recovered
- 3 referenced screenshots exist nowhere on Beastmaster or the bot computer: `d1_2549_b4_east_corner.png`, `r1_117_fire.png`, `r6.png`.
- Early version B lists only QA-001..006; no QA-007 exists in that version.
- Full helper transcripts were not exported (bulk export would burn credits). They stay in the Playtest Director chat history, listed by run id in transcript-extracts/RUN-INDEX.md.
- The thousands of unreferenced frames from the overnight Door 3 run stay on Beastmaster at `/home/patrick/.cache/templu-runs/run-1798531679-2777746d/player/`; only referenced frames are archived.

## Warning about the private test set
This repo is public. The held-out qualification set in qualification-private/ was kept away from the coding agent on purpose. Anyone who builds a new automated player can now see the answers, so it can no longer be used as a blind test for that builder.
