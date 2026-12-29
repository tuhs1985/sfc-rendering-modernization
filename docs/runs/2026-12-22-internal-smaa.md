# Internal ship AA on the player return, December 22

## Side-by-side

The sponsor's December 22 screenshot compared a shifted UE ship with the native SFC ship. Both AA passes required Inserted, while side-by-side returns Displayed. The outline also projected the unshifted source pose. These two issues invalidate that screenshot as an AA comparison.

The development build retains Displayed, applies Interior AA on the returned image and uses the sealed camera X translation for triangle projection. Tests reject missing, modified and leaked shifts. No changes to source poses, user settings, inspector or installed standalone.

Under `artifacts/ue-compare-aa`, compare100, compare125, compare and compare200 exercised all six live AA choices on six ships at 100, 125, 150 and 200 percent. Separation went from 2 to 4 to 6, then back to replacement. Each verified six shifted frames with colour, depth, native text and effects, 300 displayed owner draws and 60 suppressed. No interior bypass or triangle initialization errors. The first triangle upload used the existing fallback for 24 owner draws at the first three scales and 30 at 200 percent. All three requested triangle samples per scale passed after upload. Normal replacement live1 at 150 percent also passed with 24 initial fallback draws.

The four normal GPU qualifications, light discovery, 54 regressions and untimed preflight passed. In-game comparison remains open.

## 3G.1 — Safety

