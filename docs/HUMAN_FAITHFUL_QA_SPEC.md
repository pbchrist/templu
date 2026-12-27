# Templu — Human-Faithful QA and Player Judgment Specification

**Date:** December 27, 2026 · Revised implementation specification  
**Repository:** `pbchrist/templu`  
**Revision status:** Sections 1–3 preserve the reported baseline; Sections 4–7 are the controlling revised implementation and release specification and supersede earlier proposed acceptance thresholds.

**Audit Scope:** Read-only architectural audit of the active Beastmaster autonomous playtesting harness (`/tmp/templu-playtest/daemon.py` + executor-driven blind playtest loop) against the 7-part Human-Faithful QA & Player Judgment Specification.  
**Governing Standard:** *Human behavioral and judgment fidelity, not simply successful game completion.*

---

## 1. Executive Summary

Our current Beastmaster harness is already effective at **blind functional QA**: running a single headless Chromium instance on NVIDIA hardware at ~60 FPS on clean scenes, it has completed deep blind progression in Door 1 (`Begin`) and proved **27 real defects** (`QA-001` through `QA-027`), including a cross-room Three.js iframe retention leak (`js/game.js`), a save/resume position reset, an Archives World 2 spawn lock, an overly wide `R`+drag threshold, and missing World 1/2 signposting.

However, judged against the governing standard of **human behavioral and judgment fidelity**, the current system has major architectural gaps:

1. **No Player/Observer isolation:** The same agent that drives Sory'n also receives DOM `innerText` dumps, button bounding boxes, `localStorage` state, `fps` measurements, `console.error` events, and post-stuck source-code triage.
2. **Completion bias over human judgment:** The loop optimizes for reaching the next room rather than evaluating whether a real human would understand the goal, recognize the affordance, or quit in frustration.
3. **No behavioral persona mechanics:** Current personas (`Begin`, `The Furbidden Voyd`, `Both`) only vary book-knowledge entry doors and prompt tone — not attention, persistence, retry limits, or exploration policy.
4. **No structured PXI rubric or 6-class defect taxonomy:** Qualitative observations are ad-hoc prose rather than structured 10-dimension Player Experience Inventory (PXI) evaluations separating verified facts from simulated subjective judgments.
5. **Discrete move-then-look embodiment & zero audio perception:** Navigating 3D interiors happens via 1–2 second blind key holds followed by screenshots, with no audio sensing, no model-vs-game latency separation, and no human input record/replay benchmark.

The recommended starting point is to extend the existing harness with hard player/observer isolation, an evidence-first QA schema, and early human calibration. More advanced cognition, steering and audio are conditional on evidence and benchmark results, not prerequisites. No new paid service is authorized. The current audit's live machine observations and defect counts are reported by the harness auditor, not independently reproduced in this revision. The existing 27 findings remain intact; classify and verify each independently.

---

## 2. Verified Current Baseline (Read-Only Inventory)

