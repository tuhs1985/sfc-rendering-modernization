# Design

## Context

The existing captured-source → retained scene → UE capture → GPU native insertion
path already replaces supported opaque ships. Retained geometry/textures, source
camera/projection, adjustable viewport, metric scale, owner/session identity,
native shields/text occlusion and repeated missions have evidence. Preserve that
path and the sponsor's current test; planning does not touch runtime files.

| Ship capability | Current state | Remaining completion gate |
| --- | --- | --- |
| Shared geometry, textures, poses, native insertion | Qualified; fleet/multi-mission evidence | Integrated regression, no architecture replacement |
| Manual key/fill, Sky Light, RT shadows, material scalars/generated roughness | Implemented and individually qualified | Sponsor accepted December9; saved profile retained |
| Original illumination | Wired and standalone/native-qualified | Sponsor accepted calibration December9 |
| Bloom | Explicitly disabled in SFCAppearance.cpp | Visible halo survives correct native composition |
| Dynamic GI and reflections | Native hardware Hit Lighting qualified; optional None defaults | Live sponsor acceptance and fleet/native-resolution cost |
| Native scene/weapon lights | Qualified source/Remix work exists; UE manual lights only | UE input, activation, units and lifecycle |
| Reversible damage | Source transport/Remix work exists; UE source environment forces damage off | Neutral state/resource propagation and UE blending |
| Live break fragments | Captured fragment geometry replays; UE source environment forces break scene off | Real parent/piece lifecycle and native insertion |
| Cloak, fighter formation count, LODs | Partial/unknown, no blanket support claim | Explicit coverage/fallback; optional work kept separate |

Inspected boundaries: `source_service.source_environment` disables damage/break;
`SourceReader.snapshot` emits identity/transform instances without damage/lights;
`_install_prepared` currently records fragment=None. `SFCSessionSubsystem` owns
resident geometry/textures/materials; `SFCWorldSubsystem` owns world/capture and
manual lights. Offline fragment replay does not prove live destruction support.

## Goals / Non-Goals

**Goals:** Finish the ship's appearance and combat lifecycle in bounded, reviewable
increments, reuse captured original data and native UE facilities, and keep the
shared interface usable by a non-UE consumer. Make completion visible in one
task list. Keep settings available in the existing live window where supported.

**Non-goals:** Full scene reconstruction, new asset authoring, custom GI/shaders
replacing supported engine systems, moving SFC effects into UE without evidence,
mandatory temporal AA, prediction/queue changes, changing the source refresh rate,
release packaging or completing the separate direct-producer API as a side effect.
Per-race profiles and LODs remain follow-ons. Native backgrounds/grid/shields/UI
remain native; UE cannot claim they contribute to its GI or reflections.

## Approaches

1. **Recommended: finish ships in vertical increments on the current adapter.**
   Close calibration, qualify remaining appearance facilities, then native lights,
   damage and break lifecycle. Each adds input → retained state → rendered pixels
   → native insertion evidence. Small source gaps become neutral records with an
   independent consumer test; UE interpretation remains in the adapter.
2. **Move straight to prepared UE mods or whole-scene replacement.** Could improve
   preload/cooked rendering data, but adds asset production and background/effect
   work beyond the sponsor's current scope. Preserve it as a later optimization.
3. **Expose every UE feature before lifecycle work.** More controls do not prove
   working GI, useful reflections or correct compositing; reject this approach.

This is the lead's recommendation for review, not a recorded sponsor selection
or permission to begin implementation.

## Decisions

### 1. Freeze the usable intact-ship baseline first

Use the current illumination checkout to finish `configure-ue-appearance` task 5
or record the precise remaining issue. Preserve original user profiles and explicit
launch/live separation; save a baseline copy only through the existing workflow.
Record an enabled/disabled/unsupported table so a light/scalar is never mistaken
for GI or a reflective environment. No more ad hoc appearance tasks appended to
that change once its agreed calibration scope closes.

