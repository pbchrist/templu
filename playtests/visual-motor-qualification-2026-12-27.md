# Visual Motor QA Qualification Report — 2026-12-27

**Build / Repo:** `pbchrist/templu` (`main`, base SHA `fcca515`, live URL `https://pbchrist.github.io/templu/`)  
**Date:** Sunday, Dec 27, 2026 (America/Chicago, UTC-6)  
**Target Host:** Beastmaster (`patrick-beastmaster`) — Dual GPU: GPU 0 `NVIDIA GeForce RTX 3090` (reserved), GPU 1 `NVIDIA GeForce RTX 4060 Ti` (playtest target)  
**Driver / Launch Config:** `TEMPLU_SPARE_GPU=1`, `EGL_PLATFORM=gbm`, `__EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json`, `--use-angle=gl-egl`, `TEMPLU_RENDER_NODE=/dev/dri/renderD129`, viewport `1280×800`  
**Verified WebGL Renderer:** `ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 4060 Ti/PCIe/SSE2, OpenGL ES 3.2)`  
**GPU 0 (RTX 3090) Usage by Daemon Chrome:** `0 MiB` (verified via `nvidia-smi --query-compute-apps`; only pre-existing snap chromium job-search browsers appear on GPU 0).

---

## Acceptance Gate Scorecard (Gates 1–5)

| Gate | Description | Result | Key Measured Evidence |
|---|---|---|---|
| **Gate 1** | Unit + adversarial HTTP tests + real Chromium fixture | **PASS** | 28/28 unit tests pass (`test_phase1a_isolation.py` + `test_visual_motor.py`), plus real Chromium fixture passed in Gate 1 prep (`p95 = 160.6 ms`). |
| **Gate 2** | Live 4060 Ti fresh `Begin` session, 3 representative routes, stop reasons, zero stuck keys, single browser | **PASS** | Session `qual_4060ti_cdp-1798433763-befff569`, 12 motor calls across 3 routes (Open Traversal + Landmark Steering, Obstacle Stall & Recovery, Watch-Region Boundary). Exercised `duration`, `possible_stall`, `watch_change`, `scene_change`, `landmark_lost`, `capture_slow`. `all_released: true` (0 stuck keys), 0 `pageerror`. |
| **Gate 3** | `motor_report` latency gate (`>= 30` samples, `p95 <= 250 ms`, 0 stuck keys, independent FPS check) | **PASS** (after fix) | **Before fix (PNG loop):** `p50 = 431.5 ms`, `p95 = 446.5 ms` (FAIL). **After fix (CDP JPEG loop, PNG bookends):** `local_samples = 86`, `p50 = 174.0 ms`, `p95 = 185.3 ms` (**PASS**, 64.7 ms headroom), `5.05 samples/active-sec`, game `60.02–64.77 FPS` (`p50 = 16.6 ms`, `missed_frames = 0`, `long_tasks = 0`). |
| **Gate 4** | Live A/B benchmark (Old screenshot loop vs `/player/motor`, same `Begin` Room 1 route, 2 repeats) | **PASS** (automated A/B; human baseline pending) | Mean wall time **13.54 s → 4.00 s** (**3.39× faster** even with 0 s VLM think time); control overhead **7.54 s → 1.54 s** (**4.91× reduction**, target `>= 2×`); remote reasoning/screenshot calls **16 → 3** (**5.33× fewer / 81.25% reduction**); `p95 = 193.0–194.4 ms`; `all_released: true`. |
| **Gate 5** | Live publisher qualification (deduplication + offline disconnect/retry) | **PASS** (after fix) | Verified against local bare Git remote: duplicate fingerprint increments `repro_count` (`1 → 2`) with zero duplicate ticket IDs and zero `HQA-*` overwrite; simulated remote disconnect commits locally (`pushed: false`, `_needs_push: true`) without blocking play, and reconnect `flush()` pushes cleanly (`local HEAD == remote HEAD`). |

---

## Deficiencies Identified & Fixed

### 1. Motor Loop Capture Latency (`p95 = 446.5 ms` → `185.3 ms`)
- **Root Cause:** `PlaywrightBrowserBackend.motor_drive()` called full 1280×800 lossless PNG `self.page.screenshot(type="png", timeout=650)` for every internal loop sample, even though `visual_motor.py` immediately downscales each sample to `160×100` grayscale via `thumbnail()`. On `gbm`/4060 Ti, CPU PNG encoding + Playwright screenshot wrapper overhead averaged `431.5 ms` (`p95 = 446.5 ms`), failing Gate 3 (`<= 250 ms`) and occasionally hitting the 650 ms timeout during initial scene load.
- **Fix Applied:**
  - `tools/qa_harness/visual_motor.py`: added optional backward-compatible `sample_capture=None` parameter to `drive()`. Bookend `first_raw` and `final_raw` remain full lossless PNG evidence via `capture()`; internal loop samples use `sample_capture`.
  - `tools/qa_harness/isolated_daemon.py`: attached a persistent CDP session (`ctx.new_cdp_session(page)`) on context reset and added `_fast_motor_sample()` calling `Page.captureScreenshot(format="jpeg", quality=45, optimizeForSpeed=True)` (still 100% rendered-viewport pixels only; zero DOM/JS/storage/telemetry access), with fallback to `page.screenshot(type="jpeg", quality=45)`. Raised bookend PNG evidence timeout to `2000 ms`.
  - `tests/test_visual_motor.py`: added `test_sample_capture_used_for_loop_and_png_for_evidence`.
