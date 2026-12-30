# Live-VM qualification report

- Label: LIVE-VM — headless Chromium on the engineering VM, not Beastmaster
- URL: https://pbchrist.github.io/templu/
- Wall time s: 911.396
- Beastmaster claimed: False
- Error: None
- go_to calls: 5
- Motor sample gaps: {'n': 8, 'p50': 1857.2, 'p95': 2079.6, 'max': 2079.6}

## go_to results

- call 1: label=road_0 status=arrival
- call 2: label=road_1 status=capture_slow
- call 3: label=road_2 status=landmark_lost
- call 4: label=road_3 status=capture_slow
- call 5: label=road_4 status=capture_slow

## Limitations

- This is a live public-build run on the engineering VM, not Beastmaster GPU1.
- Five `go_to` calls ran. Statuses: arrival, capture_slow, landmark_lost, capture_slow, capture_slow.
- Live motor sample-gap p95 was 2079.6 ms, above the 250 ms gate. See `capture_overhead.md`.
- The first post-click frame was still a black load with MAP visible; later frames rendered the Proving Ground.
- No skip, warp, save edit, or game-state read was used by the player.
- Human traversal benchmarks remain unmeasured.
- Tol Manor / servants' door was not reached.
