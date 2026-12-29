# Ship detail and delivery costs, 22 December 2026

## Decision

Test **150% + Anisotropic 16x + Triangle coverage** in gameplay. The High preset starts at 150% with 8x. Changing sampling to 16x shows Custom. AA is independent and defaults to Off. The development launcher and the separate player stage accept this combination without preparing ships again. The installed player, profile files, tone mapping and lighting calibration were left alone.

The [earlier lab](2026-12-22-ship-aa.md) compared approaches. These checks use the actual player compositor and inspector reader. This is standalone evidence on the development PC. A sponsor gameplay check is outstanding. SMAA remains an optional follow-up. No temporal mode or additional surface control qualified for release.

## Native ship return

The x86 test publishes one FCA mesh with the normal background geometry publisher and imports it once. It applies the saved camera and one or six separate per-owner model transforms. It uses the player's coverage pass, compositor and actual per-owner submission order for a native 1920×1080 eight-sample target. This differs from the faster batched prototype. No SFC process runs. Saved UE triplets use 16x filtering.

For the pan check, a diagnostic target with readable sample views exposes the eight colour and depth samples separately. The diagnostic clears alpha to zero. Every accepted ship sample writes one. The test rejects disagreement between written alpha and visible depth, or a resolved pixel rounding to a different sample count. A first attempt inferred all counts from a tightly rounded UNORM byte. The driver varied by up to 1.375 code steps from the ideal average. A direct sample read resolved that ambiguity.

Across **16 views at each of FL10.1 and FL11.0**, all 265,420,800 sample comparisons per feature level passed. Coverage metrics were identical between feature levels. The comparison uses the same 16×16 independent area grid, the union of boundary and mismatched pixels, and seven moving view pairs. Lower RMS is better.

| Mode | Outline RMS | Pan change RMS |
|---|---:|---:|
| 150% Off | 13.641% | 13.027% |
| 200% Off | 9.084% | 9.773% |
| 150% guarded prototype | 6.164% | 8.357% |
| **150% player triangles** | **6.165%** | **8.357%** |

The player beat both Off controls in every view. It reproduced the improvement within 0.001 percentage point of the prototype mean. Raw results still differ. Of 2,519,249 painted pixels, 132 differed in sample count from the independently transformed prototype (at most two samples) and 404 differed by more than one RGB code. The two paths use different matrix evaluation and target bindings. The measurements do not isolate a single cause for these small differences. The pass still approximates colour from available texels and cannot recreate absent shading.

### Return cost

Each row pools three fresh processes per view on FL10.1, 48 timestamp intervals each after 60 warmups. Cost includes clear, visibility, per-owner insertion and hardware resolve. It excludes UE shading, the initial geometry upload, CPU work, synchronization with SFC and the diagnostic readback. Local memory is the maximum DXGI process usage sampled before readback, including targets and the current triplet. It excludes the separate UE renderer.

| Scale | Triangle pass | One FCA, median / p95 ms | Six FCAs, median / p95 ms | Peak MiB |
|---|---|---:|---:|---:|
| 100% | Off | 0.042 / 0.052 | 0.142 / 0.156 | 167.8 |
| 100% | On | 0.426 / 0.471 | 1.497 / 1.761 | 247.9 |
| 125% | Off | 0.176 / 0.186 | 0.899 / 1.144 | 182.6 |
| 125% | On | 0.422 / 0.435 | 1.362 / 1.623 | 262.7 |
| 150% | Off | 0.176 / 0.187 | 0.909 / 1.151 | 198.7 |
| 150% | On | 0.437 / 0.446 | 1.368 / 1.769 | 278.8 |
| 200% | Off | 0.176 / 0.187 | 0.901 / 1.140 | 239.4 |
| 200% | On | 0.422 / 0.443 | 1.347 / 1.757 | 319.5 |

At 150% the median cost increase was **0.26 ms single, 0.46 ms fleet, 80 MiB**. The 200% source itself costs more to render. The return table alone cannot predict whole-game FPS or the best choice on another PC.

