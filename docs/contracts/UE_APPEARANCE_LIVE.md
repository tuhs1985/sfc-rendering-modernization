# UE live appearance control, version 1

Backend-specific control channel; neutral scene, source asset and native output contracts do not change. Startup uses the existing immutable validated profile. Original geometry, images, UVs, transforms and game settings remain unchanged.

The Windows settings window owns a unique Local\SFCUEAppearance-<32 lowercase hex GUID> mapping before launching/elevating the existing child. Its name is passed explicitly across UAC and forwarded as -SFCAppearanceLive. No discovery files, network service or per-frame configuration reads are used. Mapping access uses the current Windows user security context.

## Launch and preparation

The [private player](../UE_PLAYER.md) and development launcher use the same
appearance controls. Launch freezes the current controls in a per-session
snapshot under `appearance/launch-snapshots`. Only explicit Save and Save As
persist profile changes. The installed player admits snapshots from its own
wrapper. The optional AA extension uses reserved header words with no version or size change.

The optional [enhancement builder](UE_ENHANCEMENTS.md) uses the saved profile
and ordered material mods. A build selects the next generation atomically.
An active session pins its previous selection. The live channel carries
tuning changes only. It cannot rebuild a mesh, swap mod files or begin a
layout job during play.

## Live ship AA

The window writes an aligned DWORD at byte 52. The value is 0x41410000 plus the triangle bit (0 or 1) and twice the interior mode (0 Off, 1 Adaptive, 2 Bends only). Only the six consecutive values are valid. The native replacement receiver verifies the named session and reads once per sealed output before its first owner. It acknowledges the word at byte 56 after a successful draw or writes -1 when a requested pass is unavailable. Off is distinct from an absent extension. A stopped writer leaves the last selection in effect. Missing live control retains the launch settings.

The UE JSON retains the initial AA fields. Changing only AA does not republish materials. Scale and quality sampling remain launch settings. The live geometry publisher can supply triangles even when starting with coverage off. An initial GPU upload may take several frames. The standalone test alone uses byte 60 in a disposable mapping for its observed mode mask.

## Wire and lifetime

See src/rendering/ue/ue_appearance_live.h and tools/ue_wrapper/appearance_live.cs. Total131392 bytes:256-byte header and two65568-byte slots, each with32-byte metadata and maximum65536-byte UTF8 JSON. Header DWORD offsets: magic0 (0x31414c55), version4, size8, owner PID12, nonce16..31, published revision32, acknowledged revision36, status40, renderer PID44 and stop48. Status0 waiting,1 accepted,2 rejected,3 control stopped. Slot revision modulo2 contains guard0, payload length4, FNV1a32 hash8 and payload32. Revision must be positive and below0x40000000; odd guard denotes writing, even guard2*revision denotes committed.

Writer coalesces edits over100ms and publishes only changed validated profiles. This is UI cadence, not a render cap. Reader polls once per game tick, copies into preallocated storage, then rechecks revision, guard, size and hash without waits/spins. Incomplete or stale updates are ignored; rejected complete updates acknowledge rejection and retain last-good values. Nonce/header checks prevent unrelated session attachment. Stop detaches control while rendering retains its last accepted values. Window disposes its channel when the child ends and on failed/cancelled launch. No source resource lifetime is transferred through this channel.

Acknowledgement means accepted and queued on the UE game thread, not GPU fence completion. Shader/render commands follow normal UE scheduling. Later assets and worlds inherit the current profile.

## Mutable scope

Light properties/types, Sky Light, scalar material/tint, grading and texture filtering update existing resources. Shading and all roughness-map generation inputs remain fixed to the launch profile. Scalar Roughness is also fixed when baked into an enabled map; otherwise it is live. Invalid locked-field changes retain the last-good whole profile. Save is separate from live publication; startup snapshots and named profiles are not rewritten by tuning. Reset preserves locked launch fields.

