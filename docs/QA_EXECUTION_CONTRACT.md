# Templu QA execution contract

**Status:** authoritative operating contract derived from `docs/OWNER_DIRECTIVE_2026-12-29.md`.  
**Machine-readable twin:** `tools/qa_harness/contract.json` (loaded at daemon and watchdog startup).  
**Issued:** 2026-12-29.  
**Owner directive:** Patrick, Dec 29 2026 1:38 AM CT. The directive is supreme. This contract does not reinterpret, simplify, omit, or substitute any requirement.

If a requirement is genuinely impossible on a given host, it is recorded as an unresolved limitation with evidence. It is not silently dropped.

## 1. Roles

| Role | Responsibility | May read game source? | May drive the player? |
|---|---|---|---|
| Director (GrokBot) | Architecture, acceptance, independent inspection, persistent state. Self-reported success is not verified success. | Yes, for inspection | No |
| Engineering (Cursor) | Implement, maintain, execute infrastructure. Commit tested work. Operate inside this contract. | Yes | Only through approved harness tools during engineering tests |
| Runtime Player | See rendered pixels and on-screen text/prompts. Issue human-equivalent inputs. Navigate by autonomous visual motor control. Explore, read, solve, recover. | **No** | Yes, player token only |
| Runtime Observer | Monitor gameplay, correlate authorized telemetry, capture evidence, publish findings. Never brief the Player with privileged data or solutions. | Yes, for diagnosis | No |

Engineering access to source does not leak to the Runtime Player. Isolation is technical: distinct ports, tokens, directories, allowlists, and adversarial tests.

## 2. Capability matrix

**Player surface** (`127.0.0.1:19881`, player bearer token):

- Allowed: `health`, `screenshot`, `input` (human-equivalent actions), `motor`.
- Denied: telemetry, storage, DOM, eval, FPS, console, goto, new_session, shutdown, observer routes, QA queue, prior findings, source files, hidden coordinates.

**Observer surface** (`127.0.0.1:19882`, observer bearer token):

- Allowed: `health`, `new_session`, `goto`, `telemetry`, `trace_log`, `compliance`, `suspend`, `shutdown`.
- Denied: gameplay input, motor, player token.

**Watchdog:** separate process. Reads observer `trace.jsonl` and `compliance.jsonl`. Loads `contract.json` at startup. Suspends through the observer surface. Writes a remediation ticket. Continues if any agent conversation resets.

**Runtime Player process:** holds only `TEMPLU_PLAYER_TOKEN`. Refuses to start if `TEMPLU_OBSERVER_TOKEN` is present. Talks only to the player surface. Spatial memory is built from screenshots, motor results, and on-screen prompts.

## 3. Controls (calibrated)

Tol Manor and Sable Street bind **both WASD and arrow keys** to the same movement wish. Therefore ordinary desktop locomotion keys are:

`w a s d` and `ArrowUp ArrowDown ArrowLeft ArrowRight`.

- `E` interact, including holds.
- `R` look / rift; `R`+drag is a camera or puzzle gesture.
- `H` hint, `Space` jump or dialogue hurry, `Escape` cancel look/turn, digits `1–9` dialogue choices.
- Puzzle drags, clicks, menus, and number keys remain individual inputs.

Locomotion keys are accepted for continuous movement only through `/player/motor`. Short single presses are rate-limited. A repeated screenshot → short locomotion pattern is rejected and logged.

## 4. Thresholds (immutable at runtime)

Loaded from `contract.json`. Changing them requires a reviewed commit. CI pins the file checksum and asserts numeric floors/ceilings so a loosened threshold fails even if someone updates the pin.

| Gate | Value |
|---|---|
| Motor share of ordinary locomotion | **≥ 95%** |
| p95 visual feedback interval | **≤ 250 ms** |
| Stagnation suspend | **10 minutes** with no scene change, new on-screen prompt/text, or visual recognition of a **new** place. A changed screenshot hash is not progress. |
| Ordinary locomotion mean hold | **≥ 2200 ms** after 20 motor samples |
| Locomotion time vs wall time | **≥ 0.25** after 20 motor samples and 60 s |
| Median think between consecutive locomotion calls | **≤ 2000 ms** |
| Stall-stop rate | **≤ 0.12** |
| Replay of the Door 3 trace | watchdog **must suspend within 10 simulated minutes** |
| Tracker consecutive-frame IoU | **≥ 0.5** on **≥ 80%** of labelled consecutive real-frame updates |
| Landmark+steer share of ordinary motors | **≥ 0.70** after 20 ordinary motor samples |
| Landmark-free turns/short probes | **≤ 8** per session |
| Motor duration | 250–12000 ms, with stall / scene / prompt / arrival / capture-slow stops |
| Ordinary continuous hold | ≥ 2500 ms unless calibrating or recovering |
| Short motor | ≤ 1800 ms; screenshot→short pattern rejected after 3 hits / 20 s |
| Single-press locomotion | ≤ 4 per 10 s, hold ≤ 180 ms |
| Camera (`R`) budget | ≤ 12 adjustments / 60 s |
| Repeated failed maneuvers | suspend after 6 |
| Reasoning-call rate | ≤ 8 counted calls / minute (think ≥ 1500 ms) |
| Daemon violation suspend | after 5 logged violations |

