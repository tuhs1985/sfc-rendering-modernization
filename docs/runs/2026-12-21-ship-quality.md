# UE ship graphics quality

## Baseline and native sample check

Local development work on codex/damage-layout-variants. No installed data required to recreate the synthetic check. Build tests/ue_spatial_gpu.cpp using MSVC x64 C++20, D3D11, DXGI, d3dcompiler, user32 and ole32. This fixture exercises the production compositor, D32 and RGBA colour on an 8-sample target. Native fills the whole red pixel. Doubling both axes leaves half the background blue at the edge and resolves two valid owners to equal red and green. The near foreground and viewport border stay unchanged. Both cases passed. Only the unavoidable rounding of 127.5 to either 127 or 128 is allowed.

Standalone pre-change six-owner FCA gate, saved progressive profile, no main view, 1280×720. Local evidence under artifacts/ue-foundation/native-insertion/quality-native-ref2. 129 frames, 60 commits, six pixel checks, zero invalid, median fixture gate 8.39 ms. Synthetic gate includes deliberately missed frames and diagnostic GPU work. It cannot establish live frame rate.

Shared profile SHA-256 C8633F8FFAB71BE2D71F5B575ED54B6DE3A9062E8A2D2A8E3BF846067F4FD9B0. Active game copy and development profile agree. Experimental profiles and output stay under artifacts/ue-foundation/quality-dec21.

## Spatial results

Local UE 5.8.4 Shipping build. See quality-dec21 under artifacts/ue-foundation. Each row is one profiled six-FCA run with the same profile copy apart from quality fields. Use tools/ue_wrapper/qualify_native_gate.py with the Shipping executable, source-reader/fca-input/scene.json, UE output receiver, native gate fixture and a fresh directory. Pass --replacement --cohort --owners 6 --no-main-view --appearance-profile followed by an isolated profile path. For the last two rows add --viewport or --resize respectively.

| Directory | Sampling | Verified frames | Median gate ms | First commit ms |
|---|---|---:|---:|---:|
| 100-warm | Original | 6 | 8.83 | 2156 |
| 125-integer | 4x anisotropic | 6 | 9.30 | 2453 |
| 150-integer | 8x anisotropic | 6 | 13.32 | 2422 |
| 200-integer | 16x anisotropic | 6 | 14.36 | 2531 |
| 150-viewport | 8x, fleet panel and full view | 10 | 12.75 | 2391 |
| 200-resize | 16x, target recreated at 1600×900 | 6 | 16.47 | 2438 |

Each run committed 60 frames with zero invalid submissions. The first native cold run took 5828 ms before first commit. Do not extrapolate synthetic gate times to gameplay FPS. Scale and filtering changed together. No isolated GPU timer or VRAM measurement yet.

The first comparison used a rounded float ratio. The native 1720-wide viewport becomes 1147 pixels at 1280×720. Fractional boundaries selected the wrong texel during motion. Integer sixteenths fixed the mismatch. The fixture checks every underlying sample against the source triplet after the far effect, before additive blending. It checks the resolved image after additive stripes and HUD text separately. HUD must be exact. Unblended colour error must stay below one 8-bit step and additive stripes within two steps. The native reference still requires exact whole-pixel equality. The first committed reference image is edge.rgba in each profile run. A green-background transition check excluding the synthetic foreground strips found zero mixed green pixels at native and 2,118 at 150% (green exceeds red and blue by over 20 but stays below 254). This indicates partial edges, not a score.

118 focused unit tests, appearance control self-test, 32/64-bit boundary tests and return probe passed. Self-test exercises all four presets, custom detection, calibration preservation and launch locks. The tested Shipping package was promoted to the development Shipping directory with its original build receipt. Prior development package retained under Shipping/before-quality-dec21. Installed game copy unchanged at this checkpoint.

Inspector source honours explicit profile scale within its existing 1920×1080 presentation limit. Old inspector profiles retain their previous 2× preference. The isolated .NET Release build succeeded with zero warnings. Reflection against its compiled PreviewScale returned 1, 1.25, 1.5, 2, and 2 for the four explicit scales and absent value. Inspector image parity remains open. The separate art project installation was untouched.

Player preflight counted 20,239,419,993 bytes with a required reserve of 570,425,344 against the 20,000,000,000-byte cap. SHA-256 grouping of generated definitions found 14 identical copies of a 56,018,944-byte image pack and ten of a 20,582,400-byte image pack. Retaining one of each would save 913,487,872 bytes. This was the pre-cleanup inventory.

## Packaged Balanced checkout