Material instances, camera postprocessing and stable light actors are updated only for their change category. Single-mip filtering replaces public RHI sampler states and recaches unchanged uniform layouts with RecacheUniformExpressions(false), without image reupload or geometry rebuild. Resource reconstruction occurs only when a light type changes; Sky cubemap is allocated on first enable.

## Qualification

See [run record](../runs/2026-12-08-codex-ue-live-appearance.md). The explicit SFCLiveAppearanceCheck plus SFCDiagnostics probe performs bounded readbacks in standalone qualification only. Normal gameplay has no such readbacks or diagnostic images. Sponsor live tuning checkout remains pending.


## Live comparison controls

Interior AA and triangle coverage apply to the left UE copy using the same per-output choices as replacement. The original SFC draw stays enabled. The triangle pass uses the camera-space translation from that output even when a newer separation has been requested.

Optional comparison_enabled=false and comparison_separation=16 preserve existing saved profiles in memory without file writes. Both are live in the Comparison tab, including Reference shading. Separation is native SFC units (1..1000), not pixels; inverse current source-view camera-right is normalized and used to move UE instances left. Original geometry/source poses stay unchanged. A checkbox update is not direct suppression authorization: disposition travels with each completed output as described in [UE output](UE_OUTPUT.md). Mode/distance changes do not reload geometry, textures or generated maps. Local point/spot-light response can change at the offset position; directional lighting remains a cleaner calibration comparison. Existing appearance settings stay independent.


## Per-light ray-traced shadows

Optional light0_raytraced_shadows and light1_raytraced_shadows default false. They use the existing lights change category; the game thread updates both native CastRaytracedShadows and capture bUseRayTracingIfEnabled. Capture ray tracing is requested only in Lit mode with an enabled light whose Cast Shadows and ray-traced switches are both on. No regeneration, neutral wire change or additional file polling. Existing render-state updates and output leases remain authoritative. Sky Light shadow behavior is unchanged.


## Global normal bias

Optional raytracing_normal_bias defaults0.01, range0.01..1, live change category32. This is an intentional correction of a previously unexposed native engine threshold at current native SFC scale. Labels use r.RayTracing.NormalBias; it affects all ray-shadow lights in this UE process. Startup/accepted appearance changes set the native variable only when different; there is no per-frame polling/setter. Bias-only updates do not recreate light components, source assets or materials. Explicit dual-flag shadow diagnostic overrides take precedence in diagnostic runs; normal play performs no such probe/audit/readback. Existing packets/frame identities and native suppression remain unchanged.
## Live culling extension (December8)

Optional fields raytracing_culling (native codes0..3, string choice default3),
raytracing_culling_radius (cm/default57555412) and raytracing_culling_angle
(degrees/default1) use existing quality change bit32. light0/1_shadow_distance
(cm/default76740552) uses light bit1 and the Directional movable CSM setter.
Native setters run only at startup/accepted appearance updates, not per capture.
Generated optional-choice defaults are strings; legacy profiles normalize in
memory without saved-file writes. No wire-layout/source/native-output change.
Explicit live-pixel diagnostics now record actual CVar values and registered
Directional CSM distances; no readbacks added to normal calibration.



## Final directional fade (December9)

Optional unbuilt_shadow_radius (native cm/default383702752) uses existing quality
mask32 and supported CVar setter. Old profiles normalize it in memory, preserving
saved tuning. No light recreation, new wire or source change. Explicit diagnostics
may record native values through SFCShadowControlReadback without activating
probe overrides; SFCLiveAppearanceCheck reports the native radius. Normal play
collects neither. Production-profile and live tests verify shadows across the
pinned2km final-lighting fade. See the December9 zoom-shadow run record.


## Original-map emission