| Component | Verified Current State (Dec 27, 2026) |
| :--- | :--- |
| **Browser Controller** | `/tmp/templu-playtest/daemon.py` (252 lines, Python `HTTPServer` on `127.0.0.1:19876`, Playwright `sync_playwright` launching a single `/home/patrick/.local/bin/google-chrome` process with `--headless=new --use-gl=angle --use-angle=gl-egl --enable-gpu-rasterization --disable-gpu-vsync`, zero visible windows). |
| **Exposed Harness Ops** | `new_session`, `goto`, `screenshot`, `click_text`, `click_xy`, `press`, `keys_seq`, `hold_drag`, `drag`, `fps`, `storage`, `set_storage`, `state`, `shutdown`. |
| **State Leakage in `state()`** | Every action returns `url`, `title`, `ui.visibleText` (up to 2,500 chars of `document.body.innerText`), `ui.buttons` (exact pixel coordinates & dimensions of every visible button/link), and `recent_errors` (last 10 console/page/HTTP errors). |
| **Telemetry & Logging** | `/home/patrick/.cache/templu-playtest/console.log` logs `console.*`, `pageerror`, `requestfailed`, and `http_error` (`status >= 400`). Screenshots saved to `/home/patrick/.cache/templu-playtest/screens/` (1,076+ PNGs in Door 1). |
| **Beastmaster GPUs & Local Inference** | **GPU 0:** NVIDIA GeForce RTX 3090 (24,576 MiB; ~24.2 GiB allocated to local `llama-server` + embeddings). **GPU 1:** NVIDIA GeForce RTX 4060 Ti (16,380 MiB; ~7.6 GiB used by local `llama-server`, ~8.7 GiB free). **Local embeddings:** `nomic-embed-text-v1.5.Q8_0.gguf` already running via `llama-server` on `0.0.0.0:8081`. |
| **QA Queue Format** | Markdown punch lists (`playtests/templu-*.md`) with `ID`, `Title`, `Door/Persona`, `Severity`, `Priority`, `Category`, `Repro Rate`, `Steps to Reproduce`, `Expected vs Actual`, `Evidence`, `Fix Direction`. Missing: 6-class finding taxonomy, `Confidence`, PXI dimension mapping, and explicit Fact-vs-Judgment separation. |

---

## 3. Gap Analysis Against the 7-Part Specification

### Summary Gap Matrix (original observed baseline)

| Spec Area | Current Status | Severity of Gap | Est. Complexity |
| :--- | :--- | :--- | :--- |
| **1. Cognitive Fidelity** | Partial (blind to source code, but leaks DOM/`localStorage`/errors; no imperfect memory or belief model) | **High** | Medium |
| **2. Human-Like Judgment** | Weak (ad-hoc notes; completion-driven retries mask poor signposting) | **High** | Low–Medium |
| **3. Behavioral Diversity** | Missing (3 lore doors only; zero parameterized behavioral personas) | **High** | Medium |
| **4. Player Experience Evaluation (PXI)** | Missing (no 10-dimension PXI scoring or Fact-vs-Judgment schema) | **Medium–High** | Low–Medium |
| **5. Independent QA Observer** | Missing (single agent reads telemetry, storage, and plays; lacks 6-class taxonomy & confidence) | **Critical** | Low–Medium |
| **6. Embodiment & Validation** | Weak (discrete move-then-look; no audio; no latency split; no human record/replay) | **High** | Medium–High |
| **7. Implementation Constraints** | Aligned (single-browser Playwright on Beastmaster; zero paid services; local inference available) | **Low** | Low |

---

### Detailed Gap Breakdown

#### 1. Cognitive Fidelity
- **What exists:** Playthroughs run sequentially from title screen with fresh `new_session` (`localStorage` cleared) and avoid reading game source code during normal play.
- **Gaps:**
  - **Privileged perception leak:** `daemon.py`'s `state()` hands the player exact pixel coordinates of every DOM button (`ui.buttons`), raw `document.body.innerText`, and `recent_errors`. Real players only see rendered pixels and can miss low-contrast or peripheral UI (e.g., `QA-012` low-contrast `HINT`/Map buttons).
  - **No visible-vs-noticed filter:** Everything in a screenshot or `visibleText` is treated as instantaneously noticed with 100% accuracy.
  - **No persistent, imperfect mental model:** There is no structured `player_mind` state tracking beliefs, hypotheses, spatial mental map, unverified expectations, or memory decay. Across executor step-limit handoffs, clean structured summaries actually *increase* omniscience beyond what a human retains.
  - **No abandonment / reconsideration mechanics:** The agent rarely misinterprets a clue, pursues a wrong theory, or abandons an unclear objective like Tol Manor's empty twins' hallway (`QA-020`) — instead it exhaustively brute-forces rooms.
  - **Cross-playthrough contamination risk:** Because the same parent orchestrator briefs Door 1, Door 2, and Door 3 executors, puzzle solutions learned in Door 1 (e.g., right-to-left Acolyte drag, 1.55s ladle hold, full-width `R`+drag) can bleed into Door 2/3 prompts unless strictly quarantined.