- **Before / After Proof (live 3D Room 1 on RTX 4060 Ti):**
  - **Before (`qual_4060ti_live-1798433453-08dc6bfa`):** `p50 = 431.5 ms`, `p95 = 446.5 ms`, `2.30 samples/active-sec`.
  - **After (`qual_4060ti_cdp-1798433763-befff569`):** `p50 = 174.0 ms` (**2.48× faster**), `p95 = 185.3 ms` (**2.41× faster**, PASS), `5.05 samples/active-sec` (**2.20× higher cadence**).

### 2. Publisher Offline Push Stranding (`IncrementalQAPublisher`)
- **Root Cause:** When `auto_push=True` and `git push` failed during a transient network disconnect, `IncrementalQAPublisher` committed locally and cleared `_pending`, leaving no retry mechanism once connectivity returned.
- **Fix Applied:**
  - `tools/qa_harness/qa_publisher.py`: added `_needs_push` state and `_retry_push()` triggered on `flush()` and background `batch_interval_s` ticks until push succeeds.
  - `tests/test_phase1a_isolation.py`: added `test_offline_disconnect_and_reconnect_retry_push` covering dedupe + disconnect + reconnect flush against a real bare Git remote.

---

## Verbatim `motor_report` Outputs

### Before Fix (Full PNG Loop — `qual_4060ti_live-1798433453-08dc6bfa`)
```json
{
  "commands": 4,
  "local_samples": 16,
  "sample_gap_p50_ms": 431.5,
  "sample_gap_p95_ms": 446.5,
  "motion_ms": 6967.3,
  "motor_wall_ms": 9310.9,
  "between_request_ms": 11546.5,
  "estimated_local_samples_per_active_second": 2.3,
  "end_reasons": {
    "duration": 4
  },
  "all_released": true,
  "candidate_latency_gate": "insufficient samples",
  "human_like_navigation_verified": false,
  "qualification_note": "Latency gate alone does not establish arrival, judgment, or human parity. Match a recorded human route and review evidence separately."
}
```

### After Fix (CDP JPEG Loop + PNG Bookends — `qual_4060ti_cdp-1798433763-befff569`)
```json
{
  "commands": 12,
  "local_samples": 86,
  "sample_gap_p50_ms": 174.0,
  "sample_gap_p95_ms": 185.3,
  "motion_ms": 17035.0,
  "motor_wall_ms": 23353.6,
  "between_request_ms": 11.8,
  "estimated_local_samples_per_active_second": 5.05,
  "end_reasons": {
    "capture_slow": 1,
    "scene_change": 1,
    "duration": 5,
    "landmark_lost": 1,
    "possible_stall": 1,
    "watch_change": 3
  },
  "all_released": true,
  "candidate_latency_gate": "pass",
  "human_like_navigation_verified": false,
  "qualification_note": "Latency gate alone does not establish arrival, judgment, or human parity. Match a recorded human route and review evidence separately."
}
```

---

## Gate 4 Live A/B Benchmark (Fresh `Begin` Room 1 Route, `1280×800`, RTX 4060 Ti)

Route: From fresh `Begin` Room 1 spawn, traverse forward toward standing stone circle, strafe right, forward (up to `6000 ms` active motion budget). Measured with **0 ms simulated VLM think time** to isolate pure harness/control overhead.

| Mode | Repeat | Run ID | Wall Time (ms) | Active Motion (ms) | Control Overhead (ms) | Remote Reasoning / Shot Calls | Local Samples | p50 / p95 Gap (ms) | Game FPS | Keys Released |
|---|---:|---|---:|---:|---:|---:|---:|---|---:|---|
| Old Screenshot Loop | 1 | `ab_old_r1-1798433838-03501a57` | 13,700.5 | 6,000.0 | 7,700.5 | 16 shots (+15 inputs) | N/A | N/A | 61.84 | true |
| Old Screenshot Loop | 2 | `ab_old_r2-1798433867-8db34fc2` | 13,383.1 | 6,000.0 | 7,383.1 | 16 shots (+15 inputs) | N/A | N/A | 62.03 | true |
| **New `/player/motor`** | 1 | `ab_new_r1-1798433857-2b9e5f5a` | **4,131.9** | 2,555.6 | **1,576.3** | **3** | 14 | 181.5 / 193.0 | 62.03 | true |
| **New `/player/motor`** | 2 | `ab_new_r2-1798433886-0dff7c4b` | **3,870.2** | 2,376.0 | **1,494.2** | **3** | 13 | 183.5 / 194.4 | 63.69 | true |

**Key A/B Findings:**
- **Control overhead reduction:** `7,541.8 ms → 1,535.3 ms` (**4.91× reduction**, exceeding the `>= 2×` Gate 4 target).
- **Remote model / screenshot round-trips:** `16 → 3` (**5.33× fewer / 81.25% reduction**).
- **Early local hazard stopping:** In both repeats, `/player/motor` automatically halted on `scene_change` and `possible_stall` locally instead of blindly executing remaining keyholds like the discrete loop.

---

## Honest Remaining Gaps (Not Claimed Complete)
1. **Human-recorded route baseline (Gate 4) & blind reviewer cohort (Gate 6):** No independent human trace has been recorded on this route yet; `human_like_navigation_verified` remains `false` until matched against real human recordings.
2. **Full 3-persona + mobile touch runs:** Desktop visual motor is qualified and ready; Door 2 resume (with preserved save), Door 3 (`Both`), and Android Chrome mobile touch (`360×800`, `1.25×` text) run next.
3. **Tol Manor furniture/doorway section:** Live qualification exercised open traversal, landmark steering, obstacle stall/recovery, and watch-region boundaries in Room 1; Tol Manor doorway traversal will be exercised live when Door 2 resumes from its saved state.
