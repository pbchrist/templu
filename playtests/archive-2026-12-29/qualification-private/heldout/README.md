# Held-out tracker labels — Director only

Keep these files on the box. Do not commit, push, or share them with the coding agent.

## Contents and method

- Source: `motorpairs-heldout.tgz`. The archive contains a nested `heldout/` directory; the same 27 pairs of 640×400 JPEG frames are also directly in this directory, beside `labels.json`.
- Every pair was viewed. `labels.json` contains 53 landmarks across 27 pairs, with one or two world-object landmarks per pair. Screen HUD elements were avoided.
- Boxes are normalized `[left, top, right, bottom]` values from 0 to 1, with the origin at the top left. Coordinates were read from percentage grids, with a target accuracy of ±0.02.
- Each box encloses the whole physical landmark as it appears in that frame, clipped to the image boundary. If more of the same object becomes visible in the final frame (for example, the painting in `motor_000228`), the final box includes the newly visible part. Partial occlusion by the player character does not by itself make a label null.
- `box_final` is null only when the landmark is no longer in view: 9 landmarks.
- Local SIFT feature matching was used as a cross-check for correspondence and movement. All pairs were reviewed as overlaid first/final images, and visible mismatches were corrected manually. Automated projections were not treated as authoritative.
- Skipped pairs: none. No pair was fully black or a loading screen. The nearly stationary pairs `motor_000045` and `motor_000087` are included.
- `check_*.png`: four side-by-side sanity images (first frame left, final frame right). Matching colors and letters identify the same landmark.
- `_work/` contains intermediate annotation scripts and images and is equally private.
