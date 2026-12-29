# Early Conflicting QA-001 – QA-007 Reports (Door 1, Dec 27, 2026)

**What this is:** The committed tickets QA-001..QA-007 come from the Room 1 report (`playtests/templu-2026-12-26.md`, run `sand-subagent-d89656a9-1382-fa70-3540-39219ff22b9d`). During the Door 1 GPU run on Dec 27, two later helper runs **reused the same numbers for different bugs**. Those versions were never committed and were not covered by Patrick's fix `e91fcfb` unless a later ticket repeats them.

**Verified vs. claim:** The text below is copied verbatim from the cited run logs (verified that these words were reported). The bugs themselves are the player's claims at the time; none has been re-tested on the current build. Screenshots named are in `screens/` of this archive when recoverable.

## Version B — run `sand-subagent-83f19116-4bc0-c3ee-61aa-80f9ffedb53b`, position 321
1. **QA-001 (Blocker / Progression-Softlock):** Keyboard movement (`KeyW`/`KeyS`/`KeyA`/`KeyD`/`ArrowLeft`) completely stops responding in the exterior garden scene (`The street` on Map, `d1_402_resume_state.png`–`d1_414_click_cat.png`) even though WebGL rendering and mouse-drag camera rotation remain active. Fast-traveling back to Tol Manor via Map (`d1_415_after_map_manor.png`–`d1_418_street_walk_W.png`) leaves Sory'n unable to move with `KeyW` and causes the top-right `Hint` button to vanish (`d1_417_go_out_fresh.png`, `d1_418_street_walk_W.png`). Needs quick root-cause check (code bug vs. input-focus/state lock) on next run.
2. **QA-002 (Major / Console-Network):** Two `404` resource load errors logged in `console.error` on initial load and persisting in `recent_errors` (`Failed to load resource: the server responded with a status of 404 ()`).
3. **QA-003 (Major / Controls & Collision):** Tank-style controls (`KeyA`/`KeyD` rotate rather than strafe) combined with tight furniture collision caused repeated snagging/wedging in Tol Manor (bedroom bedpost/window bench, study doorway/bookcase, closet loop).
4. **QA-004 (Major / Puzzle-Signposting):** Very tight interaction proximity radius (e.g., Leba in tavern; twisted tree bark `[E]` prompt in Forest Primeval) makes valid interactables easy to miss without pixel-hunting.
5. **QA-005 (Minor / UI-Hint):** Hint box in Tol Manor's morning state displayed a truncated string (`"Tol Manor / You were home before light... There's a"`); clicking the `Hint` button also leaves keyboard focus ring on the button (`d1_409_test_D_W.png`), which can interfere with keyboard input until the canvas is clicked.
6. **QA-006 (Minor / Visual):** Visual clipping observed in the tavern fireplace scene.

## Version C — run `sand-subagent-ee2ba274-0058-ec79-86b2-bc2cd039b561` ("GPU 60 FPS blind playtest of Templu on Beastmaster"), position 238
- **QA-001 (Critical / P1 — Performance / Leak):** FPS drops from ~60 to **4.86–6.0 FPS** on RTX 3090 during continuous multi-room play into `"The street"`; fresh load into `"The street"` runs at **60.47 FPS**.
- **QA-002 (Minor–Major / P2 — Console/Network):** `404` resource errors logged in `/home/patrick/.cache/templu-playtest/console.log` (patched daemon will capture exact URLs on next fresh load).
- **QA-003 (Major / P2 — Controls/UX):** Tank-style controls (`A`/`D` turn ~90° per 1.4s; no strafe) + focus trapping after clicking HUD buttons cause apparent movement freezes.
- **QA-004 (Major / P2 — Interaction):** Ginger cat `[E]` prompt in the garden failed to trigger dialogue.
- **QA-005 (Minor / P3 — UI):** `HINT` button overlaps the in-world `"SABLE STREET"` sign during the rift crack view (`d1_524_press_r.png`).
- **QA-006 (Major / P2 — Signposting):** `"The street"` lacks visual leading toward the corner; `"It isn't yours"` hint is ambiguous until after talking to the carriage driver.
- **QA-007 (Critical / P1 — Save/Resume):** `"Go on"` from `"The street"` resets Sory'n's position back to Tol Manor doorstep (`d1_487_go_on.png`, `d1_488_loaded.png`).

## Single QA-007 note — run `sand-subagent-ec5c5c7f-03cc-169c-92ae-f841b61b517b`, position 227
- Found **QA-007 (Save/Resume position reset):** Resuming from `"The street"` placed Sory'n back at the **Tol Manor doorstep** (`d1_487_go_on.png`, `d1_488_loaded.png`) instead of the saved spot in the street.

## Likely repeats of later committed tickets (judgment, not verified)
- B-001 / C-003 / C-005-style HINT focus loss → later QA-077 (fixed in e91fcfb).
- C-001 cross-room FPS leak → recovered QA-025 and committed QA-057.
- C-007 / ec5c5c7f QA-007 Save/Resume position reset from "The street" → no committed ticket found; treat as open.
- All others: no matching committed ticket found; treat as open and unverified.
