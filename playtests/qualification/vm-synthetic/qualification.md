# Qualification report (SYNTHETIC — not Beastmaster, not live Tol Manor)

- Mode: `synthetic`
- Host: `cursor`
- Synthetic: **True**
- Beastmaster live Tol Manor: **not claimed**
- Completion: True
- Wall time s: 69.651
- Motor share: 1.0
- p50 feedback ms: 127.3
- p95 feedback ms: 128.4
- Reasoning calls: 3
- Stall recoveries: 21
- Violations: 0

## Human benchmark

Human traversal timings must be measured from a recorded human run. No human run was available, so these fields are empty.

## Baseline Door 3 trace

```json
{
  "trace": "/agent/repos/templu/tools/qa_harness/fixtures/door3-trace-run-1798523176.jsonl",
  "motor_calls": 502,
  "screenshots": 417,
  "landmark_motor_calls": 1,
  "steer_field_present": false,
  "p95_sample_gap_ms": 199.1,
  "p50_sample_gap_ms": 177.6,
  "mean_inference_think_ms": 4408.7,
  "wall_ms": 6711701.746,
  "motor_report": {
    "commands": 502,
    "local_samples": 5191,
    "sample_gap_p50_ms": 177.6,
    "sample_gap_p95_ms": 199.1,
    "motion_ms": 933765.8,
    "motor_wall_ms": 1250129.5,
    "between_request_ms": 2134522.5,
    "estimated_local_samples_per_active_second": 5.56,
    "end_reasons": {
      "duration": 419,
      "possible_stall": 79,
      "scene_change": 3,
      "capture_slow": 1
    },
    "all_released": true,
    "candidate_latency_gate": "pass",
    "human_like_navigation_verified": false,
    "qualification_note": "Latency gate alone does not establish arrival, judgment, or human parity. Match a recorded human route and review evidence separately."
  }
}
```

## Limitations

- This is a synthetic headless fixture on the engineering VM, not Beastmaster and not live Tol Manor.
- Human benchmark slots are empty because no recorded human run was provided.
- Door 3 audit verification: 502 motor calls, 417 screenshots, 90 press, 76 drag, 66 click_xy. Landmark tracking appeared in 1 of 502 motor calls; steer was used in 0. Overall motor sample-gap p95 was 199.1 ms, not 211 ms; 211.5 ms was the last call's p95. Mean motion_ms was 1860. Mean inference_think_ms across player ops was 4408.7, not 12000; 85 of 1182 player ops exceeded 10000 ms think.
- A 95% motor-share gate alone would not have failed the Door 3 trace, because locomotion already went through /player/motor. The failure was short holds plus reasoning between footsteps, unused steer, and 79 stall stops.
- Watchdog progress is a detected prompt/dialogue or visual recognition of a new place. A changed screenshot hash, a player-chosen watch_change, or a scene_change without a new place is not progress.
- Human traversal benchmarks are unmeasured.
- Live Tol Manor qualification on Beastmaster was not run in this engineering pass.
