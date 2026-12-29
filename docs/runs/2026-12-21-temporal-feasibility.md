# UE ship AA feasibility, December 21

**Decision.** UE 5.8 can run TAA on the manual ship capture. Keep it experimental. Our three-plane return cannot represent all the resulting silhouette information. Prove how to return fractional coverage before spending effort on vendor backends or promising that SMAA fixes silhouettes.

## 3T.1 — Offscreen FCA

The installed path disables AA in DefaultEngine.ini, SFCWorldSubsystem.cpp and SFCAppearance.cpp. The camera already persists rendering state. UE 5.8 SceneCaptureRendering.cpp uses that to request realtime updates and a view state. SceneView.cpp SetupAntiAliasingMethod also checks postprocessing, AA and temporal flags and platform support. Enabling AA without checking actual history can silently select another method. NumericCapture copies the colour show flags, which would also affect the postprocessed owner pass unless explicitly overridden.

An isolated Development copy in artifacts/ue-temporal-lab used UnrealEditor-Cmd -game -RenderOffscreen, UE 5.8 D3D12 and the saved FCA at 512×288. Its config selected method 2. The copy enabled TemporalAA on the colour capture, toggled AntiAliasing with -SFCTemporalProof, and explicitly disabled both flags on numeric captures. The existing diagnostic reader inspected PrevFrameViewInfo.TemporalAAHistory.RT[0], sample index and projection jitter. This was a modified lab fixture throughout, regardless of the legacy packaged_unedited_fixture field on the first still runs. No production configuration or installed player changed.

Each run measured ticks 64–79 after warm-up, with depth and owner captures enabled. The motion cases translated the camera laterally by 0.375 nominal pixels per tick from tick 64 through 71, then to a 20-pixel offset at tick 72. Only pan-reset set bCameraCutThisFrame on that jump. Each motion frame read the numeric targets as float red channels using RCM_MinMax. This checks readbacks before export, not the whole game pipeline.

| Case | TAA target present | Distinct jitter positions | Outer pixels above threshold | Mean outer RGB (0–255) |
|---|---:|---:|---:|---:|
| Still Off | 0/16 | 1 (zero) | — | — |
| Still TAA | 16/16 | 8 | — | — |
| Pan Off | 0/16 | 1 (zero) | 0 | 0.10 |
| Pan TAA | 16/16 | 8 | 6,211 | 14.18 |
| Pan TAA with cut reset | 16/16 | 8 | 4,154 | 10.93 |

Outer pixels are the 13,537 observations immediately outside the exact owner mask across 16 frames, using four-connected neighbours. Threshold is any channel above 8/255 on the black capture background. These counts measure disagreement with the binary mask, not visible defects in gameplay. Both temporal runs matched all 2,359,296 owner values and the same number of depth values bitwise against Off. The different cut response and eight repeating jitter phases support real history use. No moving-object velocity buffer was validated. Actor transforms use TeleportPhysics. Test independent movement, disocclusions, late arrivals, owner reuse, camera switches, mission changes, resize, skipped frames and destruction before production. Do not reset on every normal pan.

Recheck retained evidence with `python -B tools/ue_wrapper/check_temporal_capture.py artifacts/ue-temporal-lab`. The isolated source, output and logs remain local. Removed 2,975,454,153 bytes of generated intermediate and binary files. To repeat with the retained project, build SFCUEWrapperEditor Win64 Development. Use the offscreen game arguments in the corresponding engine log with a new output folder, copied fca/scene.json, test.json, -SFCDiagnostics -SFCStillLightingProbe -SFCStillLightingPasses=both -SFCStillLightingHistory -SFCStillLightingSamples=16. Add -SFCTemporalProof for TAA, -SFCPanProof for the pan and -SFCResetProof for the cut reset. The same lab code can test a still by omitting the pan flag.

## 3T.2 — Native insertion

The [D3D11 fixture](../../tests/ue_spatial_gpu.cpp) exercises the production shader with synthetic colours on an eight-sample target. All 18 combinations passed (FL 10.1 and 11.0, 100/150/200%, opaque red, red at half alpha and red prefiltered against black). Foreground, mixed-owner, viewport and empty samples remained correct. This is a separate boundary test, not a live UE-to-SFC replay.

At 200% a half-covered pixel returned approximately 128 red over 128 blue. Halving input alpha alone had no effect. Halving red as well produced 64 red over 128 blue. The shader tests the owner, writes opaque colour and uses exact depth. The sample pattern already provides fractional coverage at higher scales. It does not carry a separate temporal coverage value. TAA colour outside the owner is discarded and a pre-darkened edge inside can be attenuated twice.

Next experiment: compare subpixel coverage from the current supersampled geometry with an explicit per-owner coverage and unassociated colour reference. Test bright and dark backdrops, thin struts, a second ship, depth occlusion and the HUD. Require valid depth and owner for every contributing sample. Do not expand a mask by guessing a neighbour's depth, average IDs, or assume UE final-colour alpha means coverage. If one resolved owner cannot describe a mixed pixel, retain separate samples or fall back to the current path. Keep SMAA as a separate interior-edge experiment.

## 3T.3 — Vendor options

The UE-side D3D12 view is the candidate integration point before final LDR output. SFCOutputProducer currently exports BGRA colour, depth and optional owner indices. The game-side D3D11 compositor lacks UE velocity, jitter, exposure and temporal view state. Native AA and frame generation are separate choices. Neither vendor backend was installed or executed. No matching plugin descriptor was found in the active project or UE 5.8 engine plugin trees.

| Backend | Reuse | Still required |
|---|---|---|
| UE TAA | Persistent colour camera, capture history, numeric separation and explicit cut flag demonstrated | Validate motion vectors and coherent edge return across multiple moving owners and discontinuities |
| NVIDIA DLAA | Colour, depth, motion, projection, jitter, exposure and reset policy belong to the UE view | Verify RTX support and native-resolution mode, actual capture view recognition, unique view identity, resources, camera constants and history reset in the plugin |
| AMD FSR Native AA | Same UE-side temporal inputs and isolated view | Verify native scale, motion units, depth convention, exposure, reset and reactive/composition masks for changing damage and emission. Never reuse owner IDs as reactive weights |

Both vendors publish UE 5.8 plugins. That alone does not verify this custom SceneCapture2D path. Require effective backend instrumentation and paired output checks in an isolated project. Keep AA Off for unsupported hardware or views. Inspector parity and the same controls belong to any production change.

References: [NVIDIA Unreal plugin and DLAA](https://developer.nvidia.com/rtx/dlss/get-started), [Streamline DLSS inputs](https://github.com/NVIDIA-RTX/Streamline/blob/main/docs/ProgrammingGuideDLSS.md), [AMD UE 5.8 support](https://gpuopen.com/learn/amd-fsr-plugin-updated-for-unreal-engine-58/), [FSR temporal inputs](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-upscaler/), [AMD Native AA](https://gpuopen.com/download/FidelityFX_Super_Resolution_3-1_Release-Overview_and_Integration.pdf#page=83).