## Inspector

Seven modes ran in three rotating orders with a fresh offscreen UE process and reader each time. A static FCA at 960×540 logical size used the original lit profile with temporary overrides. Each run first compares the real GPU output against the CPU export path on the same leased frame. Off was byte-identical. No static case differed by more than one code. The earlier moved-camera and resize tests have [separate limits](2026-12-22-ship-aa.md#inspector).

The reader timestamps 48 transfers after five warmups. Times omit UE rendering, PNG comparison, WPF presentation and IPC waits. Memory comes from Windows dedicated GPU counters sampled together every 50 ms while both processes have allocations. There were 3–8 overlapping samples per run. These are sampled peaks, and shared allocations can count against both processes.

| Scale | Sampling | AA | Reader median / p95 ms | Reader peak MiB | UE and reader peak MiB |
|---|---|---|---:|---:|---:|
| 100% | Original | Off | 0.004 / 0.005 | 17.7 | 1154.3 |
| 100% | Original | Triangles | 0.172 / 0.362 | 54.0 | 1235.4 |
| 150% | Original | Off | 0.008 / 0.008 | 22.8 | 1220.6 |
| 150% | 16x | Off | 0.008 / 0.008 | 22.8 | 1223.1 |
| 150% | 16x | Triangles | 0.312 / 1.441 | 101.1 | 1354.8 |
| 200% | 16x | Off | 0.013 / 0.013 | 29.8 | 1439.9 |
| 200% | 16x | Triangles | 0.519 / 1.722 | 166.0 | 1642.9 |

In separate WPF orbit checks at 1430×1080, the median of three runs showed 58.75 versus 59.25 presentations/s (Off versus triangles). Distinct poses fell from 46.25 to 42.63/s. The p95 gap between new poses grew from 32.25 to 46.42 ms. Median pose age was 47.36 versus 47.15 ms, p95 63.35 versus 63.21 ms. First frame was 8.674 versus 8.673 s. A steady display rate can hide a less smooth orbit.

## Surface controls

### 3B.1 · Sharpening

The isolated contrast-adaptive shader uses the centre and its four neighbours, reduces gain near high contrast and clamps the output to the local channel range. Its eligibility mask requires full sample coverage, consistent ownership over possible colour donors, depth within 1% and a protected neighbourhood. The test checks two touching owners, a high-contrast step, a one-pixel hole and clear space. Zero preserved every byte. There was no measured overshoot, alpha change or cross-owner sampling. Both feature levels agreed on the synthetic scene and the two anchor views.

The reference for detail is the 200% Off render, not ground truth. The motion residual measures how much the error changes between corresponding frames. All strengths were measured on the same eligible pixels of the 16 guarded 150% composites.

| Strength | Mean changed pixels | Mean absolute RGB error, 8-bit | Motion residual RMS |
|---:|---:|---:|---:|
| 0 | 0 | 2.3116 | 3.1953 |
| 0.25 | 4,734 | 2.3178 | 3.2924 |
| 0.5 | 11,137 | 2.3659 | 3.4164 |
| 1 | 19,052 | 2.4820 | 3.6846 |

The full-screen filter alone measured 0.0113 ms median and p95 with 18.51 MiB above device baseline in the standalone test. This omits creation of the conservative eligibility mask. No strength improved the moving view, so keep sharpening out of the controls.

### 3B.2 · Specular filtering

A material experiment measured unresolved normal variation over 2×2 cells and added half the variance to roughness raised to the fourth power before taking the fourth root. Compare a single filtered GGX distribution term against the average of four independent samples over 50 half-vector directions. The test requires greater than 99% average painted alpha. Source colour, alpha, emissive, normal and roughness remained byte-identical. All 58 FCA hull inputs lacked a separate normal map and returned ordinary roughness mips unchanged.

| Progressive-01 stage | Opaque cells | Changed over 1 code | Mean absolute distribution error before → after |
|---|---:|---:|---:|
| Light | 1,697 | 1,018 | 0.10186 → 0.07488 |
| Medium | 7,787 | 4,471 | 0.12202 → 0.09037 |
| Heavy | 19,781 | 9,772 | 0.10933 → 0.08036 |

This is a 26–27% reduction in **one analytical highlight error**. Gameplay shimmer remains unmeasured for this technique. The live damage path in `SFCSessionSubsystem.cpp` uploads a single level for each of nine artwork planes and one exact lookup table. The lookup is point-filtered and `DamageProjectionMaterial.h` loads its integer texels directly. A new slider would have no lower material levels to affect. Revisit during explicit material preparation with stamp-aware filtering, mip selection, masked borders, emissive parity and a moving-view comparison. Do not mip or average numeric lookup IDs.

### 3B.3 and 3B.4 · Texture filtering and shadow samples

A private UE 5.8.4 build changed only the continuous texture sampler and the shadow sample count. It recorded the active bias and requested ray count, leaving other lighting, image controls and distance calibration intact. Three runs of nine configurations gave 432 captured frames. All used identical scene and launch input hashes. Pixel indices, owner IDs and depth matched bit-for-bit. The comparisons use complete, consistent, shallow-depth footprints in both sources. Numeric damage lookup uploads and material expressions were outside the override. This test used the intact hull.

| Bias in mip levels | Shadow rays | Close MAE | Lettering MAE | Fleet MAE | Motion RMS | Capture median / p95 ms | Peak MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | Auto | 1.534 | 1.307 | 3.196 | 3.613 | 3.601 / 4.352 | 1926 |
| −0.5 | Auto | 1.514 | 1.302 | 3.161 | 3.615 | 3.604 / 4.427 | 1927 |
| −1 | Auto | 1.526 | 1.302 | 3.267 | 3.681 | 3.537 / 4.292 | 1929 |
| +0.5 | Auto | 1.723 | 1.853 | 3.382 | 3.679 | 3.630 / 4.394 | 1927 |
| +1 | Auto | 1.967 | 1.967 | 3.676 | 3.757 | 3.498 / 4.216 | 1923 |
| 0 | 1 | 1.534 | 1.307 | 3.196 | 3.613 | 3.488 / 4.308 | 1923 |
| 0 | 2 | 1.534 | 1.307 | 3.196 | 3.613 | 3.598 / 4.234 | 1927 |
| 0 | 4 | 1.534 | 1.306 | 3.196 | 3.613 | 3.616 / 4.454 | 1926 |
| −0.5 | 4 | 1.513 | 1.301 | 3.161 | 3.615 | 3.698 / 4.529 | 1923 |

Each GPU row pools the last 64 of 80 UE capture intervals from each run. It includes warm fixed poses as well as the final 16 sampled views. Dedicated memory is the peak sampled at 100 ms intervals for the offscreen UE process, including runtime overhead. The timing, memory and comparison masks differ across the reader, native return and capture labs. Do not add the three tables together.

A −0.5 bias slightly improved some stills without improving motion. Positive bias softened the oblique registry. The shadow-casting key has zero angular width in this calibration. The fill casts no shadows. Increasing from one to four samples changed repeat-to-repeat RMS at the bridge from 0.0704 to 0.0709 and at fleet distance from 0.0145 to 0.0154. There is no demonstrated benefit for this setup. A softer source would need its own comparison. Keep the original bias and automatic ray count.

## Verification and local evidence

- 78 focused checks across 12 suites passed in the Windows user context. Inspector discovery explicitly checks all 15 operations. The real reader and production geometry mapping tests require the Windows account boundary.
- The development launcher passed 6,566 checks over 127 fields. All nine saved profile files matched before and after the test. The inspector CPU reference passed at 960×540 and 1920×1080, averaging 15.75 and 64.25 ms respectively over five runs. This excludes readback and explains why the live GPU path is preferred.
- After scratch cleanup, the standard staging verifier checked all 1,414 files against the separate supported test copy. The untimed calibration preflight and all four native qualification records passed. Recording is off. The installed player and test profile hashes still match the [earlier receipts](2026-12-22-ship-aa.md#3f--selected-rollout).
- `artifacts/ue-surface-lab` keeps `surfaces-combined.json`, all three rounds, the lossless colour deltas and neutral baseline, `variance.json`, `detail-four/score.json`, `measured-x86.jsonl`, `direct-pan.jsonl` and `direct-pan-110.jsonl`. Intermediate build products are disposable.
- `artifacts/inspector-aa/cost-a.jsonl` and `verified-{live,coverage}-{1,2,3}` hold the separate inspector results.
- Retained `artifacts/ue-aa-staging/player/SFCUE`, previous builds, the test inventory, the prepared generation receipt and replay results. Removed only this test's isolated compiler intermediates (2,710,981,624 bytes) and disposable two-model preparation checkout (545,480,666 bytes) after comparing source and package inputs to retained copies. No installed game files or settings were removed.

### Repeat on the private workstation

Use the project Python and the retained [motion captures and SMAA comparison](2026-12-22-ship-aa.md). Start from the repository root. Use fresh file names for each result. The x86 player and x64 inspector builds require the corresponding Visual Studio developer prompts.

```bat
set "Q=artifacts\ue-surface-lab"
set "M=artifacts\ue-motion-lab"
cl /nologo /std:c++20 /O2 /EHsc /MT /W4 /WX /Itools\d3d9_proof /Itools\remix_runtime tests\ue_player_cost.cpp /Fo:%Q%\cost.obj /Fe:%Q%\cost.exe /link d3d11.lib d3dcompiler.lib dxgi.lib ole32.lib
python -B tools\ue_wrapper\measure_player_return.py %M% %Q%\cost.exe %Q%\new-player.jsonl
python -B tools\ue_wrapper\measure_player_return.py %M% %Q%\cost.exe %Q%\new-pan.jsonl --pan
python -B tools\ue_wrapper\measure_player_return.py %M% %Q%\cost.exe %Q%\new-pan-110.jsonl --pan --feature 110
```

In the x64 prompt set `GAME` to the verified test copy and `PROFILE` to the read-only lit profile.

```bat
set "Q=artifacts\ue-surface-lab"
set "I=artifacts\inspector-aa"
cl /nologo /std:c++17 /O2 /EHsc /MT /LD /W4 /WX tests\inspector_aa_pair.cpp /Fo:%I%\pair.obj /Fe:%I%\pair.dll /link d3d11.lib d3d9.lib d3dcompiler.lib dxgi.lib user32.lib
python -B tools\model_inspector\measure_aa_pair.py %I%\pair.dll "%GAME%\Assets\Models\fca\FCA.MOD" "%PROFILE%" %I%\new-cost.jsonl
cl /nologo /std:c++20 /O2 /EHsc /MT /W4 /WX /Itools\d3d9_proof tests\ue_surface_detail.cpp /Fo:%Q%\detail.obj /Fe:%Q%\detail.exe /link d3d11.lib d3dcompiler.lib dxgi.lib
python -B tools\ue_wrapper\assess_surface_detail.py artifacts\ue-motion-lab %Q%\detail.exe %Q%\new-detail
python -B tools\ue_wrapper\score_ship_surfaces.py --report new-surfaces
```

`check_specular_mips.py` takes the private Progressive-01 folder. For a fresh surface lab, `qualify_ship_surfaces.py --prepare` stages a private copy of the motion fixture. Build its SFCUEWrapperEditor Win64 Development target, then use `--repeat` 1, 2 and 3 with `--cases` for the nine settings in `SETTINGS`. Run neutral-1 first. Rotate the remaining order. The capture tool refuses existing output directories. The scorer reads the original measurements without starting UE.
