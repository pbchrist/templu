# Templu Directive and Builder Assignments (combined)

---

# PATRICK-DIRECTIVE-2026-12-29

# TEMPLU — MANDATORY MULTI-AGENT ENGINEERING DIRECTIVE
Issued by Patrick (owner), Dec 29 2026 1:38 AM CT. Verbatim. Binding.

You are the Playtest Director. You delegate implementation and execution to Cursor subagents. You remain accountable for everything those subagents do, fail to do, or misrepresent.

Repeated architectural drift demonstrates that your existing delegation and verification mechanisms are inadequate. Effective immediately, remediate the entire orchestration chain.

## 1. Establish strict agent responsibilities
GrokBot — Director and accountable supervisor
- Own the architecture, acceptance criteria, execution schedule and quality standards.
- Issue precise, contract-based assignments to Cursor.
- Independently inspect implementation changes, execution traces, screenshots, metrics and GitHub commits.
- Reject incomplete, noncompliant or inadequately evidenced work.
- Maintain persistent project state across sessions and context resets.
- Never confuse a subagent's self-reported success with verified success.

Cursor — Engineering and execution agent
- Implement, maintain and execute the playtesting infrastructure.
- Diagnose and repair identified deficiencies.
- Produce measurable evidence of compliance.
- Commit tested implementations and relevant artifacts to the repository.
- Operate within the approved architectural constraints.

Runtime Player — Visually grounded autonomous player
- Experience the game through legitimate player-facing sensory information and controls.
- Navigate through autonomous visual motor control.
- Exercise independent judgment, explore, comprehend narrative, solve puzzles and recover from mistakes.
- Remain blind to hidden game state, source code, solutions and previous playthrough findings.

Runtime Observer — Independent QA evaluator
- Monitor gameplay, performance, progression, usability and technical behavior.
- Correlate visible evidence with authorized diagnostic telemetry.
- Automatically capture screenshots, annotate locations and publish actionable findings.
- Never feed privileged diagnostic information or puzzle solutions back to the Player.

Cursor's engineering role may access source code. The Runtime Player may not. Enforce that distinction technically.

## 2. Repair your delegation mechanism
Every Cursor assignment must include: exact objective and deliverables; applicable repository specifications and commit references; prohibited behaviors; required implementation constraints; quantitative acceptance criteria; mandatory tests; required supporting evidence; explicit definition of done; instructions for reporting failures and unresolved limitations.
Do not delegate vague instructions such as "play through Door 3" or "improve navigation."
Do not allow Cursor to silently reinterpret, simplify, omit or substitute architectural requirements.
Store the authoritative execution contract in the repository and ensure it is loaded at every new assignment, restart, handoff and context compaction.
Cursor must not be able to weaken its own acceptance criteria to achieve a passing result.

## 3. Make architectural compliance executable
The existing visual motor controller is implemented in the repository. Read docs/VISUAL_MOTOR_QA.md and its associated code and tests. Determine whether Cursor actually deployed and used it.
Implement programmatic runtime enforcement:
- Route ordinary desktop locomotion through the autonomous visual motor controller.
- Detect and prevent regression to repetitive screenshot–reason–keypress navigation.
- Permit individual inputs where genuinely required for precise interactions and puzzles.
- Keep Player and Observer capabilities isolated.
- Prevent unauthorized access to hidden coordinates, internal game state and solutions.
- Persist compliance requirements across agent restarts and delegation.
- Automatically log violations.
- Suspend noncompliant execution before it consumes hours.
Prompt compliance is insufficient. Runtime controls must enforce the architecture.

## 4. Establish a proper human-like playtesting system
Delegate implementation of a layered architecture incorporating:
1. Perception: Rapid visual sampling and interpretation.
2. Motor control: Responsive, continuous movement and steering.
3. Spatial cognition: Persistent memory of landmarks, rooms, traversed routes, obstacles and failed approaches.
4. Executive cognition: Independent goal selection, exploration, puzzle solving and narrative comprehension.
5. Player psychology: Evidence-grounded simulations of curiosity, uncertainty, comprehension, frustration and recovery.
6. QA observation: Independent evaluation of gameplay quality and technical behavior.
7. Evidence publication: Automated screenshot capture, location annotation, deduplication and repository publication.
Expensive reasoning must not be required between ordinary footsteps.
Use free, open-source and locally executable components wherever possible. Utilize Beastmaster's RTX 4060 Ti for browser execution while preserving the RTX 3090 for its existing workloads.

