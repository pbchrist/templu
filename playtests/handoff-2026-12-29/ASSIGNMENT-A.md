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
