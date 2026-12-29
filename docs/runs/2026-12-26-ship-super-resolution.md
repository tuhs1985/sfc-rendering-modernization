# 3SR | Ship Super Resolution before downsampling

## Decision

Reject both tested 2:1 reconstructions for player and inspector staging. Retain 200% spatial, 16× anisotropy, Adaptive, 8× Geometry AA and depth blend. Neither candidate met the visual requirement. This decision applies to the tested input ratio and ship-only integration. It does not rule out other ratios or future full-scene use.

The [previous zoom investigation](2026-12-26-zoom-regression.md) still needs gameplay review. The normal packaged Shipping renderer, with no vendor plugins and with packed textures, passed the new full-sr30 control on the RTX 4070 Ti, driver 621.01. In 1,762 measured requests the median was 15.39 ms and p95 was 21.45 ms. One timeout at 2.390 s had no observed readiness. Six verified readbacks, zero invalid or partial. Compare vendor results to their paired controls only.

## Image quality

WZ F-CA. UE 5.8.4 Development. Compare direct 3840×2160 to 1920×1080 reconstructed to 3840×2160 and returned at 1920×1080. NVIDIA confirmed MaxPerf and 0.5 scale per axis. AMD's plugin selected provider 3.1.6 on this NVIDIA GPU. Both logged 79 half-resolution ship dispatches after setup in each visual run. Use the recorded ship dimensions, not the small auxiliary viewport. No frame generation. Held appearance, mip adjustment and return shader fixed within each comparison. The view lab uses the saved 16× profile, the delivery trial uses the December 26 diagnostic profile. The two workloads differ.

Local interactive comparison under `artifacts/sr30/review/index.html`. Click for full frames or use Loop pan and Play sweep. The 96 lossless frames come from the x86 production depth-blend replay on navy with optional black and light-grey reconstructions from 8-sample coverage. Aft and bow include six-ship views. The separate owner crossing is a numeric capture test.

| RMS error, lower is better | Spatial | DLSS | FSR |
|---|---:|---:|---:|
| Fine detail, 2,021,293 samples | 2.47 | 6.73 | 8.37 |
| Motion residual, 1,425,326 pairs | 2.84 | 5.10 | 5.55 |
| Lettering | 1.15 | 1.88 | 3.12 |
| Nacelles | 1.06 | 3.11 | 5.50 |
| Struts | 1.37 | 2.81 | 2.78 |
| Settled aft, independent 400% reference | 2.66 | 4.77 | 4.95 |
| Settled bow, independent 400% reference | 2.12 | 4.63 | 5.29 |

Used the [whole-ship reference masks](2026-12-25-whole-ship-aa.md) and excluded joins across cuts and zoom jumps from motion scoring. On 211,820 partially covered pixels, mean signed RGB change from spatial was −8.77 levels with DLSS and −10.46 with FSR. At the crossing, 6.97% and 9.22% respectively of 302,613 owner-change samples differed from spatial by over 16 levels in absolute mean RGB. This measures disagreement, not a count of confirmed ghosts.

Exact index, owner and depth matches per candidate across 9,887,233 aft, 15,854,391 bow and 4,832,729 crossing samples. Packed x86 visibility matched throughout both 16-frame returns. History cuts observed at 69, 74, 76 and 78, crossing at 74. The spatial NVIDIA lab control matched the previous plugin-free visibility exactly. Mean absolute channel differences were 0.018 aft and 0.009 bow, comparable with repeat variation. The disabled ship view did not execute vendor reconstruction. The clean Shipping path exercised plugin absence. Automatic failover from an enabled vendor on unsupported hardware remains untested.


DLSS delivery p95 fell from 23.93–24.07 to 14.92–14.97 ms, with zero measured misses. Corrected FSR fell from 24.11–24.17 to 13.59–13.93 ms but missed once per run at 2.766 and 2.781 seconds, before zoom began. These are real misses despite the lower percentiles. The visual cost outweighs these timing gains for this release.

## What the timings measure

The isolated NVIDIA DLSS 4.5 and AMD UE-FSR-4_1_2 experiments reconstruct ship colour only. A separate unjittered pass keeps full-resolution ownership and depth. The x86 replay uses the same Adaptive, Geometry AA and depth blend as the control.

Each Development editor ran offscreen with loose textures and the plugin loaded. The paired control disables SR on the ship. A 1920×1080 host with a 1720×1020 tactical viewport gave a direct 3440×2040 target or a verified 1720×1020 input reconstructed to that target. After 60 warmup successes, the [zoom fixture](2026-12-26-zoom-regression.md) ran 5 s far, 2 s approaching, 22 s near, 1 s closer, 6 s cropped, 2 s retreating and 4 s far. This approximates maximum zoom. The actual gameplay limit remains to be checked.

