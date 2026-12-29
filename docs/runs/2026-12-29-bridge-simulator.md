# Bridge simulator • December 29, 2026

The bridge alone can miss its deadline under fleet load. This is a reproducible developer workload. SFC simulation, legacy draw interception, the original background and actual scanout are absent. These timings cannot apportion CPU versus GPU time, set a player fleet limit or prove visible flashes.

## Procedure and boundaries

Use the [diagnostic instructions](../DIAGNOSTICS.md#standalone-bridge-simulator). The local evidence is under `artifacts/bridge-simulator/runs/`. Each case starts a fresh Shipping service and exercises the production mapping, native Acquire/Commit receiver, 1920×1080 D3D11 target and offscreen pacing. The unchanged timed profile uses 200%, 8× Geometry AA, Adaptive interior AA and 16× anisotropy. Packed images were active. No prepared enhancement generation selected. This is the streaming fixture, with its damage schedule, one shared geometry and unique owner identities. It does not measure a prepared roster or a different asset per ship.

The December traces lack per-frame camera data. Replay uses the retained October 23 LIVE-SCENE-001 FCA owner 3, revision 4, frames 1571–1800. SHA-256 pins cover the asset, metadata and updates. The recorded window spans 3,765 ms with a final 100 ms hold. World, view, projection and viewport fields enter a fresh session. The existing fixture recomputes aspect and composed screen coordinates. The latest available pose is sampled at each attempt. All 42 updates were selected in order, with 185 holds and zero skips in scale02. This is pose playback, not mission simulation.

Grids use 20-unit pitch and constant camera-space depth of 310. The ships occupy more total pixels as counts increase. Each case targets at most 60 attempts/s. First full is elapsed from the native loop start to the first complete insertion, excluding process startup. The performance window starts after at least 35 full frames and a successful independent pixel check. Verification readback is outside that window. Synthetic cases measure four seconds. Every final check found pixels for every requested owner. The Geometry AA bypass count covers complete warmup frames. All measured full frames selected Geometry AA.

## Results

Scale02 ran descending, then replay. Scale03 repeated larger counts ascending. Times are milliseconds. Median and p95 include only complete frames and exclude pacing sleep. Wait measures gate entry to output ready, and insert measures ready to the last insertion timestamp. These elapsed intervals include scheduling. Misses are recorded separately and excluded from successful-frame percentiles.

| Case | First full | Warm timeouts | Warm AA bypass | Full | Attempts | Timeouts | Median | p95 | Wait median | Insert median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| scale02 64 | 5640.87 | 34 | 15 | 68 | 109 | 41 | 30.58 | 38.83 | 23.88 | 5.14 |
| scale02 32 | 3031.76 | 7 | 17 | 143 | 171 | 28 | 19.43 | 31.78 | 15.47 | 3.04 |
| scale02 16 | 2075.38 | 1 | 12 | 212 | 212 | 0 | 16.74 | 29.4 | 13.81 | 1.98 |
| scale02 8 | 1540.78 | 0 | 6 | 231 | 231 | 0 | 15.12 | 20.97 | 12.95 | 1.26 |
| scale02 4 | 1615.85 | 0 | 3 | 235 | 235 | 0 | 15.32 | 17.56 | 13.39 | 1.06 |
| scale02 2 | 1728.5 | 1 | 2 | 236 | 236 | 0 | 13.86 | 15.94 | 12.5 | 0.66 |
| scale02 1 | 1452.62 | 0 | 1 | 236 | 236 | 0 | 13.41 | 15.17 | 12.15 | 0.53 |
| scale02 replay | 1396.22 | 1 | 1 | 227 | 227 | 0 | 13.54 | 16.87 | 12.33 | 0.53 |
| scale03 16 | 1910.57 | 1 | 13 | 218 | 218 | 0 | 15.78 | 26.98 | 13.51 | 1.47 |
| scale03 32 | 2855.39 | 1 | 21 | 160 | 180 | 20 | 18.38 | 34.47 | 14.97 | 2.47 |
| scale03 64 | 5192.45 | 31 | 20 | 63 | 106 | 43 | 29.56 | 42.06 | 23.91 | 5.1 |

## Findings and verification

The main increase precedes output readiness. Insertion also grows from 0.53 ms for one to approximately 5.1 ms for 64. Next isolate the renderer and submission queue with correlated CPU and GPU timestamps and hold projected area constant while varying owner count. Compare prepared and streamed assets separately. The current grid grows both count and total area.

The two pilot launches exposed a string-path error in post-run hashing. The corrected runner accepts paths read back from the evidence manifest. The first sweep (scale01) had one steady timeout at 16 and failed independent AA evidence at 32. At 64 its diagnostic hardware replay budget ran out after 96 checks and it reported 23 mismatches. Repeat01 reached verification before AA selection in both large cases. These trials remain excluded. Verification now waits for a complete AA-active frame and reports warmup bypasses separately. The simulator build expands the independent replay allowance to 512 while preserving every sample comparison and zero mismatch requirement. Scale02 at 64 needed 117 such checks and finished with zero mismatches. No production policy changed.

Six Python tests pass. Both final summaries were recomputed from retained logs and CSVs, with unchanged input hashes and successful player cohort replacement qualification. The diagnostic output tree uses about 3.4 MB. Read-only timed gameplay preflight was short by 44,656,707 bytes against its evidence budget. No game run, cleanup or settings changes.
