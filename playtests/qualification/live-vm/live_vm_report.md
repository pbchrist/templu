# Live-VM qualification report

- Label: **LIVE-VM** — headless Chromium on the engineering VM, not Beastmaster
- URL: https://pbchrist.github.io/templu/?v=919d88d
- Beastmaster claimed: **false**
- Wall time: 657.767 s
- Violations: 0
- Skip/warp/state read: none

## What happened

1. Title screen loaded. BEGIN was located from gold button pixels at (639, 362) and clicked.
2. After a black load with only MAP visible, the Proving Ground rendered.
3. Professor Axmar dialogue appeared: "Initiates! Welcome to the Proving Ground..."
4. Later frames show the player closer to the proving ring and crystals, with the control hint "W A S D to walk. Drag to look around. There's a place next to Leba."
5. All three fallback intents ended with motor stop reason `capture_slow`. On this VM the live WebGL sample gap was 4911–6096 ms, far above the 250 ms gate. Keys were released.

## Limitations

- This is not Beastmaster GPU1 qualification.
- Live-VM motor sampling missed the 250 ms p95 gate because Playwright/CDP capture was multi-second on this host.
- The first post-click frames were black; the scene rendered later.
- Human traversal benchmarks remain unmeasured.
- Real Tol Manor traversal to the servants' door was not achieved in this live-VM run.
