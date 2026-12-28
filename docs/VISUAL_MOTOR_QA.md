# Templu: local visual locomotion and autonomous player-quality gate

**Status:** implementation candidate; not qualified on Beastmaster or Templu. The active playthrough must finish without restart or changes to its browser, save, or QA publisher. This work requires no new paid model/API or service.

## Why this matters

The previous agent loop used expensive reasoning calls between small steering steps. 60 game FPS says nothing about that loop. Keep visual blindness (no source, hidden coordinates, answers, DOM, storage, telemetry or issue queue for the Player). Replace remote inference per step with a bounded, screen-only motor skill on the existing Playwright owner thread. A reasoning agent decides what it wants to do; local control sees the screen repeatedly while movement is held. The QA observer independently receives evidence and reports findings.

This is not a learned end-to-end game agent. Motion estimation and patch tracking are fallible: animation is not proof of moving, repeated texture can confuse tracking, and visual changes are not necessarily room transitions. The fallback is stop, show evidence, reconsider. Never convert those signals into a verified game defect automatically.

## Deploy safely after active run

On Beastmaster, use the existing isolated daemon interpreter and the same Chrome/GPU launch configuration. Install the two local Python libraries:
```sh
python -m pip install -r tools/qa_harness/requirements-motor.txt
python -m unittest discover -s tests -p test_visual_motor.py -v
```
The new authenticated POST endpoint is `/player/motor` (port 19881 by default). Do not use legacy port 19876. Start only after the current single Chrome session is safely handed off. Keep separate Player/Observer identities, tokens and directories. OS-level account/container isolation must also be verified if agents have shell access (HTTP tokens alone do not protect against a shared Unix identity). A player must not be given a repository checkout with walkthrough answers.

### Player contract

Use a visible, meaningful intent (“walk toward the far arch”), not blind roaming. For ordinary desktop movement, use the motor call **instead of** individually issuing keypress → screenshot → reasoning actions. First establish controls using on-screen instructions and short visible tests; never assume WASD moves the camera in a specific way.

```sh
curl -sS --max-time 9 -X POST http://127.0.0.1:19881/player/motor \
  -H "Authorization: Bearer $TEMPLU_PLAYER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"keys":["w"],"duration_ms":2400,"sample_ms":125,"include_base64":true}'
```

This captures beginning and ending PNGs, samples internally without a model request, holds and releases the keys, and returns image paths/hashes, measured sample cadence, and stop reason. The requested 125 ms cadence is **not guaranteed**. No browser telemetry is available through this call. Do not use the image dimensions as hidden scene coordinates.

Optional `watch`: normalized rectangle [left, top, right, bottom] on the visible screen that should remain stable, e.g., a HUD dialogue area. The motor stops on substantial change. Optional `landmark` and `steer`: a visually distinctive patch on the current frame and two movement keys already calibrated to bring an off-center patch toward the middle. Example only; coordinates must come from the present screen:
```json
{"keys":["w"],"duration_ms":2200,"sample_ms":125,"landmark":[0.24,0.32,0.37,0.52],"steer":["a","d"],"include_base64":true}
```
The routine locates the patch across sequential frames and changes steering keys locally. It stops on lost/ambiguous patch, camera/scene change, suspected stall, watched-region change, slow capture, or bounded duration. No automatic click, puzzle solving, route finding through invisible geometry, or arbitrary scripting. Use existing ordinary visual input actions for dialogue, precise timed holds, puzzle drag, and touch. This version is **desktop locomotion only**; mobile still requires actual touch testing.

Never hold manual movement keys across a motor request. On error, stop and capture a new screenshot; verify keyboard release and regain focus using normal visible interaction. Do not retry the same failed intent endlessly. After two unsuccessful motor calls, use a distinct visible strategy or escalate to the Observer as an agent limitation. Do not teleport, reload saves, or pre-read puzzles to recover. If the local loop cannot sustain the desired rate, instrument capture, decoding, tracking and control overhead before changing the model.

## Cognitive Player protocol

