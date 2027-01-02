# Exclusive tactical rendering · Can the independent image arrive in time?

2 January 2027 · OpenSpec experiment A, 5.5c–e. [Inputs and native paint proof](2027-01-02-exclusive-encounter.md). [Tasks](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md).

**Decision.** Keep the original order and shader. Limit each draw to the screen rectangle that can contain that placement. This preserved every checked sample and removed most of the fleet cost in the private replay. A faster alternative changed colour and failed. Neither version is deployed. The old game, player and inspector have not been changed.

## Matched GPU trials

The overhead fleet is the stressful case for submission count. In the first five of its six views, 151 placements represent 65 owners and 67 distinct transforms. The last view has 138 placements. The other recording has one to five placements over twelve views. Replay all of them, including coincident formation members. Never reconstruct a missing asset from a later frame.

The stock control uses the same 200% Adaptive and 8× Geometry AA inputs as the saved Shipping replay. The first alternative draws the scene into one geometry target and shades the scene together. The second (bounded) keeps the original per-placement target, clears, draws, shader and order. It projects the eight corners of the uploaded mesh bounds and pads the rectangle by four **output** pixels. It uses the whole viewport on an unsafe, behind-camera or unusable projection. Genuine occlusion still goes through the depth test. It never infers an owner, drops a draw or changes the fallback policy.

Each case runs a separate original control and three instrumented x86 D3D11 builds on identical resident inputs. Eight warm-ups, then 24 measured synchronous copies per view and path, with order rotated. Each timer spans the work on the GPU. Wall time ends after readback and CPU packing and includes the GPU wait. The rows below pool measurements across poses. They exclude UE scene rendering, upload, launcher work, SFC, HUD and display. They cannot establish frame rate or a deadline pass.

| Recording and path | GPU median / p95 ms | Wall median / p95 ms | Wall p99 / worst ms |
|---|---:|---:|---:|
| Fleet original | 20.566 / 21.489 | 24.087 / 25.352 | 26.071 / 26.559 |
| Fleet bounded | **1.762 / 2.705** | **5.295 / 6.689** | 7.935 / 15.466 |
| Fleet single, rejected | 1.018 / 1.549 | 3.235 / 4.595 | 5.667 / 10.052 |
| Skirmish original | 1.292 / 2.002 | 3.401 / 4.580 | 4.963 / 10.614 |
| Skirmish bounded | **0.840 / 1.554** | **2.868 / 4.233** | 6.569 / 15.391 |
| Skirmish single, rejected | 1.015 / 1.553 | 3.005 / 4.162 | 4.639 / 7.503 |

The fleet geometry stage fell from 19.847 to 0.935 ms median. Submission on the CPU rose from 3.045 to 3.289 ms and reached 12.921 ms once. The bounded skirmish run had an 11.672 ms CPU pack outlier. Its wall p99 regressed. Peak sampled local memory was the same between methods, 527.36 MiB fleet and 527.10 MiB skirmish, excluding UE and the extra inspection after timing.

The three original controls (published, rebuilt and timed) must agree on the same bytes. Each measured output must be stable. Across separate UE launches the new source images differed from the saved references by 145 fleet RGB pixels (up to four levels) and 79 skirmish pixels (one level). Those differences were present before changing the resolve. An extra untimed draw compares colour and D32 at each of the eight sample positions, then final colour, reconstructed coverage and packed 565 words. The separate sampler checks the stored resolve, including hardware rounding. Directly rounding the theoretical alpha was unreliable for partial coverage. All equality checks compare the actual buffers.

| Candidate | Different sample colours | Different final pixels | Different 565 words | Depth / coverage changes |
|---|---:|---:|---:|---:|
| Bounded, both recordings | 0 | 0 | 0 | 0 / 0 |
| Single, fleet | 1,148 | 100 | 20 | 0 / 0 |
| Single, skirmish | 2,102 | 182 | 51 | 0 / 0 |