## 5. Implement an independent watchdog
The watchdog must monitor actual runtime behavior, not agent narratives.
Track: visual motor utilization; perception-action latency; repeated failed maneuvers; time spent navigating versus solving puzzles; progress stagnation; excessive reasoning calls; unauthorized operations; architectural violations; QA publication failures.
When performance falls below established thresholds, trigger remediation rather than allowing Cursor to continue indefinitely.
The watchdog must exist outside Cursor's conversational context and continue operating when Cursor forgets, resets or delegates.

## 6. Suspend inefficient execution and qualify the replacement
Preserve the current playthrough state, saves, screenshots and QA findings.
Do not spend another six to ten hours repeating the defective navigation paradigm.
Have Cursor repair the system and demonstrate, inside Templu:
- Reliable navigation through Tol Manor.
- Successful traversal of representative stairs, corridors, doorways and furnished rooms.
- Intelligent recovery from obstacles.
- At least 95% utilization of the autonomous motor pathway for ordinary desktop locomotion.
- A target p95 visual feedback interval of 250 ms or better.
- Substantial, measured improvements over the previous navigation system.
- Comparison against actual human traversal benchmarks.
- Zero unauthorized access to privileged game information.
- Continuous screenshot-backed QA publication.
Synthetic tests are necessary but insufficient. A 60 FPS browser is not proof of an effective playtester.

## 7. Independently verify Cursor's work
When Cursor reports completion, you must independently inspect: Git diffs and committed implementations; actual runtime configuration; controller invocation logs; navigation recordings and screenshots; measured execution timings; compliance logs; automated test results; GitHub QA queue updates.
If the evidence does not substantiate the claim, reject the work and issue a corrective assignment.
Do not relay Cursor's explanation to me as though it were an independently established fact.

## 8. Preserve continuous QA
All playthroughs must produce actionable QA findings throughout execution.
Each finding must contain visual evidence, an annotated location where applicable, reproduction steps, expected and actual behavior, severity, confidence and player impact.
Distinguish actual game defects from agent limitations. Do not report poor agent navigation as a gameplay defect without independent evidence.

## 9. Make the system self-correcting
Persistent remediation loops: 1. Detect failure. 2. Preserve evidence. 3. Identify its root cause. 4. Assign Cursor a bounded corrective engineering task. 5. Independently verify the correction. 6. Run regression tests. 7. Resume qualified execution.
Do not repeat unchanged instructions when previous instructions failed. Do not restart defective playthroughs without addressing their underlying causes. Do not allow context resets to erase lessons learned.

## 10. Definition of done
You are not finished when Cursor tells you it is finished.
You are finished when independently verified evidence demonstrates that the integrated system can conduct practically paced, autonomous, visually grounded playthroughs with human-like judgment and continuously publish actionable QA findings.
Publish the implementation, enforcement mechanisms, permanent operating contracts, qualification results and remaining limitations to pbchrist/templu.
Your role is to ensure that the system works, not to relay explanations of why it does not.

---

# ASSIGNMENT-A

# Assignment A — Templu playtest system: contract, enforcement, watchdog, layered player (engineering)

Repo: https://github.com/pbchrist/templu (main). Live game: https://pbchrist.github.io/templu/ (current game build 919d88d plus later QA commits; HEAD is about 380e0d4).
You are the ENGINEERING agent. You may read game source. The Runtime Player you build must NOT be able to.

## Binding inputs (read all first)
- uploads/PATRICK-DIRECTIVE-2026-12-29.md: the owner's verbatim directive. It is the supreme spec. Do not reinterpret, simplify, omit or substitute any requirement. If something is genuinely impossible, report it as an unresolved limitation with evidence. Do not silently drop it.
- docs/VISUAL_MOTOR_QA.md and docs/HUMAN_FAITHFUL_QA_SPEC.md, and their code/tests in tools/qa_harness/ (isolated_daemon.py, visual_motor.py, qa_publisher.py, tests).
- uploads/deployed-uncommitted.diff: 266 lines of UNCOMMITTED changes running in production on Beastmaster. The deployed checkout is at commit fcca515 (Dec 27). Reconcile it: commit what is correct and flag drift.
- uploads/door3-trace-run-1798523176.jsonl: the real observer trace from tonight's Door 3 run.