- Keep a per-run private memory of **what the player has seen**: current goal in their own words, last visible landmark, hypotheses, attempted actions, expected feedback, observed outcome, and confidence. Never read the Observer's discoveries or previous run's puzzle solution. Distinct blind runs start with different declared lore background, not leaked foreknowledge.
- Reason on consequential events: new room, new instruction, interaction/failed hypothesis, ambiguous choice, discovery, frustration, or navigation breakdown. Use local motor during ordinary traversal. Read dialogue fully; preserve genuine hesitation; distinguish agent processing time from intended reading time.
- Use the existing judgment checkpoints. Before action: what does the player think will happen and why? After: did the result communicate progress? Would a person naturally know the next step? Did a wrong attempt change the hypothesis? Document contradictory cues, story continuity, missing affordance, confusing spatial layout, and moments of delight, not just failures.
- Personas: fresh first-time casual puzzle player, exploration-driven player, reader with book-one knowledge, and mobile player (appropriate touch controls). Introduce different priorities, memory and tolerance, not fake randomness or pretended human validation. Do not penalize the game for agent-only failures or missing audio modalities.
- No single “human score.” Human resemblance is established by comparison with separate human traces, especially decisions, recoveries, missed interactions, time-at-choice and completion. Independent human evidence beats synthetic confidence.

## Observer and continuous publishing

Keep the existing `ConsolidatedQAQueue` and `IncrementalQAPublisher` active; the motor adds trace event `player_motor`, key action, measured sample gaps, timestamps, before/after evidence paths and SHA-256. It does not assign new QA IDs or write findings automatically from pixel noise. The separate Observer interprets player observations, correlates technical telemetry, copies original screenshots into versioned evidence paths, annotates exact visible region or in-world location, and invokes the existing `record_finding` handoff as soon as evidence is sufficient. Preserve original files; annotations are separate. Keep a local durable outbox when Git is unavailable; verify remote commit and evidence exist, retry after reconnect, deduplicate using existing defect signature, and never overwrite human HQA IDs. Existing findings stay untouched.

Required report fields: visible location/door/world (observer-confirmed if possible), exact repro and expected/actual, screenshot(s) and optional pin coordinates, timestamp, commit/build, finding class, confidence, evidence versus interpretation, player impact. Publish critical blockers immediately and ordinary tickets within the existing publisher interval (target <=2 minutes when connected). Leave agent-only failures marked separately. QA publication does not pause the player to write narrative reports.

## Acceptance: run these, then report results, not promises

1. Unit and adversarial HTTP tests pass; real Chromium fixture passes in CI. Test watchdog behavior, slow sampling, capture exception, steering key release, denied observer routes, and screenshot integrity.
2. On Beastmaster spare 4060 Ti, single separate **new** test session. Start with a fresh blind route. Choose 3 representative sections: open traversal, furniture/doorways in Tol Manor, and a dialogue/puzzle boundary. Record ten maneuver calls each with and without landmark steering as applicable. Include a blocked path, abrupt transition, intentional watch change and recovery. Check no held keys, no forbidden data, no save damage, no concurrent browser.
3. Run `python -m tools.qa_harness.motor_report RUN/observer/trace.jsonl`. Proposed initial gate: at least 30 visual samples per representative route, p95 sample interval <=250 ms, no stuck-key failures and no unresolved control-caused blockage. If not achieved, report measured gap and fix capture pipeline; optimize screenshots or use a bounded compositor frame stream if required. The current implementation uses browser still-frame reads, not video streaming. Compare game FPS independently and quantify capture overhead.
4. A/B comparison: old screenshot-reasoning loop vs new local loop vs independently recorded human playing matched room/route. Same build, starting state, controls and viewport; multiple repeats. Record completion, total wall time, active movement time, remote model calls, p50/p95 perception-action intervals, stall recoveries, incorrect turns, unexpected scene transitions and screenshots. Require no worse completion rate and >=2x reduction in control overhead; human timing must be measured, not invented. Require at least 3 full blind runs across personas and actual mobile touch coverage before “human-faithful” is claimed.
5. Independently trigger a harmless test finding through the actual publisher **while play continues**. Verify the GitHub queue and evidence paths become visible, dedupe on repeated submission, and failure/retry on disconnection. If this fails, separate QA pipeline failure from game bug.
6. Evaluate gameplay judgment on real human comparisons: reviewers blind to source rate goal comprehension, plausible action choices, clue discovery, recovery strategy, usability findings, false positives and missed evidence. Report disagreement, not simulated UX scores as human truth.
7. Preserve all artifacts and publish results with raw timings, route labels, commit SHA, failures and remaining gaps. Do not call this “10/10” or promote to default until actual live gates pass.

Existing Phase 1A isolation, trace, judgment and QA publication infrastructure remains in place. This adds a missing local control path; it does not replace comprehensive playtesting or a human cohort.