Bounded passed 37,324,800 final pixels and 298,598,400 colour/depth sample locations across 18 views. Only 1,561,158 sample locations had geometry. This makes a close-zoom check important. The single pass differed on seven views, starting at fleet frame 529. Maximum final channel difference was one code value. Even those small changes reached 71 packed words. The driver-level reason remains unproven.

## Where the time goes before the HUD

[The clock join](../../tools/ue_wrapper/exclusive/world_delivery.py) uses the sealed CONTACT-003 recording, with no extra observation. Match source scenes 764–5638 to display ordinals 765–5639 by the original scene and translation evidence. Verify the common clock, process, thread, native lock and role, operation order and wraparound before measuring. All 4,875 tactical frames joined. Here “close” means **entry** to the outer EndScene call. The guarded lock follows the device end. The translated read callback is after D3D11 Map and does not timestamp the return of the native Lock.

| Observed interval, ms | Min | Median | p95 | Max |
|---|---:|---:|---:|---:|
| Outer begin to close | 0.5035 | 1.8570 | 2.2043 | 12.1963 |
| Last model call to close | 0.0398 | 1.1283 | 1.3723 | 10.6616 |
| Close to guard entry | 0.0015 | 0.0041 | 0.0065 | 0.8075 |
| Guard entry to translated read | 4.5414 | 11.7493 | 13.5339 | 18.3596 |
| Translated read to guard exit | 1.2209 | 1.3763 | 1.5212 | 2.7139 |
| Outer begin to flip | 7.7571 | 15.9502 | 17.7664 | 26.5373 |

There is virtually no time between completing the scene description and entering the paint guard. Much of the time *inside* the guard precedes the translated read. That wait may shrink when original drawing is removed. The remaining time already includes native work. Treat neither as free rendering time. Do not add these rows to timings from a different process or change the 50 ms startup and 33.33 ms steady limits.

Scene-entry and scene-close cameras both matched the first primary camera on all 4,875 frames, including the 218-frame Fleet resize from 1720×1020 to 1680×980 at frame 4186 and back at 4404. The first intermediate setter matched zero frames and the last setter only 1,297. A useful early start would prepare from the entry camera, then verify the actual placements, camera, viewport, target generation and scene before delivery. Never use a previous scene as a substitute.

