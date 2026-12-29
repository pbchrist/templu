# Templu — Consolidated QA Queue & Evidence Index (Phase 1A)

Preserves automated `QA-*` and human `HQA-*` ticket IDs independently without overwriting or renumbering.
Separates verified technical facts, simulated judgments, and human observations.

## Automated QA Queue (`QA-*`)

| ID | Class | Severity | Confidence | Room / World | Repro Count | Human Validation | Status | Related | Title |
|---|---|---|---|---|---:|---|---|---|---|
| QA-001 | `confirmed_technical_defect` | Major | high | bookshop (W1) | 1 | pending | open | — | Backroom collision snags around Uncle P'taxx's stool, main table, and far-table aisle |
| QA-002 | `probable_usability_issue` | Major | medium | market-street (W1) | 1 | pending | open | — | Apple crates hiding prompt fails directly behind the front crate |
| QA-003 | `confirmed_technical_defect` | Minor-Cosmetic | high | market-street (W1) | 2 | not_required | open | — | Holding Space in free-walk outside the bookshop floats Sory'n to windowsill height |
| QA-004 | `confirmed_technical_defect` | Minor-Cosmetic | high | proving-ground (W1) | 2 | not_required | open | — | Missing space in 'Spaceto go on.' HUD prompt text |
| QA-005 | `confirmed_technical_defect` | Minor-Cosmetic | high | market-street (W1) | 2 | not_required | open | — | Tiny white untextured strip/gap under Market Street brick wall |
| QA-006 | `confirmed_technical_defect` | Minor-Cosmetic | high | market-street (W1) | 1 | not_required | open | — | Sackcloth cat's tail clips through back of robe |
| QA-007 | `confirmed_technical_defect` | Minor-Cosmetic | high | global | 1 | not_required | open | — | favicon.ico returns HTTP 404 twice on load |
| QA-052 | `confirmed_technical_defect` | Blocker | high | archives | 2 | pending | open | — | Hard Softlock: Global Rift-Turn Cap + TRY THIS PLACE AGAIN Trap Makes Archives Unfinishable |
| QA-042 | `probable_usability_issue` | Critical | high | archives (W2) | 1 | pending | open | — | Archives Progression Wall: Unreadable West Shelf Bays, Tight Interact Radius, and Misleading Map Objective |
| QA-049 | `probable_usability_issue` | Critical | high | b4 | 1 | pending | open | — | Furbidden Stacks (b4) Blind Stealth Wall: Three Completely Unsignposted Core Mechanics |
| QA-045 | `probable_usability_issue` | Major | high | b4 (W1) | 1 | pending | open | — | K'aelen Detects Player Through Gold Cage Bars at Long Range With Zero Warning Telegraph |
| QA-048 | `probable_usability_issue` | Major | high | b4 | 1 | pending | open | — | No Directional Footsteps, Patrol Telegraph, or Corner Buffer Inside High Bookcase Aisles (b4) |
| QA-050 | `probable_usability_issue` | Major | high | global | 1 | pending | open | — | Hidden Global Rift-Turn Cap Has Zero HUD Counter or Approaching-Limit Warning |
| QA-043 | `player_experience_concern` | Minor-Cosmetic | high | archives | 1 | pending | open | — | Rift Void Covers ~85% of Screen at size: 21 |
| QA-044 | `confirmed_technical_defect` | Minor-Cosmetic | high | b4 | 1 | pending | open | — | Center Bookcase Gap in b4 Looks Walkable But Has Solid Invisible Collision |
| QA-046 | `probable_usability_issue` | Minor-Cosmetic | high | b4 | 1 | pending | open | — | Prominent White Open-Book Pedestal Outside b4 Gold Cage Has No [E] Prompt (Decoy Lure) |
| QA-047 | `confirmed_technical_defect` | Minor-Cosmetic | high | b4 | 1 | pending | open | — | Protruding Perimeter Wall Pilasters Snag Cat Avatar During Stealth Movement (b4) |
| QA-051 | `probable_usability_issue` | Minor-Cosmetic | high | b4 (W2) | 1 | pending | open | — | In World 2 After Completing b4 Drawer & Box, Exit Stairs Have No Prompt and HINT Is Stale |
| QA-053 | `confirmed_technical_defect` | Minor-Cosmetic | high | proving-ground (W1) | 1 | not_required | open | — | [E] Take your place prompt overlaps subtitle text in Proving Ground / cellar |
| QA-054 | `confirmed_technical_defect` | Minor-Cosmetic | high | alley (W1) | 1 | not_required | open | — | Thin white vertical wall geometry seam visible in Alley |
| QA-055 | `confirmed_technical_defect` | Minor-Cosmetic | high | manor (W1) | 1 | not_required | open | — | Sory'n's bedroom desk front-left clipping block and purple curtain vertical striping |
| QA-056 | `probable_usability_issue` | Minor | high | manor (W1) | 1 | not_required | open | — | Tol Manor grand staircase wooden banister occludes camera view of Sory'n |
| QA-057 | `confirmed_technical_defect` | Critical | high | street (W1) | 1 | not_required | open | — | WebGL context leak causes 60->4.8 FPS collapse and unrecovered permanent black screen in street |
| QA-058 | `confirmed_technical_defect` | Major | high | street (W1) | 1 | not_required | open | — | Save/Resume (MAP -> STOP HERE -> GO ON) loses mid-street position and re-shows 'Keep low. Get to Hort.' |
| QA-059 | `confirmed_technical_defect` | Minor-Cosmetic | high | hall (W1) | 1 | not_required | open | — | Top-center white instruction banner lacks dark scrim over bright gold mural in Templu Grand Hall |
| QA-060 | `probable_usability_issue` | Major | high | hall (W2) (W0) | 1 | not_required | open | — | Grand Hall hammer-crack water-pouring puzzle gives zero progress or timing feedback |
| QA-061 | `confirmed_technical_defect` | Minor-Cosmetic | high | hall (W2) (W0) | 1 | not_required | open | — | Empty ladle banner says 'Empty. The basin is across the hall.' while [E] Fill the ladle instantly refills in-place |
| QA-062 | `probable_usability_issue` | Minor-Cosmetic | high | hall (W2) (W0) | 1 | not_required | open | — | Dim low-contrast MAP button blends into bright purple/gold Grand Hall stonework |
| QA-063 | `confirmed_technical_defect` | Major | high | hall (W2) (W2) | 1 | not_required | open | — | World 2 Grand Hall Archives door shows World 1 'First-years wait to be sent for.' with no Usher present and mismatched HINT |
| QA-064 | `probable_usability_issue` | Major | high | hall (W1) (W1) | 1 | not_required | open | — | Post-hammer Grand Hall progression lacks visual signposting for the 'masons' way' while both exits refuse entry |
| QA-065 | `confirmed_technical_defect` | Critical | high | hall (W2) (W0) | 1 | not_required | open | — | Pressing E on Grand Hall '[E] Up the stairs' after rift-turning from World 1 while carrying the candle causes total permanent input freeze |
| QA-066 | `confirmed_technical_defect` | Major | high | archives/creek (W2) (W0) | 1 | not_required | open | — | Turning world from W1 (w=1) to W0 (w=0) inside The creek fails to spawn Doye until leaving and re-entering via Map |
| QA-067 | `confirmed_technical_defect` | Minor-Cosmetic | high | archives/creek (W2) (W0) | 1 | not_required | open | — | Camera clips into dense tree canopy and FPS drops from ~63 to 22-31 FPS near creek bank foliage |
| QA-068 | `confirmed_technical_defect` | Minor-Cosmetic | high | archives/stair (W1) (W1) | 1 | not_required | open | — | Casebook overlay pagination ('2 of 2') overlaps live NPC dialogue subtitle in The Archives |
| QA-069 | `probable_usability_issue` | Major | high | manor/servants (W0) (W0) | 1 | pending | open | — | Tol Manor upstairs twins ('[E] Tell them the plan') give no pre-honey signposting toward kitchen honey; hiding honey silently unlocks choice [3] 'Y'saris has a stomachache' |
| QA-070 | `confirmed_technical_defect` | Minor-Cosmetic | high | manor/servants (W0) (W0) | 1 | pending | open | — | Tol Manor servants' staircase mid-landing displays large dark elliptical shadow/projection artifact across plaster wall and stair opening |
| QA-071 | `confirmed_technical_defect` | Minor-Cosmetic | high | manor/servants (W0, Father's Lab) (W0) | 1 | pending | open | — | Father's W2 lab paper-pile interact prompt does not trigger from the front edge of the spare table |
| QA-072 | `confirmed_technical_defect` | Minor-Cosmetic | high | manor/servants (W0, Father's Lab) (W0) | 1 | pending | open | — | Margin-note overlay text in Father's W2 lab lacks contrast scrim over bright parchment pile |
| QA-073 | `probable_usability_issue` | Major | high | manor/servants (W0, Upstairs Hallway) (W0) | 1 | pending | open | — | No in-world cue after keeping promise to the twins in Tol Manor; eating before leaving is only revealed via HINT |
| QA-074 | `confirmed_technical_defect` | Critical | high | manor/servants (W0, Kitchen -> Map -> Street -> Manor) (W0) | 1 | pending | open | — | Tol Manor ('paper') does not persist tuna/salt completion and resets manor progress to 'The twins are waiting for your word.' on leaving and re-entering; Map text stays stale |
| QA-075 | `probable_usability_issue` | Major | high | manor/servants (W0, Kitchen) (W0) | 1 | pending | open | — | No in-world cue to take salt from the Tol Manor kitchen dresser after eating tuna, and '[E] Take the salt' triggers while facing the sink counter away from the dresser |
| QA-076 | `probable_usability_issue` | Major | high | manor/servants (W0, Upstairs Hallway) (W0) | 1 | pending | open | — | Tol Manor upstairs wing lacks study/lab signposting and has an unpassable ajar doorway with no feedback |

| QA-077 | `confirmed_technical_defect` | Major | high | manor/servants (W0, Ground-Floor Parlor) (W0) | 1 | pending | open | — | Clicking the HINT HUD button steals keyboard focus from the 3D canvas, freezing WASD/Arrow movement until the canvas is clicked again |
| QA-078 | `confirmed_technical_defect` | Minor-Cosmetic | high | manor/servants (W0, Upstairs) (W0) | 1 | not_required | open | — | Tol Manor HINT overlay text has low contrast against light floral wallpaper |
| QA-079 | `probable_usability_issue` | Critical | high | manor/servants (W0, Upstairs) (W0) | 1 | pending | open | QA-076 | Tol Manor laboratory door is indistinguishable from decorative rooms, stalling an experienced puzzle player for 45+ minutes across 5 blind legs |
| QA-080 | `probable_usability_issue` | Critical | high | manor/servants (W0, Father's Laboratory) | 1 | pending | open | — | Tol Manor laboratory spare-table parchment pile and binder shelf fail to show [E] prompts from normal approach angles (tight circular/sub-band triggers + unmarked binder shelf) |

## Human QA Queue (`HQA-*`)

_No imported human QA tickets yet (`playtests/human-qa/tickets.json` not present or empty). Run `python3 tools/import_human_qa.py <export.json>` after Phase 1B live verification._

## Cross-Links (`QA-*` ↔ `HQA-*`)

_No cross-links yet._
| QA-081 | Major | P2 | Puzzle/Signposting | open | pending | Tol Manor kitchen tuna cans and salt sack lack visual affordance/glint, omit pickup prompt/toast on salt, and leave all 4 tuna cans rendered after taking 2 |
| QA-082 | Major | P2 | Puzzle/Signposting | open | pending | Tol Manor dusk Rift transition lacks on-screen keybind/drag affordance (requires holding R + mouse drag; Space gives zero feedback in kitchen/dining room) |
| QA-083 | Critical | P1 | Controls/3D | open | pending | Tol Manor (RUN HOME, w=1): Hold R + drag across 93% of viewport width (x=80..1270) still fails with 'Not far enough — drag across the screen.' and simultaneously spins the 3D camera |
| QA-084 | Major | P2 | Controls/3D | open | pending | Tol Manor upstairs master bedroom walk-in closet causes severe 90-100% third-person camera occlusion by hanging robes and tight doorway snagging |
| QA-085 | Critical | P1 | Audio/Visual | open | pending | Tol Manor (RUN HOME, w=1): Rift portal opened on the kitchen stool renders 100% solid flat #090200 black inside the crack instead of the alternate-world view |
| QA-086 | Blocker | P1 | Progression/Softlock | open | pending | Tol Manor (RUN HOME, w=1): Progression blocked — Mother's '[E] Where's Hort?' prompt repeats Sory'n's line with no reply or state change, and stool Rift fails to solve RUN HOME |
| QA-087 | Blocker | P1 | Progression/Softlock | open | pending | Archives (THE FURBIDDEN STACKS, w=1): Global 24-turn limit causes permanent softlock/death loop — 'TRY THIS PLACE AGAIN' restores turns=23 (0 safe turns remaining) |
| QA-088 | Major | P2 | UI/Mobile | open | pending | Mobile (360×800 Android Chrome): Root 1.25× large-text scaling (html font-size: 125%) is ignored across Title Screen, 4-Door Picker, Map overlay, and Room 1 HUD |
| QA-089 | Minor-Cosmetic | P3 | UI/Mobile | open | pending | Mobile (360×800 Android Chrome): Top-left MAP HUD button is undersized (51×33px, 11.88px text) and low-contrast on sunlit rock, and #act interact button (41px height) is below 44px touch-target minimum |
| QA-090 | Minor-Cosmetic | P3 | Controls/3D | open | pending | Mobile (360×800 Android Chrome): Invisible left-thumb walk zone shows no virtual joystick/thumb visual feedback on touch-hold, and fine-pointer touch devices fall back to unplayable WASD/SPACE prompts |
| QA-091 | Major | P2 | Puzzle/Signposting | open | pending | Rock (The Twisted Tree, w=1): Laying a paw on the bark locks camera and WASD with zero on-screen [E] prompt while silently requiring 4x E presses to complete the ritual |
| QA-092 | `verified_functional_bug` | Major | high | manor (W1) | 2 | pending | open | — | Tol Manor (Bedroom, w=1): Inward-swinging bedroom door creates a physical softlock corner pocket behind the door leaf (collider wedged between nightstand & door, head clips door, Map fast-travel blocked) |
| QA-093 | `verified_functional_bug` | Blocker | high | manor (W1) | 1 | pending | open | — | Tol Manor (Basement Stairwell, w=1): Wall/stair collider seam allows Sory'n to clip out-of-bounds into exterior void and permanently softlock (Map disabled, cannot re-enter) |
| QA-094 | `verified_functional_bug` | Blocker | high | hall (W1) | 4 | pending | open | — | Grand Hall (The Cracked Hammer, w=1): Clicking GO ON to resume a mid-room Hall save crashes the Chrome renderer tab (Target crashed) — permanent save-state brick |
| QA-095 | `verified_functional_bug` | Blocker | high | before (W1) | 3 | pending | open | QA-094, QA-057 | Fresh Door 3 (Both): clicking BOTH on the title screen with clean storage loads the opening room 'before' to a black screen (only MAP visible), then the Chrome tab crashes |
| QA-096 | `probable_usability_issue` | Major (was Critical, blind) | high | hall (W0) | 3 | pending | open | — | Grand Hall (Door 3, w=0): '[E] Take the hammer' prompt does nothing; E repeats Leba's gravity line; hint 'You've seen it done, over there' doesn't lead anywhere a blind player can find |

- **QA-094 retest:** Retested on e91fcfb 2026-12-28 6:10 PM CT: STILL OPEN 3/3. Trace: ERR_INSUFFICIENT_RESOURCES on rooms/cracked-hammer/assets/tex/*.webp at ~+1.1s -> THREE.WebGLRenderer Context Lost/Restored -> Shader Error 1282 / useProgram invalid flood -> Page Target crashed ~+5s. White flash is gone. Evidence: `playtests/evidence/qa094_e91fcfb_retest_s2.png`. Runs: run-1798502758-8557a1dc, qa094_e91fcfb_try2-1798502940-84acc0dd, qa094_e91fcfb_try3-1798502952-db682c55.
- **QA-057 cross-ref:** Retested on e91fcfb 2026-12-28 6:10 PM CT: STILL OPEN 3/3 (see QA-094 retest above; WebGL Context Lost/Restored on hall resume).

- **Retest on 919d88d, 2026-12-28 ~8:00 PM CT (RTX 4060 Ti):** QA-094 FIXED (1/1, hall GO ON resume rendered, alive 30 s, 0 errors, ~61–65 FPS; run qa094_919d88d-1798509634-adac6293). QA-095 FIXED (1/1, fresh BOTH start rendered 'before', alive 30+ s, 0 errors, ~64 FPS; run qa095_919d88d_fresh-1798509833-83e3242b). QA-057 no regression seen (1 iframe, ~61–65 FPS), street scenario not replayed. QA-091/092/093/065 NOT REACHED. Statuses left open pending full Door 3 replay.
- **QA-083 retest:** Retest 919d88d, Door 3 Archives, Dec 28 ~10:45 PM CT: the left-turn Rift drag was repeatedly rejected with 'Not far enough. Drag it all the way left before you let go.' even on full-width drags, before one attempt succeeded (turns 5→6). Partially reproduces; STILL OPEN.


- **QA-096 (filed 2026-12-28 ~8:50 PM CT, build 919d88d):** Filed blind on 2026-12-28 ~8:50 PM CT, before any inspection of the game code. Evidence: `playtests/evidence/qa096_l19_tell.png`, `playtests/evidence/qa096_l19_holdE.png`, `playtests/evidence/qa096_l19_keys.png`, `playtests/evidence/qa096_l19_hint.png`, `playtests/evidence/qa096_l19_map.png`, `playtests/evidence/qa096_step_0511.png`, `playtests/evidence/qa096_step_0513.png`.
- **QA-096 post-blind code check (code-informed, 2026-12-28 ~8:55 PM CT):** design/signposting flaw, not a code bug. The hammer is mended, not taken: ladle from the pool, `[E] Stand over the crack`, hold E to pour while Leba's weight opens the crack (`rooms/cracked-hammer/js/main.js:537`). `[E] Take the hammer` near Leba only plays her refusal. Severity Critical -> Major, P1.
- **QA-096 Follow-up 9:08 PM CT: hammer mended by ladle pour during Leba's weight; ladle prompt worked once held; no separate bug.**

- **QA-097 (filed 2026-12-28 ~11:40 PM CT, build 919d88d, Blocker, P1):** Door 3 vault and Archives: 3D view goes black/white mid-play in the vault and never recovers; GO ON resume into the vault or Archives renders black/white with Shader Error 1282 (tab stays alive). Evidence: `playtests/evidence/qa097_vault_last_good.jpg`, `playtests/evidence/qa097_vault_black.png`, `playtests/evidence/qa097_vault_white.png`, `playtests/evidence/qa097_vault_resume_white.png`. Caveat: Beastmaster swap nearly full during failures; machine pressure not fully ruled out.
