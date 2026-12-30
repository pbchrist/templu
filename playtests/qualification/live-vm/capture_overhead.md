# Capture overhead breakdown (engineering VM)

## Idle public-page profile

`python3 -m tools.qa_harness.capture_profile` on the title/load page:

| Stage | Mean ms |
|---|---|
| Playwright PNG screenshot | 33.82 |
| CDP `Page.captureScreenshot` JPEG q40 | 24.50 |
| CDP base64 decode | 0.065 |
| JPEG PIL decode | 6.74 |
| JPEG thumbnail to 160x100 | 8.80 |
| CDP screencast latest-frame read+decode | 2.03 |

Encode, base64, and decode are cheap. They are not the multi-second cost.

## Live WebGL scene after the Proving Ground rendered

Measured on this engineering VM with headless Chromium / SwiftShader, not Beastmaster GPU1:

| Stage | Measured |
|---|---|
| Playwright PNG bookend | timeout at **8000 ms** (`waiting for fonts to load`) |
| CDP `Page.captureScreenshot` JPEG | **4037 ms** |
| CDP screencast cached frame read | **0.0 ms** |
| `wait_for_timeout(125)` while holding W | **126–134 ms** |
| Tracker update on 640x400 screencast frame | **~11 ms** |
| Playwright `keyboard.down('a')` during motor steer | **1848 ms** |
| Playwright `keyboard.up('a')` | **1840 ms** |
| CDP `Input.dispatchKeyEvent` keyDown `a` | **1514 ms** |

The motor `capture_slow` stops were therefore not JPEG encode or base64. On this VM the live WebGL main thread stalls key dispatch for about 1.5–1.8 s, and the next sample gap includes that stall. Screencast sampling removes the screenshot cost; it does not remove the SwiftShader key-dispatch stall.

Motor bookends now use the screencast/JPEG path and convert to PNG, so a hold no longer pays two 8 s PNG timeouts.

Beastmaster previously measured ~180–200 ms gaps on GPU1. This VM live motor p95 was **2079.6 ms** on the 5-call `go_to` run, so the 250 ms gate **failed here**. That is not a Beastmaster result.