Do not loosen these numbers to obtain a pass.

## 5. Layered Runtime Player

1. **Perception.** Fast frame sampling. Target p95 ≤ 250 ms. Classical local vision; optional local model only if it fits beside the existing GPU1 `llama-server`. No paid API is required for locomotion.
2. **Motor.** Continuous steering toward a visual target, landmark tracking, stall detection, back-off-and-turn unstick. Keys released on every stop.
3. **Spatial cognition.** Per-run disk memory of landmarks, rooms visited, routes, obstacles, and failed approaches, built only from what the player saw. Survives restarts.
4. **Executive cognition.** The primary intent is `go_to(box, label)`, where the reasoning layer picks a box on the current frame (door, sign, arch, stair, road). The runtime tracks that box with multi-scale template matching plus RANSAC affine/homography on the landmark region only. ORB is not used as a full-frame bounding box of matches. The motor hold uses this tracker, including for large road, arch, and facade boxes. Ordinary traversal requires landmark+steer; a bounded budget covers landmark-free turns and short probes. `explore` uses spatial memory of unexplored openings. Hard-coded intents remain fallbacks only. Optional `TEMPLU_LOCAL_VISION_URL` may propose boxes and is not required. One reasoning call per intent, not per footstep. Visible prompt/dialogue/map text is read with Tesseract OCR.
5. **Player psychology.** Curiosity, uncertainty, frustration, and recovery events logged from observable evidence (repeated failures, time stuck, re-reading hints).
6. **QA observation.** Independent of the player.
7. **Evidence publication.** Existing `ConsolidatedQAQueue` / `IncrementalQAPublisher` with dedupe. Never overwrite ticket IDs `QA-001..007` or `QA-042..097`. Next free ID is `QA-098`.

Browser execution on Beastmaster uses GPU1 (RTX 4060 Ti, `/dev/dri/renderD129`). GPU0 (RTX 3090) stays on its existing workloads.

## 6. Observer findings

Each finding carries screenshot evidence, annotated location, repro, expected/actual, severity, confidence, player impact, and:

`class: game_defect | agent_limitation`

Agent navigation failures are `agent_limitation` unless independent evidence shows a game defect. Existing six-class `finding_class` is retained.

## 7. Definition of done (Engineering)

Working, tested code for directive sections 2, 3, 4, 5, 8, and 9 is committed. Tests pass. Qualification tooling exists. A synthetic VM qualification may be published if labelled synthetic. Real Tol Manor qualification on Beastmaster is run and independently verified by the Director. Engineering must not claim that live gate passed.

The Director is finished only when independently verified evidence shows practically paced, visually grounded playthroughs with continuous QA publication.

## 8. Remediation loop

1. Detect failure (daemon enforcement or independent watchdog).
2. Preserve evidence (trace, compliance log, screenshots, remediation ticket). Suspend the player session.
3. Identify root cause from logs and runtime config, not from an agent narrative.
4. Assign Engineering a bounded corrective task.
5. Independently verify the correction.
6. Run regression tests.
7. Resume qualified execution.

Do not repeat unchanged instructions after a failure. Do not restart a defective playthrough without addressing the cause. Context resets must not erase the contract: it is loaded from the repository at every daemon and watchdog start.

## 9. Qualification

`python -m tools.qa_harness.qualify` runs a representative route set (stairs, corridors, doorways, furnished rooms, outdoor road and hill) and writes JSON + markdown. It compares against the Door 3 trace fixture and against human benchmark slots. Human timings stay empty until a recorded human run fills them. They are never invented.

Synthetic headless runs on a non-Beastmaster VM are labelled synthetic. They do not qualify live Tol Manor play.

## 10. Production diff reconciliation

The 266-line uncommitted Beastmaster diff (`isolated_daemon.py`, `qa_publisher.py`, `visual_motor.py`) matches commit `f2ecbd8` and current `main`. Applying that diff onto `fcca515` reproduces the current files with no remaining drift. GPU1 EGL/GBM launch, CDP motor sampling, storage-state restore, and publisher push-retry are already committed. This assignment does not re-commit those hunks.

## 11. Load rule

Every new assignment, restart, handoff, and context compaction loads this contract and `contract.json`. Cursor cannot weaken acceptance criteria at runtime.
