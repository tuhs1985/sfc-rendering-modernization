# 3Y — FCA interior crease blend

Offline Windows D3D11 only. No player, inspector, profile, plug-in or launch changes. This follows the [saucer diagnosis](2026-12-26-fca-rim.md). Review the local four-frame comparison at `artifacts/rim27/guarded/compare.html` before staging anything.

## Decision

Recommend testing the guarded variant at 200% with Adaptive and 8× Geometry AA in the player and inspector after visual approval. Keep 150% unchanged. Do not add another player setting yet. Keep 4.3 open. The first standalone retains current prerequisites. Long term, qualify our own presentation path with neither external tool, each alone and both together. No third-party configuration was changed. These measurements precede external effects and establish no live compatibility result.

## What changed in the experiment

The older inside.exe embedded a shader, so the initial all-identical replay was discarded. Rebuilt the control and required the external shader filename in the binary, plus a nonzero candidate difference. Tested a fit on the dominant axis in both directions. It extrapolates two depth slopes from six taps, checks the two middle samples and perpendicular support and accepts only an unambiguous intersection. It mixes original ship colours once according to the estimated fraction across the fold. Adaptive stays in place for rejected sites.

The first attempt applied that correction before geometry resolve. A few partial pixels changed colour after source selection, including two in aft fleet tick 69 at 200%. Moved the decision to the final triangle resolve with the original colour bound alongside Adaptive. Require a direct source match, all eight visibility samples in the same slot and limited depth span. No new full image. The test builder generates isolated headers for this proof. Its lab binding is single-process test scaffolding only. Production needs explicit per-draw resources with the same lifetime, device, viewport and frame as Adaptive, including translated viewports, inspector depth conversion and proper unbinding.

## Results

RGB RMS in 8-bit levels against 16 shifted UE samples. Motion is the RMS of consecutive error differences at matching positions with unchanged owner, excluding the transition into fleet. Lower is better. Each cell gives Adaptive → guarded.

| Camera and scale | Image | Motion |
| --- | ---: | ---: |
| Matched five-row rim 200% | 1.334 → 1.024 | 1.062 → 0.875 |
| Bright five-row rim 200% | 6.891 → 4.617 | 4.575 → 4.225 |
| Aft interior 200% | 1.406 → 1.325 | 1.447 → 1.359 |
| Bow interior 200% | 1.253 → 1.166 | 1.528 → 1.394 |
| Aft interior 150% | 3.213 → 3.190 | 2.527 → 2.462 |
| Bow interior 150% | 2.794 → 2.754 | 2.478 → 2.368 |

Aft strut at 150% worsened from 1.676 to 1.706. At 200% it improved from 0.658 to 0.647. All scored lettering, digits and ring regions retained their RMS. The largest bow nacelle improvement was 1.368 to 0.883 at 200%. No claim for arbitrary models, scales or post-processing.

Across 32 paired outputs, 6,541,905 ship pixels retained exact packed positions, coverage and split flags. All 142,819 partial and 501,054 split-depth pixels retained Adaptive colour. The replay independently checked sample depth and alpha, clear pixels, foreground and disabled behaviour. Feature levels 10.1 and 11 agreed for aft and bow ticks 64 and 69 at both scales. The lab's separate synthetic layer tests exercise the original upstream SMAA pass. The guarded resolve was evaluated on actual captured single and six-ship geometry. A depth fit alone cannot prove mesh connectivity in subpixel gaps.

200% return GPU timestamps on aft ticks 64 and 69. Median of three 48-draw medians per variant, alternating order. Solo 0.755 → 0.717 ms, six ships 1.611 → 1.656 ms. Solo timing varied enough that no speedup is assumed. Peak reported local memory remained 418,914,304 bytes in both cases. These are return costs only.

The [approved rollout](2026-12-26-depth-rollout.md) retains this original evidence. Current comparisons write to `artifacts/rim28/replay` and leave 150% unchanged.

## Repeat

Use the existing [3G x86 build recipe](2026-12-22-internal-smaa.md) with LAB set to artifacts/rim27 for inside.exe, using the current file-loading shader harness. Keep the existing rim26, motion and interior labs. From the same x86 MSVC shell use the project Python for these commands. The replay reads the same pinned development SMAA inputs as 3G.

```
python -B tools/ue_wrapper/build_depth_blend.py
python -B tools/ue_wrapper/check_depth_blend.py match --guarded
python -B tools/ue_wrapper/check_depth_blend.py bright --guarded
python -B tools/ue_wrapper/check_depth_blend.py aft --guarded --ticks 64 65 66 67 69 70
python -B tools/ue_wrapper/check_depth_blend.py bow --guarded --ticks 64 65 66 67 69 70
python -B tools/ue_wrapper/check_depth_blend.py aft --guarded --bench --ticks 64 69
python -B tools/ue_wrapper/score_depth_blend.py
```

Omit --guarded to reproduce the earlier source-only candidate. The viewer uses real resolved colour crops and no sharpening. The first row uses the saved alone pass and its own visibility mask with both AA passes disabled at the same 200% scale. Hold Space to substitute it for the proposed blend. Headless validation found 24 distinct crops, verified substitution and restoration across both lighting sequences, checked native sizing and reported no page exceptions.
