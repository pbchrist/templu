# Templu — Human-Faithful QA and Player Judgment Specification

**Date:** December 27, 2026  
**Repository:** `pbchrist/templu`  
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

Every gap above can be closed by **extending `/tmp/templu-playtest/daemon.py` and existing Beastmaster local resources** (RTX 3090, RTX 4060 Ti, existing `llama-server` + `nomic-embed-text-v1.5` on `127.0.0.1:8081`) with **zero new frameworks, zero paid services, and zero gameplay code modifications**.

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

### Summary Gap Matrix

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

## 4. Proposed Architectural Changes

All changes extend the existing `/tmp/templu-playtest/` Python/Playwright harness (relocated to a durable repo/tool folder when approved) with zero new frameworks and zero paid services.

### A. Split `daemon.py` into Dual Surfaces: Blind Player API vs. Privileged Observer API
- **Player surface (`POST /player/*`):**
  - Allowed ops ONLY: `screenshot` (JPEG/PNG viewport pixels only — **no** `ui.buttons`, **no** `visibleText`, **no** `recent_errors`, **no** `storage`, **no** `fps`), `input` (`key_down`, `key_up`, `mouse_move`, `mouse_down`, `mouse_up`, `wheel`, `touch_tap`, `touch_drag`, `wait_ms`), and optional filtered audio cue captions (only what a human ear would hear).
  - **Hard architectural block:** Player requests physically cannot invoke `storage`, `fps`, `eval`, or read `console.log`.
- **Observer surface (`POST /observer/*` — separate process/agent):**
  - Read-only telemetry stream per step: `console.*`, `pageerror`, `http_error`, `requestfailed`, `localStorage` diffs, `performance.now()` + `requestAnimationFrame` frame-time histogram (`p50`/`p95`/`p99` FPS), WebGL `renderer.info` / iframe count, audio element/Web Audio state, and paired screenshots + player action timestamps.
  - Clock separation built into every event record: `action_start_ts`, `action_end_ts`, `game_render_ms`, `inference_think_ms` (explicitly excluding LLM wait time from game latency metrics).

