# Fleet damage material updates • December 29

[The cost investigation](2026-12-29-bridge-costs.md) isolated a repeatable stall when many ships changed damage together. This checkout tests that specific case on branch `codex/damage-layout-variants` over `0820732`. It cannot identify the cause of a particular live gameplay flash.

## What changed

One FCA has 58 material slots. The old code assigned all three damage levels to each owned slot on every level change. That included diffuse, illumination and roughness parameters already present on the material. Each UE owner still holds its own materials. With the same family, generation and materials, the renderer now changes only the blend target and primitive weights. A duplicate state leaves the existing fade alone. Life-cycle and appearance refreshes still reset the binding. A changed family or damage library still forces the full assignment. The existing rules for missing artwork, clean hulls, repair and fixed-heavy breakup remain.

The second candidate also resolves all nine sheet textures once per required binding and uses stable parameter names. The resulting pointers live only for that call. With the prepared FCA, the old per-slot triplet loop did 1,218 resource queries per binding (58 slots × 3 levels × 7 queries). This excludes the separate eligibility check, surface setup and actual material writes. Counts describe calls in application code. UE may itself suppress writes with unchanged values.

## Offline simulator

The test used UE 5.8.4 Shipping, 1920 × 1080, offscreen, packed images, Ultra at 200%, 16× anisotropy, Adaptive interior AA and 8× Geometry AA. The source, motion and plan came from the same pinned FCA input for each matched case. The profile hash started with `dabc2be7`. The existing per-request budget remained 33.3334–40 ms. Each fresh process measured a four-second grid window. The synchronized controls ran for an additional 20 seconds before measurement to allow preparation. Startup, detailed native pixel verification and measured frames are counted separately.

### Same-frame damage bursts

The installed control was `879aef6b9498`. The first candidate `tier01` (`63adba8a43e5`) skipped the level-only rebind. The second, `tier02` (`6d99273528ee`), also resolved textures and parameter names once. Each pair reversed fleet size order. Every synchronized request listed below used a measured 33.3334 ms deadline. Attempt time includes the work up to a completed insertion or a fallback. A timeout does not tell us when that render would have finished.

| FCA owners | Build | Synchronized timeouts | Median burst attempt | Median first-to-last owner span in each run | All measured frames inserted | All-frame p95 in each run | GPU insertion median in each run |
| ---: | --- | ---: | ---: | --- | ---: | --- | --- |
| 32 | Original | 8/8 | 35.46 ms | 20.51 / 21.55 ms | 449/457 | 18.51 / 18.70 ms | 6.12 / 5.65 ms |
| 32 | Second | 0/8 | 21.03 ms | 3.72 / 3.81 ms | 465/465 | 18.76 / 17.86 ms | 5.65 / 5.65 ms |
| 64 | Original | 8/8 | 44.08 ms | 43.28 / 41.94 ms | 359/372 | 24.02 / 24.57 ms | 11.45 / 11.12 ms |
| 64 | Second | 0/8 | 28.38 ms | 7.41 / 7.67 ms | 392/392 | 21.16 / 25.36 ms | 10.95 / 11.26 ms |

The second build delivered all 768 requested owner changes in these 16 bursts. The recorded material slot count was zero on those changes. The original had no slot counter. Both builds applied the requested levels on the right owner, revision, source frame and sequence in the equal 120-request comparisons. The verifier checks the last warmup binding and rejects unprepared or changed layouts, wrong per-level totals, duplicated or dropped events. The event span includes logging and scheduling. It measures neither isolated CPU time nor GPU duration. The GPU column covers native insertion only. GPU insertion still scales with fleet size.

The first candidate also had no synchronized timeouts (8/8 bursts delivered at 32 and 7/7 at 64). Its first 64-owner run consumed 10.07 UE process cores on average versus 3.96 on repeat. The existing adaptive policy allowed up to 37.23 ms on those bursts. That run alone is insufficient evidence of an improvement against the control at 33.33 ms.

### Additional workloads