Ten optional emissive_* controls normalize legacy profiles in memory: enabled=true,
strength=1, tint RGB=1, desaturation=0, gamma=1, black=0, white=1 and
diffuse_modulation=false. All use existing material change bit2. Enabled profiles
require black<white; shader width is also clamped to0.0001. Updates set existing
MID scalar/vector parameters, without image regeneration/reupload or mesh builds.
Per-group UseEmissionMap is set at admission and is independent of global enable;
groups without maps cannot turn into a glowing white hull.

Original RGB goes through saturate((RGB-black)/max(white-black,0.0001)),
pow(value,1/gamma), native Desaturation, optional original-diffuse multiplication,
then emissive tint/strength/enabled. Default shaping is identity and black stays
black. UE Base Color remains independent. Bloom/GI are not enabled.

## GI/reflection fields

Optional gi_method/reflection_method default None; lumen_ray_lighting_mode defaults
Hit Lighting. None/Lumen methods and Hit Lighting/Hit Lighting for Reflections
choices match the shared catalog. GI Lumen with reflection-only lighting is
rejected without replacing accepted state. These are live capture-settings
changes (existing bit4), not asset rebuilds or a new transport version. The native
capture opts into hardware RT when GI/reflection is enabled even if manual RT
shadows are disabled. Source resources and temporal AA remain unchanged.

## Ray-traced emission scaling

Optional number emissive_raytraced_multiplier defaults1, range0..100; existing
emissive_* material-change bit2 handles it. ApplyMaterialAppearance updates the
scalar on all retained MIDs at admission and live update. Native
RayTracingQualitySwitchReplace Normal receives existing shaped/tinted/enabled
map emission, RayTraced receives that times the multiplier. Full Hit Lighting
Lumen evaluates the ray branch for GI and reflections. This is not a GI-only
switch. Default1 preserves legacy strength/shaping;0 preserves visible glow
while removing ray emission. No new transport revision, image, geometry, resource
lease, queue, callback or numeric owner/depth interpretation. Missing optional
field defaults in memory and does not rewrite source/saved profiles.

## Final Gather Quality

Optional number lumen_final_gather_quality default1, UI slider0.25..2/numeric
0.25..8. Existing live capture-settings change bit4 applies native
bOverride_LumenFinalGatherQuality/LumenFinalGatherQuality. No MID/image/geometry
rebuild, shader replacement, new transport version or output lease change.
SceneCapture color retains its existing temporal state; numeric capture has GI
off and is unaffected. GI None disables the UI row but preserves its stored
value. Other lights/emission/reflection/AA/timing settings are unchanged.
Native receipt reports accepted quality in diagnostic mode; actual GPU/native
and live1→2→1 are separate from sponsor gameplay acceptance.

## History/control experiments are not appearance fields

The December9 GPU history study adds no saved/live appearance fields or defaults.
SFCProbeHistory/MaxRay/Temporal/ReflectionTonemap arguments apply only in the
bounded standalone still-lighting diagnostic. History10remains the normal engine
baseline.15/20and clamp5were isolated experiments, not accepted settings. See
[study](../runs/2026-12-09-codex-ue-history-controls.md). No frame-buffer policy,
source/output version or replacement authorization change.

## Per-owner damage materials

When optional source damage UVs are present in Lit mode, each world owner retains
its own MID overrides while geometry, original maps and calibrated asset materials
remain shared. Appearance changes still update shared source values first; the
world then copies their native interpolation parameters and restores that owner's
current damage layer. No saved preference is rewritten and no mesh/map generation
is triggered by live tuning or repair. Dynamic MIDs use the static material parent;
UE does not accept another MID as their parent. Reference inspection is unchanged.

## Damage controls — post-stream qualified

Optional profile fields damage_feather_percent(default5),
damage_transition_seconds(default.15) and damage_emissive_strength(default1) are
wired in source. Feather is fixed at launch and locked in both UI and native live
acceptance, like prepared maps. Duration is live, retains the current mixture when
changed, and uses private change bit64; zero means instant. Damage gain is a live
material scalar applied to original damage SI contribution only, before existing
global emission shaping/master/ray multiplication. It does not modify normal ship
SI input, source pixels, geometry, bloom or the neutral source/output wire.