The [existing paint checks](2027-01-02-exclusive-encounter.md#where-sfc-can-still-paint) and the read-only graphics atlas phase 4 interface agree on preserving the first successful guarded back lock after device end, including cursor-free frames. The atlas reuses parts of this recording and decoder. It supplies corroborating interpretation, not a second independent run.

## Reproduction

Run with the documented Windows Python from the project root. Use new cost receipt numbers. The helpers build in temporary project subdirectories. No game, live input, profile edit or observer installation is involved.

```powershell
& $py -I -B tools/ue_wrapper/exclusive/world_delivery.py
& $py -I -B -u tools/ue_wrapper/exclusive/world_costs.py cost-005 fleet-002
& $py -I -B -u tools/ue_wrapper/exclusive/world_costs.py cost-006 sample-007
```

Original receipts under `artifacts/ue-exclusive/world` are `cost-003/results.json` (fleet, SHA-256 `03db5704412479eb6411e2734b4aa2c3db119396d0704410f38402ebe93615b9`) and `cost-004/results.json` (skirmish, `e4768c02a5aa0e1b6415700e2a7616f0052b18bb31105dc4740212e91e83800e`). Both preserve per-iteration timings in microseconds and the helper, host, shader and calibration identities. The scene and source receipts remain local.

## Maximum zoom

[The isolated zoom control](../../tools/ue_wrapper/exclusive/world_zoom.py) used mission two from [the old flicker run](2026-12-31-zoom-baseline.md). It used the actual pose and light damage for the FCA, revision 4, with its prepared atlas. No other ships, native imagery or sky were supplied. The new host output goes through the published, rebuilt, timed and bounded versions of the current sky-capable resolve, each with the same black background. The earlier damage proof supplies the asset and host identity. Its older resolve predates the sky path.

| Frame | 3816 | 3861 | 3902 | 3903 | 3950 | 4050 |
|---|---:|---:|---:|---:|---:|---:|
| Viewport covered by the FCA | 66.78% | 69.50% | 70.20% | 29.80% | 70.20% | 70.20% |

Five poses use the recorded closest distance. Frame 3903 pulls away. The percentages measure actual covered 8× samples in the 1720×1020 viewport. The old projection estimate used a coarser grid. Across the six comparisons all 99,532,800 sample locations matched, including 52,867,075 covered ones. No changed colour, depth, coverage, alpha or packed word. The [native bounds test](../../tests/ue_exclusive_world_bounds.cpp) also checked the four-pixel pad, Y direction, resize, screen clipping, invalid coordinates, non-finite matrices and near-plane fallback. Code review found a missing non-finite check on the depth term. The private prototype now rejects it and the native test covers the case.

At maximum zoom the median GPU time was essentially flat, 1.594 ms original and 1.592 ms bounded, with p95 of 2.497 and 2.393 ms. Wall time to packed output went from 3.632 to 3.772 ms median and 4.778 to 4.944 ms at p95. There is little empty area to skip. This does not explain away the original stall. The 120 measurements per method repeat fixed inputs at the five maximum poses. They exclude live UE shading, scheduling and communication.

Use `& $py -I -B tools/ue_wrapper/exclusive/world_zoom.py zoom-002` with a free tag. Original receipt `zoom-001/results.json`, SHA-256 `e1d34c62238746ef9756a98a683cf55879fe25c2641a3e8f9e3550bb658439bb`.

## Recorded repair with a controlled camera

The local search covered 36 application logs and 750 damage events. Two recorded a reduction in the applied tier for one owner and revision. Only one explicitly confirmed a bound surface on both sides. Run `20261212-034740-362674-in-game`, Hydran destroyer HDD, owner 34, revision 26. This is a material control for 5.1. The cause of the drop in damage and the exact in-game camera at repair are unverified.

[The control](../../tools/ue_wrapper/exclusive/world_repair.py) joins each qualified update to the most recent source words for that exact owner and revision. It rejects a later substitute or a different layout. The source packet hash, definition, rest placement, geometry and surviving material descriptors agree. Two duplicate base maps no longer present in this recording matched both the original BMP digest and the decoded BGRA digest from the relocated test copy. The damage pairs matched by name. The current calibrated offline host used the original sheet format and this ship's own legacy surface. The historical run did not record sheet digests. This does not prove parity for the newer card atlas.

The definition records an admission pose only. The fixed view retains its orientation and projection and translates the eye for a readable close view. The first attempt exposed a private host restriction requiring equal owner and revision. The [fleet convention](../../tools/ue_wrapper/exclusive/world_fleet.py) converts the tuple to one private occurrence slot after validation. The control preserves (34, 26) in the result and uses (34, 34) only in temporary replay input. Do not impose that equality on gameplay or use these labels to merge two ships.

| Observed application frame | Settled tier | Pixels changing by over ten channel levels since previous |
|---|---|---:|
| 6,667 | Light | First sample |
| 7,340 | Medium | 96 |
| 7,674 | Heavy | 302 |
| 8,144 | Medium | 302 |

The two medium images differed by at most eight levels. 14,475 pixels differed by some amount, so the colour result is not bit exact. All four depth and owner planes were byte identical. No active transition, fixed-heavy override or missing surface survived capture. This checks the settled reduction at a constant viewpoint, without measuring transition duration or introducing substitute events in the January battle.

Run `& $py -I -B tools/ue_wrapper/exclusive/world_repair.py repair-003` with an unused suffix. The four original frames and receipt are local under `artifacts/ue-exclusive/world/repair-002/`. Receipt SHA-256 `b8a3a73fc4a171e4df797951b16a6dad703248324b282d8ca6ebe1740b74873f`.