### 2. Complete the lighting pipeline with two explicit gates

**Bloom first, as a return-path check.** Use native UE Standard Bloom and native
Intensity/Threshold names, separately from material emissive controls. It is a
postprocess over the UE-rendered image, not guaranteed emission-only bloom.
Compare it with existing ReShade postprocessing to avoid accidental double glow.

The current normalizer derives coverage from physical depth and owner index
(`ue_output_normalizer.h`, PS). Halo pixels outside the hull have no such owner/
depth. Establish with a bright-panel fixture whether the current compositor drops
them. A successful UE-window screenshot is insufficient. If a separate additive
contribution is required, design and version the smallest return extension under
the same completed source ticket/lease, with no fabricated hull depth, transparent
registry text, altered opaque-owner coverage, second wait or shield replay. Stop
at the exact missing compositing relationship before broadening architecture.

**GI/reflections next, as capability qualification.** Inspect pinned UE 5.8.4
SceneCapture and runtime StaticMesh behavior. Use the same retained FCA geometry
and simple receiver geometry to demonstrate an emissive nacelle lighting another
surface and a moving ship reflecting real retained geometry. Compare GI and
reflection methods separately; manual Sky Light fill is not an accepted GI proof.
Verify hardware RT acceleration geometry, Lumen surface/card representation,
capture opt-in, persistent view state and offscreen behavior. Fast runtime mesh
builds are not assumed to have cooked Lumen data. Do not rely on screen traces of
native SFC pixels that UE never received, temporal AA as a hidden prerequisite,
or latest upstream behavior absent from the pinned engine.

Prefer supported UE hardware-ray/Lumen facilities if they work with the existing
assets/capture. If they require cooked resources, an engine change, a backend
upgrade or a different return contract, report the measured boundary and obtain
a scope decision. Do not silently simulate GI with invented helper lights or
declare a knob functional because the profile accepted it. Optional quality modes
are enabled deliberately after qualification, preserving current defaults until
the sponsor accepts a new profile. No new environment textures are authored.

