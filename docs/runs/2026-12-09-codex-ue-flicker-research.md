# December9 — Persistent emissive flicker research

Sponsor reports Final Gather Quality does not meaningfully stop visible flicker.
Treat this as a failed visual remedy, not accepted quality completion. Research
uses official Epic material/known issues and pinned UE5.8.4 CL58902052 source.
C:/Project/SFC-Modernize Engine, codex/ue-native-insertion, parent c96f892, dirty
work preserved. No application/profile/engine changes, builds or GPU campaign.
Systematic debugging applied; documentation only. No Git actions.

## Findings

### 1. More rays are not a complete flicker solution

Existing ABBA quality2reduces adjacent variation2.46%; quality8only13.8% while
source-to-ready cost rises substantially in the native fixture. Sponsor now
confirms this is not a satisfactory visual fix. Do not keep increasing quality
or label task2.4accepted. No default should change on this evidence.

Epic's Temporal Quality Guide by staff Tim Stullich, updated November13,2025,
discusses Lumen specular instability, temporal filters/history rejection and
noise/response tradeoffs. It explicitly recommends measuring targeted temporal
changes; complete removal is not guaranteed:
https://dev.epicgames.com/community/learning/tutorials/mjo7/unreal-engine-temporal-quality-guide

Epic warns small/bright emissive sources are noisy:
https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-emissive-material-input-in-unreal-engine

### 2. Native bright-outlier suppression exists in our pinned engine

LumenScreenProbeFiltering.cpp:68–75 defines
r.Lumen.ScreenProbeGather.MaxRayIntensity=10, explicitly to reduce fireflies;
lower values remove some GI features/energy as well as noise. Filtering shader
LumenScreenProbeFiltering.usf:82–84 scales over-limit ray RGB. This is a different
lever from Final Gather Quality:limit rare very bright samples instead of merely
tracing more samples. Primary-camera map emission can remain untouched, but the
wanted indirect hull brightness may decrease. A clamp is not an energy-preserving
free fix. Its threshold is pre-exposure-dependent; compare with current exposure
held fixed. No threshold changed or empirically qualified in this research.

LumenReflections.cpp:179–184 independently defines
r.Lumen.Reflections.MaxRayIntensity=40. Lines223–232 define
r.Lumen.Reflections.DenoiserTonemapRange=10. The latter is specifically intended
to suppress noisy bright reflection outliers while preserving energy in areas
without noise; lower values can still remove bright reflection detail. These
reflection controls do not fix diffuse GI. Do not combine them under one setting.

Official temporal guide and pinned comments support the mechanism; a third-party
lookup was corroborative only, not proof of efficacy for SFC:
https://unrealdirective.com/resources/console-variables/r-lumen-reflections-denoisertonemaprange/

### 3. Persistent camera state does NOT prove useful per-pixel history

Our previous tests prove numeric passes no longer amplify color variation;
stationary noise exists before export without SFC or live slider traffic. They
do not prove Lumen accepts/accumulates each pixel's history. Therefore the
strongest earlier inference (all remaining flicker is unavoidable native noise)
was too broad. Engine integration/history use remains a named unverified layer.

Pinned LumenScreenProbeGather.cpp:2442–2447 requires temporal enabled, no camera
cut/previous-transform reset, no forced clear, unchanged gather CVars and no
propagated global lighting change. Later old depth/normal/lighting resources
must exist and be compatible. Per-pixel history may still be rejected even with
persistent component ViewState.

Defaults:temporal filter1, forced-clear0, MaxFramesAccumulated10. Effective max
is scaled by Final Gather Lighting Update Speed. LumenScreenProbeGatherTemporal.usf:
486–500 additionally shortens history in fast-update regions; high moving-light
classification can reduce useful history to about one frame at default max10
and MaxFastUpdateModeAmount0.9. Hardware shader derives motion from previous
GPU-scene position/velocity, not simply the component's Movable designation.
We have not measured that moving classification or actual accumulated counts.
Do not assume our movable ships automatically cause this, or change teleport/
transform semantics without evidence.

TAA is not a mandatory gate in the inspected Lumen history-validity condition.
Lumen's internal temporal denoising is distinct from TAA/TSR. Do not force TAA,
claim AA-off necessarily disables GI history, or increase history blindly. More
history may trade flicker for trails/slow lighting response, especially relevant
to future weapon lighting. MaxRayDirections also interacts with history budget.

### 4. Known SceneCapture defect matters, but is not proven current cause

UE-396764 describes scene captures clearing shared radiosity atlases every frame;
fixed,target5.8.4,fix58524658:
https://issues.unrealengine.com/issue/UE-396764

Our pinned build is5.8.4 CL58902052. Existing color/numeric separation passes
actual saved comparisons; do not blindly apply an older workaround or conclude
this exact issue is present from a similar symptom. Confirm relevant cache/history
lifetime if GPU evidence implicates it. A version label alone is not proof that
every history lifetime is healthy.

UE-264283 distant Skylight flicker is backlogged, lists5.4/5.5/5.6, and disabling
screen traces reduces but does not remove it:
https://issues.unrealengine.com/issue/UE-264283

Our screen traces are already disabled; this is related context, not a diagnosed
SFC issue. UE-218073 specifically documents a missing temporal-accumulation case
outside Lumen Scene and gives a history-count visualization:
https://issues.unrealengine.com/issue/UE-218073
Neither distant-object report establishes cause on our close retained hull.

### 5. Texture representation is another limited hypothesis

Our original runtime images use CreateTransient/single uploaded mip, with the
chosen existing bilinear/nearest sampling. Tiny bright texels can be hard to
sample, but single-mip representation is not established as the flicker cause.
Do not edit images, blur maps, change filtering or generate mips as a supposed
fix without controlled evidence. Likewise ray-hit moving velocity/normal history
requires observation, not speculative source-transform rewrites.

## Smallest next diagnostic increment

1. Hold the source/appearance/camera fixed, include current strong emission and
   Sky, split GI-only/reflection-only/both. Preserve main images and projection.
   Existing GI-only noise proves a diffuse component; it does not exclude extra
   specular noise with sponsor reflections enabled.
2. Verify actual effective native temporal/clamp values and per-pixel history
   accumulation/fast-update behavior using bounded GPU diagnostics on the saved
   fixture. Persistent boolean alone is insufficient. If history is missing or
   repeatedly discarded, repair that wiring first; do not mask it with smoothing.
3. If history is healthy, compare native GI MaxRayIntensity10against5 (and a
   lower value only if justified), then history10against20, one variable at a
   time. Keep quality/brightness/exposure fixed. Measure mean desired hull light,
   peak flashes, temporal variance and GPU cost; rejecting a dimmer pretty result
   is allowed. These are proposed experiments, not new defaults/settings promises.
4. Reflection-only:separate DenoiserTonemapRange10/5 test, then its own history if
   needed. No omnibus knob or wholesale CVar preset.
5. Test movement/camera-return and emission on/off for trails/settling before
   accepting increased history. Correct source-to-output pose/frame identity and
   native foreground handling must remain intact. Use deterministic saved data
   first; no new gameplay discovery run is required yet.

Only expose controls or fix code supported by that comparison. No helper lights,
AA, engine upgrade, ReSTIR rewrite, source modification, refresh cap or extra
presentation buffer is authorized by this research. Current calibration and
accepted baseline remain intact. Task2.4stays open; bloom parked.