All four standard single and cohort additive and replacement receipts passed with 60 commits each and zero invalid submissions. Isolated package verification passed. The builder prepared the two-model selection with two variants in 4.89 seconds, 179,573,849 active bytes, 192 resources, no warnings or fallbacks. The packaged 125% replay used six meshes, 90 images and 61 roughness cache hits with no misses. See quality-dec21/stage-replay.log under artifacts/ue-foundation. These are offline results.

Installed in the SFC test copy. Player check, status and hidden launcher check passed. The existing profile and seven protected files were unchanged by SHA-256. Retained artifacts/player-quality-dec21/previous-SFCUE.zip (249,309,316 bytes) checked against all 1,838 previous installation files. Restore with the player closed by setting aside the current SFCUE and extracting into an empty SFCUE directory.

Removed 959,944,704 bytes of redundant generated files and another 135,424,000 bytes of replay duplicates after matching SHA-256. See quality-dec21/cleanup-639335026796763809.csv and cleanup-639335032094470423.csv. Removed 637,049,517 bytes of temporary copies including the uncompressed rollback and 151 copied fixture files after verification. Evidence preflight passed at 19,414,124,025 bytes plus 570,425,344 reserved. No live gameplay test.

## Live failure and graphics device regression

The 02:55:41 and 03:04:23 UTC runs both failed component initialization with error 1 at 1920×1080, epoch 0, before the tactical controller. Snapshots confirmed 150% at 16× and 8× respectively. Both test proxies were restored via the installed recovery path. Neither launch measured gameplay quality.

The test copy requests Direct3D 11 feature level 10.1. The x86 hardware regression in tests/ue_spatial_device_test.cpp reproduced failure creating the shader model 5 spatial pixel shader on 10.1 while native succeeded. Targeting ps_4_1 with the same sample-position math passed both paths on 10.1 and 11.0. Earlier offline checks on a newer device missed this. Initialization errors now distinguish spatial compilation (101), shader creation (102) and feature level (103), with the target dimensions and numeric code. Other caught exceptions retain their message on the debugger channel.

17 startup tests, native light qualification, four standard gates and a six-owner High 16× fixture passed. The latter had 60 commits, six verified and zero invalid. The five fl101-* fixture definition directories were compressed and checked against the source bytes. Repeated raw image files identical to previous evidence were omitted. The sponsor subsequently reported smoother ships with residual jaggies. No retained recording establishes the exact retest settings.

## Downsampling before SMAA

Run `python -B tools/ue_wrapper/probe_ship_downsampling.py` with the development Python. This CPU model uses the eight positions in gate_fixture.h, integer source addressing, full viewport scale ratios and all fractional phases at 125/150/200%. It sweeps a uniform edge, a 0.65-pixel-wide strut and a painted stripe of the same width across a pixel in 1/32-pixel steps, using eleven slopes on both axes. The reference integrates the ideal shape over a unit pixel. The box weights use exact texel overlap. The separable tent uses a one-native-pixel radius. Both normalize valid colour taps and keep the original visible sample count.

| Scale and filter | Edge RMS | Strut RMS | Stripe RMS | Stripe step RMS | Mean peak stripe contrast |
|---|---:|---:|---:|---:|---:|
| 125% current | 7.665 | 11.100 | 11.100 | 6.234 | 66.193 |
| 125% box | 7.665 | 11.100 | 10.926 | 6.342 | 67.273 |
| 125% tent | 7.665 | 11.100 | 10.237 | 5.706 | 60.496 |
| 150% current | 6.513 | 7.191 | 7.191 | 4.813 | 60.227 |
| 150% box | 6.513 | 7.191 | 7.181 | 5.054 | 63.636 |
| 150% tent | 6.513 | 7.191 | 6.929 | 3.842 | 51.515 |
| 200% current or box | 4.504 | 6.693 | 6.693 | 5.403 | 86.364 |
| 200% tent | 4.504 | 6.693 | 7.302 | 3.922 | 60.795 |

Values are percentages of full contrast. RMS compares against ideal area. Step RMS measures change in error between consecutive positions. It is a motion proxy. For a flat-colour owner the unchanged silhouette follows mathematically from preserving coverage. At 200% each source texel receives two samples, matching box weights. At 150% the tent reduces stripe step error by 20.2% relative to current but loses 14.5% peak contrast. Keep the current resolve. No new downsampling control is justified yet.

Rebuilt tests/ue_spatial_gpu.cpp with the x64 command above. The production compositor passed 100/150/200% on FL 10.1 and 11.0 including foreground, viewport, uncovered and mixed-owner cases. At 150% the lower left test pixel got five red, two green and one background sample. Only the existing resolve ran on GPU. The candidate kernels are mathematical probes, with no FCA image, GPU cost or gameplay claim. A colour-only SMAA filter faces the same flat-silhouette limit. Require separate evidence before treating it as an outline fix.