The tables measure offer to observed readiness on the same performance counter. Six pixel readbacks per trial verified the insertion path. Successful inserts were joined to receiver records. No invalid or partial results were accepted. Fixed pacing and sleep granularity affect request counts, so counts are not FPS. Only completed, serial trials are scored. Excluded setup pilots included incompatible diagnostic contracts and editor material readiness. The isolated editor waits for the owner material before readiness.

AMD 10 and 11 are preliminary. The editor tick could be shorter than 1 ms between requests even when ship frames were much farther apart. For AMD 12 and 13 only, the lab passed measured milliseconds between ship captures on the render thread. The warnings disappeared. The separate 4K visual test used the original plugin timing and showed startup warnings at tick zero. No timing workaround was installed in the player.

Capture-only GPU measurements use the visual sequence after 16 startup frames. They include a small auxiliary view and differ from delivery timings. DLSS actually increased aft GPU time in this workload. SR also added roughly 0.5–0.6 GiB of peak process video memory. Neither lab predicts a Shipping speedup or proves the gameplay flicker is gone.

Local evidence in `artifacts/sr30` includes settings.json, the n and a experiments, verify.py, gpu.json, quality.json, review, full-* logs, delivery.py, delivery.json and tables.py. The Shipping control is in `artifacts/rim29/full-sr30`. All 53 protected files matched their starting hashes. The diagnostic launcher passed read-only preflight.

## Combined gameplay checkout

Run `artifacts/rim28/check-flash.cmd --execute` once with the baseline. Watch the F-CA and Klingon during the first five seconds, change targets, repeat maximum zoom holds of about 20 seconds and pull back. Check shields and UI. Note approximate mission time for each flash or appearance change. Exit normally. Correlate observations with deadlines and fallback before closing 3SR.5, 3Z.5 or 4.3.

## Delivery time by trial

All times in ms. Count covers the 42 seconds after warmup. Missing readiness timestamps count toward misses and are excluded from percentiles. Streak is the longest consecutive gap. First insert runs from first fixture present, including editor startup. Warm misses start after the first successful insertion. Peak is total device MiB sampled at 1 Hz.

| Trial | Count | Missing time | Misses | Streak | p50 | p95 | p99 | First insert | Warm misses | Peak |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NVIDIA control 10 | 1873 | 1 | 1 | 1 | 20.55 | 23.93 | 24.83 | 11448.1 | 1 | 4751 |
| NVIDIA SR 10 | 1368 | 0 | 0 | 0 | 12.86 | 14.92 | 16.24 | 10659.6 | 0 | 4393 |
| NVIDIA SR 11 | 1384 | 0 | 0 | 0 | 13.05 | 14.97 | 16.6 | 10466.4 | 0 | 4391 |
| NVIDIA control 11 | 1825 | 0 | 1 | 1 | 21.65 | 24.07 | 25.16 | 10838.7 | 0 | 4501 |
| AMD control 10 | 1828 | 1 | 1 | 1 | 21.65 | 24.19 | 25.21 | 8482.7 | 0 | 4488 |
| AMD SR 10 | 1380 | 0 | 0 | 0 | 11.72 | 13.43 | 14.75 | 8389.2 | 0 | 4152 |
| AMD SR 11 | 1382 | 0 | 0 | 0 | 11.74 | 13.58 | 14.55 | 8566.1 | 0 | 4146 |
| AMD control 11 | 1849 | 1 | 1 | 1 | 21.21 | 23.97 | 25.07 | 8543.2 | 0 | 4810 |
| AMD control 12 | 1816 | 0 | 1 | 1 | 21.71 | 24.17 | 25.0 | 8733.9 | 0 | 4485 |
| AMD SR 12 | 1378 | 0 | 1 | 1 | 11.68 | 13.59 | 14.6 | 8570.4 | 0 | 4124 |
| AMD SR 13 | 1364 | 0 | 1 | 1 | 12.07 | 13.93 | 14.97 | 8453.7 | 0 | 4153 |
| AMD control 13 | 1809 | 0 | 0 | 0 | 21.74 | 24.11 | 25.07 | 8602.5 | 0 | 4738 |

### Phase percentiles

Each cell gives p50 / p95 / p99 in ms followed by missed frames in parentheses.