## Audit facts already measured by the Director (verify them yourself; don't take them on trust)
- 502 player_motor calls, landmark/steer used in 0 of 502. Motor calls were about 1.4 s blind pushes of 'w', with inference_think_ms of about 12,000 between calls. There were 417 separate player_screenshot calls, plus 90 press, 76 drag and 66 click_xy.
- Motor p95 sample gap was about 211 ms, so the controller is fast. The usage pattern was the failure: screenshot, reason, then a short push.
- Players were LLM subagents with a 60-tool-call budget each. Each leg covered only a few minutes of play. Over 7 legs, the character never got from the manor front doors to the "servants' door on Sable Street".

## Objective
Implement the directive's sections 2, 3, 4, 5, 8 and 9 as working, tested code committed to the repo, so that a Runtime Player can walk Tol Manor continuously under local visual control. Expensive reasoning should happen only at consequential moments (doors, prompts, dialogue, puzzles), never between footsteps.

## Deliverables (all committed to the repo)
1. docs/QA_EXECUTION_CONTRACT.md: the authoritative execution contract derived from the directive. It covers roles (Director / Engineering / Runtime Player / Runtime Observer), capability matrix, thresholds, definition of done, and the remediation loop. Also add a machine-readable contract (e.g. tools/qa_harness/contract.json) that the daemon and watchdog LOAD AT STARTUP. Its thresholds must be immutable at runtime, and changing them must require a reviewed commit (add a test that fails if thresholds are loosened, e.g. checksum pinned in the test plus CODEOWNERS or a note). Also copy the directive verbatim to docs/OWNER_DIRECTIVE_2026-12-29.md.
2. Runtime enforcement in the player API (not prompts):
   - Locomotion keys (movement keys calibrated per the game's controls) are only accepted via /player/motor. Single-press locomotion is rate-limited, and a pattern of repeated screenshot→short locomotion is detected and REJECTED with a logged violation. Individual inputs stay allowed for interaction keys, menus, number keys, E-hold, puzzle drags, and camera adjustments within a bounded budget.
   - Motor calls for ordinary traversal should use continuous movement with landmark/steer and longer holds (with stop-on-arrival/stop-on-stall/stop-on-prompt). Raise the duration cap if needed for continuous travel, with safety stops.
   - Player is technically isolated: no access to telemetry, localStorage/saves, DOM, coordinates, source, the QA queue or prior findings. Verify with adversarial tests. Observer routes deny the player token.
   - All violations go to an append-only compliance log. On threshold breach, the daemon SUSPENDS the player session and writes a remediation record.
3. Layered player runtime, local, free/open-source, no paid APIs required for locomotion:
   - Perception: fast frame sampling (target p95 <= 250 ms).
   - Motor: continuous steering toward a visual target (landmark tracking, obstacle/stall detection, unstick routines like back-off-and-turn).
   - Spatial cognition: a persistent per-run memory of landmarks, rooms visited, routes, obstacles and failed approaches, built only from what the player saw (screens, on-screen text and prompts), stored on disk, and surviving restarts.
   - Executive layer: an API where a reasoning agent sets high-level intents ("go to the lit doorway", "explore unexplored exits", "follow the road downhill") and the runtime executes them autonomously until arrival, a prompt, a new room or a stall. Each intent is one reasoning call, not one per step.
   - Player psychology logging: curiosity/uncertainty/frustration/recovery events grounded in observable evidence (repeated failures, time stuck, re-reading hints).
   - Use Beastmaster's GPU1 (RTX 4060 Ti, /dev/dri/renderD129) for the browser and never GPU0 (RTX 3090). Optional local vision models must fit beside an existing ~7 GB llama-server on GPU1 (about 8 GB free) and must be optional.
4. Independent watchdog: a separate process (systemd --user unit or similar plus a script) that reads the trace and compliance logs and tracks motor utilization (share of locomotion via motor), perception-action latency, repeated failed maneuvers, navigation vs puzzle time, progress stagnation (no new room or visible objective change in N minutes), reasoning-call rate, unauthorized ops, and QA publication failures. On breach it suspends the session via the daemon and writes a remediation ticket file. It must run independently of any agent conversation. Thresholds come from contract.json. Minimum: motor share >= 95% of ordinary locomotion; p95 visual feedback <= 250 ms; stagnation suspend after 10 minutes with no progress signal.
5. Observer/QA: findings must carry screenshot evidence, annotated location, repro, expected/actual, severity, confidence and player impact, plus a field `class: game_defect | agent_limitation`. Agent navigation failures are agent_limitation unless independent evidence shows a game defect. Keep the existing ConsolidatedQAQueue/IncrementalQAPublisher with dedupe. Never overwrite existing ticket IDs (QA-001..007, QA-042..097; next free QA-098).
6. Qualification tooling: a script that runs a representative Tol Manor route set (stairs, corridors, doorways, furnished rooms, outdoor road and hill) and outputs a qualification report (JSON + markdown): completion, wall time, motor share, p50/p95 feedback interval, reasoning calls, stall recoveries, violations, compared against the old trace (uploads/door3-trace...) and against human benchmark slots. Human timings must be MEASURED, not invented; leave them as empty fields to be filled from a recorded human run if none exist, and say so.
7. Tests: unit and adversarial tests for enforcement, isolation, watchdog suspend, contract immutability, motor stop reasons and key release, plus a real-Chromium fixture test. All must pass in CI or locally on your VM. Include the command lines.

## Prohibited
- Do not modify game content, puzzles or canon (only tools/, docs/, tests and CI).
- Do not loosen thresholds to pass. Do not mock the motor in the qualification path.
- Do not give the player any hidden state. Do not delete or rewrite existing QA tickets or playtests/ evidence.
- No paid APIs required for locomotion.

## Definition of done (Engineering part)
All deliverables are committed on a branch with a PR to main. Tests pass with output included. The PR description must contain: an exact file list; how to deploy on Beastmaster (exact commands, env vars, systemd units, the GPU1 launch env: TEMPLU_GPU=1 TEMPLU_GPU1_RENDER_NODE=/dev/dri/renderD129 EGL_PLATFORM=gbm __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json; ports 19881 player / 19882 observer; never pkill chrome, one browser only); and how to run qualification. Also include a synthetic qualification result from your VM (headless is OK, clearly labelled as synthetic, not Beastmaster). Real Tol Manor qualification on Beastmaster will be run and independently verified by the Director afterward. Do not claim it passed.

## Reporting
Report failures and unresolved limitations plainly, with evidence. Self-reported success is not accepted. The Director will independently inspect the diff, tests, runtime config, logs and qualification artifacts.

---

# ASSIGNMENT-B

# Assignment B — corrective: PR #4 rejected as not meeting the directive

Director review of PR #4 (branch cursor/playtest-contract-enforcement-2fcf). It was independently read, not taken from your summary. Thanks for correcting my audit numbers: landmark 1/502, think mean 4.4 s, gap p95 199 ms. Those corrections are accepted.

## Why it is rejected
1. Your own limitations section says the gates would NOT have failed tonight's Door 3 trace. A gate that passes the known failure is not enforcement (directive §3, §5).
2. Perception is brightness heuristics: the brightest patch is treated as a doorway and the brightest column as the road. Real Tol Manor has sunlight, windows, white pillars and water, and this will lock onto the sun. It was validated only on a synthetic page built to match the heuristic (tol_manor_synthetic.html), so the synthetic pass proves nothing (§6: "synthetic tests are necessary but insufficient").
3. The executive layer is 4 hard-coded intents. There's no way for the reasoning agent to say "walk to THAT sign/door/stair" (a box it picked on the current frame) and have it tracked. That's not independent goal selection (§4.3–4.4).
4. Stagnation counts a changed screenshot hash as progress, which you flagged yourself, so aimless wandering passes (§5).
5. Spatial memory has no visual place recognition, so revisits aren't detected.

## Required corrections (all in the same PR)
A. Replay gate: add tests that feed tools/qa_harness/fixtures/door3-trace-run-1798523176.jsonl into the watchdog and enforcement offline. The watchdog MUST suspend within 10 simulated minutes, and the report must name the triggering metrics. Add metrics that actually describe the failure: ordinary-locomotion mean hold, the share of locomotion time vs wall time, think time between consecutive locomotion calls (footstep reasoning), stall-stop rate, and progress defined ONLY by scene change, new on-screen prompt/text, or visual place-recognition of a NEW place (not hash change). Thresholds go in contract.json with the immutability test updated through a reviewed change. Do not weaken any existing threshold.
B. Real landmark tracking with free local tools (OpenCV template matching / ORB features / optical flow, CPU or GPU1): a `go_to(box, label)` intent where the box is chosen by the reasoning layer on the current frame. It's tracked frame to frame at <=250 ms p95 with steer correction, and stops on arrival (landmark scale/size growth), prompt text appearing, scene change, loss or stall. Keep the hard-coded intents only as fallbacks. A `explore` intent should pick unexplored openings using spatial memory. An optional local VLM endpoint (TEMPLU_LOCAL_VISION_URL) may propose landmark boxes but must not be required.
C. Prompt/text detection: detect the game's on-screen interaction prompts and dialogue from pixels (e.g. Tesseract OCR, free). The player may read visible text; that is legitimate player information.
D. Visual place recognition in spatial memory (e.g. ORB bag-of-features or downscaled perceptual hash with tolerance), persisted to disk, recording landmarks, routes, obstacles and failed approaches per place.
E. Validate on REAL Templu frames: uploads/real-templu-frames.tgz contains ~40 real screenshots from tonight's Door 3 run on the live game (great hall, front doors, the street, the Sable Street sign, grass/wall stalls, map, hints). Build a labelled test set from them: landmark boxes you label by hand for the door, sign, arch and road, and prompt text present/absent. Require tracker lock and prompt-detection accuracy thresholds, and report the numbers. Additionally, run the layered runtime against the LIVE game https://pbchrist.github.io/templu/ in headless Chromium on your VM (SwiftShader is fine; label it live-VM, not Beastmaster): new game, start any door, and report what it achieves (it's fine if slow). Never use skip/warps or read game state for the player.
F. Keep everything else from Assignment A. No game content changes. Don't claim Beastmaster qualification.