- Recorded motion delivered 228/228 measured frames. The grid swept 1, 2, 4, 8, 16, 32 and 64 owners. Together they delivered 1,754/1,754 on the second build, excluding 12 startup timeouts. The first build had one measured timeout at 64.
- With staggered changes the second build delivered 231/231 at 32 and 191/191 at 64. The first matched cycle applied 64 and 128 changes respectively with zero material slots rewritten.
- At steady medium the second build delivered 220/221 and 145/145. Frame 201423 at 32 had zero sequence, offer and members. There was no matching receiver entry. This counts as incomplete even though no deadline expired. The repeat delivered 222/222 and 183/183.
- The original draw-count damage stress on the second build delivered 228/228 and 190/190, then 231/231 and 175/175. Startup still had 47 and 52 timeouts at 64. These runs hit the bounded event log limit. Use source and insertion counts only. They cannot certify every individual applied level.

### Startup and installation

With medium damage held steady, four interleaved launches per build at each fleet size ran in ABBA then BAAB order. Median time to first complete fleet was 3.22 vs 3.49 s at 32 and 5.99 vs 5.82 s at 64 for the first and second candidates. The 32-owner test had six vs twelve warmup timeouts, 64 had 56 vs 53. After measurement began, the 32-owner runs had no losses. The 64-owner runs had one vs two timeouts. There was no source damage change in those three requests. The early trials cannot establish faster initial loading.

The next comparison rotated the original and both test builds through the order, three launches per build. The last column repeats the selected binary after staging at the normal executable path. Figures are median times to the first complete owner set. Each run started a fresh process with OS caches retained.

| Ships | Installed original | First isolated | Second isolated | Second installed |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1.518 s | 1.592 s | 1.596 s | 1.534 s |
| 32 | 3.133 s | 3.443 s | 3.597 s | 2.946 s |

The 32-ship isolated slowdown did not repeat on the normal path. Neither the process path nor driver behavior is established as the cause. The single-ship medians differ by 15 ms, within the observed variation. We selected the second build because it completed every synchronized burst at the same wait limit and removed redundant lookups while preserving quality. No startup speedup is claimed.

The installed repeat delivered 709/709 single-ship and 639/641 32-ship requests. The latter had four additional warmup timeouts. At 200423 in `stage42Medium2` the native gate logged no sequence, offer, entry or receiver record. As in the isolated steady run, the next full request succeeded. At 200234 in `stage42Medium3` the first late stage was fence observation. One valid layout rebind for owner 27 occurred in the same frame. This timing alone cannot attribute causation. Both cases had zero requested level changes. First admission and background validation remain separate follow-ups.

The installed synchronized test delivered 225/225 at 32 and 181/181 at 64, including all eight simultaneous bursts and 384 owner transitions, with no redundant rebind. It had two and fourteen warmup timeouts respectively. Every burst used the original 33.3334 ms wait. The longest burst at 64 was ready after 30.636 ms and finished insertion after 35.657 ms. The wait limit applies to output readiness. It cannot guarantee presentation inside that period. Installed native GPU insertion medians were 6.10 and 11.44 ms. The installed replay delivered 226/226.

## Rendering, ownership and regression checks

- The live change sits in [SFCWorldDamage.cpp](../../src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private/SFCWorldDamage.cpp) and the [binding policy](../../src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private/SFCDamageUpdate.h). The cooked files and engine matched the control. Only the Shipping renderer, symbols and three generated package manifests differed. The three changed UE source files were the implementation, the private helper and the subsystem declaration.
- The Inspector builds the same UE source. Its manual stamp preview has no fleet of live owners. This change adds no visual control or separate UI or MCP behavior. The offline check used the Inspector's prepared layout reader, the same FCA and camera, calibrated shading, original artwork and four captured fragments. No standalone Inspector installation was replaced.
- Captured 16 stills at 512 × 288 for each of eight cases in the original, both candidates and a repeat original. Compared 128 second-candidate frames to the installed control. To compare the same point in the fade, only the disposable still-probe profiles used a zero-second transition. Live-clock simulator and late-arrival fixtures used the existing profile. The seven checkpoints were clean, light, medium, heavy, medium, light and clean. Both prepared variants matched the original's hull mask, level and weights, with a largest RGB channel difference of 1/255. SFC-derived fallback, unavailable artwork and the four fragments stayed within 2/255. Missing artwork stayed clean. Every fragment began at fixed heavy. A repeated original layout 2 capture itself differed by up to 13/255. The probes do not establish perfect determinism or replace user review of moving ships.
- On the second candidate, a late FCA joined after 205 incumbent commits. Both retained distinct prepared layouts. The incumbent completed damage and repair, and the missing-member test left the other ship undamaged. Late and simultaneous runs recorded 39 and 18 events. Four in each touched 58 material slots, the rest touched zero.
- The independent GPU comparison initially stopped because its historical CPU reader expected loose BGRA files. [The reader](../../tools/ue5_proof/verify.py) now checks the pack identifier, size, offsets, extents and SHA-256 for sampled textures. [Shared definitions](../../tools/ue_wrapper/qualify_cohort_pixels.py) inherit the same verified pack only for matching content. The original loose-file path and thresholds are unchanged. The saved capture passed on reanalysis. Fresh control and candidate captures matched byte for byte on the two color, two depth and two ID buffers (1,843,200 pixels per channel set). The independent reference checked 9,119 and 11,043 interior samples. Color matched within tolerance on 99.56% and 99.43%, owner on 99.85% and 99.78%, depth on 100% and 99.991%. Both rejected the previous frame. This unlit reference tests transport and depth separately from the shaded damage checks.


