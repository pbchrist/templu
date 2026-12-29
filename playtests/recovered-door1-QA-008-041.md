# Recovered Door 1 Tickets — QA-008 through QA-041

These tickets were reported in the December 27, 2026 Door 1 (Newcomer / `Begin`) run logs but were never committed to the repository. The committed report [templu-2026-12-27.md](templu-2026-12-27.md) omitted them. **These recovered tickets were not among the 60 tickets covered by fix commit `e91fcfb`.** Where an issue closely overlaps a later committed ticket, the fix for that later ticket may also address it; the recovered issues have not been retested for this recovery.

Recovered: **34 of 34 IDs**, with additional versions where the same ID was reused for different issues (QA-012, QA-018, QA-033).

The blocks under **Recovered ticket text** are copied verbatim from the cited transcripts, with the run ID and message position for each. Severities, priorities, and diagnoses are preserved as originally reported, including later corrections. Fields absent from the original write-ups have not been filled in. The summary table uses short descriptive labels for indexing.

**Duplicate assessment:** Compared against the existing tickets in [qa-queue.json](qa-queue.json) (QA-001–QA-007 and QA-042–QA-094) by described issue and room. 11 recovered IDs are likely duplicates or partial duplicates of an existing committed ticket. These are review flags, not confirmed resolutions. The later QA-042–QA-052 tickets concern the Archives and Furbidden Stacks and the global Rift-turn cap; none is a clear duplicate of a recovered ticket.

**Other numbering conflicts:** The December 27 Door 1 logs also used QA-001–QA-007 for different issues from the Room 1 tickets committed under those same numbers. Those earlier reports should not be matched to the committed queue by ID alone. See, for example, run `sand-subagent-ec5c5c7f-03cc-169c-92ae-f841b61b517b`, position 227.

Bare screenshot filenames refer to Beastmaster `/home/patrick/.cache/templu-playtest/screens/`.

## Summary

| ID | Title | Room | Severity | Priority | Likely duplicate of |
|---|---|---|---|---|---|
| QA-008 | Tol Manor front steps block walking up onto the porch | Tol Manor exterior | Minor | P3 | — |
| QA-009 | Templu entrance Rift / Acolyte drag unclear | Street — Templu entrance | Critical | P1 | — |
| QA-010 | Left edge of Templu stairs bypasses Acolyte greeting | Templu stairs | Major | P2 | — |
| QA-011 | Hall cracked-hammer pouring puzzle lacks failure feedback | Templu Grand Hall | Critical → Major | P1 → P2 | QA-060 |
| QA-012A | Low-contrast top-center instruction text | Templu Grand Hall | Minor-Cosmetic | P3 | QA-059 |
| QA-012B | Low-contrast stone door hint text | Templu Grand Hall; later also Tol Manor foyer | Minor | P3 | — |
| QA-013 | Archives World 2 spawn lock and Rift-drag failure | Archives, World 2 | Blocker | P1 | — |
| QA-014 | Camera clips during Leba dialogue | Leba dialogue (room not stated) | Major | P2 | — |
| QA-015 | PUT IT AWAY button partially obscures logbook text | Logbook (room not stated) | Minor | P3 | — |
| QA-016 | Delayed save of completed Casebook puzzle | Archives — Casebook | Minor | P3 | — |
| QA-017 | Map sends player upstairs to twins, but no twins are present | Tol Manor upstairs | Major | P2 | — |
| QA-018A | Camera clips behind wooden window mullions | Tol Manor upstairs gallery | Minor | P3 | — |
| QA-018B | Map SVG intercepts pointer events on text labels | Map overlay | Minor | Not stated | — |
| QA-019 | World-flip fails repeatedly in Tol Manor | Tol Manor, World 2 | Critical | P1 | QA-083 |
| QA-020 | Twins absent upstairs and hint gives no direction | Tol Manor upstairs, World 1 | Major | P2 | — |
| QA-021 | Kitchen cat does not respond; awkward doorway camera angles | Tol Manor kitchen and doorways | Minor | P3 | — |
| QA-022 | Unbounded pour history array bloats saved game | Global save state | Major | P2 | — |
| QA-023 | World-flip requires very wide drag and fails silently | Great Hall and Tol Manor | Critical | P1 | QA-083 |
| QA-024 | No persistent current-world indicator; unhelpful hint | Tol Manor, World 2 | Major | P1 | — |
| QA-025 | Cross-room Three.js iframe retention, memory and FPS leak | Global / cross-room | Critical | P1 | QA-057 |
| QA-026 | Camera occluded behind foyer pillars | Tol Manor foyer | Minor-Cosmetic | P3 | — |
| QA-027 | Back staircase switchback camera orientation is disorienting | Tol Manor back staircase | Minor-Cosmetic | P3 | — |
| QA-028 | First hint on Tol Manor honey-hiding puzzle misdirects the player | Tol Manor kitchen | Minor → Major | P3 → P2 | — |
| QA-029 | Clicking HINT steals keyboard focus from the 3D canvas | HUD / 3D rooms (Tol Manor) | Major | P2 | QA-077 |
| QA-030 | HINT focus loss and wide Rift-drag requirement | Tol Manor, World 1 | Minor-Cosmetic | P3 | QA-077, QA-083 |
| QA-031 | Clicking HINT steals keyboard focus from the 3D canvas | Tol Manor, World 2 | Major | P2 | QA-077 |
| QA-032 | Purple wallpaper clipping through stone wall | Tol Manor — Father's laboratory | Not stated | Not stated | — |
| QA-033A | Wall candle sconces clip through purple banners | Tol Manor — Father's laboratory | Minor-Cosmetic | P3 | — |
| QA-033B | Ambiguous bottom-shelf binder interaction | Tol Manor — Father's laboratory | Major | P2 | QA-080 (partial) |
| QA-034 | Objective text does not update after taking Sol's pages | Tol Manor — Father's laboratory and kitchen | Major | P2 (initial); later not stated | — |
| QA-035 | Exterior wing of Tol Manor floats in midair | Tol Manor upstairs window / exterior | Minor-Cosmetic → Major | P3 (initial); later not stated | — |
| QA-036 | Father confrontation cutscene occurs off-screen | Tol Manor kitchen | Major | Not stated | — |
| QA-037 | Rejected Rift drag shows misleading error | Tol Manor kitchen | Major | P2 | QA-083 |
| QA-038 | Player walks onto Tol Manor kitchen table | Tol Manor kitchen | Major | P2 | — |
| QA-039 | Rift orb renders as solid pitch-black disc | Tol Manor | Major | P2 | QA-085 |
| QA-040 | Loose-pike hint does not say which building's third floor | Archives and Templu third floor | Major | P2 | — |
| QA-041 | Syrass interaction prompt overrides loose-pike prompt | Templu third floor — pike rack | Major | P2 | — |