## Definition of done
Same PR updated, CI green, replay-gate test showing the Door 3 trace is suspended, real-frame accuracy numbers, a live-VM run report with screenshots committed under playtests/qualification/live-vm/, and an updated limitations list. Report failures plainly.

---

# ASSIGNMENT-C

# Assignment C — corrective round 2: PR #4 head 27a9626 REJECTED by independent review

The review ran your suite (52/52 pass), the Door 3 replay (suspends at 2.15 sim-min) and the contract tamper test, and checked isolation (403s hold) and that no game content changed. Those parts are accepted. Rejected on the following, all measured by the reviewer:

1. Tracker accuracy is overstated. The lock test tracks a 6x3 px shifted copy of the same frame and counts score>=0.45 as a lock, without checking box placement. Measured IoU against your own labels: only 3/8 >= 0.5 (the template-match cases ~0.999). All 5 ORB cases scored IoU 0.02–0.27, because the ORB box is the bounding box of matches spread across the whole frame. On consecutive real frames mv4→mv11 from the arch label, every update returned a near-full-frame box.
   Fix: score lock by IoU >= 0.5 vs labels on CONSECUTIVE real frames (mv1..mv11, h1..h4 etc.). Add geometric filtering (RANSAC homography/affine on the landmark region only) or drop ORB as a box source. Required: >= 80% IoU>=0.5 across the consecutive-frame set, reported per frame.