Local work on `codex/damage-layout-variants`. The sponsor saw smoother outer edges in gameplay but could still see steps. The revised [order](../../openspec/changes/improve-ue-ship-image-quality/design.md#temporal-feasibility-before-smaa) retains triangle coverage. This is an offline test of complementary SMAA 1x. The [previous combination](2026-12-22-ship-aa.md#3a--smaa-1x-scale-and-coverage) used an earlier indexed prototype. This time the x86 replay submits the saved model and poses through the player's real geometry pool, projected triangles, depth checks and per-owner compositor. Only ship colour passes through SMAA. SFC, the installed player, the inspector and saved settings are untouched.

### Regression and correction

The first SMAA lab allowed a fixed device-depth difference below 0.001. That spans more world space at a distance. On the 150% single FCA at frame 64, 1,841 of 10,086 changed source pixels had a neighbour outside the player's projected depth tolerance. This counts unprotected neighbourhoods, not proven visible leaks. Using the same four-source-pixel depth tolerance in both directions and requiring all four adjacent pixels to match the owner reduced this to zero of 7,969 changed pixels at High. This is conservative around steep surfaces. The original threshold is available only to repeat the earlier lab.

With one owner and a near depth step of 0.0005, differently coloured moving layers must stay separate at three offsets. An adjacent same-surface diagonal must actually blend. A mixed-owner band exercises equal-depth owners. The independent readback also checks alpha, clear and border pixels and local colour range. These fixtures deliberately separate coverage from texture smoothing.

### Verified boundaries

- `tests/ue_smaa_internal.cpp` and `tools/ue_wrapper/check_internal_smaa.py` ran 76 cases. Each of D3D feature levels 10.1 and 11.0 exercised 16 FCA and six-ship frames at 150%, the solo and fleet controls at 100%, 125% and 200%, and 16 matched frames at 200% with both AA passes off. Resolved colour and sample counts agreed exactly across the two levels.
- High, Ultra and Ultra with colour detection each exercised 44 filtered cases. All 132 Off draws matched the corresponding unfiltered triangle return at every sample. All filtered draws preserved exact D32 depth, coverage and uncovered colour. Each filter saw 55,362,664 painted samples across the 44 cases. 48 extra foreground-depth draws preserved native occlusion. The separate layer fixture passed 96 checks with synthetic shields, overlaid UI, holes and mixed owners. The fixture does not establish gameplay behaviour.
- An unallocated filter bypasses to the original view. A missing depth view, invalid owner format or incoherent frame is rejected. No new shipping runtime dependency. SMAA runs only on a dedicated diagnostic context and checks the local shader and both lookup textures against the existing pins before use.
- The factored player harness also passed its original solo and fleet smoke checks with coverage on and off. Local evidence is under `artifacts/ue-interior-lab/primary/verification.jsonl`. Private triplets, images, local shaders and binaries stay outside Git.

## 3G.2 — Internal quality and motion

**Decision requested.** Adaptive SMAA gave the lowest combined still error at both scales. Bends only preserved the forward registration at 150% with almost the same motion score. At 200% both approaches improved on the triangle baseline. Keep Off as the default. This replay authorizes no player or inspector change.

### What to look at

Open `artifacts/ue-interior-lab/review/compare.html` locally with its sibling `orbit` directory. The F-CA model is by WZ. The 1920 × 1080 source PNGs are actual resolved D3D11 output over the fixed diagnostic background. Click any ship to inspect the same coordinates across the three columns. Play steps through recorded frames in both directions. Playback speed is for inspection.

- Forward, Registration and Hull rings show why unmodified High is too aggressive on flat surfaces. Compare 150% Triangles, 150% Adaptive SMAA and 150% SMAA on bends.
- Aft, Deflector and Nacelle overlap separate the lit rim and dark surface strip from the actual visibility boundary. Use Orbit to see the nacelle uncover the saucer.
- Compare the fleet at fixed sampling. Use `?sheet=native` for 1:1 crops, `?sheet=cost` for 150% against 200% alone, `?sheet=bends` for the two adaptive choices and `?sheet=large` for 200%. The local review folder also contains PNGs of the six comparison boards. Headless Edge exercised all 14 entries, both camera angles, six shot groups, playback, crop controls, all 11 orbit steps and the board dimensions.

### Methods

Use the saved 16 frames per view, one F-CA and six instances, 16× sampling, fixed lighting and no temporal history. The second view changes the camera. Each comparison reuses exactly the same colour, depth, owner and projection at each scale. The final matrix repeats 3G.1 with seven detectors or strengths. It supersedes the initial three-setting test for the results below.

High uses luminance. Ultra lowers its detection threshold. Colour uses Ultra with colour detection. Half applies half of High's correction. Selective raises the threshold to 0.15. The two shape-aware modes use High and scale its correction by the change in depth slope across the four immediate neighbours. Convert the larger absolute second difference in device depth to projected pixels with the projection pitch divided by far depth minus centre depth. Smoothstep from 0.05 to 0.8 pixels. Adaptive maps this response to 15–80% strength. Bends only uses 0–100%. Both keep the same depth and owner checks. Neither uses part labels or the original texture UVs.

UE 5.8 replayed the 200% source at a centre control and four quarter-grid offsets (±0.125 native pixels on both axes). Each offset contributes a 2 × 2 block to a 4 × 4 reference. Centre-control RGB RMS was below 0.247 in the aft view and 0.176 in the forward view. The measured depth-span ratios on sloped surfaces were 1.50015–1.50023, matching the wider grid. This reference shares texture sampling with 200%, so prefer comparisons within a scale.

Only score pixels fully covered in all returns, with the same owner across the native sample footprints and all reference taps and a projected depth span of at most four pixels. Of 5,945,184 eligible pixels, 2,021,293 have a reference contrast of at least eight code values in any RGB channel along either axis. Motion compares the change in error at the same screen location between successive frames, requiring the same owner and detail in either frame. There are 1,425,326 matched pairs across ten frame transitions per view. Cuts and zoom jumps are excluded. This measures error relative to the reference motion, not frame rate or a subjective reduction in shimmer.

### Pooled RGB error

Lower is closer to the reference. Pool squared errors by channel count across the two angles, then take the square root. All rows include triangle coverage except 200% alone.

| Scale and filter | Detail RMS | Motion RMS |
| --- | ---: | ---: |
| 150% baseline | 5.572 | 5.524 |
| 150% High | 5.447 | 4.901 |
| 150% Ultra | 5.518 | 4.959 |
| 150% Colour | 5.531 | 4.978 |
| 150% Half | 5.329 | 4.985 |
| 150% Selective | 5.390 | 4.872 |
| 150% Adaptive | **5.276** | **4.862** |
| 150% Bends only | 5.310 | 4.870 |
| 200% alone | 3.153 | 3.730 |
| 200% baseline | 3.160 | 3.747 |
| 200% High | 2.643 | **2.955** |
| 200% Half | 2.679 | 3.128 |
| 200% Adaptive | **2.593** | 3.002 |
| 200% Bends only | 2.617 | 3.003 |

Adaptive reduced detail and motion error by 5.3% and 12.0% at 150%, and 17.9% and 19.9% at 200%. The 150% combination still lost to 200% alone on interior detail and motion. The [earlier outline win](2026-12-22-ship-aa.md#3f--selected-rollout) measures a different part of the image.

The tradeoff is visible in the fixed forward number region. At 150%, error went from 4.581 to 6.281 with High, 4.709 with Adaptive and 4.581 with Bends only. Adaptive increased letter error by 2.5% and ring error by 2.1%. At 200% it reduced number error from 1.311 to 1.195 and letter error from 1.258 to 1.178. The aft overlap region improved from 4.161 to 3.757 at 150% and 2.540 to 1.986 at 200%. The score covers visible surfaces near the overlap. The depth step itself is deliberately excluded.

### Overlap and visibility

The final two-angle replay passed 200 cases on feature levels 10.1 and 11.0. The 136 filtered cases included seven settings each. Every one of the 952 Off comparisons matched. All seven settings preserved sample coverage, D32 depth and uncovered colour across 216,469,532 painted samples each. Adaptive changed 5,941,862 painted samples. The 168 extra foreground checks and 336 native-layer fixture checks passed.

Across the two 150% views Adaptive changed 370,083 of 6,541,684 resolved ship pixels. This includes 1,911 of 212,401 partially covered pixels and 4,016 of 326,492 fully covered pixels spanning a large depth step. A valid colour tap on one surface can change its contribution to a resolved pixel. The filter cannot borrow the other surface's colour across a protected depth break or change which samples win. The [sample check](../../tests/ue_smaa_samples.h) tests this before resolve.

A separate 150% orbit used 11 distinct UE camera poses from −5° to +5° and the same fixed model, owner, lights and appearance. Back-projecting source depth into two disjoint local landmark volumes identified 1,251 nacelle-to-saucer transitions over ten steps. This is a count of changing source positions across frames, not a count of distinct objects. All 11 frames have distinct output fingerprints and passed the sample checks. The landmark volumes are for this model's diagnostic only. This sequence tests visibility. It has no 16-tap motion reference and does not enter the error scores.

### GPU cost

D3D11 feature level 10.1 in the x86 replay. Three runs with rotated mode order, each measuring 48 timed draws per view and scene size. The table pools both angles, 288 timings in each solo or fleet cell. Return is the median and 95th percentile in milliseconds, including the filter. Filter is its isolated median for one and six ships. Memory is the peak sampled local GPU usage of the replay. These figures exclude UE shading, SFC simulation, presentation and inspector transfer.

| Mode | Solo return | Six-ship return | Filter solo / six | MiB |
| --- | ---: | ---: | ---: | ---: |
| 150% triangles | 0.482 / 0.493 | 1.517 / 1.540 | Off | 278.8 |
| 150% Adaptive | 0.632 / 0.755 | 1.677 / 1.704 | 0.145 / 0.154 | 324.9 |
| 150% Bends only | 0.632 / 0.928 | 1.682 / 1.857 | 0.146 / 0.153 | 324.9 |
| 200% alone | 0.188 / 0.200 | 0.927 / 1.204 | Off | 239.4 |
| 200% triangles | 0.486 / 0.716 | 1.533 / 1.959 | Off | 319.5 |
| 200% Adaptive | 0.735 / 0.750 | 1.797 / 1.831 | 0.249 / 0.261 | 399.5 |
| 200% Bends only | 0.749 / 0.757 | 1.715 / 2.010 | 0.254 / 0.262 | 399.5 |

Allow roughly 46 MiB extra at 150% or 80 MiB at 200% for these 1080p inputs. Compare measurements from this replay against its own baselines. The extra 200% rendering cost in UE cannot be inferred from this table.

### Repeat offline

Use a fresh local output directory under ignored artifacts. Retain the previously built neutral `artifacts/ue-surface-lab` editor project, `artifacts/ue-motion-lab` recorded inputs and the qualified test copy's local shader folder. The runtime, shader files, artwork and results are private inputs. No game launch or preparation is required.

Build [the diagnostic](../../tests/ue_smaa_internal.cpp) from an x86 MSVC developer prompt at the repository root. Use the documented Windows Python and the UE 5.8 Engine directory for the replay. Supply absolute paths through `LAB`, `MOTION`, `SHADERS`, `ENGINE` and `PY`. The scripts create their own fresh subdirectories. Keep the quoted paths for spaces.

```bat
mkdir "%LAB%"
cl /nologo /std:c++20 /O2 /EHsc /MT /W4 /WX /Itools\d3d9_proof /Itools\remix_runtime tests\ue_smaa_internal.cpp /Fo:"%LAB%\inside.obj" /Fe:"%LAB%\inside.exe" /link d3d11.lib d3dcompiler.lib dxgi.lib ole32.lib
set "T=tools\ue_wrapper"
"%PY%" -B "%T%\sample_internal_reference.py" "%ENGINE%" "%LAB%\ref16"
"%PY%" -B "%T%\sample_internal_reference.py" "%ENGINE%" "%LAB%\bow-ref" --bow "%LAB%\bow"
"%PY%" -B "%T%\check_internal_smaa.py" "%MOTION%" "%SHADERS%" "%LAB%\inside.exe" "%LAB%\aft"
"%PY%" -B "%T%\check_internal_smaa.py" "%LAB%\bow" "%SHADERS%" "%LAB%\inside.exe" "%LAB%\forward" --paired-only
"%PY%" -B "%T%\check_internal_smaa.py" "%MOTION%" "%SHADERS%" "%LAB%\inside.exe" "%LAB%\aft" --timing
"%PY%" -B "%T%\check_internal_smaa.py" "%LAB%\bow" "%SHADERS%" "%LAB%\inside.exe" "%LAB%\forward" --paired-only --timing
"%PY%" -B "%T%\score_internal_smaa.py" "%MOTION%" "%LAB%\aft" "%LAB%\ref16"
"%PY%" -B "%T%\score_internal_smaa.py" "%LAB%\bow" "%LAB%\forward" "%LAB%\bow-ref"
"%PY%" -B "%T%\check_smaa_orbit.py" "%ENGINE%" "%SHADERS%" "%LAB%\inside.exe" "%LAB%\orbit"
"%PY%" -B "%T%\review_internal_smaa.py" "%LAB%\aft" "%LAB%\forward" "%LAB%\review"
```

In each angle folder inspect `verification.jsonl`, `timings.jsonl` and `quality.json`. For each metric and mode compute `sqrt(sum(count * rms²) / sum(count))` over both angle summaries. Divide channel counts by three for pixel counts. Combine individual timed draws before taking percentiles. Keep the orbit separate.

Seven new unit tests, nine related spatial, coverage and surface tests, the original x64 SMAA smoke replay, the x86 player smoke replay, untimed preflight and staged qualification passed. All 1,414 staged files matched the previous manifest. Both saved profile hashes still begin `C8633F8FFAB71BE2`. The next step is [3G.3](../../openspec/changes/improve-ue-ship-image-quality/tasks.md#3g-internal-edges-with-triangle-coverage). Real SFC context restoration, production resource lifetime, shader packaging, inspector parity and gameplay remain untested for SMAA.

## 3G.3 — Choice

The sponsor approved Adaptive and allowed Bends only on December 22. Carry both in one independent choice, default Off. In the 150% outputs, 22,922 of 6,541,684 painted pixels differed between those filters by more than two code values in any channel (0.35%). At 200% the corresponding count was 15,463 of 6,541,523 (0.24%). The difference is subtle. One selected mode runs per frame. This decision approves implementation and offline checks, with no change to the sponsor's saved settings.

## Live switching

December 22. The sponsor accepted the first gameplay appearance with residual jaggies and requested a direct in-session comparison. Use Advanced → Rendering → Quality in the development window. Toggle one option at a time at a fixed camera pose. Wait for the native acknowledgement. The first triangle upload may briefly bypass coverage.

Offline reproduction uses the FCA input and the six-owner replacement qualification with an appearance profile, `--live-appearance-check` and test-process variable `SFC_TEST_AA_CYCLE=1`. The distant fixture failed the minimum visible-pixel check. The first FCA trial expected an indexed draw on the first request before its asynchronous mesh upload completed. The final fixture exercises both colour-only modes first, requests triangles during the normal intervening frames, then checks both combined modes, triangle alone and both Off. There is no wait in gameplay.

All four scales passed in `artifacts/ue-live-aa` under `cycle-100`, `cycle-125`, `live-off` and `cycle-200`. The 150% case launched with both Off. Each recorded 60 commits and six verified frames with acknowledgement, colour, depth, native effects and text checks. The four standard native qualifications, launcher self-test, 54 focused regressions and untimed preflight passed. Live sponsor comparison is pending. The installed standalone remains unchanged.

## Integration checks

December 22, after sponsor selection. The development launcher and both repo inspector builds expose Off, Adaptive and Bends only. The optional field `quality_interior_aa` is launch-only in gameplay. All three choices work with either outline mode. Changing a preset retains both switches. No ship preparation is needed. The SMAA shader and tables are embedded at build time. The player has no game-time dependency on ReShade for this pass.

- The native comparison initially expected unfiltered colour. That rejected valid filtered test frames. The corrected fixture filters an independent copy of the source for its colour expectation while retaining the original depth, sample coverage and native-layer assertions. The earlier offline reference and matched captures remain the separate checks on filter quality.
- Rebuilt UE 5.8 Shipping development host and x86 receiver. All four normal single/cohort additive and replacement qualifications passed. The 16 six-owner replacements exercised both interior modes at 100%, 125%, 150% and 200%, each with triangle coverage off and on. Each recorded 60 commits and six verified frames. See `artifacts/ue-interior-build/p{scale}-{1,2}-{0,1}/qualified.json`. The standard runs cover Off. Prior development inputs are preserved under `artifacts/ue-interior-build/previous-dev`.
- The launcher self-test, 52 focused Python tests, light discovery qualification, staged-input qualification and normal untimed calibration preflight passed. The preflight started no game. The development and installed profile hashes still begin `C8633F8FFAB71BE2`. The installed manifest still begins `7D9414F15D63B846`.
- Both GPU and CPU live inspector checks passed the switch from Adaptive to Bends only to Off with triangle coverage held on, including resize, picking, camera, restart and invalid-profile handling. The repo MCP tested all 24 scale and AA selections. Its four actual FCA exports reported the expected modes across all four scales, with and without outline coverage. See `live-gpu.txt`, `live-cpu.txt` and `mcp-run.log` under the same build directory. The wider inspector suite passed 33 tests after updating the discovery list and adding a check that the two AA commands reject each other’s modes.
- One of six independent 1440 × 810 inspector PNGs was unexpectedly dark. The first Bends only image averaged 4.88 across all RGB channels including the background. In the reverse-order repeat the same mode averaged 18.946, Adaptive 18.946 and Off 18.947. The first export also lost the registration and the blue nacelle colour. Zero pixels had a channel spread above eight, versus 25,500 in the repeat. A missing material during editor startup is a possibility. This is not a consistent brightness offset from the selection. The trigger remains unknown. Retain the anomalous original and the matched `repeat-*.png` set. Do not use the first Bends only export for a visual comparison.

The separate staging attempt stopped at the existing evidence budget check before package creation. At that checkpoint the inventory was 20,321,339,202 bytes against 20,000,000,000 with a required reserve of 570,425,344. The old private stage and installed player were left alone. Staging and an actual in-game check remain distinct from these tests.