### B. Cognitive State & Imperfect Memory Module (`player_mind.py`)
- Per-run isolated JSON state file (`runs/<run_id>/mind.json`, wiped clean on every `new_session` — zero shared summary across independent runs):
  - `perceived_salience`: Attention filter driven by persona profile (e.g., ignores low-contrast HUD elements `< 3:1` contrast or peripheral text on first glance; notices them only if actively scanning or stuck).
  - `working_memory` (bounded FIFO, e.g., 5–7 active items) + `long_term_memory` (indexed via Beastmaster's existing local `nomic-embed-text` at `127.0.0.1:8081` with recency/salience decay so older room details can fade or blur naturally).
  - `beliefs` & `hypotheses`: Explicit `{ claim, confidence, source_step, status: active | revised | abandoned }` records — allowing wrong theories, reconsideration, and objective abandonment.
  - `spatial_sketch`: Imperfect room-to-door node graph built strictly from rooms the player walked through (no coordinate cheating).

### C. Parameterized Behavioral Persona Engine (`personas.json`)
Five persistent persona configs that directly parameterize the player decision loop (not just system-prompt adjectives):

| Persona | Max Retries / Puzzle | Hint Hesitation | Dialogue Read Depth | Exploration Breadth | Quit / Abandon Trigger | Attention Filter |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. First-time casual** | 3 | Low (checks Hint early) | Medium | Narrow (follows obvious path) | Abandons unclear beat after ~2 min stuck | Misses subtle/low-contrast UI |
| **2. Experienced adventure gamer** | 6 | High (avoids Hint) | High | Wide (tests edges/items) | Backtracks & re-hypothesizes before abandoning | High visual affordance scanning |
| **3. Narrative-driven explorer** | 4 | Medium | Full (exhausts all NPCs/lore) | Medium–Wide (story landmarks) | Frustrated when lore contradicts mechanics | Strong text/story recall, weaker spatial |
| **4. Impatient, low-tolerance** | 2 | Immediate or skips | Skims / rapid-clicks | Minimal (beelines) | Quits or skips after 2 failed attempts / slow walk | Misses fine print & buried clues |
| **5. Methodical completionist** | 8 | Very high | Exhaustive | Full (every room, both worlds) | Only abandons on proven softlock | Systematic sweep, tests wrong-order actions |

- **No compulsive optimization or fake RNG errors:** Mistakes emerge naturally from the persona's attention filter, bounded memory, and retry ceiling — never from injected random misclicks.

### D. Interaction-Point Judgment & 10-Dimension PXI Evaluator (`pxi_evaluator.py`)
- At every **meaningful interaction point** (room arrival, NPC dialogue, puzzle attempt/failure, hint press, world flip, room completion, or persona abandonment), the Player records a structured **Subjective Beat Check** (6 judgment questions: objective clarity, action recognizability, consequence legibility, feedback sufficiency, narrative meaning, challenge-vs-communication).
- The independent **Observer** maps each beat + telemetry into the **10 PXI Dimensions** (*Ease of control, Clarity of goals, Progress feedback, Challenge, Audiovisual presentation, Curiosity, Immersion, Autonomy, Mastery, Meaning*), recording:
  - Both **positive** and **negative** gameplay evidence (screenshot + step ID + player quote).
  - Strict epistemic tagging: `FACT` (verified from telemetry/DOM/pixel/repro) vs. `SIMULATED_JUDGMENT` (inferred from persona cognition).

### E. Upgraded QA Queue Schema (6-Class Taxonomy + Confidence)
Extend the existing `playtests/templu-*.md` schema (preserving full backward compatibility with `QA-001`..`QA-027`) by adding:
- **`Finding Class`** (exactly one of the 6 required classes):
  - `Confirmed technical defect`
  - `Probable usability issue`
  - `Narrative comprehension issue`
  - `Player experience concern`
  - `Agent capability limitation`
  - `Finding requiring human validation`
- **`PXI Dimension(s)`**: One or more of the 10 PXI categories.
- **`Epistemic Basis`**: `Verified Fact` vs. `Simulated Subjective Judgment` (or `Both — separated`).
- **`Confidence`**: `High` / `Medium` / `Low` with rationale.

### F. Embodiment, Passive Audio Tap & Human Input Record/Replay
1. **Continuous micro-steering loop (`steer_loop.py`):** Replace coarse 1.5–2.0s blind holds with short `200–350ms` continuous control ticks (overlapping `W` + small mouse-look deltas) driven by Beastmaster's local inference (`llama-server` on RTX 3090/4060 Ti) for low-latency navigation, escalating to a deeper reasoning model only at puzzle/dialogue decision beats.
2. **Passive Audio Tap (`audio_probe.js` injected via `add_init_script` on Observer side):** Wraps `HTMLMediaElement.prototype.play`, `AudioContext`, and Web Audio buffer/oscillator creation to log active audio tracks, volume/mute state, playback errors, and sound-event timestamps without altering gameplay. Observer receives full audio telemetry; Player receives only human-audible cue events (e.g., `[sound: chime]`, `[music: tense_loop]`, `[silence]`).
3. **Human Input Recorder & Replayer (`record_human.py` / `replay_trace.py`):**
   - Launches a single headed Chrome window on demand for Patrick (or a human tester) with an injected lightweight event listener capturing timestamped `keydown`/`keyup`, `pointermove`/`pointerdown`/`pointerup`, `wheel`, and room-transition markers to `traces/human_<session>.jsonl`.
   - Replayer feeds the exact human trace back through Playwright to produce side-by-side comparison metrics against synthetic personas: time-per-room, retry count, camera smoothness, interaction timing, and where humans vs. synthetic personas stall.

---

## 5. Estimated Complexity & Acceptance Criteria

| Workstream | Est. Effort | Complexity | Concrete Acceptance Criteria (Pass / Fail) |
| :--- | :--- | :--- | :--- |
| **WS-1: Player / Observer API Split & Clock Separation** | 0.5–1 day | **Low** | (1) Player endpoint returns HTTP `403` on `storage`, `fps`, `console`, or `eval`. (2) Player receives screenshot pixels only (no `ui.buttons` coordinates or `innerText` dump). (3) Every trace event logs `game_render_ms` separately from `inference_think_ms`, verified by injecting a synthetic 3s inference sleep and confirming reported FPS/game-time is unaffected. |
| **WS-2: 6-Class Taxonomy, Confidence & PXI Queue Schema** | 0.5 day | **Low** | (1) Every new QA entry contains `Finding Class` (1 of 6), `Confidence`, `PXI Dimension(s)`, and separate `Verified Facts` vs. `Simulated Judgments` fields. (2) Re-classifying 5 sample findings from Door 1 cleanly separates technical defects (e.g., `QA-025`) from agent limitations (e.g., discrete doorway snags) and usability issues (`QA-023`). |
| **WS-3: Cognitive State & Imperfect Memory (`player_mind.py`)** | 1.5–2 days | **Medium** | (1) `mind.json` resets completely on `new_session`; cross-run leak test proves Run B has zero knowledge of Run A puzzle solutions. (2) Working memory respects bounded capacity and retrieval uses local `nomic-embed-text` (`127.0.0.1:8081`) with recency decay. (3) Logs show at least one explicit belief revision or objective abandonment on an ambiguous room without external hints. |
| **WS-4: 5 Behavioral Personas & Interaction-Point Judgment** | 1.5–2 days | **Medium** | (1) Running the *Impatient* persona vs. *Methodical completionist* on the same room produces measurably different retry counts, hint usage, dialogue coverage, and quit/continue decisions — not just different prose. (2) Every meaningful interaction beat emits all 6 judgment checks + 10-dimension PXI evidence (both positive and negative). |
| **WS-5: Human Input Recorder & Replayer** | 1.5–2 days | **Medium** | (1) A 3-minute human playthrough records clean timestamped keyboard/mouse events to JSONL without dropping frame rate >5%. (2) Replaying the trace deterministically reproduces the room transitions and outputs a comparison report (time-in-room, retry count, stall locations) against a synthetic persona run. |
| **WS-6: Continuous Micro-Steering & Audio Tap** | 2–3 days | **Medium–High** | (1) Micro-steering navigates Tol Manor's upstairs corridor and doorways without blind wall-bumping loops, cutting `Agent capability limitation` false positives by >=50% vs. baseline. (2) Observer logs all `<audio>` / Web Audio playback events and catches broken/missing audio assets; Player receives human-level sound cues only. |

---

## 6. Prioritized Implementation Plan

All phases preserve the single-browser Playwright architecture on Beastmaster, require **zero paid services**, do **not** interrupt the active Door 1–3 playtest, and do **not** modify Templu's gameplay code.

### Phase 1 — Architectural Isolation & QA Schema Upgrade *(Highest ROI, ~1 day)*
1. Split `/tmp/templu-playtest/daemon.py` into `/player/*` (pixels + input only) and `/observer/*` (telemetry, `localStorage`, FPS histograms, console/HTTP logs, WebGL/iframe counters).
2. Add strict `game_render_ms` vs. `inference_think_ms` clock separation to every logged step.
3. Upgrade the QA punch-list template to enforce the **6-class finding taxonomy**, **`Confidence`**, **10 PXI dimensions**, and explicit **`Verified Facts` vs. `Simulated Judgments`** separation.
4. Pin headless Chrome to Beastmaster's spare **RTX 4060 Ti** (`GPU 1`) so the RTX 3090 (`GPU 0`) remains dedicated to local inference.

### Phase 2 — Cognitive Fidelity, Judgment & Behavioral Personas *(Core Fidelity Leap, ~3–4 days)*
1. Implement `player_mind.py` (salience/attention filter, bounded working memory, local `nomic-embed-text` long-term memory with decay, explicit beliefs/hypotheses, imperfect room-graph spatial sketch, strict per-run isolation).
2. Implement `personas.json` with the 5 behavioral archetypes governing real loop parameters (retry ceiling, hint hesitation, dialogue depth, exploration breadth, abandonment triggers).
3. Wire the **6-question Interaction-Point Judgment** prompt + **10-dimension PXI Evaluator** into the Observer pipeline, capturing both positive and negative gameplay evidence.

### Phase 3 — Human Validation & Embodiment *(Ground-Truth Calibration, ~3–4 days)*
1. Build `record_human.py` and `replay_trace.py` to capture real human sessions on Beastmaster and benchmark synthetic personas against human baselines.
2. Replace coarse 1.5–2s `keys_seq` holds with a continuous `200–350ms` micro-steering loop using Beastmaster's local `llama-server` for reflex navigation, reserving heavier reasoning for puzzle/narrative beats.

### Phase 4 — Audio Perception & Continuous Regression *(Completeness, ~2 days)*
1. Add `audio_probe.js` to the Observer to monitor `<audio>` and Web Audio API cues, detect silent/missing audio defects, and feed human-audible cue summaries to the Player.
2. Run a full multi-persona calibration sweep (1 human trace + 5 synthetic personas across Door 1) to validate that findings flagged as `Probable usability issue` or `Player experience concern` align with real human friction points.

---

## 7. Non-Negotiable Guardrails
- **Never** modify Templu gameplay code or add test-only hooks inside the game repo; all instrumentation stays inside the external Playwright harness.
- **Never** expose Observer telemetry (`localStorage`, `fps`, `console`, DOM coordinates) to the blind Player context.
- **Never** treat puzzle completion as proof of good puzzle design — always evaluate via the 6 interaction-point judgment questions and 10 PXI dimensions.
- **Always** keep at most one headless Chrome instance open on Beastmaster and shut it down cleanly between runs.