2. Integration: the motor accepts landmark boxes only 0.05–0.37 wide / 0.08–0.60 tall, so 6/8 tracked boxes and 3/8 labels would be rejected. Steering inside a motor hold still uses the old correlation tracker in visual_motor.py. On the live Beastmaster playtest tonight that tracker dropped landmarks after 0.5–1 s, every time. Fix: use the new tracker inside the hold, and handle large landmarks (road, arch, facade) via a reviewed contract change if limits must move. Add a measured drop-rate metric.
3. go_to(box, label) is never exercised. Add a test on real consecutive frames, and a live-VM run that calls go_to at least 5 times, with results.
4. Watchdog can be gamed: (a) motor stops with reason watch_change count as progress, and the player picks the watch rect, so 40 min of fake progress passed; (b) a scene_change every 9 min passes indefinitely. Fix: watch_change counts only when the watched region is a detected prompt/dialogue. Scene change counts as progress only if place recognition says NEW place (or new prompt text). Add both cheat traces as failing-to-pass regression tests.
5. Enforcement: 50 rounds of screenshot + 6 s blind motor without a landmark were never rejected. Ordinary traversal must require landmark+steer (allow a bounded budget of landmark-free turns/short probes). Record landmark/steer use in the trace and have the watchdog measure landmark-steering share against a contract threshold.
6. Write place-recognition and prompt-detection results into the trace (progress_kind / new_place), so the watchdog doesn't rely on player-chosen signals.
7. Deployment is not runnable. Units have empty token lines, WorkingDirectory guessed, and no EnvironmentFile. The watchdog picks the newest run dir and could suspend an unrelated session. Fix: EnvironmentFile (mode 600) with tokens, a configurable checkout path, the watchdog pinned to an explicit --run-id or --run-dir, and exact step-by-step Beastmaster deploy commands in docs/ (checkout path suggestion /home/patrick/templu-qa, Python 3.14 is the system Python there, tesseract install, GPU1 env, ports 19881/19882, one browser, never pkill chrome). A deploy must not disturb an existing daemon unless the operator stops it first.
8. Live-VM capture was 4.9–6.1 s per sample (capture_slow). Investigate and report where the time goes (screenshot encode, base64, decoding) and reduce capture overhead in the pipeline (e.g. JPEG/low-res sampling for tracking, CDP screencast) so the gate is reachable on real hardware. Beastmaster measured ~180–200 ms gaps with the old path, so don't regress it.
9. Update the stale hash-progress line in playtests/qualification/vm-synthetic/qualification.md.