A/B suffixes distinguish separate issues recorded under the same original ID; they are not new ticket IDs.

## Recovered ticket text

### QA-008 — Tol Manor front steps block walking up onto the porch

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-ec5c5c7f-03cc-169c-92ae-f841b61b517b`, position 227.

````text
- **QA-008 (Minor / P3 — Collision):** Tol Manor front steps block walking up onto the porch (`d1_508_up_steps.png`).
````

**Later handoff: tavern robe clipping also grouped under this ID** — Source: run `sand-subagent-7a7c471d-7a96-52ff-886f-7dba83cd6410`, position 0 (handoff prompt written to this run).

````text
- **QA-008 (Minor / P3 — Collision & Visual):** Tol Manor front steps block walking onto porch (`d1_508_up_steps.png`), and robe-through-stool visual clipping in tavern fireplace scene (`d1_134_coins_dlg_10.png`).
````

### QA-009 — Templu entrance Rift / Acolyte drag unclear

**Likely duplicate of existing ticket:** No clear duplicate found.  Related world-drag controls: QA-083.

**Original write-up** — Source: run `sand-subagent-7a7c471d-7a96-52ff-886f-7dba83cd6410`, position 116.

````text
1. **QA-009 (Critical / P1 — Progression & Puzzle Clarity — Templu Entrance Rift / Acolyte):**
   - Walking up the center of the Aard Voreath Templu steps automatically triggers the Acolyte: `"State your business with the Magical Guild of Voreath."` (`d1_556_up_to_cat.png`).
   - Advancing the Acolyte dialogue displays the banner `"Hold [R], and drag it all the way across."` (`d1_557_acolyte_dlg.png`).
   - **Stuck / Unclear Mechanic:** Holding `KeyR` and dragging across the viewport (`(120, 420) -> (1160, 420)`, 40 steps) dismissed the banner (`d1_558_hold_r_drag.png`) without opening the rift or advancing the scene; pressing `E` while nose-to-nose with the Acolyte (`d1_564_acolyte_e.png`) does nothing, and the doorway behind him is a flat texture.
   - **Hint Stale / Unhelpful:** Clicking `Hint` while standing on the Templu steps still says `"They've gone up to the Templu without you. It's to the right, at the top of Acatdemy Road."` (`d1_560_hint_templu.png`) — gives zero help on the Templu doorway / Acolyte / `[R]` drag step.
````

**Later correction** — Source: run `sand-subagent-fd81c874-9fa9-09eb-e17c-3ed2a6110063`, position 234.

````text
- **QA-009 (Street Rift-Drag) diagnosed & cleared:** Confirmed `KeyR` + right-to-left mouse drag (`hold_drag` from `1160,420` to `120,420`) works in `rooms/street/js/main.js` — logged as a **puzzle-clarity/feedback design flaw**, not a broken handler.
````

### QA-010 — Left edge of Templu stairs bypasses Acolyte greeting

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-7a7c471d-7a96-52ff-886f-7dba83cd6410`, position 116.

````text
2. **QA-010 (Major / P2 — Trigger Volume Bypass — Templu Stairs):**
   - Hugging the left edge of the Templu stairs bypasses the Acolyte greeting trigger completely (`d1_540_inside_door.png`–`d1_546_walk_in.png`), letting Sory'n walk right up to the invisible wall inside the doorway with no `[E]` prompt and no dialogue until backing down and walking up the center of the steps (`d1_556_up_to_cat.png`).
````

### QA-011 — Hall cracked-hammer pouring puzzle lacks failure feedback

**Likely duplicate of existing ticket:** QA-060

- Existing QA-060: Grand Hall hammer-crack water-pouring puzzle gives zero progress or timing feedback

**Original write-up** — Source: run `sand-subagent-fd81c874-9fa9-09eb-e17c-3ed2a6110063`, position 113.

````text
- **`QA-011` (Critical / P1 — Puzzle Tuning & Feedback, Hall Cracked-Hammer Pour):**
  - Prompt: `"Hold [E] as her weight comes down."` / Hint: `"She's got the weight and he's got the water. Neither is enough alone."`
  - Chartru'el raises/lowers her arms on a ~3.6s cycle and the crack glows bright purple for ~1.8s when her weight comes down (`d1_602_r1`–`r6.png`).
  - Across 5 honest human timing strategies (`2.5s` hold, `1.0s` bursts, `1.1s` synced to purple onset, `750ms` synced bursts, `1300ms` peak bursts, and `600ms` center-of-window bursts — `d1_598`–`d1_614`), the crack fills to ~85–92% white-silver and then the ladle runs out (`"Empty. [E] to fill it again."`) and resets the crack with zero feedback explaining why it fell short or whether another input/cue is required.
  - Started post-stuck check of the Hall pour handler (`js/game.js` maps `hall: { at: "cracked-hammer" }`), hit step limit before reading the active iframe's JS.
````

**Later follow-up** — Source: run `sand-subagent-fd81c874-9fa9-09eb-e17c-3ed2a6110063`, position 234.

````text
  - Logged **QA-011** (Cracked-Hammer Pour Puzzle): pouring consistently stopped 8–15% short on normal taps/short holds. Post-stuck code check confirmed `P.fill` requires a single continuous `heavy > 0.5` pour for ~1.55s (`1/0.72`s + ramp). Executed real human input (`KeyE` continuous `1750ms` hold) to mend the pike in World 2 and the hammer in World 1 (`d1_630_hammer_mended.png`; shell `965590` exited `0`).
````

