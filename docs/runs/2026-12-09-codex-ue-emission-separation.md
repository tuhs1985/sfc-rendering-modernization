# December9 — Separate visible and ray-traced emission

Sponsor authorizes stronger hull illumination without brighter visible maps;
keep existing settings intact. Worktree C:/Project/SFC-Modernize Engine,
branch codex/ue-native-insertion, parent c96f892; previous dirty work preserved.
Implementation and verification inline, no helper/resource overlap, no commits.
Plan: current OpenSpec complete-ue-ship-integration/design.md task2.4 extension.

Native mechanism: RayTracingQualitySwitchReplace, same existing emission on
Normal; multiplier on RayTraced. This also affects Lumen reflections. Default1
is neutral even when saved Emissive Strength differs from1. GIReplace is not
selected by Lumen hit-lighting in pinned UE5.8.4 Common.ush. No source edits.

## Implemented and qualified

Added optional emissive_raytraced_multiplier (default1, range0..100) under
Illumination as **Ray-Traced Emission Multiplier**. Slider0..20, numeric0..100.
Existing Emissive Strength remains unchanged. Original shaping/tint/modulation,
strength, enable and map-availability gates precede the native material switch.
Normal input uses existing emission; RayTraced uses that times the multiplier.
New field follows existing material live-change bit2; admission and retained MID
updates both set it. No additional callback, image upload, geometry build, helper
light, queue, engine patch or output/source ABI change. Lumen GI must be enabled
to illuminate hulls; ray-traced reflections also see the multiplier. It is not a
GI-only control. Native sources checked: UE5.8.4 CL58902052
MaterialExpressionRayTracingQualitySwitch.h, HLSLMaterialTranslator.cpp and
Common.ush GetRayTracingQualitySwitch/GetGIReplaceState.

[Official Epic guidance](https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-ray-tracing-tips-and-tricks-in-unreal-engine)
describes Ray Tracing Quality Switch Replace for Lumen Hit Lighting. Pinned
source and actual cooked GPU results establish our version's behavior.

## Verification

- Profile regression first failed (missing field), then passed: absent optional
  field becomes1 in memory without mutating any old value; saved strength7 and
  all other values preserved; negative/nonfinite/bool rejected. 99 UE Python
  regressions pass; editor/content/Shipping cook succeeds with no material error.
- Compiled current WinForms window:778checks/93fields pass. Initially Windows
  locked the open settings executable; staged self-test passed, and after the
  window closed the canonical executable rebuilt and passed independently.
- Retained original FCA/current rig:12stationary cases, actual color/depth/owner
  captures,64warmup/16samples. Multiplier1 versus20 gives **zero** primary-camera
  changed pixels and max difference0 with GI/reflections off. Neutral1 is also
  pixel-identical to the prior package's matched primary-camera baseline.
  Non-self-emitting receiving hull response rises from0.482 to6.231display-RGB
  levels average positive residual; pixels above conservative noise guard rise
  from350 to4420. All physical masks equal. This is display-RGB measurement,
  not HDR radiometry or formal statistical significance.
- Actual live channel1→20→1:46736synthetic-receiver pixels change and0remain
  changed on restore; asset/image/material builds stay1/81/1. Normal detach/exit,
  original profile untouched. First diagnostic attempt retained probe GI0;
  second accidentally selected reflection-only hit mode. Both rejected. Third
  explicitly initializes GI1/HitLighting1/screenTraces0 and passes. These are
  development harness initialization errors, not accepted production evidence.
- Expanded original-map live regression:ray multiplier20 leaves visible emission
  pixel-identical with GI/reflections off. Existing shaping, diffuse independence,
  optional invalid/missing/inactive/black-map behavior and normal shutdown pass.
- Four alternating poses through D3D12 export→GPU receiver→actual native
  8xMSAA RGBA8/D32 compositor:2223–2474interior changed pixels; exact depth/owner
  integrity, solid coverage, near/far native effects and depth-disabled text pass.
  All8submitted/completed leases drained; changing poses cannot hide stale color.
- Five native gate fixtures (player/cohort additive/replacement and calibrated
  six-owner replacement) each60commits,0invalid/partial. Untimed recording-off
  normal launcher preflight passes. This is standalone, not sponsor gameplay.

## Evidence and activation

All beneath artifacts/ue-foundation/appearance/:emission-separation-01,
emission-live-01/-02(rejected)/-03(accepted),emission-direct-live-01,
emission-return-01 and emission-native-01. Development probes recorded in
DIAGNOSTICS.md; none are imported by normal play. Return arrays losslessly
compacted116121600→1275039bytes with56verified hashes in lossless-storage.json.
Source-matched package active;9changed files have verified rollback under
Shipping/indirect-stage/emission-rollback and emission-activation.json.
No additional game copy or ZIP created.

Saved calibration SHA256 remains
99d8662863d4f6e41ceb55522d4ae76705e428e96e73475163781f3f110141a5.
No value saved/replaced, no source image/geometry edit. No SFC gameplay by Codex.

Next: reopen usual appearance CMD, Illumination tab; leave Emissive Strength at
its current value, increase Ray-Traced Emission Multiplier while Lumen GI uses
Hit Lighting. Verify preferred hull spill in game and retain current settings
unless sponsor explicitly saves changes. Task2.4 remains open for appearance
acceptance; bloom still parked. No commit/push/merge requested/performed.

