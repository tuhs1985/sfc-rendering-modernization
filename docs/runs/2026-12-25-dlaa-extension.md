# F-CA edge extension and internal AA stage, December 25, 2026

## Decision

Close [3X.1](../../openspec/changes/improve-ue-ship-image-quality/tasks.md#3x-final-offline-aa-comparison) with the spatial path. Extending the colour of a visible surface before DLAA largely removes the dark outline seen in [3W](2026-12-25-dlaa-audit.md). The result still has higher overall detail error, a small increase in bright outliers and higher capture cost. No more temporal work for the first release. No vendor code entered the player or inspector.

## Matched native replay

UE 5.8.4 Development, RTX 4070 Ti, F-CA by WZ. Captures at 3840 × 2160 with 16× anisotropy. All three use the actual x86 D3D11 Triangle Coverage compositor at 1920 × 1080. The spatial control uses Adaptive Interior AA. Both DLAA modes use 1:1 input and output with no additional SMAA. Used the [whole-ship reference and masks](2026-12-25-whole-ship-aa.md) with forward and aft views, 16 ticks per view, one and six ships. Excluded zoom and cut joins from the pan metric. Lower RGB RMS is better.

| Metric | Spatial | DLAA | Extended DLAA |
|---|---:|---:|---:|
| All detail, 2,021,293 pixels | 2.593 | 3.305 | 3.303 |
| Motion, 1,425,326 pairs | 3.002 | 2.933 | 2.933 |
| Lettering | 1.146 | 0.836 | 0.835 |
| Digits | 1.195 | 1.076 | 1.076 |
| Struts | 1.435 | 1.063 | 1.060 |
| Nacelles | 1.499 | 2.372 | 2.376 |
| Settled aft / bow, independent 400% crops | 2.751 / 2.305 | 2.481 / 2.189 | 2.477 / 2.188 |
| UE capture GPU median / p95 ms | 5.32 / 6.58 | 7.45 / 13.90 | 7.80 / 14.22 |
| Peak dedicated MiB | 2,499 | 2,948 | 2,947 |

Spatial image columns use the retained digest-verified Adaptive output. Matched poses were replayed through the same x86 fixture for both DLAA paths. All 6,541,523 returned pixel indices, coverage counts and split flags agreed. At the 211,820 partially covered pixels, mean signed RGB difference from spatial went from −3.247 to −0.006 codes. Mean absolute difference dropped from 3.780 to 1.264. The fraction averaging over 16 codes darker fell from 0.85% to 0.07%, while the fraction over 16 brighter rose from 0.18% to 0.29%. This is a check for possible halos against the spatial control, not a perceptual ground truth. No extra pixels were inserted.

Timings use separate captures without diagnostic velocity or edge readbacks. Two orders per angle and method, last 64 of 80 GPU samples each, 256 per method. Dedicated memory was sampled at 100 ms per process, including the editor and small preview. Timings cover UE colour capture and exclude the downstream spatial filter, transfer, SFC and presentation. See 3H.1 for separate compositor costs. The small VRAM difference between DLAA variants is within run variability.

## What changed in the private test

In the isolated DLSS project only, bind the existing persistent ship view and apply a single compute pass before DLAA. For a clear pixel (zero reversed depth and stencil), inspect its eight immediate neighbours. Require one nonzero stencil ID across all covered donors and a depth spread at most 1% of the minimum. Use nearest visible RGB, preferring cardinal neighbours. Always read from the original image, preserve alpha, and leave depth, motion, identity and final coverage untouched. This is a local surface approximation. Same-owner surfaces at similar depths can still be ambiguous.

An independent CPU check enumerated destinations from the donor side using actual GPU colour, stencil and depth at tick 71 in two diagnostic captures. All 16,588,800 pixels matched. The crossing changed 5,698 clear samples, rejected 52 including all 24 with conflicting IDs. The six-ship view changed 21,636 and rejected 141. No occupied pixel or alpha changed.

Across 80 paired ticks including repeats and a separate two-owner crossing, 56,315,977 source records retained exact indices, owner IDs and depth for both variants. Each temporal run logged 79 ship bindings, full-size DLAA and matched jitter and cuts. The crossing was scored before insertion. Compared with temporal Off in a two-pixel rim, signed change fell from −5.455 to −0.440 codes. At 139,215 same-coordinate foreground-to-rear changes, absolute difference barely moved (4.554 to 4.523), with RMS 8.982 to 9.020. This test cannot distinguish every trail from legitimate smoothing.

## Reproduction and local evidence

The private project remains under `artifacts/v3`. The original vendor integration is documented in [3V](2026-12-25-native-vendor-aa.md). Keep vendor sources private. In `artifacts/v3/edge`, prepare.py records the test hooks. The private shader and helper are SFCEdge.usf and SFCEdge.inl. Use capture.py from the repository root with fresh case names. The -ext suffix enables extension. The -off suffix omits temporal processing. The -probe cases record full colour before and after plus depth and owner for check.py. Run timing cases separately. Retained cases use aft/bow-x1 and x2 with off/base/ext, cross-x1 with the same three modes, and aft/cross-x-ext-probe.

Run check.py and capture_scores.py for the raw checks, replay.py for the x86 buffers, native_scores.py for the comparison and viewer.py for the gallery. Scores are in checked.json, capture_scores.json and native_scores.json. Open `artifacts/v3/edge/review/compare.html`. Verified 96 full-size outputs against the saved RGB and tested camera selection, stepping, fleet and both crop sheets in headless Edge. Compressed 584 new binary files in place with NTFS, verified SHA-256 unchanged. 4,945,832,316 logical bytes occupy 1,996,062,720 bytes. Cleared only the experiment PCH (2,575,040,320 bytes).

## 3A.4 staging and 4.3 handoff

The [previous staging attempt](2026-12-22-internal-smaa.md#integration-checks) stopped at the evidence limit. Current inventory passed the guard (18,929,031,365 bytes before staging). Revalidated light and all four native qualification receipts against current inputs. Each native fixture recorded 60 commits and zero partial or invalid results. These checks reused qualified receipts. The installed pre-AA player verified 1,413 manifest entries (manifest 7D9414F15D63B846…) and the existing triangle stage verified 1,414 (84FA3AB076682EE2…). Both remain in place.

Built a fresh internal stage with tools/release/verify_ue_stage.py, local pinned dependencies, UE_5.8 notices and a disposable copy of seven files from SFC-Remix-Return-Test. The sandbox attempt timed out during observe-only host teardown. The Windows rerun passed read-only preflight, missing and modified dependency rejection, host, controller configuration, interruption, recovery and retry. No game, retained sessions or installation. See `artifacts/v3/edge/stage-windows.log`. New `artifacts/q3x/SFCUE` manifest AE170F46CE3DACAF94444E275624CEDDC19699151C1776AEC4BB4DB45A925881 has 1,417 entries totaling 340,019,956 bytes. This is internal AA staging only. The combined 5Q roster package still requires separate staging and checkout.

Development launcher self-test passed 6,599 checks, nine focused internal AA tests passed and untimed calibration preflight passed with recording off. All 53 tracked profile, configuration and settings hashes matched. No SFC gameplay performed. For 4.3 use the development appearance launcher, existing lit progressive-01-20261216.json, Ultra (200%, 16×), Triangle coverage and Adaptive, comparison off. Launch without saving or preparing. Check the lettering, saucer rim and struts at rest and through fast camera motion, overlap, shields and UI. Switch Interior AA alone if useful. Exit normally.