Category/sub-tab metadata is UI-only; saved keys, section reset identity and all
old profile values remain. Seven categories replace the long row; reset affects
only selected sub-tab. Optional defaults are in-memory migration, never implicit
file saves. Post-stream build/CPU/GUI/native automation and actual GPU/live-control checks
pass. Normal untimed calibration enables source damage without diagnostic capture.
See [qualification](../runs/2026-12-10-codex-damage-tuning-ui.md).

### Damage feather range refinement

The single UI range bar binds transparent start damage_feather_start_percent
(optional default0) and opaque stop damage_feather_percent (existing key/default5).
Encoded maximum-channel brightness is clear through start, smoothly blends to
stop and is solid above stop. Equal endpoints are a hard threshold. Both ordered
0..100 and launch-locked in UI/C#/Python/UE; never swap or silently rewrite saved
settings. Exact numeric entry and keyboard-accessible two handles are supported.
GPU0→5/2→7and live rejection verified; no source/output ABI change.

## Independent damage roughness — December10

Optional launch-only damage_roughness_{dark,bright,red,green,blue}, defaults
.9/.35/.95/.85/.8, range0..1. Interpret original encoded RGB via documented colour
heuristic, not native measured material properties. Hue is chroma-weighted RGB;
saturation blends the colour result with dark→bright neutral roughness. These
controls are live-locked in C#, native validation and UI; older profiles gain
defaults in memory without writes. Preview uses the same rule on read-only BMP
pixels, independent of UE/game/live transport. No per-frame image generation.

Existing damage worker derives linear BGRA maps once per library, existing
game-thread upload caches them by decoded content, extent and transfer function,
and owners share texture references. Damage UV/channel and mask/tier weights
match colour. Roughness = intact roughness*(1-damage mask) + weighted damage
roughness; matte .9 optional-map fallback. Repair restores underlying hull.
Source RGB/SI, base metallic/specular and emission controls are unchanged.
[GPU/native evidence](../runs/2026-12-10-codex-damage-roughness.md).

## Optional damage projection controls — December 11

Optional `damage_projection_mode` defaults to `SFC-derived`; choices also include
`Hard-axis`, `Triplanar` and `Volumetric`. It is launch-locked in UI, C# transport and native UE
acceptance. Separate cooked materials avoid evaluating triplanar samples in the
default path. `damage_projection_tile` (default 100 metres, 1..2000),
`damage_projection_sharpness` (default 4, 1..32), `damage_projection_rotation_{x,y,z}`
(default 0 degrees, -180..180), `damage_projection_offset_{x,y,z}` (default 0 metres,
-2000..2000) and `damage_projection_variation` (default 0 metres, 0..1000) are live
material changes (bit 2). Inactive controls are disabled in the UI. Modes remain
artistic adapter interpretation, not source requirements or physical damage size.

No saved-field migration. Shared original textures and geometry remain retained;
per-owner MIDs receive fixed rest scale/offset and stable root-owner variation.
All three damage channels and mask share the same projection. Missing rest
qualification falls back per owner to SFC-derived mapping, without native ship
fallback or terminating the scene. [Source metadata](UE_SOURCE.md#optional-ue-damage-rest-interpretation--december-11).

Volumetric uses the same tile, offset, rotation and root variation. It ignores
sharpness and normals. Feather endpoints apply to both original image keys
and the three nested field thresholds. Equal handles produce a hard edge.
Dark damage roughness also controls the scorch between original marks.

Surface stamps is launch-locked. All damage_projection_* controls are also
launch-locked in that mode in the UI, C# transport and UE acceptance. Existing
shading/fade live behavior remains. Variation moves the geometry-specific
placement lattice; it is shared by instances and their qualified fragments.
This differs from the owner-specific shader offset in earlier projection modes.