#### 2. Human-Like Judgment
- **What exists:** Occasional qualitative notes (e.g., noting the World 2 golden-cat shadow puzzle hits the *A Link to the Past* bar, or flagging `QA-009` Acolyte drag clarity).
- **Gaps:**
  - **No mandatory interaction-point judgment checkpoints:** There is no structured evaluation triggered at meaningful beats (room entry, new dialogue, puzzle start, failed action, hint click, world flip, room solve) assessing all 6 required questions:
    1. Is the current objective understood?
    2. Are available actions recognizable?
    3. Are likely consequences understandable?
    4. Does gameplay provide sufficient feedback?
    5. Do narrative choices feel meaningful?
    6. Does difficulty arise from intentional challenge or poor communication?
  - **Completion bias:** Solving a puzzle after 8 failed drags or 10 minutes of blind room-sweeping still marks the room "solved," under-weighting the human frustration cost unless manually called out.

#### 3. Behavioral Diversity
- **What exists:** Three lore-background personas (`Begin`, `The Furbidden Voyd`, `Both`) that select different starting doors.
- **Gaps:**
  - **No persistent behavioral archetypes:** None of the 5 required behavioral personas exist as runtime policies:
    1. *First-time casual player*
    2. *Experienced adventure gamer*
    3. *Narrative-driven explorer*
    4. *Impatient, low-tolerance player*
    5. *Methodical completionist*
  - **No policy-level control:** Personas do not govern attention radius, dialogue reading depth, hint-button hesitation, retry ceiling before abandoning/backing off, camera-pan thoroughness, or backtracking inclination.
  - **Compulsive optimization:** The current executor behaves like a single hyper-persistent debugger (e.g., retrying `R`+drag with mathematically swept pixel coordinates `x=40 -> 1260`), which no human player does.

#### 4. Player Experience Evaluation (10 PXI Dimensions)
- **What exists:** Freeform "Fun & Pacing Notes" and 1–5 scores for only two buckets (*Puzzle Clarity*, *Immersion & Fun*).
- **Gaps:**
  - **Missing all 10 PXI qualitative categories:** *Ease of control*, *Clarity of goals*, *Progress feedback*, *Challenge*, *Audiovisual presentation*, *Curiosity*, *Immersion*, *Autonomy*, *Mastery*, *Meaning*.
  - **No positive + negative evidence pairing:** Positive moments are under-logged compared to bug reports.
  - **No Fact vs. Simulated Judgment separation:** Verified technical observations (e.g., `fps: 4.86`, `404` response, `localStorage` payload growth) are mixed directly with simulated player impressions ("felt disorienting") without explicit epistemological tagging.

#### 5. Independent QA Observer
- **What exists:** `daemon.py` captures console errors, HTTP `>=400`, `fps`, and `storage`, and the player executor reads all of them directly.
- **Gaps:**
  - **Zero architectural separation:** The blind player can call `storage`, `fps`, and inspect `recent_errors` — violating the blind-player boundary and contaminating player decisions (e.g., checking `localStorage.now.w` to confirm whether a world flip succeeded instead of relying on on-screen visuals).
  - **Missing 6-class finding taxonomy:** Current QA categories (`Progression/Softlock`, `Puzzle/Signposting`, etc.) do not classify findings into the required 6 epistemic classes:
    1. `Confirmed technical defect`
    2. `Probable usability issue`
    3. `Narrative comprehension issue`
    4. `Player experience concern`
    5. `Agent capability limitation`
    6. `Finding requiring human validation`
  - **Missing `Confidence` field:** Queue items lack an explicit confidence level (`High` / `Medium` / `Low`) tied to repro evidence vs. simulated judgment.

