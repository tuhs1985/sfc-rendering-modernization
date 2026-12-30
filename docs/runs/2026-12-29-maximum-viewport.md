# Maximum viewport qualification

## Scope

Following the [sequential replay](2026-12-29-sequential-kcl.md), the cohort renderer now keeps color, depth, owner indices and both export slots at scaled native target size. UE reconstructs the projection from the source for every attempt, fitting the same active pixel centers into the top left without changing Z or W. The receiver validates physical dimensions and handles, clears unused pixels and normalizes only the active region at the scaled native origin. The original frame, pose, viewport and ownership checks still govern insertion. Single-owner captures retain their original allocation rules. Device and native target changes still drain and retire resources.

## Offline evidence

Use the previous replay command with a fresh label and --candidate artifacts/bridge-simulator/builds/max01 for this Shipping and receiver pair. The recorded 200% Adaptive profile and deadline were unchanged. Results under artifacts/bridge-simulator/sequential use matching frame, sequence and hash.

| Replay | Previous offer to pool | New offer to pool | New misses during steps 11-25 |
|---|---|---|---|
| Fourth arrival, live1-4 vs maxlive1-4 | 51.2-60.1 ms | 22.1-27.0 ms | 0/4 |
| Step 24, shift1-4 vs maxshift1-2 | 42.0-44.6 ms | 15.0-17.0 ms | 0/2 |
| Hold dimensions, fixed1-4 vs maxfixed1, step 14 | 20.5-27.8 ms | 26.5 ms | 0/1 |

All 35 first arrivals matched UE returns and native insertions. Five warm hits per run. In the four recorded-resize runs, pooled native cost after step 30 was 15.33 ms median and 17.87 ms p95 over 808 frames, previously 15.10 and 17.45 over 802. The larger allocation can cost more bandwidth and memory. No steady misses in the four new runs. The initial edge snapshots against live1 had identical non-background masks and a largest channel difference of 10/255, also seen between original runs. These comparisons do not prove exact shading across every camera. Interior AA applied. As before, the simulator bypassed Geometry AA during new owner admission. Keep that separate from target retirement.

## Staging and next test

Both x86 and x64 layout tests passed, including projection checks at all four scales. Eleven simulator tests passed. Under artifacts/ue45, single and six-owner additive and replacement, disconnect, viewport and physical resize passed. Both viewport trials made 12 commits in each of five phases. Only the physical resize recreated the target, exactly once. The verified rollback covers 39 files and the installed set covers 29. Profile and protected settings checks passed. Both untimed and timed preflights passed. No gameplay launched.

Run artifacts/bridge-simulator/transfer52/check.cmd --execute. Toggle the fleet panel and hide/show the UI while moving the camera. Destroy a visible KCL. Compare break-membership.json, native commits and receiver times before closing 5Q.B8. The previous live membership delays remain unverified in game.