Upstream references: [Emissive Material Input](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-emissive-material-input-in-unreal-engine),
[Bloom](https://dev.epicgames.com/documentation/unreal-engine/bloom-in-unreal-engine),
[Lumen Technical Details](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-technical-details-in-unreal-engine).
The current technical page resolves to newer documentation; its description of
offline mesh cards and tracing methods is research guidance, not qualification
of installed 5.8.4. Verify every used facility in local pinned headers/source.

### 3. Add game-driven light state, then tune it

Reuse existing source-light observations, weapon-light runs and resource mapping.
Publish qualified original type/color/intensity/position/direction/attenuation/
activation and frame/session association through shared scene data. Unknown
weapon identity, shape or intensity stays unknown; enhanced radius/brightness
belongs to UE settings with provenance, not rewritten original records.

Make native scene lights versus manual calibration rig an explicit mode to avoid
double lighting. Treat scene lights 0/1 as persistent by the sponsor's known
policy, and represent that policy as configurable when integrated. Keep the
manual Sky Light independent; it is not a captured SFC light or dynamic GI.
Weapon lights activate/update/deactivate from SFC data, including moving photons;
attenuation is distance, not duration. Convert positions and spatial lengths with
the existing metric basis. Qualify original hardpoint placement/inside-hull effects
and sphere/source radius before adding any artistic offset. Reuse live light
objects where possible; no permanent lights left on after fire, retirement or
mission transition and no one-light-per-worker population limit.

### 4. Damage is reversible state with original resource associations

Reuse the evidenced native damage state/family and original damage images plus
the accepted Remix blend investigation. Preserve pure-black transparent/key
semantics where evidenced; do not assume every effect BMP carries an alpha channel
or apply black-key transparency to the base hull/registry. Admit original state
and texture association independently of UE material parameters.

Blend the damage layer on the retained ship, preserving source UVs and existing
roughness/emission unless a real source association says otherwise. Repairs can
reduce damage, return to a prior level or remove the layer. No geometry reload or
whole-ship disappearance while preparing optional resources. Keep required base
rendering if one association is unavailable. State transitions may later drive
extra effects, but new smoke/fire/particles are not part of this increment.

### 5. Destruction replaces the instance lifecycle

Use retained destruction runs and `_brk.mod` work before requesting captures.
Connect actual parent, visual epoch, fragment index, asset/revision, transform and
retirement relationships. Cached fragment geometry alone does not supply them.
Preserve original intact/fragment assets and convert only in the UE adapter.

Prepare/cache once and reuse shared break images/geometry. Intact-to-fragment
suppression occurs only against the matching committed replacement, with fallback
scoped to the affected owner/piece. Retire the intact instance and associated
lights without ghosts or returning it on camera changes. Keep native explosions,
shield and UI drawing untouched. Repeated same-class destruction must reuse caches;
one unsupported break file must not stop other ships. Do not impose another small
hull/fragment cap; use the established growing budgets and hardware limits.

### 6. Complete a bounded ship acceptance matrix

Qualify these combinations, reusing prior evidence where it remains applicable:

- shared/unique hulls, late arrival, fast camera/zoom, fleet menu and hidden UI;
- persistent scene lights and moving weapon lights, correct units and retirement;
- damage increase/repair and destruction of multiple ships with cached fragments;
- fighters, representative carrier load and repeated campaign missions;
- native foreground shields, pause text and solid black registry marks throughout;
- cloak entry/exit and formation display count: supported behavior or explicit
  per-owner native fallback, never an unsupported enhanced hull suppressing SFC;
- normal early exit, immediate relaunch and interrupted recovery.

Cloak and one-owner/multiple-visual fighter formations are coverage investigations,
not claimed implementations. If exact rendering needs another distinct interface
family, propose it separately. Optional LOD support is not smuggled into this gate.

## Risks / Trade-offs

- GI/reflections can introduce new GPU cost, settling/history and unavailable mesh
  representations. Measure before adding a mode to normal calibration.
- Bloom is spatial image data outside geometry. Preserve glow and opaque coverage
  separately; never fix it by assigning background pixels a ship's depth/owner.
- Optional resources can arrive late. Preserve the current base-first/per-owner
  behavior; do not reintroduce full-scene waits, fixed caches or texture rehashing.
- Early source discovery/direct producer and prepared mods remain useful separate
  work. This plan does not claim asset readiness delays are already solved.

## Verification and completion

Each increment uses focused neutral-state tests, actual standalone GPU pixels and
native insertion when output behavior changes, followed by one targeted sponsor
checkout. Diagnostic readbacks/timing are explicit, not normal-play prerequisites.
Use the untimed calibration launcher for human tuning; keep recording off by
default and preserve cleanup, 20 GB evidence and current resolution/lease limits.

Measure first base ship, first textured ship, enhancements, late-resource admission,
GPU cost and source-to-native-present median/p95/p99 separately. Compare against
the same current profile/scene; avoid comparing manually different battles as if
identical. No refresh cap, prediction, deeper queue or renewed deadline. Ordinary
camera changes must not cause repeated fallback. Record any measured limitation
instead of changing acceptance or safety policy silently.

Update owning input/output contracts and ICD in each interface increment, plus
run evidence, OpenSpec checkboxes, handoff/status and Obsidian read-back. A new
ship input must be inspectable without UE/Remix; outputs remain renderer-specific.
Ship completion is the accepted matrix, not every UE slider or full-scene parity.

## Open decisions

- GI/reflection viability and preferred native method are not established.
- Bloom's smallest halo-return extension is not designed before reproduction.
- Exact source weapon intensities/types and damage associations must be reconciled
  against saved evidence; do not infer they match UE photometric units.
- If the sponsor wants enhanced cloak/formation/LOD rather than explicit native
  fallback, that adds a separately defined support increment after core lifecycle.

## December9 bloom gate result

Sponsor accepts calibration. Explicit GPU diagnosis establishes that native
Standard Bloom reaches normalized RGB but611/333/615/341positive-luminance exterior
pixels are dropped by unchanged physical owner/depth composition. Native hull
color changes remain, depth/owner unchanged; separate synthetic foreground draws
pass. Current ReShade active techniques include AmbientLight/GaussianBlur but no
Bloom technique; only read-only preset inspection, not a measured ReShade run.
Step2.2must specify a distinct radiance contribution and blending/foreground rules
under the existing synchronized output lifetime. Do not expand opaque coverage
or assign invented depth. No working glow mode or broader return architecture
was implemented by this diagnosis.

December 9 step 2.2 checkpoint: development-only additive exterior-RGB candidate
rejected by actual GPU native-occluder and background-offset fixtures. Isolated
bloom plus source visibility/order is missing; broader presentation work requires
the explicit scope decision above. No production contribution or UI enabled.
See docs/runs/2026-12-09-codex-ue-glow-contribution.md. Task remains unchecked.

## Sponsor scope decision — December 9

Bloom is deferred by explicit sponsor direction after the rejected glow candidate.
Task 2.2 stays unchecked/deferred and is not a ship-completion blocker. Continue
with 2.3 GI/reflection qualification, then remaining supported ship lights,
damage and destruction gates. Do not broaden presentation now or enable bloom.
After ship integration is accepted, the sponsor anticipates merging this branch
to main and starting a separate bloom branch; neither merge nor branch creation
is authorized by this future intent. Carry the retained visibility/signal evidence
into that later change. Current calibration and accepted native insertion remain
unchanged. Obsidian CLI unavailable; existing Parking Lot/Tracker/Restart update
pending, with this repository decision authoritative until synchronization.

## Reuse constraint — sponsor reminder December 9

This is a second renderer consumer, not a new source-discovery project. Reuse
qualified original-image/emission associations, light transport and activation,
reversible damage mapping/state, and break-parent/piece lifecycle from the Remix
integration. Existing neutral decoding/caches stay shared; Remix-specific USD,
material API and presentation interpretation remain in that adapter. UE work
should add the smallest missing neutral fields and native UE interpretation,
not repeat broad discovery or reimplement source decoding. GI/reflection tests
address UE engine representation/capture differences only. New observation is
justified only for a named relationship absent from retained evidence.

## Temporal-state correction from task2.4 checkout

Keep color lighting history independent of numeric outputs. One numeric capture
component reuses depth/owner work with its own persistent view state (required
by Epic's owner blendable); GI/lighting/RT are off there. It shares camera pose,
projection, extent and source selection, but cannot overwrite color temporal
history. No extra pass/queue or source/output ABI change. Verify stationary
consecutive-frame variation with Sky Light and original mask equality, then
changing viewport/resize and actual native composition. Keep sponsor retest open.

## Sponsor-approved emission separation — December 9

Keep visible Emissive Strength and all existing profile bytes intact. Add optional
emissive_raytraced_multiplier, default1, to the Illumination window. Use native
RayTracingQualitySwitchReplace: Normal gets the existing shaped/tinted/gated
emission; RayTraced gets that expression times the new multiplier. This increases
Lumen hull lighting without increasing primary-camera self emission. It also
changes ray-traced reflections; label/disclose that rather than claiming GI-only.
Pinned Common.ush GetGIReplaceState is reflective-shadow-map-only, so GIReplace
is not the Lumen Hit Lighting mechanism. No engine edits, helper lights, source
image/geometry edits, wire changes, bloom or new queues.

Task2.4 extension (existing approved change, no parallel plan):
- [x] Profile regression: missing field defaults1 without mutation; old strength,
  shaping and all other values retained; invalid/nonfinite values rejected.
- [x] Catalog/generated native field/MID live scalar and native material switch;
  UI slider/help identify direct versus ray-traced contribution.
- [x] Cook actual material, prove primary-camera invariance, stronger receiving
  hull light, live update/restore with no resource builds, and native output.
- [x] Preserve calibration bytes, qualify normal preflight, update contracts and
  continuity, then request one sponsor visual checkout. No Git action authorized.

Files: appearance-controls.json, generated SFCAppearanceFields.inl,
SFCSessionSubsystem.cpp, BuildBridgeCommandlet.cpp, appearance_window.cs;
profile tests and development GPU probes. GPU work/build/cook serial, existing
capture lifetime and source/target identity checks unchanged. Neutral multiplier
must preserve legacy strength other than1; disabled or absent emission remains0.

## Sponsor-approved Final Gather Quality — December9

Extend task2.4 only. Preserve every saved value/file; optional
lumen_final_gather_quality defaults1 (UE native default). Label Final Gather
Quality, UI slider0.25..2 (Epic range), numeric0.25..8 with explicit GPU cost warning.
Apply bOverride_LumenFinalGatherQuality + LumenFinalGatherQuality in existing
SFCApplyAppearance, live capture-settings bit4; no new material/asset work.
No reflection quality, AA, update-speed, brightness or timing default change.

- [x] Profile RED→GREEN: missing defaults1 without mutation, preserved brightness,
  invalid/nonfinite values rejected; generated native metadata synchronized.
- [x] Catalog, native capture parameter/readback, existing-window enable/slider;
  default1/2/restore live ack, unchanged geometry/image/material counters.
- [x] Bounded development stationary probe: optional GPU timestamp and up to64
  samples after64warmup; normal game never activates timestamps/readback. Compare
  saved-FCA fill-off/emission20 quality1/2 in both orders, equal masks, noise and
  warmed GPU median/p95/p99. Native insertion baseline1 versus2 measures whole
  path/deadline misses separately, not inferred from screenshot timing.
- [x] Source-matched Shipping build and focused native return/gate qualification;
  activate with verified rollback, normal untimed preflight, update contracts and
  continuity. Keep sponsor appearance checkout/task2.4 open; no Git actions.

Files: appearance-controls.json, generated SFCAppearanceFields.inl,
SFCAppearance.cpp, appearance_window.cs, SFCWorldSubsystem.cpp diagnostic receipt,
SFCInspectionMode.cpp/.h and SFCLightingStabilityCheck.cpp bounded probe;
profile tests and development qualify_final_gather.py. Resource reservation:one
lead, serialized build/cook/GPU/native checks, no helpers or source edits mid-build.

## Approved history-first flicker diagnosis — December9

Sponsor authorizes actual history verification then one-variable control tests,
with current settings intact. Keep existing plan2.4 open. No appearance default
change, helper lights, TAA, engine patch or new timing policy.

- [x] Add/test shader-accurate packed-history decoder; verify missing history is
  not accepted as useful accumulation. New diagnostic module SFCBridgeDiagnostics,
  LoadingPhaseNone, owns pinned Renderer-private SceneViewState access only.
  Runtime invokes it solely from SFCDiagnostics+StillLightingProbe+History flag;
  no view extension, callbacks, polling or readback in normal play.
- [x] Bounded saved-FCA probe reads actual GPU history after color capture at
  early1/2/4/8/16/32 and warmed sample frames, plus depth/normal history presence.
  Match physical-mask extent, decode low-nibble frame count/high-nibble fast
  update per pinned shader. Temporal-off negative control must lose accumulated
  history. If baseline missing/rejected, fix evidence-supported cause first.
- [x] Only after accumulation established:GI clamp10/5, history10/20 individually,
  GI/reflection split and reflection tonemap10/5 if implicated. Record effective
  CVars, noise/flash tails, mean wanted light and GPU cost. Profiles remain private.
- [x] Compare movement/light-change settling before recommending smoothing;
  record uncertainty if stationary evidence cannot justify live activation.
- [x] Build/source-match, normal probe-disabled loading check/native preflight,
  rollback if activating diagnostic-only code, contracts/status/Obsidian/handoff.

Implementation:separate Plugins/SFCBridge/Source/SFCBridgeDiagnostics build/public
interface/private GPU reader; existing runtime lighting probe calls it after
capture and before numeric passes, writes bounded raw evidence. Renderer module
is already an engine dependency; no Renderer-private header enters normal adapter
source. Consumer/testing under tools/ue_wrapper/qualify_lumen_history.py and
focused decoder tests. Pin engine version/headers in diagnostic provenance.
One lead, no helpers, serialize all build/cook/GPU and freeze hashed sources.

## Sponsor deferral/order update — December9

Park remaining emissive-flicker/history/highlight-compression work with the
post-ship bloom increment. Preserve current settings and measured tradeoffs;
ray-only highlight compression is a candidate, not implemented/qualified.
This explicitly removes that appearance follow-up as a blocker to step3.
Now wire source-driven weapon lights using existing neutral data/Remix lifecycle;
do not broaden into replacing weapon sprites/beams or inferred per-weapon shapes.
Existing source positions/colors/activation and unknown strength semantics remain
intact; UE interpretation/enhancement settings stay adapter-owned.

## Weapon-light implementation increment — December10

Follow docs/runs/2026-12-10-codex-ue-weapon-lights.md implementation/reservations
within3.1–3.3. Reuse exact source bank and hook; preserve manual key/fill/Sky.
Native Point Light Nits/Source Radius is an explicit UE proxy interpretation,
not physical SFC radiance or guaranteed area diffuse. Original range retained,
not assumed attenuation cutoff. Verify native surface behavior before offsets.
Source-neutral readers are independent of Remix; original sprites/beams remain.
Task2.4flicker/highlight refinement remains deferred with bloom, not a blocker.

## Sponsor checkout and telemetry decision

Weapon lights receive a sponsor functional visual pass. The untimed calibration
run intentionally retained no logs; this does not close outstanding measured
performance/mission-lifecycle criteria in3.2/3.3/6. The next implementation
increment remains reversible damage, followed by live breaks and integrated ship
qualification. Sponsor explicitly authorizes bounded telemetry for the upcoming
damage/destruction diagnostic tests and final integrated checkout. Reuse existing
native gate/admission/result recording and verify that required weapon-light
lifecycle and readiness/presentation measurements are actually retained before
claiming final data. Keep normal untimed calibration/play recording off and
separate instrumented timing from normal performance. No new discovery campaign,
full frame images or unbounded trace is implied. Preserve later sponsor profile
saves; the historical preservation hash is not a rollback target.

## Damage implementation checkpoint

Step4 uses existing five-word native state and raw bounds/polygon-normal mapping,
with no new native hook or wire version. A separate optional damage UV channel
participates in geometry identity. Original resource names/families feed UE's
standard independent image worker; base readiness never waits for that library.
The existing opaque SourceLit graph blends original damage color/SI within the
surface, rather than copying Remix's backend-specific coplanar decal draw.
Per-owner MIDs preserve shared geometry/textures and independent repair state.
Source RGB/files/calibration remain unchanged. Exact native SI/physical blend
arithmetic is still an unknown; the explicit UE adapter interpretation is recorded.

The dedicated checkout keeps the approved source/native/applied-state telemetry
bounded, including source weapon-light changes for follow-up qualification. It
preserves ordinary untimed recording-off behavior. Offline/native qualification
passes;4.2 stays open for sponsor visuals, real repair and gameplay timing. No
live destruction or all-ship completion claim follows from these results.

## Sponsor-approved quick damage transition — December10

Use150ms per-owner smooth weight interpolation across the three retained damage
tiers and undamaged base, including repair. Retarget from the current mixture;
never queue old damage states or wait to admit geometry. Cached original maps
and the existing0..2%black feather remain. Update one MID weight vector only
while active; live appearance rebind reapplies current weights. Opaque geometry,
source state/frame identity and settings unchanged. Qualify endpoints, rapid
interruptions, repair and independent owners through CPU/native/MCP evidence.

December 10 sponsor adjustment: widen the adapter-only primary damage alpha
feather from 0–2% to 0–5% encoded maximum-channel brightness. Pure black stays
clear, RGB/SI are unchanged, and the 150 ms per-owner fade remains unchanged.

## December10 break bridge implementation

Reuse existing high-bit child epochs, parent/index/range metadata, native
simulation poses, destructor retirement and indexed-list insertion. Preserve each
binding's metadata independently of cached geometry. Native v1 does not publish
an independent visual-lifetime token; expose visual_epoch=null and raw opaque
visual_identity. Session+child owner epoch is already nonreused within the source
session and sufficient for UE retained lifetime; parent death never retires a
child. Do not borrow the historical isolated probe's asset_epoch or canonical
asset parent metadata. Keep this exact source limitation explicit in task5.1.
Original source callbacks, transport, GPU resource/lease and ticket matching do
not change. Existing per-owner unsupported/unready behavior keeps native drawing.

Dedicated start_break_session.cmd inherits bounded90-second damage/weapon/native
checkout and saved appearance. It additionally enables source break hooks and
receiver decoding; default launchers stay unchanged until sponsor acceptance.
Source-break diagnostics log lifecycle changes only (2MiB/drop not terminate),
count moving poses and preserve source times/independent native insertion counters.
Retained eight live packets prove four shared assets from two parents offline;
actual GPU/native fixture uses a synthetic common camera/pose and does not claim
live destruction, original-source rate or new-frame gameplay timing acceptance.

## Sponsor-authorized damage tuning / appearance UI cleanup — December10

Source edits only while sponsor streams. Do not build/cook, run tests, start GPU
fixtures/editor/game, restart apps or activate a candidate until stream completion.
This overrides test-before-implementation execution for this increment; write
expectations now but execute them afterward. Current packaged binary remains
unchanged and is not claimed to implement these new controls.

Three optional UE-only profile fields preserve old files without writes:
damage_feather_percent=5 (0..100, launch-time CPU alpha preparation;0 hard key),
damage_transition_seconds=.15 (0..2, live with interruption continuity;0 instant),
damage_emissive_strength=1 (0..100, live gain on original damage SI input only).
Existing global illumination shaping/master/ray multiplier still apply; the new
damage gain does not brighten the ship's normal original emission input or enable
bloom. Feather preparation snapshots the launch scalar before its image worker;
no source file or shared geometry rewrite. No image reupload for live gain/duration.
Private appearance change bit64 denotes duration, not a new source/output ABI.

UI grouping is metadata presentation only. Categories Setup (Profile/Comparison),
Lighting (Key/Fill/Sky/Weapons), Materials (Surface/Roughness map), Illumination,
Damage, Image and Rendering (Quality/Indirect lighting/reflections) replace the
long single tab row. Existing section/key identities own values and reset scope;
page labels never enter saved profiles or semantic fingerprints. Nested tabs
retain scrolling/help and keyboard controls; captures/layout checks must visit
all sections. No save/reset/migration of sponsor preferences during implementation.
After streaming: focused native/Python/GUI checks, full normal editor/material/
Shipping build, actual SI-isolation and live duration tests, required normal native
qualifications/preflight, then activate only the qualified package. Reuse existing
stage and delta rollback; no new full game copies or broad discovery.

## Two-handle feather adjustment — sponsor December10

Keep the existing damage_feather_percent as the opaque stop, and add optional
 damage_feather_start_percent=0 as the transparent start. A single compound UI
range bar plus two exact numeric entries controls both; encoded maximum RGB at
or below start is clear, smoothstep between, at/above stop is solid. Coincident
endpoints use a hard cutoff. Both launch-time, ordered0..100 and locked during
live tuning. No source RGB/SI, hull, illumination or fade-duration change. Missing
start in older profiles defaults0 in memory; retain their existing stop and all
other settings. Do not replace an open user window or discard unsaved tuning.

## Damage roughness refinement — December 10

Sponsor authorizes separate damage-only maps from known original damage BMPs at launch, not inherited hull maps. Source inspection: neutral torn bright rims, dark scorch, orange hot spots, organic green. Colour is not physical evidence. Adapter heuristic: neutral intensity interpolates dark .9 to bright .35, encoded RGB saturation blends toward chroma-weighted red/orange .95, green .85 and blue .8. Five optional launch-time controls 0..1 permit correction; defaults are artistic starting points, no metallic change. Black outside damage remains controlled by existing damage alpha; grayscale output is linear roughness (white matte). Existing CPU damage worker derives nine 256px maps; existing game-thread upload caches by derived content plus linear/sRGB semantics and shares across owners. No damage-event generation, wire changes or geometry reload. Optional missing map uses matte .9 under damage instead of hull roughness; repair restores intact roughness. Existing damage-transition weights blend roughness too. Simple C# original/map preview is separate read-only CPU work, same colour rule, selected bounded BMP, no UE/editor/process requirement. No persistent disk cache or per-frame image work.

## Break streaming correction — December11

The first live checkout reached native fallback only: current negotiated-budget
producer rejected piece metadata and selected empty/stale budget scratch while
indexed break capture wrote the fixed mesh. Correct packet selection by semantic
piece ownership, and share legacy reference+piece JSON serialization with stream
encoding. Preserve existing schema/checksum, parent/piece partition, child owner
epochs, acknowledgements and offscreen lifetime. Use actual native worker and
eight saved packets, then downstream UE/native composition from those received
bytes. No new transport version, renderer/material/settings change, broader
capture or assertion of gameplay acceptance. Task5.2 remains open until live.

## Indexed fixed-heavy damage correction — December11

Add optional original bounds to existing damage header27..29 on indexed capture
and additive break_damage reference JSON(schema sfc.break.damage.v1, owner_epoch,
family, level2). Original child+15c family and verified indexed-heavy selection
remain distinct from the unchanged five-word health damage state; no invented
scalar. Missing/invalid optional mapping/selection leaves base debris usable.
UV projection uses whole break-model bounds/raw polygon normals and original
model-space positions, not per-piece extrema or diffuse UVs. Per-binding fragment
metadata carries fixed family independently of shared mesh content; UE caches it
at binding admission, reuses existing damage/roughness/SI materials and tuning,
and starts pieces heavy immediately (no clean-to-heavy creation fade). Ordinary
repair/fade behavior unchanged. Tests use original saved geometry with explicitly
diagnostic bounds where historical packets lack them; live capture supplies real
bounds. Full live appearance remains task5.2, not granted by fixture metadata.

## Integrated fleet performance observation — December11

Sponsor accepts corrected break appearance and requests monitoring for the large
battle. Development-only PerformanceSession reuses BreakSession (all supported
ships, weapon lights, damage, break pieces, saved calibration), existing90s tactical
window/285s workflow and native gate/timing receipts. An isolated read-only child
samples Windows CPU/system/process RAM and installed-driver NVML GPU totals1Hz;
no callbacks, renderer flags, simulation pacing, assets or settings change. It
starts inside existing cleanup before game launch, opens exact coordinator/game/UE
process lifetimes, and retains self-overhead. GPU totals explicitly include other
applications; no per-process GPU attribution or clean baseline cost claim.

Sensor absence/failure,8MiB sample limit and330s observation deadline end only
sampling. Stop requests join for3s, terminate only the owned observer if stuck.
Normal play/calibration does not import it. Existing native evidence supplies
frame/source-presentation/fallback timing; sampled-utilization p95 is not frame p95.
No extra shader/GPU profiler or driver installation. Additive files remain under
the current run. Integrated fleet/mission/performance acceptance stays pending.