**Later handoff with downgraded severity** — Source: run `sand-subagent-a787f860-3bef-ac33-dcde-1764d164c927`, position 0 (handoff prompt written to this run).

````text
- **QA-011 (Major / P2 — Puzzle Clarity — Hall Cracked-Hammer/Pike Pour):** Normal taps/short holds consistently leave ladle 8–15% short; post-stuck check confirmed single continuous `KeyE` hold for ~1.55s (`1750ms`) required (`d1_630_hammer_mended.png`).
````

### QA-012A — Low-contrast top-center instruction text

**Likely duplicate of existing ticket:** QA-059

- Existing QA-059: Top-center white instruction banner lacks dark scrim over bright gold mural in Templu Grand Hall

**Original write-up** — Source: run `sand-subagent-fd81c874-9fa9-09eb-e17c-3ed2a6110063`, position 113.

````text
- **`QA-012` (Minor-Cosmetic / P3 — UI Contrast, Hall Top-Bar Prompts):**
  - Top-center white instruction text in the Hall (`"Leba has handed you the ladle..."`, `"Hold [E] as her weight comes down."`, `"Empty. [E] to fill it again."`) sits directly over bright gold/purple masonry without a dark pill backdrop (`d1_596`, `d1_597`, `d1_609`), hurting legibility.
````

### QA-012B — Low-contrast stone door hint text

**Likely duplicate of existing ticket:** No clear duplicate found.  Similar contrast issues: QA-062, QA-078.

**Later version** — Source: run `sand-subagent-fd81c874-9fa9-09eb-e17c-3ed2a6110063`, position 234.

````text
  - Logged **QA-012** (Hint / UI contrast issue): stone door HINT text (`"This isn't your way down. Turn to World 2 to find your path."`) had poor contrast against the background.
````

**Later handoff** — Source: run `sand-subagent-300a94ab-c361-7ffc-1c8a-c860a89d7c46`, position 0 (handoff prompt written to this run).

````text
- **QA-012 (Minor / P3 — UI Contrast):** Hall stone door HINT text has poor contrast; rainbow lighting in Tol Manor foyer reduces Map button contrast.
````

### QA-013 — Archives World 2 spawn lock and Rift-drag failure

**Likely duplicate of existing ticket:** No clear duplicate found.  Related Rift-drag failures: QA-083.

**Original write-up** — Source: run `sand-subagent-a787f860-3bef-ac33-dcde-1764d164c927`, position 116.

