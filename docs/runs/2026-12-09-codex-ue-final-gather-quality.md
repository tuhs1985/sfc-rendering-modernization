# December9 — Native Final Gather Quality

Sponsor authorizes control plus noise/performance test while preserving current
settings. Existing change complete-ue-ship-integration, task2.4; plan in design.md.
C:/Project/SFC-Modernize Engine, codex/ue-native-insertion, parent c96f892;
previous dirty work retained. Inline implementation, no helpers; serialize all
GPU/build/cook work. No Git actions, engine changes or appearance-default edits.

Source truth pinned UE5.8.4 Scene.h/Scene.cpp native property
LumenFinalGatherQuality default1; Epic advises increased quality reduces noise
at increased GPU cost. No promise of free performance or noise elimination.

## Implemented

Existing window: **Indirect lighting and reflections → Final Gather Quality**.
Native optional lumen_final_gather_quality defaults1, slider0.25..2 (Epic UI
range), numeric0.25..8 with high-cost warning. GI None disables the row without
losing its value. Live capture-settings bit4 sets native postprocess override;
no geometry/image/MID rebuild. No brightness, lights, reflection quality, AA,
timing, source/output ABI or default change. Missing field becomes1 in memory,
not a file rewrite. Saved calibration bytes verified unchanged against snapshot:
d36a4d1fc2a0e7e143c79eddfe18f1b20738ff994bc3049d12a8c15f98bb10a7.

Diagnostic-only stationary mode optionally records GPU color-capture timestamps
and16..64samples. Default remains16/no timestamps.64warmup+64samples finish128
captures, below existing150query-result budget; external harness90second ceiling
bounds failed readiness. Normal play has no new observer/wait/readback. Native
receipt reports quality and sample count; actual readback was checked, not just
requested metadata. Inspection-mode sample bounds validate before capture.

## Noise and GPU cost

Private saved-rig clone: original FCA/images, emission multiplier20, fill off,
GI Lumen/Hit Lighting, reflections None. Fixed512x288closer diagnostic view,
real depth/owner captures. ABBA1/2/2/1 and1/8/8/1, each64warmup/64samples.
All11,523-pixel physical masks equal; no inference from metadata alone.

| Quality | Mean adjacent RGB change | Mean temporal standard deviation | p95 pixel temporal std | GPU color median, paired ABBA |
| --- | ---: | ---: | ---: | ---: |
|1 (pair with2)|1.11742|1.53494|3.90883|2.0725ms|
|2|1.08993|1.48655|3.55864|2.0673ms|
|1 (pair with8)|1.11743|1.53495|3.90911|1.9823ms|
|8|0.96323|1.23900|3.38611|2.1425ms|

Quality2:2.46%less adjacent fluctuation,3.15%lower mean std,8.96%lower p95std.
Color GPU difference−0.25%is within run variability, not an optimization claim.
Quality8:13.80%less adjacent fluctuation,19.28%lower mean std,13.38%lower p95std,
8.08%higher GPU color median. Noise remains. Higher sampling changes estimated
mean indirect light slightly; it does not edit emission strength/source images.
These are display-RGB diagnostic measures, not HDR radiometry/confidence bounds.

Raw GPU color median/p95/p99/max, respectively:
-1a paired2:2.089/2.500/2.634/2.698ms;1b:2.056/2.672/2.784/2.833ms.
-2a:2.140/2.669/2.924/3.041ms;2b:1.995/2.496/2.730/3.000ms.
-1a paired8:1.966/2.369/2.487/2.534ms;1b:1.999/2.373/2.437/2.441ms.
-8a:2.203/2.763/3.081/3.110ms;8b:2.082/2.451/2.627/2.663ms.

Analysis initially sorted filenames lexically;64samples cross100, so this put
100..127before64..99. Corrected to numeric frame order and recomputed adjacent
metrics from lossless stored samples; no GPU rerun required. Verified ticks64..127
in all cases. Std/GPU results unaffected. Reported table uses corrected metrics.
GPU timestamps bracket color capture only; diagnostic flush/readback alters CPU
scheduling. Do not infer game FPS, full pipeline or numeric-capture cost from it.
Default1 remains within2display levels of prior accepted package across16matched
images, zero pixels beyond2; settings unchanged.

## Actual transport/native pipeline

Six-owner retained-cohort fixture,1280x720native target, same private strong-light
profile, native receiver Acquire/Commit and existing pipeline timing. One run per
quality; these are comparative diagnostics, not live SFC or a statistical sample
of arbitrary battles. Contrary to an early progress message, this fixture is
1280x720, not the sponsor's full1920x1080game target.

| Quality | Source→pool ready median/p95/p99/max | Gate median/p95/p99/max | Commits / invalid / partial | Misses after first |
| --- | --- | --- | --- | ---: |
|1|5.623/7.270/19.912/25.838ms|6.551/168.086/185.328/198.887ms|60/0/0|0|
|2|5.927/8.500/15.465/23.247ms|6.879/164.197/177.092/188.671ms|60/0/0|0|
|8|8.265/10.653/20.657/24.068ms|9.336/170.471/182.937/187.217ms|60/0/0|0|

Gate figures include synthetic fixture coordination/GPU validation/preparation
phases, excluding cadence; high tails are retained, not hidden or described as
SFC frame times. Source→pool is independently joined timing. Do not sum these
columns or claim all live33.3msadmission deadlines passed. Quality8increased the
source→pool median by47%; quality2by5%. No live FPS forecast established.

## Other verification, activation and next action

- Profile regression first failed for missing field, then passes: legacy defaults1
  without mutation, other brightness/light values preserved, invalid/nonfinite
  inputs rejected.100UE Python tests pass; Shipping source-matched build/cook pass.
- Current compiled settings window789checks/94fields, including GI-dependent
  enablement, live row, neutral1 and native slider endpoint2.
- Actual live1→2→1 receipts match; geometry/image/material builds stay1/81/1,
  normal detach/exit, source profile untouched. Reflection quality not changed.
- Five baseline native player/cohort additive/replacement/profile fixtures:
  each60commits,0invalid/partial. Appearance fingerprint and package receipts
  refreshed through actual runs, no validators bypassed. Normal untimed,
  recording-off launcher preflight passes.
- Source-matched package/GUI active;6changed package files with verified rollback
  Shipping/indirect-stage/gather-rollback and gather-activation.json.

Evidence under artifacts/ue-foundation/appearance/:final-gather-source-profile.json,
final-gather-noise-01,final-gather-high-01,final-gather-live-01,
final-gather-native-01 and final-gather-pipeline-01. GPU images lossless PNG;
no new game copy/ZIP or bulk capture campaign. No SFC gameplay by Codex.

Recommend start with2, then compare higher numeric values only if desired;
8is qualified as costly experimentation, not selected automatically. Keep saved
quality1 and all current tuning intact. Sponsor can use the same untimed appearance
CMD, adjust Final Gather Quality live and pan/hold still; report preferred balance
and any remaining flashes. Task2.4appearance acceptance remains open; bloom
parked. No commit/push/merge requested/performed.