| Trial | Far | In | Near | Closer | Cropped | Out | Recovery |
|---|---|---|---|---|---|---|---|
| NVIDIA control 10 | 17.09 / 23.16 / 25.16 (1) | 19.31 / 22.85 / 23.88 (0) | 20.13 / 23.85 / 24.76 (0) | 22.22 / 24.33 / 24.7 (0) | 21.32 / 23.91 / 24.76 (0) | 22.17 / 24.11 / 24.87 (0) | 22.35 / 24.35 / 24.75 (0) |
| NVIDIA SR 10 | 12.98 / 15.04 / 16.84 (0) | 12.99 / 15.6 / 16.3 (0) | 12.84 / 15.09 / 16.22 (0) | 13.19 / 14.9 / 15.64 (0) | 12.9 / 14.19 / 14.83 (0) | 12.59 / 13.45 / 13.77 (0) | 12.65 / 14.5 / 15.15 (0) |
| NVIDIA SR 11 | 13.31 / 15.17 / 16.58 (0) | 12.97 / 13.96 / 14.57 (0) | 13.14 / 15.05 / 16.67 (0) | 12.7 / 13.61 / 14.37 (0) | 12.74 / 14.1 / 16.06 (0) | 13.37 / 15.9 / 17.36 (0) | 12.75 / 13.84 / 14.43 (0) |
| NVIDIA control 11 | 16.76 / 23.1 / 25.19 (1) | 19.5 / 23.45 / 23.98 (0) | 21.64 / 24.1 / 25.12 (0) | 21.97 / 24.03 / 25.1 (0) | 22.02 / 24.35 / 25.22 (0) | 22.09 / 23.7 / 24.76 (0) | 22.31 / 24.0 / 25.07 (0) |
| AMD control 10 | 16.74 / 23.29 / 24.67 (1) | 17.7 / 23.38 / 23.72 (0) | 21.7 / 24.24 / 25.24 (0) | 22.0 / 24.5 / 24.73 (0) | 22.12 / 24.26 / 25.46 (0) | 22.25 / 24.56 / 25.28 (0) | 22.14 / 24.5 / 24.99 (0) |
| AMD SR 10 | 11.64 / 12.9 / 15.6 (0) | 11.68 / 12.42 / 13.2 (0) | 11.69 / 13.42 / 14.8 (0) | 11.42 / 12.32 / 12.54 (0) | 11.75 / 13.45 / 14.15 (0) | 12.65 / 14.05 / 14.91 (0) | 11.87 / 13.38 / 13.58 (0) |
| AMD SR 11 | 11.97 / 14.2 / 15.71 (0) | 11.52 / 13.39 / 14.2 (0) | 11.64 / 13.22 / 14.48 (0) | 12.66 / 14.28 / 15.42 (0) | 11.83 / 13.65 / 14.48 (0) | 11.38 / 12.2 / 12.3 (0) | 12.09 / 13.59 / 14.19 (0) |
| AMD control 11 | 18.76 / 23.52 / 24.7 (1) | 19.56 / 23.61 / 24.31 (0) | 21.56 / 24.31 / 25.22 (0) | 22.24 / 23.96 / 25.49 (0) | 21.14 / 23.51 / 24.02 (0) | 17.11 / 23.69 / 23.99 (0) | 22.15 / 23.93 / 24.76 (0) |
| AMD control 12 | 19.36 / 23.58 / 25.32 (1) | 19.7 / 23.7 / 24.56 (0) | 21.8 / 24.24 / 24.93 (0) | 22.43 / 24.26 / 24.8 (0) | 22.12 / 24.41 / 25.48 (0) | 22.14 / 24.13 / 24.46 (0) | 22.0 / 23.81 / 24.47 (0) |
| AMD SR 12 | 12.03 / 14.62 / 16.92 (1) | 11.56 / 12.44 / 13.21 (0) | 11.61 / 13.42 / 14.38 (0) | 11.85 / 13.56 / 13.89 (0) | 11.58 / 12.51 / 12.94 (0) | 12.3 / 14.18 / 14.56 (0) | 11.69 / 13.22 / 14.0 (0) |
| AMD SR 13 | 12.1 / 13.91 / 15.25 (1) | 11.75 / 13.29 / 14.18 (0) | 12.11 / 14.03 / 15.04 (0) | 11.91 / 12.86 / 13.59 (0) | 12.03 / 13.46 / 14.44 (0) | 11.71 / 12.5 / 12.96 (0) | 12.29 / 14.33 / 14.91 (0) |
| AMD control 13 | 19.1 / 22.88 / 24.02 (0) | 20.37 / 23.47 / 23.7 (0) | 21.86 / 24.27 / 25.12 (0) | 21.9 / 23.96 / 24.75 (0) | 22.01 / 24.34 / 24.75 (0) | 22.06 / 24.01 / 24.61 (0) | 22.24 / 24.09 / 24.84 (0) |

