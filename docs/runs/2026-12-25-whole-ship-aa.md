# Whole-ship spatial AA comparison, December 25, 2026

## 3H.1 decision

Take 200% Adaptive with Triangle Coverage and 16x sampling into the gameplay and inspector check. Compare Bends only at the same scale, then use 150% Adaptive if the frame budget demands it. Keep the existing resolve. The [area candidate](2026-12-22-quality-audit.md) missed the benchmark on motion. Reopen 3H.0b if reconsidered. [Native temporal](2026-12-22-temporal-return.md) and [vendor AA](2026-12-22-vendor-aa.md) remain outside the qualified choices.

## Matched images

Recomputed both views from retained GPU frames, verifying digests, scene and lighting against the [16-sample reference](2026-12-22-internal-smaa.md#methods). Two angles, 16 ticks each, single FCA and six FCAs. Lower RGB RMS is better. Motion measures changes in error across matched camera steps, excluding cuts. The fixed 200% texture footprint favors comparisons within a scale. T means Triangle Coverage.

| Mode | Detail | Motion | Solo motion | Fleet motion | Letters | Digits | Overlap region | Strut | Nacelle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|150 T|5.572|5.524|4.040|5.883|3.483|4.581|4.989|3.101|3.813|
|150 T Adaptive|5.276|4.862|3.362|5.215|3.567|4.709|4.684|3.001|3.495|
|150 T Bends only|5.310|4.870|3.337|5.229|3.483|4.581|4.764|3.009|3.482|
|200 alone|3.153|3.730|2.895|3.938|1.222|1.311|3.154|1.645|2.149|
|200 T|3.160|3.747|2.888|3.961|1.222|1.311|3.148|1.645|2.149|
|200 T Adaptive|2.593|3.002|2.269|3.182|1.146|1.195|2.618|1.435|1.499|
|200 T Bends only|2.617|3.003|2.263|3.185|1.222|1.311|2.685|1.426|1.424|

At 200%, experimental High reached 2.955 motion RMS at the cost of 2.642 digit error. Retain the two approved filters. The overlap score covers visible detail near the crossing. Depth discontinuities are excluded from RGB scoring. The [sample checks and 150% orbit](2026-12-22-internal-smaa.md#overlap-and-visibility) establish layer isolation separately.

Independent 16×16 geometry sampling using score_ship_aa.truth and the packed visibility counts from score_internal_smaa.load_frame. Average per-frame RMS on a common union of partial and mismatched pixels across three paths, with seven uncut pan pairs per angle. The internal filter preserves coverage. This two-angle measurement uses a different comparison set from the earlier outline report.

| Path | Outline error | Pan change error |
|---|---:|---:|
|150 T|6.187%|8.480%|
|200 T|6.112%|8.474%|
|200 alone|8.939%|10.238%|

## Fresh GPU replay

Replayed the retained x86 inside.exe using check_internal_smaa.py --timing with the pinned shader inputs. D3D11 FL10.1, native 1920×1080, three rotated runs per view, 48 GPU draws each, 288 per cell. Median / p95 milliseconds include the player return and filter. Peak local GPU usage is for that replay. UE shading, game simulation, inspector transfer and presentation are excluded. 200% shades 78% more source pixels than 150%. Full gameplay frame time remains open.

| Mode | One FCA | Six FCAs | Peak MiB |
|---|---:|---:|---:|
|150 T|0.481 / 0.660|1.530 / 1.953|278.8|
|150 T Adaptive|0.633 / 0.921|1.671 / 2.077|324.9|
|150 T Bends only|0.632 / 0.959|1.684 / 2.183|324.9|
|200 alone|0.188 / 0.202|0.926 / 1.313|239.4|
|200 T|0.484 / 0.788|1.534 / 1.957|319.5|
|200 T Adaptive|0.745 / 1.075|1.805 / 2.348|399.5|
|200 T Bends only|0.745 / 1.084|1.804 / 2.212|399.5|

Local artifacts/ue-3h1 contains replay.py, both score sets, edge results and gpu-aft and gpu-forward timings. The empty aft/timings.jsonl from the sandbox upload failure is excluded. The rerun used the desktop session for shared geometry. All 17 interior, triangle and inspector boundary tests passed, including the shared-memory rerun. Untimed launcher preflight passed. Saved settings were never written. No new inspector render or gameplay run. Use the retained artifacts/ue-interior-lab/review/compare.html for the paired images.

For 4.3, keep 200% and triangles fixed. Switch Interior AA between Off, Adaptive and Bends only at a fixed view and during a slow orbit. Watch the registry, nacelle crossing, shields, native text and camera motion. Retain native depth and test replacement mode.