#### 6. Embodiment & Validation
- **What exists:** `keys_seq` / `press` / `drag` / `hold_drag` via Playwright with 1–2s discrete holds and post-step screenshots.
- **Gaps:**
  - **Choppy, non-continuous steering:** Move-then-look creates artificial doorframe snags and slow 3D exploration that can conflate *agent capability limitations* with *real game control bugs*.
  - **No spatial memory representation:** Camera yaw, room topology, and visited doorways aren't tracked as an imperfect human spatial sketch.
  - **Zero audio perception:** Background music, ambient cues, interaction chimes, and missing/broken audio files are completely invisible to both player and observer.
  - **No latency separation:** Total run duration mixes cloud/local LLM inference latency (`think_time_ms`) with actual browser frame/load performance (`game_time_ms`, frame times, rAF jank).
  - **No human input record/replay:** There is no way to record Patrick (or a tester) playing a 5-minute segment in Chrome and replay/compare human trajectories, turn rates, dwell times, and interaction timings against synthetic personas.

#### 7. Implementation Constraints
- **What exists:** Single-browser Playwright daemon on Beastmaster, local GPUs (RTX 3090 + RTX 4060 Ti), local `llama-server` + `nomic-embed-text`, zero paid external QA services.
- **Gaps:** None structurally — we only need to enforce strict adherence (keep single Chrome instance, pin Chrome to the spare RTX 4060 Ti when desired, do not interrupt active runs, do not modify game code).

---

## 4. Corrected architecture and integration

**Release decision:** approve Phase 1 only once the active playtest is complete. Do not authorize Phases 2–4 automatically. Reuse the existing controller instead of replacing it. Publish implementation work on isolated branches; do not alter a live browser or game save mid-run.

### A. Hard player/observer capability boundary (P0)

- Player process receives rendered screenshot pixels, human-equivalent keyboard/mouse/touch actions, waits and only independently validated audible cues when available. Displayed HUD text is observable through pixels; extracting DOM text or coordinates is privileged. No state dumps, selectors, debug warps, raw console, hidden save state, FPS or source.
- Observer process reads telemetry, screenshots and action outcomes. It may access game state and source for diagnosis, but has no gameplay-driving credentials and never sends puzzle solutions, hints or inferred hidden state to the Player.
- The parent/controller may start/stop runs; it must never mix the privileged observer report into player context or conversation history. Store observer traces separately from sanitized player traces. Use distinct processes, scoped capabilities/credentials and file permissions (or an equivalent enforceable execution sandbox). Merely naming routes /player and /observer does not enforce isolation on a shared host.
- Player interface allowlist: screenshot, key/button down/up, pointer movement, wheel, touch and wait. Deny all unknown operations, including arbitrary JS evaluation, storage writes, DOM inspection, host filesystem/console access, direct CDP, legacy endpoint bypass and observer read access. Explicitly test both valid and invalid capabilities. If the player runs as an unrestricted shell agent, do not claim blindness.
- New sessions reset player memory, agent conversation/context and local gameplay profile. Lore background is an explicit independent input (Begin, Book One, Both); knowledge earned in one route cannot enter another. The observer preserves evidence across runs but may not brief a subsequent player from it.

### B. Evidence-first QA (P0)

Retain the existing QA-001…QA-027 queue. Add the following fields without renumbering or deleting previously reported incidents:

| Field | Requirement |
|---|---|
| Finding class | Confirmed technical defect; probable usability issue; narrative comprehension issue; player experience concern; agent capability limitation; requires human validation |
| Confidence | High / medium / low plus evidence rationale; distinguish reproducibility from impact |
| Evidence | Stable run ID, room/world/door, screenshot or replay pointer, observed action, expected/actual, timestamp; link related tickets |
| Epistemic basis | Verified observation or fact versus simulated judgment, with distinct fields when both occur |
| Player experience dimension | Only relevant categories, with positive and negative examples where available; N/A is valid |
| Human validation | Not required / pending / confirmed / contradicted; keep human evidence distinct from synthetic evidence |
| Status | Open / investigated / fixed / verified / won't fix; retain change and regression evidence |