### Matched stages

Median / p95 in ms. Stages overlap and use different valid sample sets. Pool publication and observed readiness are distinct timestamps.

| Trial | Matched | Offer to receiver | Receiver to pool | Ready to present |
|---|---:|---:|---:|---:|
| NVIDIA control 10 | 1873 | 11.68 / 19.73 | 6.75 / 11.33 | 0.69 / 1.84 |
| NVIDIA SR 10 | 1368 | 9.05 / 12.07 | 3.65 / 4.64 | 0.63 / 1.42 |
| NVIDIA SR 11 | 1384 | 9.51 / 12.21 | 3.46 / 4.52 | 0.65 / 1.28 |
| NVIDIA control 11 | 1825 | 11.58 / 19.79 | 10.09 / 11.59 | 0.66 / 2.12 |
| AMD control 10 | 1828 | 11.56 / 20.42 | 10.03 / 11.71 | 0.64 / 1.84 |
| AMD SR 10 | 1380 | 8.32 / 10.82 | 3.33 / 4.03 | 0.6 / 1.56 |
| AMD SR 11 | 1382 | 8.45 / 10.91 | 3.22 / 3.93 | 0.59 / 1.37 |
| AMD control 11 | 1848 | 11.58 / 19.43 | 9.48 / 11.69 | 0.66 / 2.61 |
| AMD control 12 | 1816 | 11.25 / 19.49 | 10.45 / 11.96 | 0.6 / 1.98 |
| AMD SR 12 | 1378 | 8.21 / 10.95 | 3.41 / 4.13 | 0.59 / 1.29 |
| AMD SR 13 | 1364 | 8.71 / 11.39 | 3.29 / 3.98 | 0.6 / 1.11 |
| AMD control 13 | 1809 | 11.34 / 19.51 | 10.4 / 11.91 | 0.65 / 2.59 |

## Capture GPU measurements

Per run, each cell gives median / p95 GPU ms and process peak dedicated MiB, sampled every 100 ms. Sequence is control, SR, SR, control.

| Lab | View | Control 1 | SR 1 | SR 2 | Control 2 |
|---|---|---:|---:|---:|---:|
| NVIDIA | aft | 5.316 / 6.717 / 2500 | 6.234 / 10.248 / 3095 | 6.594 / 11.406 / 3096 | 5.392 / 6.421 / 2499 |
| NVIDIA | bow | 6.27 / 7.98 / 2497 | 5.722 / 10.077 / 3095 | 6.643 / 10.525 / 3094 | 5.697 / 8.357 / 2497 |
| AMD | aft | 5.244 / 6.688 / 2411 | 4.042 / 5.21 / 2931 | 4.23 / 5.982 / 2933 | 5.382 / 6.922 / 2411 |
| AMD | bow | 5.508 / 7.076 / 2412 | 5.058 / 8.252 / 2932 | 3.866 / 6.475 / 2999 | 5.437 / 9.609 / 2411 |

### Combined gameplay observation, 20261226-195316-843438-in-game

The player noticed one or two possible flashes. Normal exit, launcher settings unchanged. NATIVE-GATE-001.bin recorded 4,613 committed frames from 4,621 requests, zero invalid or partial results. The 83 original frames include 74 before requests, three startup misses, five later misses and one final frame without a request.

Seconds from first gate record, using QPC and receiver-timing.csv joined by frame, sequence and hash. Present callbacks do not establish display scanout.

| Seconds | Frames | Observation |
|---|---|---|
| 17.560–17.709 | 787–789 | Three consecutive misses. 244.96 ms elapsed between the preceding present and frame 787 start, before the request. No matching receiver rows for 787–788. Frame 789 reached the receiver after 39.46 ms. About 182 ms between first fallback present and next UE present. |
| 56.086 | 2873 | Receiver at 22.23 ms, pool at 34.88 ms. Next UE present 28.5 ms after fallback. |
| 78.319 | 3805 | Receiver at 32.03 ms, pool at 33.41 ms. Next UE present 29.3 ms after fallback. |

All five had a 33.333 ms budget. Median source to receiver was 5.97 ms. Investigate the pre-offer stall and late receipt before changing AA or extending the deadline. The 1 Hz whole-device samples cannot resolve individual frames. No reliable camera or target alignment or exact visual timestamps. Leave gameplay acceptance open.
