# 3Y.3 | 200% depth blend rollout

The sponsor approved the [offline comparison](2026-12-26-depth-blend.md). The player, side-by-side preview and inspector apply the local depth fit automatically at 200% with 8× Geometry AA on and Adaptive selected. No new setting or preparation step. Missing inputs, ambiguous fits and partial coverage retain the existing result. The inspector uses its requested scale even when capped at 1920×1080.

## Verification

Local evidence under `artifacts/rim28/` with UE 5.8.4. No live gameplay result is claimed.

- Production shader replay against the same build with the blend disabled (replay, match and bright). Matched rim error fell from 1.334 to 1.021 and motion error from 1.062 to 0.870. Bright rim error fell from 6.891 to 4.615 and motion from 4.575 to 4.224. No protected colour or coverage changes. Bow and aft replays also exercised 200% and retained identical 150% output.
- Exact fixture comparisons exposed rounding differences. Blend weights now use 1/4096 steps. At 200% all Geometry AA modes now use exact sample phase to choose between equally close colour donors on resized viewports. This can change colour at ties even with Adaptive off. Depth and coverage stay unchanged. The final matched and bright previews differ from the original proof by at most 3 and 6 byte levels respectively in the measured band.
- Standalone native gate and cohort, addition and replacement, each passed 60 commits (single-add, single-replace, fleet-add, fleet-replace). Six-ship normal replacement, six combinations during live switching and side-by-side (normal, live, newside), and five viewport states (phase, viewport-control) passed. Untimed calibration preflight passed with recording off.
- Inspector CPU checks and nine GPU pair cases passed (finalpair.log). At 1920×1080 with the blend enabled, 15 pixels differed by more than one channel level, maximum 17, within existing tolerance. Offscreen PNG export succeeded (inspector.png). 65 focused tests passed. All 53 saved-file hashes matched.

## Pending 4.3

Check normal replacement in gameplay at Ultra, 8× Geometry AA on, Adaptive. Move across the FCA rim, windows, struts and overlapping ships. Check shields, UI and viewport resize. Switching to Bends only or Off also changes the interior filter. Use paired replay for isolated blend comparisons.