An agent stall is not a confirmed game defect. Diagnose whether the game failed, the affordance was misunderstood, the action was not actually sent, inference latency altered the outcome, or the controller lacked skill. For a technical issue, reproduce with deterministic inputs or independent observation where possible. For usability or narrative issues, capture player-facing evidence and confirm with real people where practical. Keep one observed incident linked to multiple candidate interpretations until resolved; don't double-count it.

**Cognitive walkthrough at meaningful beats:** room arrival, new objective, consequential choice, puzzle failure/retry, hint usage, world shift, abandonment or completion. Ask only the relevant questions: does the player understand the goal, notice and recognize possible actions, anticipate their effect, receive legible feedback, understand meaningful choice consequences, and experience intended challenge rather than poor communication? Log compact observations; do not force six answers and ten ratings at every screen or interrupt steering to generate prose.

**Player Experience Inventory:** use ease of control, goals/rules, progress feedback, challenge, audiovisual appeal, curiosity, immersion, autonomy, mastery and meaning as a qualitative taxonomy. This is not a validated PXI score when a model fills it out; reserve validated questionnaire scores for actual humans using the original scale as designed. Report unknowns (e.g., no audio perception) rather than inventing ratings or emotions. The observer may map evidence to categories asynchronously, away from the player's decision loop.

### C. Integrate Cranbrook-derived manual screenshot QA (new, independent P0 workstream)