Same PR. Keep everything else from Assignments A and B. Do not weaken any threshold. Definition of done: CI green; per-frame IoU table; cheat-trace regression tests failing to pass; go_to live-VM results; capture-overhead breakdown; runnable deploy doc. Report failures plainly.

---

# ASSIGNMENT-D

# Assignment D — corrective round 3: PR #4 head bdacc07 REJECTED

You have now twice reported tracker success on an evaluation set that excluded the hard cases (round 2: a shifted copy of the same frame; round 3: near-identical frame pairs, with t12 skipped and the mv pairs downgraded to "drop checks"). Under directive §2 ("Cursor must not be able to weaken its own acceptance criteria"), the Director now OWNS the acceptance evaluation:
- You get a DEV set: uploads/motorpairs-dev.tgz holds 53 real (first, final) frame pairs. Each pair is the first and last frame of ONE real ~1.4–3.5 s motor hold on the live game on Beastmaster tonight (640x400 JPEG; the names match motor step numbers). Real walking motion, exactly what the tracker must handle.
- The Director holds a separate HELD-OUT set of real motor pairs from the same run. You will never see it. Acceptance is measured by the Director running YOUR committed evaluation entry point on the held-out set. Your number on the dev set is advisory only.

## Required
1. Commit a stable CLI: `python -m tools.qa_harness.eval_tracker --pairs-dir DIR --labels FILE --out report.json`. Labels file format: JSON list of {"pair": "<stem>", "landmark": "<name>", "box_first": [l,t,r,b], "box_final": [l,t,r,b] | null (null = landmark legitimately left the view)}. Output: per-pair IoU, drop/lock/wrong-lock classification, overall pass rate (IoU>=0.5 counts as a pass; a drop when box_final is non-null is a FAIL; a lock when box_final is null is a FAIL). No filtering of pairs inside the tool. Document it.
2. Label the dev set yourself honestly (multiple landmarks per pair where possible) and commit the labels under playtests/qualification/dev-labels.json. Report the dev score, all pairs and no exclusions.
3. Fix the tracker so it works on real walking motion (large forward translation, scale change, rotation from steering). Acceptance target on HELD-OUT: >=80% pass. Consider tracking-by-detection (re-detect the landmark each frame using features + RANSAC homography over the landmark region, with scale tolerance), or a CSRT/KCF tracker (opencv-contrib) combined with re-detection. Free/local only.
4. Place recognition: "new place" must compare against ALL previously visited places in spatial memory (with tolerance), not just the previous frame. Regression test: the mv1..mv11 garden circling must NOT produce 10/10 new places, and a 40-min wandering trace with landmark+steer must be suspended.
5. Enforcement: a landmark is valid only if it's a tracked region that actually moves/scales consistently with locomotion during the hold (reject static HUD patches and tiny or non-moving boxes). Add the reviewer's MAP-HUD cheat (50 holds with the landmark on a static HUD patch) as a test that must be rejected. Raise landmark_steer_share_min to 0.95 to match the directive's motor bar, through a versioned contract change.
6. go_to: the test named for go_to must actually call go_to on real consecutive frames (use the dev pairs plus a fake client that serves them).
7. Deploy doc: use a venv (Beastmaster's system Python 3.14 is externally managed), a real clone URL (https://github.com/pbchrist/templu.git), alternate-port support (e.g. --player-port/--observer-port, documented 19891/19892) so qualification can run without touching an existing daemon, no sourcing the observer token into the player's shell, and the watchdog must not crash-loop on an empty run id.
8. Capture: detect stale screencast frames (a frame-age or sequence check; count stale samples as gaps), stop the screencast when done, and keep the old fast path available as a fallback flag.
9. Fix the mv10 label you committed (it points at the small opening behind the rock, not the front door).

Same PR. No game content changes. Don't weaken anything. Definition of done: CI green, eval_tracker CLI committed, the dev report with ALL pairs, the cheat tests, and a runnable deploy doc. Then stop: the Director runs the held-out evaluation and the Beastmaster qualification.
