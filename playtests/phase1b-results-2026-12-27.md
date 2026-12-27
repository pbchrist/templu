# Phase 1B — Live Verification Results (2026-12-27)

Build: https://pbchrist.github.io/templu/ and https://pbchrist.github.io/templu/?qa=1
Machine: Beastmaster, headless Google Chrome for Testing 148, one instance at a time.
GPU: RTX 4060 Ti (GPU 1), selected with `DRI_PRIME=1` + ANGLE Vulkan.
WebGL renderer: `ANGLE (NVIDIA, Vulkan 1.4.312 (NVIDIA NVIDIA GeForce RTX 4060 Ti (0x00002805)), NVIDIA)`.
Default EGL/Vulkan without `DRI_PRIME=1` landed on the RTX 3090.

No gameplay code changed.

## Phase 1A regression
`tests/test_phase1a_isolation.py`: 12/12 passed after rebasing onto `origin/main` (`bbbff8b`).

## ?qa=1 manual reporter — live 3D checks

| Check | Result | Evidence |
|---|---|---|
| Normal URL has no QA chrome (title + 3D) | PASS | p1b_01_normal_title.png, p1b_02_normal_3d.png |
| `?qa=1` shows reporter inside the 3D scene after Begin | PASS | p1b_04_qa_3d_reporter_button.png, p1b_05_qa_panel_open_3d.png |
| Capture game tab, nonblank | PASS (headless needed `--auto-accept-this-tab-capture`; captured 1280x800, ~65k colors) | p1b_06_capture_game_tab_result.png |
| Capture cancel falls back to upload/paste | PASS (cancel simulated by rejecting getDisplayMedia with NotAllowedError) | p1b_06b_capture_cancel_fallback.png |
| Upload screenshot, nonblank | PASS (1280x800, ~67k colors) | p1b_07_uploaded_screenshot_in_panel.png |
| Paste screenshot fallback | PASS | p1b_07b_pasted_screenshot.png |
| Pin 1 placed at 30%, 40% | PARTIAL — reporter showed "Marked 30%, 40%", but "QA-001 saved." did not appear within 8 s | phase1b_remaining_results.json |
| Second pin, resize to 412x915, coordinate persistence | NOT VERIFIED — run stopped at pin 1 save | — |
| IndexedDB persistence across reload | NOT VERIFIED | — |
| Export JSON templu.qa.v1 | NOT VERIFIED live (no live export produced) | — |
| Back to game restores focus | NOT VERIFIED (focus before opening reporter was the game iframe) | — |
| Game localStorage save unaffected | NOT VERIFIED | — |
| import_human_qa.py + repeat import dedup | PASS on a synthetic fixture export built from a live 3D screenshot: first import "Imported 2 new tickets; 2 total" (HQA-001, HQA-002); repeat "Imported 0 new tickets; 2 total". Fixture kept out of the repo queue. | local run |

Observation: in headless Chrome without `--auto-accept-this-tab-capture`, clicking **Capture game tab** hid the reporter panel and launch button and did not return within 10 s (peek_capture_1.png, peek_capture_10.png). Headed behavior not checked.

Playwright `locator.click()` and `page.screenshot()` on the live 3D page were slow or timed out (screenshots ~20–25 s), which is why later steps did not finish inside the time cap.

## Isolated daemon smoke (19881 player / 19882 observer)
- Both ports came up.
- First observer call `new_session` failed: `greenlet.error: Cannot switch to a different thread`. `isolated_daemon.py` serves requests on `ThreadingHTTPServer` worker threads, but Playwright's sync API can only be used from the thread that started it.
- So player isolation, observer telemetry, and FPS were NOT verified live.
- Shutdown endpoint was never reached; the daemon process was terminated. Ports 19876, 19881, 19882 confirmed CLOSED afterwards; no playtest Chrome left.

## Consolidated queue
`playtests/qa-queue.json`, `QA_QUEUE.md`, `unified-qa-index.md` now hold 18 unique automated tickets: QA-001..QA-007 plus Door 1 QA-042..QA-052 (including QA-050, QA-051, QA-052). Existing QA-001..QA-007 entries unchanged. No synthetic HQA tickets added.
Evidence pointers for the Door 1 tickets reference `playtests/door1-shots/` paths that exist on the playtest box, not in the repo; the source report `playtests/templu-2026-12-27.md` is in the repo.

## Verdict
Phase 1B is PARTIAL. Reporter opt-in, capture, cancel fallback, upload, and paste passed live. Pin save, resize, reload persistence, export, Back to game, and save integrity were not verified live. The isolated daemon cannot drive live Playwright from its HTTP threads.