The implementation exists in [Templu PR #1](https://github.com/pbchrist/templu/pull/1), branch `qa/human-screenshot-reporter`, initial commit `a98d222c4d6baaa6a6192e3d3d5cb3ffe4c14f79`. It adapts [Cranbrook's verified QA pin workflow](https://github.com/pbchrist/cranbrook-rpg/blob/main/art/PLAYBOOK.md#L161) (original [commit 0083d26](https://github.com/pbchrist/cranbrook-rpg/commit/0083d26e2ee1be399570150ef25716c72902b5b6)). No additional repository or paid service is needed.

| Component | File / contract |
|---|---|
| Opt-in reporter entry | `index.html` loads the module only when the query includes `qa=1` |
| Screenshot reporter | `js/qa-reporter.js`: Report a problem, authorized browser-tab capture or pasted/uploaded screenshot, frozen image, multiple location pins, notes, category/severity, local numbered tickets |
| Evidence persistence | Browser IndexedDB scoped to origin/profile; JSON schema `templu.qa.v1`, image, normalized and pixel coordinates, room/world/door context, timestamp |
| Repo import | `tools/import_human_qa.py` creates `playtests/human-qa/README.md`, `tickets.json` and JPEG evidence with deduplicated HQA identifiers |
| Usage | `docs/HUMAN-QA-REPORTER.md` |
| Browser regression | `tests/qa-reporter.spec.cjs` (deterministic fixture; full game staging validation remains separate) |

**Human workflow:** open a staging/test build with `?qa=1`; walk through normally; click Report a problem; capture the Templu tab or paste/upload a screenshot; mark exact points, describe and save each issue; return to gameplay; export. On the repository workstation run:

```sh
python3 tools/import_human_qa.py /path/to/templu-qa-YYYY-MM-DD.json
```

This produces a durable human QA queue; review and commit it on a QA branch. Do not put secrets or GitHub tokens in browser code. Do not commit private screenshots into the public repo. Screen-relative pin coordinates are not game-world coordinates; capture context identifies room/world/door, and pasted historical screenshots may need context correction. Keep the exported image and normalized coordinates together so a reviewer can locate the mark.

**Unify evidence, not IDs:** existing automated QA-* IDs and native human HQA-* IDs remain stable and separate to avoid collision. The observer links matching defects by room/world/action/evidence and annotates cross-references, rather than overwriting independent human reports. Extend human queue processing to apply the same finding-class, confidence, fact/judgment, PXI and regression schema described above; imported manual entries are independent observations, not automatically verified defects. The initial importer implements its own persistent queue and deduplication, not automatic merging into legacy QA Markdown or automatic GitHub uploads.

**Release gate:** syntax and importer tests are verified for the initial reporter code. A real browser smoke test on an isolated staging instance must pass: normal URL unchanged, ?qa=1 reporter appears, capture or upload works and image is nonblank, pins map correctly after resizing, two tickets save and persist after reload, JSON exports with both images/points, repeat import deduplicates, Back to game returns focus, and current game/save is unaffected. Test capture permission cancellation and clipboard/upload fallback. If the browser fixture cannot run, leave reporter deployment pending and publish the spec and code branch only. A fixture test is not a full WebGL playthrough.

**Exception to read-only instrumentation:** the opt-in reporter is the sole approved test-facing UI module in the game repo. It is for human spot checks and is never activated in ordinary player runs. It does not write gameplay saves, influence puzzles, expose hidden solutions, or add debug shortcuts. All privileged machine telemetry remains in the external observer. Do not conflate manual reporter with automated player perception.

### D. Human calibration before advanced personas (P1)

Recruit a small initial set of consenting human testers with varied gaming experience and lore familiarity. As a practical pilot, aim for 3–5 independent first-time sessions over the opening/one representative puzzle, using the existing build and ordinary laptop controls. This is not a statistically representative sample; increase coverage when decisions require stronger evidence.

- Record browser input event timestamps, visible room transitions, attempts, routes, hint usage, dialogue coverage, delays and abandonment. Use consent and opt-in capture; redact private inputs, never record outside Templu.
- Use retrospective interview or light non-leading questions at natural breaks (what did you think your goal was, what did you expect this to do, what surprised/confused you?). Do not teach the solution during baseline.
- Have testers use the manual screenshot reporter for salient defects, or an observer record them independently. For a pristine baseline, run without visible reporter or report retrospectively so the overlay doesn't change behavior.
- Replay test segments with the same starting save, viewport, clock/input conditions and build where practical. Browser/WebGL behavior is not universally deterministic; report divergence, seed/state/version and timing rather than guaranteeing exact room transitions from every trace.
- Compare synthetic and real player traces on action/tactical/strategic levels: retry distributions, backtracking, hints, dwell time excluding model waits, goal abandonment, optional interaction and missed cues. Use actual human-human variability as a calibration reference. Report raw examples and denominators.
- Maintain at least one held-out human route or tester for later evaluation to avoid tuning to a single trace. Early pilots guide design; they don't prove broad human fidelity.

### E. Lightweight behavioral personas and cognitive state (P1/P2)

Start with persistent, explicit player preferences and a small observation-derived state: current goal, observed affordances, recent actions, beliefs with evidence and confidence, visited locations and unresolved hypotheses. A bounded history and simple retrieval are sufficient for the first experiment. Do not build embeddings, complex decay, salience models, spatial graphs or artificial emotional simulation unless baseline evidence shows the lightweight approach cannot reproduce the relevant behavior.

The five requested archetypes remain distinct from lore backgrounds:

| Persona | Intended tendency (test hypothesis, not measured human trait) |
|---|---|
| First-time casual | Follows obvious goals; checks hints earlier; abandons persistently unclear tasks |
| Experienced adventure gamer | Tests plausible mechanics and alternate routes; selectively uses hints |
| Narrative explorer | Prioritizes narrative dialogue, character motives and optional discoveries |
| Impatient | Skims, dislikes repetitive actions, quits or reroutes earlier |
| Methodical completionist | Thorough exploration and retries within finite tolerance |

Use actual policy knobs (attention/scan strategy, retry and hint tendencies, dialogue depth, exploration, willingness to stop) rather than role-play adjectives. The earlier fixed retry counts, two-minute abandonment and contrast threshold are uncalibrated hypotheses; replace them with adjustable, documented ranges based on real traces. Do not pretend all pixels are noticed; vary observation focus and scanning using plausible human constraints, not indiscriminate random errors. Do not suppress low-contrast text based on hidden DOM measurements. Permit uncertainty, plausible errors, revision, curiosity and quitting as valid outcomes. Do not require that a playthrough intentionally makes a mistake or abandons a goal to pass.

Only if lightweight observations fail: test an isolated memory retriever (existing local embeddings where useful) against simple recency retrieval and held-out traces. Require measurable improvement in remembered clues, spatial recovery and reduced knowledge contamination, not merely an increasingly elaborate memory module. No assumption that embeddings simulate human memory.

### F. Separate timing, motor control and audio (P0 measurement; P2 improvements)

- Measure browser load/transition duration, long tasks, frame time p50/p95/p99 in milliseconds and missed frames independently from model response latency, input dispatch delay, intentional dwell and real wall-clock elapsed. FPS is derived from frame times; don't label frame-time percentiles as FPS percentiles. Report render workload while the model waits rather than pretending a live browser pauses during inference. For comparable benchmark scenarios, replay agreed inputs independently of inference and report both timing tracks.
- Use 4060 Ti for isolated browser testing only after measuring GPU headroom and actual process utilization; do not evict existing models or stop the current 3090 playtest. RTX 4060 Ti still is not a normal integrated laptop. Test actual MacBook/ordinary laptop and Android separately at realistic viewport/DPR/device settings. CPU throttling cannot accurately emulate laptop GPUs.
- Profile whether existing local model endpoints support the required visual input, actual end-to-end latency, concurrent inference memory and screenshots per second. A text-only Qwen model cannot consume raw pixels without a separate perception component. No fixed target of 200–350ms model calls is approved without benchmark evidence.
- First use short interruptible input chunks and feedback between actions, safe key-release on interruption, and a simple low-latency controller. Consider a learned vision/action controller only if the simpler baseline fails on representative steering tasks. Keep deliberate strategic judgment separate from motor control. Compare real movement traces, not just speed.
- Audio telemetry can confirm playback events, failed assets and mute/volume state; it cannot prove a sound was audible or identify musical affect. Instrument observer only; use actual captured output (with consent and suitable local analysis) or human verification before feeding perceived sound cues to the player. Do not reveal track names, internal event IDs or narrative labels unavailable to a human. If audio unavailable, mark auditory findings unknown.
- Treat frame drop causes as hypotheses until profiled. A clean-load versus cross-room differential is evidence of accumulated cost, not proof of a particular memory leak. Test iframe count, heap/GPU resource proxies, render-loop multiplicity, draw calls, frame time, and return-to-room vs fresh load. Compare on normal hardware.

---

## 5. Revised sequencing, gates and acceptance criteria

Effort is a provisional engineering estimate, not authorization for a multi-day build. Phase 1 may be small if interfaces are already separable; hard capability isolation may require more than endpoint splitting. Stop and report if the assumptions fail.

| Phase | Scope | Pass / fail acceptance gate |
|---|---|---|
| **0: Protect live run and baseline** | Finish active Door 1–3 run; snapshot harness source/config and commit durable controlled version; retain raw traces/queue, freeze known baseline. | Existing test is uninterrupted; no gameplay/source/save changes; prior reproduction evidence remains accessible; isolated test port/profile allocated. |
| **1A: Evidence and capability separation** | Separate player/observer execution scopes; allowlisted player surface; trace clock separation; six-class evidence schema, confidence, targeted judgment checkpoints. | Unauthorized requests to storage/FPS/eval/observer/log files/CDP/legacy routes fail from actual player principal; successful screenshot/input returns only allowed data. Fresh independent run lacks prior puzzle answers. Reclassify five real QA entries without changing their IDs; distinguish agent fault and game fault. Synthetic inference delay is separately measured, while an independent replay verifies render metrics against controlled baseline. |
| **1B: Human reporter release** | Review and test Cranbrook-derived opt-in reporter independently on staging. | Opt-in/no-op normal mode, authorized capture or upload, two pins, persistent queue, export and repeat import deduplication, resume focus, no gameplay/save changes. Existing agent QA queue preserved and human findings cross-linked. No production activation until browser test passes; no current run interruption. |
| **2: Human pilot + lightweight personas** | Human input record/replay and independent reports; 3–5 pilot sessions; small state + calibrated behavioral knobs; compare same segment in independent synthetic runs. | Capture and playback evidence is reviewable; distinguish real elapsed time from model delay; report recorded events and divergence. Persona differences visible in choice/attempt/hint/exploration distributions, not prose alone; compare against real human variability. Qualitative judgments evidence-tagged, not presented as validated PXI scores. |
| **3: Conditional cognition and motor improvements** | Only after Phase 2 evidence, benchmark retrieval, short-tick control and model/vision availability; try advanced state/embedding or sensory controller only if needed. | Demonstrate held-out behavioral improvement with no increased privilege leakage and acceptable measured latency/VRAM; no arbitrary 50% claim without denominator and baseline. Fail safely and revert when no gain. |
| **4: Conditional audio / regression** | Add actual audio observability and validated cues where required, and build fixtures for independently reproduced defects. | Capture missing/broken playback and validate audible cues with real output/human evidence; no hidden event labels. Each fixed defect has regression evidence where feasible and QA queue records verification. |

**Immediate authorization:** Phase 0 and Phase 1 design, after the existing playthrough finishes. Phase 1B is independent of harness changes and may be tested on an isolated machine/instance. Phase 2 onward requires the Phase 1 results and a decision. Do not start an eight-to-eleven-day engineering program by default.

## 6. Research basis (no further literature review required)

- [Cognitive Walkthrough](https://www.nngroup.com/articles/cognitive-walkthrough-workshop/) — objective, action recognition, association with desired result and feedback.
- [Automated Playtesting with Procedural Personas](https://arxiv.org/abs/1802.06881) — diverse synthetic play styles; archetypes need calibration.
- [Player Experience Inventory](https://playerexperienceinventory.org/instrument) and [user guide](https://playerexperienceinventory.org/docs) — ten dimensions; original scale validated for humans, not synthetic judgments.
- [Games User Research Methods](https://gamesuserresearch.com/games-user-research-methods/) — independent observation, non-leading probes and potential effects of think-aloud.
- [Foreseeing Meaningful Choices](https://www.cs.uky.edu/~sgware/reading/papers/cardonarivera2014foreseeing.pdf) — perceived agency and foreseeable differences in narrative outcomes.
- [Mind the Sim2Real Gap](https://arxiv.org/abs/2603.11245) — evidence of overly cooperative/positive simulated users in interactive agent evaluation; not a Templu-specific study.
- [GameWorld](https://github.com/gameworld-project/GameWorld) and [Cradle](https://github.com/BAAI-Agents/Cradle) — architectural references for browser interaction and embodied reasoning, not validated substitutes for human experience.
- [Cranbrook QA playbook](https://github.com/pbchrist/cranbrook-rpg/blob/main/art/PLAYBOOK.md#L161) — operational precedent for pin-to-ticket reporting. The adapted reporter adds screenshots and browser-local persistence.

## 7. Non-negotiable guardrails

- Existing active playthrough and production save remain untouched; no restart, GPU reallocation, or live deployment without an explicit safe window.
- No new paid tools or paid services; existing Grok/model expenses are not assumed to be zero. Minimize model calls; observers assess offline/batched where practical.
- Preserve existing gameplay code; opt-in screenshot reporter is the scoped exception only. No developer hints or privileged APIs on the blind player side.
- No hidden telemetry/solutions in player context even at agent handoffs; verify the isolation boundary using adversarial tests.
- Do not equate completion, synthetic emotions, or a fluent explanation with actual user experience. Maintain verified fact / simulated judgment / human observation separation.
- Manual reporter is additive: use its human evidence to calibrate independent automated QA. Export/import is deliberate and reviewable, not an automatic public upload.
- Keep production and active runs on their existing builds until verified release; use isolated staging, exact commit IDs and regression evidence.
- Record implementation state, benchmark result, limitations, and exact commit/PR URL in GitHub. Do not label pending browser or live tests as passed.
