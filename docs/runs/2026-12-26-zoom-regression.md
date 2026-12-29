# December 26 | FCA zoom regression

Six of 25,162 measured requests timed out, all at 2.234–2.844 seconds during the opening distant view. All 22,160 requests from the start of zoom through recovery committed, including 13,191 sustained near and 3,588 cropped. Worst delivery after zoom began was 26.40 ms. Four additional misses after initial insertion occurred during unscored warmup. Six readbacks per run verified the initial view. Later frames have timing and insertion evidence only.

## Paired results

Start to ready in milliseconds, median / p95 across both runs, including late arrivals. Peak memory is whole-device MiB sampled once a second. It includes other processes. These are wall times through the output path, not GPU timer queries or game FPS.

| Scale and features | Requests | All | Near | Cropped | Peak MiB | Timeouts |
|---|---:|---:|---:|---:|---:|---:|
| 100% original (base) | 2745 | 8.01 / 9.73 | 7.89 / 9.34 | 8.01 / 9.66 | 2872 | 0 |
| 100% 16x (filter) | 2739 | 8.07 / 9.87 | 8.23 / 10.13 | 7.90 / 9.86 | 3143 | 0 |
| 150% 16x (mid) | 2803 | 14.43 / 16.21 | 14.40 / 16.38 | 14.44 / 16.01 | 3648 | 1 |
| 200% 16x (ultra) | 3510 | 15.33 / 21.48 | 15.37 / 21.73 | 15.15 / 20.96 | 4576 | 1 |
| 200% plus 8× Geometry AA (geo) | 3514 | 15.19 / 21.38 | 15.07 / 21.28 | 15.46 / 20.92 | 4339 | 1 |
| 200% both AA without depth blend (adaptive) | 3515 | 15.29 / 21.16 | 15.54 / 21.10 | 15.17 / 21.46 | 4494 | 0 |
| 200% both AA with depth blend (full) | 3514 | 15.35 / 21.17 | 15.31 / 21.30 | 15.25 / 20.78 | 4494 | 1 |
| 150% both AA (midfull) | 2822 | 14.33 / 16.01 | 14.36 / 16.20 | 14.26 / 15.56 | 3889 | 2 |

Render scale ate the most headroom. Depth blend changed p95 by 0.01 ms in this pair. All six misses reached the output receiver 22.59–36.93 ms after frame start and became ready at 35.61–42.58 ms. The output receiver observes UE export before waiting on its fence. These timestamps cannot isolate scheduling from rendering. The adaptive budget stayed at 33.33 ms throughout the measured intervals. It did not exercise the extension. A brief delivery spike can still cause native fallback. Neither AA nor zoom is necessary to trigger one.

## Method and limits

Standalone Shipping UE, one captured FCA, 1920×1080 native receiver, packed images, zero registry rejects, 16x filtering except base. December 17 quality settings on current code, no historical binary comparison. After 60 commits each 42 s trial used distance 80 for 5 s, moved to 21.1 over 2 s, held 22 s, moved to 14 over 1 s, held 6 s, returned over 2 s and held 4 s. Closest of 45 saved poses was 27.866. The game zoom stop is unknown. Synthetic pacing sleeps between frames, so compare matched time windows. No second ship, anchor handoff, SFC workload or live presentation.

Local artifacts/rim29/report.py pools d and reverse e for six modes. The lab required exactly one visible owner instead of the default two. A name collision in the lab reference invalidated full-d. The corrected checked.py pair ran full-f, adaptive-f, adaptive-g, full-g with explicit global switch and independent pixel checks. Exclude earlier adaptive-d/e from the paired table (one more early timeout across those exploratory runs), failed pilots and full-d. Join native/stages.csv with receiver-timing.csv by frame, sequence and hash, then native/hold.csv by unique frame within run. Retain 3Z.5 and 4.3 open. Follow the [gameplay checkout](2026-12-26-player-timing.md) at 200% and compare first seconds, owner changes and sustained close-up separately.
