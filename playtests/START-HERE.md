# Templu QA — Start Here

**Game:** https://pbchrist.github.io/templu/  (repo `pbchrist/templu`, branch `main`)

## What to do, in order
1. **Fix the unfixed tickets.** Open the punch list, section 5b: about 23 Door 1 tickets (QA-008..041) were never fixed. Skip the 11 marked as duplicates in the last column. Then fix QA-096 and QA-098, and check QA-097.
   https://github.com/pbchrist/templu/blob/main/playtests/templu-2026-12-28.md
2. **Re-test the 60 tickets Patrick already fixed** (QA-001..007 and QA-042..094, commit `e91fcfb`) on the current build. Only QA-094 and QA-095 have been re-checked.
3. **Finish Door 3 (`Both`).** It stopped at K'aelen's brass cage in the lower stacks under the Archives. Still to do: cage latch/rug, uncle's box, drawer, "Up, and out", vault, five, brine, dusk manor, both endings.
4. **Re-play Door 1 (`Begin`) and Door 2 (`The Furbidden Voyd`) start to finish** on the current build, in a fresh browser, to confirm the fixes hold.
5. **Do not merge PR #4** (the failed automated-player rebuild). Either reject it or finish it to the standard in the directive. A human playtester is a fine alternative.

## Details if you need them
- Full handoff (what failed, save files, Beastmaster locations): https://github.com/pbchrist/templu/blob/main/playtests/HANDOFF-2026-12-29.md
- Recovered Door 1 tickets, full text: https://github.com/pbchrist/templu/blob/main/playtests/recovered-door1-QA-008-041.md
- Directive and builder instructions: https://github.com/pbchrist/templu/blob/main/playtests/HANDOFF-2026-12-29-directive-and-assignments.md
- Failed rebuild PR: https://github.com/pbchrist/templu/pull/4

## Rules
Play blind from the screen only, at human speed. No skip-ahead or debug warps. Write every finding to a committed file the moment you find it. Stop any test leg after 15 minutes without progress and report the blocker.