````text
- **QA-013 (Blocker / P1 — Progression/Controls — Archives World 2 Spawn Lock & Rift-Drag Failure):**
  - **Door/Persona:** Door 1 (`Begin` / Newcomer), `archives` (`w: 1` / World 2), right at the `"Up to the great hall"` plinth/stair spawn (`d1_725`–`d1_741`).
  - **Repro Rate:** Always (8/8 consecutive rift-drag attempts + 3/3 WASD movement attempts).
  - **Observed:**
    1. Holding `R` and dragging right all the way across the viewport (`140→1140`, `40→1250`, `2→1278`, `20→1260` with `pre_ms: 400..2200` and `hold_end_ms: 300..2000`, `steps: 10..80`) consistently rotated the camera (`rig.drag`) AND failed with `"Not far enough. Drag it all the way right before you let go."` (`d1_730_w2_edge_drag.png`, `d1_732_w2_slow_hold.png`, `d1_733_w2_from_left.png`, `d1_734_w2_pre1000.png`, `d1_735_w2_pre2200.png`, `d1_737_archives_turn_center.png`, `d1_739_archives_open_turn.png`, `d1_741_slow80_drag.png`).
    2. `KeyW`, `KeyD`, and `KeyS` movement keys (`d1_736`, `d1_738`, `d1_740`) produced zero movement (Sory'n remained frozen at the plinth/stair trigger), while `KeyC` (Casebook, `d1_742`) and `KeyE` (`Up to the great hall`, `d1_743`) still worked.
    3. **Control comparison proving it's `archives`-specific:** Immediately after taking `[E] Up to the great hall` into `hall`, the exact same `hold_drag` (`20→1260`, `pre_ms: 800`, `steps: 25`, `hold_end_ms: 800`) succeeded on the **first try** (`d1_744_hall_turn_w1.png`, `d1_745_hall_w1_done.png`, `turns: 3→4`, `w: 1→0`).
  - **Post-stuck code check (`rooms/archives/js/main.js`, clearly marked as post-stuck):** `pointermove` guards `rig.drag(dx, dy)` behind `if (bolt && (p || e.pointerType === "mouse")) { drag(...); return; }` where `bolt = B.mode === "look" || B.mode === "turn"`. Because `rig.drag` ran during the drag AND `endTurn()` still reported `0.22 < prog <= 0.9`, `B.mode === "turn"` was not active at drag start or was interrupted mid-drag in `archives` (compounded by `archives` running at 16.71 FPS vs 57–60 FPS).
````

### QA-014 — Camera clips during Leba dialogue

**Likely duplicate of existing ticket:** No clear duplicate found.

**Numbered ticket in handoff prompt** — Source: run `sand-subagent-300a94ab-c361-7ffc-1c8a-c860a89d7c46`, position 0 (handoff prompt written to this run).

````text
- **QA-014 (Major / P2 — Camera/Visual):** Camera clips during Leba dialogue (`d1_814_kaelen_dlg1.png`), obscuring Leba's face with a visible polygon spike.
````

### QA-015 — PUT IT AWAY button partially obscures logbook text

**Likely duplicate of existing ticket:** No clear duplicate found.  Similar UI overlap: QA-053, QA-068.

**Numbered ticket in handoff prompt** — Source: run `sand-subagent-300a94ab-c361-7ffc-1c8a-c860a89d7c46`, position 0 (handoff prompt written to this run).

````text
- **QA-015 (Minor / P3 — UI Overlap):** In `d1_826_logbook_open.png`, `"PUT IT AWAY"` button partially obscures logbook text.
````

### QA-016 — Delayed save of completed Casebook puzzle

**Likely duplicate of existing ticket:** No clear duplicate found.

**Numbered ticket in handoff prompt** — Source: run `sand-subagent-300a94ab-c361-7ffc-1c8a-c860a89d7c46`, position 0 (handoff prompt written to this run).

````text
- **QA-016 (Minor / P3 — Save State Delay):** Completing Casebook scrap notch did not persist `"archives"` to `localStorage["nyandor-game"].solved` until closing Casebook (`"PUT IT AWAY"`).
````

### QA-017 — Map sends player upstairs to twins, but no twins are present

**Likely duplicate of existing ticket:** No clear duplicate found.  Same recovered issue: QA-020; related stale objective/hint: QA-074.

**Original write-up** — Source: run `sand-subagent-300a94ab-c361-7ffc-1c8a-c860a89d7c46`, position 113.

````text
- **QA-017 (Major / P2 — Progression/Signposting — Missing Twins / Contradictory Map vs. Hint):** The Map directs the player to *"upstairs, outside their own room"* for the twins (`d1_915_map_open.png`), yet standing directly outside the twins' bedroom (`d1_925_twins_hall_left.png`, `d1_926_twins_hall_right.png`), no twins are present and clicking `HINT` returns `"Not here. Not yet."` (`d1_927_hint_twins.png`). Either the Map objective activates prematurely before a downstairs/kitchen/lab-door trigger or the twins only appear in World 1.
````

**Later version** — Source: run `sand-subagent-300a94ab-c361-7ffc-1c8a-c860a89d7c46`, position 231.

````text
  - **QA-017 (Puzzle/Signposting — Major):** Map explicitly states the twins are "upstairs, outside their own room," but visiting outside their room shows no twins and `HINT` returns `"Not here. Not yet."` (the same generic `"Not here. Not yet."` also fires in the cellar and kitchen stairs, `d1_966_cellar_hint.png`, `d1_973_kitchen_hint.png`).
````

### QA-018A — Camera clips behind wooden window mullions

**Likely duplicate of existing ticket:** No clear duplicate found.  Similar camera occlusion: QA-056, QA-084.

**Original write-up** — Source: run `sand-subagent-300a94ab-c361-7ffc-1c8a-c860a89d7c46`, position 113.

````text
- **QA-018 (Minor / P3 — Camera/Visual):** Camera clips behind the wooden window mullions in the Tol Manor upstairs gallery (`d1_910_far_end.png`), obstructing Sory'n.
````

### QA-018B — Map SVG intercepts pointer events on text labels

**Likely duplicate of existing ticket:** No clear duplicate found.

**Later version reusing the ID** — Source: run `sand-subagent-300a94ab-c361-7ffc-1c8a-c860a89d7c46`, position 231.

````text
  - **QA-018 (UI/Controls — Minor):** When the Map modal is open, `<svg role="group" aria-label="The map">` intercepts pointer events on text labels (coordinate clicks work; text-locator clicks time out).
````

### QA-019 — World-flip fails repeatedly in Tol Manor

**Likely duplicate of existing ticket:** QA-083

- Existing QA-083: Tol Manor (RUN HOME, w=1): Hold R + drag across 93% of viewport width (x=80..1270) still fails with 'Not far enough — drag across the screen.' and simultaneously spins the 3D camera

**Original write-up** — Source: run `sand-subagent-cb39127d-7053-3b75-6c5f-80c0166f6f33`, position 121.

````text
- **QA-019 (Critical / P1 — Progression/Controls):** **World-flip (`R` + drag) fails repeatedly in Tol Manor with false "Not far enough" error.** Three consecutive `R` + right-drag attempts inside Tol Manor (including a full-viewport drag `x=40 → x=1260` over 60 steps with `pre_ms=600` and `hold_end_ms=500`) all failed to turn the world (`w` stayed `1`, `turns` stayed `5`) and returned `"Not far enough. Drag it all the way right before you let go."` Meanwhile, FPS inside Tol Manor had degraded to **~24.86 FPS** (consistent with the cross-room Three.js leak from earlier rooms). Evidence: `d1_1004`–`d1_1006_manor_w2_try2.png`.
````

### QA-020 — Twins absent upstairs and hint gives no direction

**Likely duplicate of existing ticket:** No clear duplicate found.  Same recovered issue: QA-017; related: QA-074.

**Original write-up** — Source: run `sand-subagent-cb39127d-7053-3b75-6c5f-80c0166f6f33`, position 121.

````text
- **QA-020 (Major / P2 — Puzzle/Signposting):** **Tol Manor upstairs objective ("outside their own room") has no twins present on arrival in World 1, and `HINT` returns only `"Not here. Not yet."`** Leaving a blind Newcomer wandering across 6+ rooms (kitchen, twins' room, Sory'n's bedroom, Father's study, Mother's bedroom, foyer, conservatory) without knowing whether Father's laboratory door must be visited first to trigger the twins or if the twins are in World 2 (blocked by QA-019). Evidence: `d1_1007_hall_purple_room.png`, `d1_1020_hint_popup.png`, `d1_1025_hint_gold.png`.
````

### QA-021 — Kitchen cat does not respond; awkward doorway camera angles

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-cb39127d-7053-3b75-6c5f-80c0166f6f33`, position 121.

````text
- **QA-021 (Minor / P3 — Visual/Interaction):** **Kitchen cat has no interaction affordance or response** (`d1_982_kitchen_cat_approach.png`) and **fixed/awkward doorway camera angles** in Tol Manor make navigating narrow doorways (e.g., Sory'n's bedroom doorframe, white bedroom doorway) require blind strafing.
````

### QA-022 — Unbounded pour history array bloats saved game

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-3ac9c674-7224-8889-756b-3e038bbb586a`, position 141.

````text
1. **QA-022 — Unbounded `pour` history array bloats `localStorage["nyandor-game"]`**
   - **Severity:** Major | **Priority:** P2 | **Category:** Console/JS / Save State | **Repro:** Always
   - **Actual:** `localStorage["nyandor-game"]` accumulates hundreds of duplicate `[-7.95,-1.93,0.12,"pour",1]` entries, growing save payload size without bound.
   - **Fix Direction:** Deduplicate or cap the `pour` history array before serializing to `localStorage`.
````

### QA-023 — World-flip requires very wide drag and fails silently

**Likely duplicate of existing ticket:** QA-083

- Existing QA-083: Tol Manor (RUN HOME, w=1): Hold R + drag across 93% of viewport width (x=80..1270) still fails with 'Not far enough — drag across the screen.' and simultaneously spins the 3D camera

**Original write-up** — Source: run `sand-subagent-3ac9c674-7224-8889-756b-3e038bbb586a`, position 141.

````text
2. **QA-023 — World-flip (`R` + drag) requires an unintuitively wide full-screen drag and fails silently on normal drags**
   - **Severity:** Critical | **Priority:** P1 | **Category:** Controls/3D / Puzzle/Signposting | **Repro:** Always
   - **Actual:** Normal-length `R`+drag gestures (hundreds of pixels across the viewport) do not complete `endTurn()`/`worldTurn()` and snap back with no feedback. Only a nearly full-viewport horizontal drag (`x: 80 -> 1220` on 1280px width) flipped `w` from `1` (World 2) to `0` (World 1).
   - **Evidence:** Repeated failed `R`+drag attempts in both Great Hall and Tol Manor vs. successful flip in `d1_1050_manor_w1.png`.
   - **Fix Direction:** Lower the drag threshold (e.g., 25–35% of viewport width) and show a clear progress indicator / snap cue while dragging with `R` held.
````

### QA-024 — No persistent current-world indicator; unhelpful hint

**Likely duplicate of existing ticket:** No clear duplicate found.  Related generic hint: QA-074.

**Original write-up** — Source: run `sand-subagent-3ac9c674-7224-8889-756b-3e038bbb586a`, position 141.

````text
3. **QA-024 — No persistent HUD indicator of current World (W1 vs. W2) + opaque "Not here. Not yet." hint**
   - **Severity:** Major | **Priority:** P1 | **Category:** Puzzle/Signposting / UI | **Repro:** Always
   - **Actual:** Entering Tol Manor in World 2 (`w: 1`) gives no visual HUD indicator that you are in the wrong world (only Sory'n's cloak color changes subtly), and pressing `HINT` returns `"Not here. Not yet."` instead of nudging the player to flip worlds. A blind newcomer can wander the entire manor in W2 with no clue why the twins/laboratory triggers are absent.
   - **Evidence:** `d1_1038_green_parlor.png` – `d1_1050_manor_w1.png` + `tol-manor/js/main.js` hint fallback (`S3.part ? "Not here. Not yet."`).
   - **Fix Direction:** Add a subtle persistent World indicator (or cloak/rift icon) and make the Hint button explicitly mention shifting/turning the world when the active objective belongs to the other world.
````

### QA-025 — Cross-room Three.js iframe retention, memory and FPS leak

**Likely duplicate of existing ticket:** QA-057

- Existing QA-057: WebGL context leak causes 60->4.8 FPS collapse and unrecovered permanent black screen in street

**Original write-up** — Source: run `sand-subagent-3ac9c674-7224-8889-756b-3e038bbb586a`, position 141.

````text
4. **QA-025 — Cross-room Three.js iframe retention / memory & FPS leak**
   - **Severity:** Critical | **Priority:** P1 | **Category:** Controls/3D / Performance | **Repro:** Always
   - **Actual:** In `js/game.js`, `go(place, door)` only calls `drop(from.place)` when `!from.roams`, keeping roaming room iframes alive in the DOM across transitions and compounding WebGL contexts/render loops (driving severe frame drops on non-flagship GPUs).
   - **Evidence:** `js/game.js` `go()` / `drop()` inspection + progressive FPS degradation across room transitions.
   - **Fix Direction:** Properly dispose Three.js renderers/geometries/textures and pause/remove inactive room iframes (or cap active WebGL contexts to 1).
````

### QA-026 — Camera occluded behind foyer pillars

**Likely duplicate of existing ticket:** No clear duplicate found.  Similar camera occlusion: QA-056, QA-084.

**Original write-up** — Source: run `sand-subagent-3ac9c674-7224-8889-756b-3e038bbb586a`, position 141.

````text
5. **QA-026 — Camera occlusion behind architectural pillars in Tol Manor foyer**
   - **Severity:** Minor-Cosmetic | **Priority:** P3 | **Category:** Controls/3D | **Repro:** Always
   - **Actual:** Walking near the foyer columns places the camera directly behind a stone pillar, filling ~50% of the viewport and hiding Sory'n completely.
   - **Evidence:** `d1_1068_toward_stairs.png`.
   - **Fix Direction:** Add camera collision/raycast pull-in or pillar fade-out when geometry intersects the camera-to-player line of sight.
````

### QA-027 — Back staircase switchback camera orientation is disorienting

**Likely duplicate of existing ticket:** No clear duplicate found.  Similar camera occlusion: QA-056.

**Original write-up** — Source: run `sand-subagent-3ac9c674-7224-8889-756b-3e038bbb586a`, position 141.

````text
6. **QA-027 — Back staircase switchback camera orientation is disorienting**
   - **Severity:** Minor-Cosmetic | **Priority:** P3 | **Category:** Controls/3D | **Repro:** Always
   - **Actual:** Climbing the back stairs to the half-landing leaves the player facing a blank wall while the second flight climbs back toward the camera (`S` key), with the banister partially obstructing Sory'n.
   - **Evidence:** `d1_1070_up_back_stairs.png`, `d1_1071_upstairs_corridor.png`, `d1_1074_upstairs_top.png`.
   - **Fix Direction:** Smoothly pan the camera around the switchback landing to align with the upper flight.
````

### QA-028 — First hint on Tol Manor honey-hiding puzzle misdirects the player

**Likely duplicate of existing ticket:** No clear duplicate found.  Related honey signposting: QA-069.

**Original write-up** — Source: run `sand-subagent-d7b4bf65-b23e-1326-7293-379b854950f3`, position 113.

````text
- **QA-028 — Tol Manor honey-hiding first hint misdirects player out of the kitchen (Minor / P3, Puzzle/Signposting):**
  - *Details:* Hint 1 (`"You've got his honey. Put it somewhere he'd never look."`, `d1_1116_hint_honey.png`) implies hiding the honey somewhere else in the manor (e.g., conservatory or upstairs), while the actual valid spots are all inside the kitchen (`"The onion sack, the good plates, or the copper pot."`, `d1_1129_hint2.png`) with no visual affordance/highlight until standing directly next to them.
````

**Later version with changed severity** — Source: run `sand-subagent-d7b4bf65-b23e-1326-7293-379b854950f3`, position 230.

````text
- **QA-028 — First hint on Tol Manor honey-hiding puzzle misdirects the player**
  - **Door/Persona:** Door 1 (`Begin` / Newcomer)
  - **Severity / Priority:** Major / P2
  - **Category:** Puzzle/Signposting
  - **Repro Rate:** Always
  - **Details:** The first `HINT` for hiding the honey in Tol Manor's kitchen misdirects away from the actual valid hiding spot (the big copper pot).
  - **Evidence:** `/home/patrick/.cache/templu-playtest/screens/d1_1145_after_hide_hint.png` (and surrounding kitchen hint screenshots).
````

### QA-029 — Clicking HINT steals keyboard focus from the 3D canvas

**Likely duplicate of existing ticket:** QA-077

- Existing QA-077: Clicking the HINT HUD button steals keyboard focus from the 3D canvas, freezing WASD/Arrow movement until the canvas is clicked again

**Original write-up** — Source: run `sand-subagent-d7b4bf65-b23e-1326-7293-379b854950f3`, position 113.

````text
- **QA-029 — Clicking `HINT` steals keyboard focus from the room iframe, silently blocking WASD movement (Major / P2, Controls/UI):**
  - *Details:* Clicking the top-right `HINT` button (parent UI overlay) leaves keyboard focus outside the 3D room iframe so subsequent `WASD` movement keys do nothing until the player clicks back onto the 3D canvas (`d1_1099_into_stairs.png` → `d1_1100_focused_move.png`).
````

**Later version** — Source: run `sand-subagent-d7b4bf65-b23e-1326-7293-379b854950f3`, position 230.

````text
- **QA-029 — Clicking `HINT` (UI buttons) steals keyboard focus from the 3D canvas**
  - **Door/Persona:** Door 1 (`Begin` / Newcomer)
  - **Severity / Priority:** Major / P2
  - **Category:** Controls/3D / UI
  - **Repro Rate:** Always
  - **Details:** After clicking the `HINT` button, subsequent `WASD` keyboard inputs are ignored by the 3D room until the player clicks back inside the 3D canvas (`640, 400`) to restore focus.
  - **Fix Direction:** Return focus to the 3D canvas/iframe immediately after dismissing or toggling HUD buttons (`HINT`, `MAP`, etc.).
````

### QA-030 — HINT focus loss and wide Rift-drag requirement

**Likely duplicate of existing ticket:** QA-077, QA-083

- Existing QA-077: Clicking the HINT HUD button steals keyboard focus from the 3D canvas, freezing WASD/Arrow movement until the canvas is clicked again
- Existing QA-083: Tol Manor (RUN HOME, w=1): Hold R + drag across 93% of viewport width (x=80..1270) still fails with 'Not far enough — drag across the screen.' and simultaneously spins the 3D camera

**Original write-up** — Source: run `sand-subagent-51a1bb41-bc48-6693-37a1-518780370495`, position 118.

````text
- **QA-030 (Minor-Cosmetic / P3 / Controls-3D):** In Tol Manor World 1, clicking `HINT` while Father's distraction is active continues to require re-clicking the 3D canvas to restore WASD focus (reconfirms QA-029). Additionally, the `R`+drag world-flip threshold rejects a 600px drag (`900 -> 300` on `1280×800`, `d1_1231_flip_w2.png`) with `"Not far enough. Drag it all the way left before you let go."` — demanding near full-viewport drag (`1150 -> 100`, `d1_1232_in_w2.png`), which is awkward on trackpads and small phone screens.
````

### QA-031 — Clicking HINT steals keyboard focus from the 3D canvas

**Likely duplicate of existing ticket:** QA-077  Same recovered issue: QA-029.

- Existing QA-077: Clicking the HINT HUD button steals keyboard focus from the 3D canvas, freezing WASD/Arrow movement until the canvas is clicked again

**Original write-up** — Source: run `sand-subagent-4b6ce8b3-60d2-1106-0503-8dfa02dfdb34`, position 113.

````text
- **QA-031 — Clicking `HINT` steals keyboard focus from the 3D canvas**
  - **Door/Persona:** Door 1 (`Begin` / Newcomer)
  - **Severity:** Major (Usability) | **Priority:** P2 | **Category:** Controls/3D | **Repro Rate:** Always
  - **Steps to Reproduce:** In Tol Manor World 2 (`d1_1267_hint_w2.png`), click the top-right `HINT` button (`1228, 38`), then press `W`/`A`/`S`/`D` to move.
  - **Expected vs Actual:** Expected `WASD` movement to continue immediately after checking a hint. Actual: keyboard input is completely ignored (`d1_1270_up_stairs.png` unchanged from `d1_1269_stairs_foot.png`) until the player manually clicks back inside the 3D viewport (`d1_1271_up_stairs.png`).
  - **Evidence:** `/home/patrick/.cache/templu-playtest/screens/d1_1267_hint_w2.png`, `d1_1269_stairs_foot.png`, `d1_1270_up_stairs.png`, `d1_1271_up_stairs.png`.
  - **Fix Direction:** Call `blur()` on the `HINT` (and `MAP`) HUD buttons on click and return focus to the active room canvas/iframe.
````

### QA-032 — Purple wallpaper clipping through stone wall

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-e033f648-1601-7242-97d1-d3367c0633aa`, position 279.

````text
- **`QA-032` (Visual/Geometry):** Purple wallpaper clipping through the stone wall near the doorway inside Father's lab (evidence: `/home/patrick/.cache/templu-playtest/screens/d1_1489_lab_toward_door.png`).
````

### QA-033A — Wall candle sconces clip through purple banners

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-c676e8b0-8649-43b6-0c7f-5d5301f11187`, position 115.

````text
- **`QA-033` (Minor-Cosmetic / P3 / Audio/Visual — Always):** Inside Father's Laboratory (Tol Manor, upstairs, both World 1 and World 2), two wall candle sconces on the right-hand stone wall clip directly through the bottom tips of the hanging purple paw-emblem banners. Also note a floating/protruding white timber beam block intersecting the top of the stained-glass window frame on that wall.
  - Evidence: `/home/patrick/.cache/templu-playtest/screens/d1_1538_inside_lab_w2.png`, `d1_1539_inside_lab_w1.png`, `d1_1543_lab_w1_parchment_side.png`, `d1_1550_lab_w1_back_view.png`.
````

### QA-033B — Ambiguous bottom-shelf binder interaction

**Likely duplicate of existing ticket:** QA-080 (partial)  Related binder shelf triggers: QA-071.

- Existing QA-080: Tol Manor laboratory spare-table parchment pile and binder shelf fail to show [E] prompts from normal approach angles (tight circular/sub-band triggers + unmarked binder shelf)

**Later version reusing the ID** — Source: run `sand-subagent-c676e8b0-8649-43b6-0c7f-5d5301f11187`, position 233.

````text
2. **New QA Finding (to log as `QA-033`):**
   - **Title:** Father's Lab bottom-shelf binder interaction hitbox/targeting is ambiguous and gives identical generic rejection text ("Laboratory notes. Must be.") even when standing directly in front of Binder #3 (the Rift-gap binder).
   - **Severity / Priority:** Major / P2 (Category: Puzzle/Signposting & Controls/3D; Repro: Always in current attempts).
   - **Evidence:**
     - `d1_1598_lab_w2_binders_actual.png` (World 2 clearly shows Binder #3 missing, #4 leaning left).
     - `d1_1596_lab_w1_pull_binder3.png` and `d1_1601_lab_w1_pull_e_check.png` (pressing `E` while standing directly in front of Binder #3 in World 1 produces `"SORY'N: Laboratory notes. Must be."` with no visual highlight indicating which specific binder was targeted/pulled, and the `[E] Pull out this binder` prompt stays active even from the middle of the aisle in `d1_1602_lab_w1_pan_right.png`).
   - **Suspected cause (blind observation only — no source read):** Either the interaction hitbox/snap pulls an adjacent binder (#2 or #4) instead of #3 when standing near #3, or there is an un-triggered prerequisite / different interaction expected at the gap.
````

### QA-034 — Objective text does not update after taking Sol's pages

**Likely duplicate of existing ticket:** No clear duplicate found.  Related stale Map text: QA-074.

**Original write-up** — Source: run `sand-subagent-81c13fc7-3ddb-0c44-b331-f380997f7034`, position 113.

````text
- **`QA-034` (Major / P2 — UI/Objective Tracking):** After pulling Sol's pages in Father's lab, the HUD objective text did not visibly update on screen; player had to open `HINT` to learn the next step (*"You promised to teach the twins magic. Find them in the parlor downstairs."*).
````

**Later version** — Source: run `sand-subagent-81c13fc7-3ddb-0c44-b331-f380997f7034`, position 231.

````text
- **`QA-034` (Major / UI — Stale Objective Text):** After retrieving Sol's pages, the Map/objective text never updates and remains stuck on `"Somebody cut Sol’s pages out and left blank ones, on paper only your father uses. So the real ones are at Tol Manor. Down the hill, and in by the servants’ door."` through the entire kitchen/Father sequence (`d1_1730`).
````

### QA-035 — Exterior wing of Tol Manor floats in midair

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-81c13fc7-3ddb-0c44-b331-f380997f7034`, position 113.

````text
- **`QA-035` (Minor-Cosmetic / P3 — Audio/Visual / 3D Geometry):** Looking out the upstairs bedroom alcove window (`d1_1641_hallway_from_bedroom.png`), the adjacent exterior wing of Tol Manor visibly floats in midair above the grass with no ground-floor wall or foundation beneath it. (Also noted tight camera occlusion inside the upstairs walk-in closet, `d1_1656_closet_orient.png`.)
````

**Later version with changed severity** — Source: run `sand-subagent-81c13fc7-3ddb-0c44-b331-f380997f7034`, position 231.

````text
- **`QA-035` (Major / Audio-Visual — Floating Geometry):** Exterior wing of Tol Manor appears suspended mid-air when viewed from the upstairs window.
````

### QA-036 — Father confrontation cutscene occurs off-screen

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-81c13fc7-3ddb-0c44-b331-f380997f7034`, position 231.

````text
- **`QA-036` (Major / Audio-Visual — Cutscene Framing):** During the Father confrontation cutscene in the kitchen (`d1_1720_kitchen_leaving.png`, `d1_1723_kitchen_post_cat_hint.png`–`d1_1725_father_voiceover_2.png`), the camera does not lock or frame on Father and Sory'n. Father appears briefly at the far-left edge (`d1_1720`) and delivers his entire pivotal monologue completely off-screen while the camera stares at an empty kitchen wall.
````

### QA-037 — Rejected Rift drag shows misleading error

**Likely duplicate of existing ticket:** QA-083

- Existing QA-083: Tol Manor (RUN HOME, w=1): Hold R + drag across 93% of viewport width (x=80..1270) still fails with 'Not far enough — drag across the screen.' and simultaneously spins the 3D camera

**Original write-up** — Source: run `sand-subagent-a8a8c6a9-3135-897e-b33a-14c04d5b2ac9`, position 114.

````text
   - **QA-037 (Major / P2 — Controls/3D, Rift drag rejected inside Tol Manor kitchen):** Inside the Tol Manor kitchen (both on the floor beside the end stool and on top of the table), 6 left-to-right `R`+drag attempts spanning up to 97% of the `1280×800` viewport (`20->1260`, `60->1260` at 120 steps, `80->1220`, `120->1278`, `640->1260`, `640->1350`) all failed with *"Not far enough. Drag it all the way right before you let go."* and rotated the camera on most attempts (`d1_1871`–`d1_1875`, `rift_test_off_table`). By contrast, the exact same `80->1220` (`steps: 25`) drag succeeded immediately outdoors in **The street**. (Needs verification on the fresh retry whether Tol Manor requires a **peek** / partial crack at the end stool rather than a full turn, or if Tol Manor's Rift drag threshold/camera capture is bugged.)
````

**Later version** — Source: run `sand-subagent-a8a8c6a9-3135-897e-b33a-14c04d5b2ac9`, position 233.

````text
- **QA-037 (Major / P2 — Puzzle/Signposting & Controls):** Misleading `"Not far enough. Drag it all the way right before you let go."` message when an obstructed Rift flip triggers `slam()` in Tol Manor (`B.land.no` sets `B.mode = "back"`, firing the short-drag tutorial toast instead of reporting the obstruction). Confirmed via live attempts before inspecting `tol-manor/js/main.js`.
````

### QA-038 — Player walks onto Tol Manor kitchen table

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-a8a8c6a9-3135-897e-b33a-14c04d5b2ac9`, position 233.

````text
- **QA-038 (Major / P2 — Controls/3D Collision):** Sory'n repeatedly walks/clips straight onto the top of the Tol Manor kitchen table (`d1_1928_near_kolso.png`, `d1_1940_white_sack_check.png`, `d1_1941_sack_closer.png`), where the table obstruction then causes Rift flips to fail silently with the misleading QA-037 toast.
````

### QA-039 — Rift orb renders as solid pitch-black disc

**Likely duplicate of existing ticket:** QA-085

- Existing QA-085: Tol Manor (RUN HOME, w=1): Rift portal opened on the kitchen stool renders 100% solid flat #090200 black inside the crack instead of the alternate-world view

**Original write-up** — Source: run `sand-subagent-a8a8c6a9-3135-897e-b33a-14c04d5b2ac9`, position 233.

````text
- **QA-039 (Major / P2 — Audio/Visual / Rendering):** In the Tol Manor Rift peek and finale choice (`d1_1925_current_live.png`, `d1_1926_peek_drag_right.png`, `d1_1930_tap_r_for_leba.png`, `d1_1931_leba_cutscene_1.png`), the Rift orb renders as a solid pitch-black disc (only the blue/orange rim swaps when dragging; the interior never reveals the other side, though the ghost cat renders outside/beside it in `d1_1930`). *(Needs RTX 4060 Ti re-check in Phase 1B to confirm whether this is a shader/render bug or llvmpipe-specific.)*
````

### QA-040 — Loose-pike hint does not say which building's third floor

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-b7170cff-d313-845a-3dab-b89713ab9fb8`, position 227.

````text
- **QA-040 (Major / P2 — Puzzle/Signposting):** Hint `"On the third floor, hold at the loose pike, and let go as it sinks"` is ambiguous about *which* building's third floor — The Archives has a 3-floor winding stair (`the hisstories` / `The Archives` / `The Guild Rolls`) where the hint also fires verbatim (`d1_2087_guild_rolls_hint.png`), sending players searching the wrong 3rd floor before discovering the stairs behind The Great Hall dais.
````

### QA-041 — Syrass interaction prompt overrides loose-pike prompt

**Likely duplicate of existing ticket:** No clear duplicate found.

**Original write-up** — Source: run `sand-subagent-b7170cff-d313-845a-3dab-b89713ab9fb8`, position 227.

````text
- **QA-041 (Major / P2 — Interaction/Hitbox Priority):** Standing directly in front of the gold-banded loose pike on the pike rack still displays `[E] Syrass` (the nearby NPC to the left) instead of a pike interaction prompt (`d1_2106_pike_exact_prompt.png`, `d1_2107_pike_gold_band_prompt.png`). Needs verification on next step whether holding `e` triggers the pike despite the `[E] Syrass` label, or whether talking to Syrass / moving right is required first.
````

**Later status** — Source: run `sand-subagent-b7170cff-d313-845a-3dab-b89713ab9fb8`, position 356.

````text
- QA-041 (whether `[E] Syrass` overrides the pike) was not rechecked this turn. The run was already inside the stacks.
````

## IDs not found

None. All IDs from QA-008 through QA-041 were found. QA-040 and QA-041 were found in an additional later Door 1 run, `sand-subagent-b7170cff-d313-845a-3dab-b89713ab9fb8`, position 227.

## Transcripts searched

- `sand-subagent-084f7059-294a-cc19-617d-999327fd5009`
- `sand-subagent-ee2ba274-0058-ec79-86b2-bc2cd039b561`
- `sand-subagent-b7170cff-d313-845a-3dab-b89713ab9fb8`
- `sand-subagent-d89656a9-1382-fa70-3540-39219ff22b9d`
- `sand-subagent-83f19116-4bc0-c3ee-61aa-80f9ffedb53b`
- `sand-subagent-ec5c5c7f-03cc-169c-92ae-f841b61b517b`
- `sand-subagent-7a7c471d-7a96-52ff-886f-7dba83cd6410`
- `sand-subagent-fd81c874-9fa9-09eb-e17c-3ed2a6110063`
- `sand-subagent-a787f860-3bef-ac33-dcde-1764d164c927`
- `sand-subagent-0bece76a-b24d-0cf3-2171-754e3eda9b3d`
- `sand-subagent-300a94ab-c361-7ffc-1c8a-c860a89d7c46`
- `sand-subagent-cb39127d-7053-3b75-6c5f-80c0166f6f33`
- `sand-subagent-3ac9c674-7224-8889-756b-3e038bbb586a`
- `sand-subagent-d7b4bf65-b23e-1326-7293-379b854950f3`
- `sand-subagent-51a1bb41-bc48-6693-37a1-518780370495`
- `sand-subagent-4b6ce8b3-60d2-1106-0503-8dfa02dfdb34`
- `sand-subagent-1bf5cd50-463f-3f46-c1ba-52dd0b202a28`
- `sand-subagent-e033f648-1601-7242-97d1-d3367c0633aa`
- `sand-subagent-c676e8b0-8649-43b6-0c7f-5d5301f11187`
- `sand-subagent-81c13fc7-3ddb-0c44-b331-f380997f7034`
- `sand-subagent-2b56b256-724f-1c9a-76a5-f54478caaf4f`
- `sand-subagent-a8a8c6a9-3135-897e-b33a-14c04d5b2ac9`
- `sand-subagent-8f851509-8407-9857-0dec-28e0b090945e`