## Evidence and next step

- Follow [fleet cost controls](../DIAGNOSTICS.md#fleet-cost-controls) with fresh names. Local evidence is under `artifacts/bridge-simulator/runs`. Compare `bindControlA/B`, `bindCandidateA/B` and `lookupSyncA/B`. Other groups use `bind` or `lookup` plus `Steady`, `Stagger`, `Early`, `Legacy`, `Arrival` or `Pair`. `gateC`, `gateA` and `gateB` are original, first and second startup checks. `stage42Medium1–3`, `stage42Sync` and `stage42Replay` verify the installed build. Recomputed 38 pre-install runs covering 88 cases and 17,861 measured attempts. There were 17,833 valid insertion GPU timestamps. Rechecked all nine installed cases separately. Compare like workloads only. All measured cases retained the same native pixel coverage for their inputs and zero steady AA bypasses. The existing startup bypasses while geometry arrives are counted separately.
- Local `visual/settled` and `qualification` folders in the simulator hold the image and GPU probes. 185 Python tests passed, including a correction to the calibration test to mock the service at its current `ue_play` import. C++ passed 187 binding checks, 2,016 transition checks and 205 source damage checks. The [C++ binding test](../../tests/ue_damage_material_tests.cpp) uses the UE runtime private and `src/rendering/ue` include paths, C++20 and warnings as errors.
- The active internal Shipping build and receipt match `tier02`. Single and six-owner additive and replacement, disconnect and viewport checks passed under `artifacts/ue42`. All four active receipts match the new package. The 34-file rollback is in `artifacts/ue42/prior` with hashes in `rollback.json`. It includes the old 27 package files, receipt, four qualifications and two superseded source files. The new private header was absent from the old build. No game, driver, appearance or quality setting changed. All eight saved profiles and the timed profile matched the pretest hashes.
- The external archive at `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive` holds `Relief52-Dec16` (196,555,774 local bytes including checksum record) and `MaterialUpdates-20261229` (439,154,016 local bytes for the superseded first build and exploratory clock trial). Verified every file against SHA-256 before removing those local copies. These totals describe removed copies, not net disk growth after new evidence. The active package and current rollback have no dependency on D. Read-only timed offscreen, optional diagnostic window and untimed calibration checks passed again. Evidence use at preflight was 19,277,675,847 bytes against 20,000,000,000, including room for the 570,425,344-byte reservation.
- Local work only. No commit, push, merge, public package or live gameplay. Obsidian sync remains pending while the desktop CLI is unavailable.

Run the combined [3Z.5, 3SR.5 and 4.3 checkout](../../openspec/changes/improve-ue-ship-image-quality/tasks.md) in the verified test copy with the same profile and 90-second timer. Use the FCA and a Klingon, ideally with multiple ships taking fire together. Watch the first swap, hold wide for five seconds, zoom fully in and back, switch targets and watch damage changes, shields and UI. Note any flash times. Exit normally at the two-beep cue.

```cmd
"C:\Project\SFC Modernization\SFC-Modernize Engine\artifacts\ue34\check.cmd" --execute
```
