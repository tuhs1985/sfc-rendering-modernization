# Native temporal AA decision, December 22

3D.3 is an offline feasibility decision. Keep 200% Adaptive as the gameplay benchmark. TAA helped a settled view but did not beat it across the moving sequence. Do not expose TAA in the launcher or inspector. 3D.2 remains unqualified. Next is the separate 3E.3 input review.

## Paired GPU replay

The [3H.0a sequence](2026-12-22-quality-audit.md#3h0a--fractional-area-replay) supplies the matched controls. Offscreen UE 5.8 Development, 16x sampling, two FCA angles, one and six instances, 16 ticks per angle and scale after warm-up. The x86 D3D11 fixture consumed the TAA colour through triangle coverage without SMAA. Every temporal source agreed bit for bit with the unfiltered owner and depth records. All 64 return frames agreed on coverage and depth-break classification. The isolated control uses the exact same pose from the separately saved unfiltered sequence. It is an offline reference, not a way to obtain free unfiltered colour in game.

| Mode | Detail RMS | Detail excluding initial and discontinuity frames | Motion RMS |
|---|---:|---:|---:|
| 150 area Adaptive | 4.967 | 4.696 | 4.825 |
| 150 TAA | 6.165 | 6.077 | 4.378 |
| 150 protected TAA | 5.973 | 5.974 | 4.990 |
| 200 Adaptive | 2.593 | 2.558 | 3.002 |
| 200 TAA | 3.351 | 3.341 | 3.053 |
| 200 protected TAA | 3.278 | 3.312 | 3.569 |

Lower is closer to the independent 16-sample reference at fixed 200% texture LOD. Motion subtracts reference changes at matched owners and skips discontinuities. It measures error in changes, not subjective shimmer. The detail metric pools 6,063,879 RGB channel observations. Excluding the initial frame and all zoom changes leaves the same ranking.

### Warm still cross-check

Against the separate [400% density crops](2026-12-22-quality-audit.md), unguarded 200 TAA beats 200 Adaptive at tick 64. Aft 79,564 interior pixels score 1.886 versus 2.007, forward 189,588 score 1.274 versus 1.327. Fine-detail subsets alone score 2.482 versus 2.751 and 2.188 versus 2.305. These stills have a different reference LOD and sampling window. They do not settle the moving comparison or measure the exterior.

## Motion and failure modes

- The original diagnostic read only the upper-left 512 by 288. The isolated reader samples every eighth pixel on both axes across the velocity texture, excluding padding. During the independent crossing test, one FCA moves 40 projected pixels per frame at its origin and the camera pans 0.375. The second ship remains stationary in world space. Eight jitter phases, valid colour history and a verified cut at 74. Across 25,276 moving interior observations the depth-adjusted absolute horizontal velocity error was 0.0071 pixels median and 0.0347 p99. No encoded object motion was found inside the stationary ship. This does not verify camera-only reconstruction in UE.
- Across 170,344 changes between two visible owners, the channel difference from unfiltered colour averaged 3.78 codes, p95 18. The protected policy rejected every such transition. Differences include legitimate smoothing and cannot all be attributed to ghosting.
- In the matched sequence UE flagged cuts at 69, 74, 76 and 78. The zoom at 68 retained history. Forcing a cut reset the sample index and increased mean absolute difference to unfiltered colour from 2.70 to 3.57. Unfiltered is not ground truth. This supports testing explicit reset handling, not a universal cut rule.
- Reject history on first observation, jumps, owner changes, adjacent boundaries and depth discontinuities at the same screen coordinate. This conservative test kept 60.9% at 150 and 61.9% at 200. At 200 the unguarded edge and depth-break band darkened by 3.68 RGB codes on average, mean absolute change 7.15. Protected colour removed that input difference but increased motion error. Future experiments should isolate straight colour in the current capture and test rejection using the previous projected position.
- No live transport, full frame cost, inspector, HDR, gameplay, damage or mission reset qualification. No changes to profiles or builds used for gameplay.

## Repeat

Use the existing private surface, motion, interior, area and cropped reference labs. The isolated development output is artifacts/ue-taa-audit. Never overwrite existing evidence. Run prepare() in tools/ue_wrapper/audit_temporal_return.py on a fresh path, build SFCUEWrapperEditor Win64 Development there with UE 5.8 and compile tests/ue_smaa_internal.cpp as native.exe there using the 3G x86 recipe. Supply the engine directory then aft:150 aft:200 bow:150 bow:200 cross-off:150 cross:150 aft-reset:150 to audit_temporal_return.py. Run replay_temporal_return.py with the first four cases and score_temporal_return.py with no arguments. The replay requires Windows shared memory. No native SFC session is needed.
