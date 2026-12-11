# Design

Sponsor go authorizes implementation of the audited configure-and-launch approach.
Use a native Windows Forms desktop frontend compiled with Windows .NET Framework,
not a browser/editor or new installed toolkit. It reads application-owned JSON
control metadata and writes user profiles atomically beneath artifacts/ue-foundation/
appearance/profiles. Numeric entry supplements sliders, type-specific fields clarify
applicability. Root is passed by the CMD entry point, not baked in from this PC.

`src/rendering/ue/appearance-controls.json` is the field/default metadata contract.
Profile shape is {schema_version:1,values:{key:value,...}} with exact known keys,
finite/ranged numbers, strict bools/enums, relational spot cone checks and bounded
UTF8 input. `appearance_profile.py` validates/freezes the profile into the run folder.
`SFC_UE_APPEARANCE_PROFILE` opts in; no env means no behavior change. SourceService
passes `-SFCAppearance=<immutable JSON>` to the existing child. Validate before game
launch as well as at process activation. UI launches existing cohort replacement.

UE validates JSON once, uses material parameters and manual lights, with source
geometry/normal/UVs untouched. Cook SourceLit with DefaultLit, sRGB texture input,
BaseColor tint/multiplier, Roughness/Specular/Metallic parameters. Unlit reference
keeps old linear/nearest semantics. Lit capture uses final LDR colour with fixed
manual exposure and supported colour grading, disabling bloom/AA/motion blur/GI.
No illumination is fabricated from diffuse. Local lights use native types and units;
coordinate source offsets/hardpoints and automatic SFC light following are later.

Depth captures preserve/restore the selected colour capture source. Owner-index
capture saves/restores complete colour postprocess settings and uses a clean numeric
pass; physical depth and owner membership do not inherit appearance effects.
Profiles are immutable per launched session; no live-edit promise this increment.

Lead owns profiles/UE/tests/docs. One gpt-6.1-sol medium helper owns only Windows
frontend/build/CMD files. GPU/editor/build/receipts are serialized under the lead.
Keep current branch, private data, unmerged status and existing public alpha intact.
Use shared daily allowance; no independent credit override or Git operations.

Implementation details qualified during development: lights use the same SFC-to-UE
basis as geometry, including SFC world-Z elevation. Lit final LDR uses display
encoding (TargetGamma2.2) on the UNORM target; Reference retains TargetGamma1.
Numeric owner capture uses a separate linear float target and restores the full
colour settings afterward. GUI freezes a unique snapshot before child/UAC startup
and deletes only that owned working file after exit; per-run backend copy remains.
User profiles are protected settings during evidence cleanup. Explicit profile
arguments survive elevation without relying on inherited environment alone.

December8 sponsor checkout exposed inverted actual lighting despite correct angle
vectors. The UE basis has determinant-1; submitted triangle winding must reverse
at the adapter boundary. Two-sided material normal flipping had hidden this while
unlit. Reverse each submitted triangle, preserve source arrays/normals/UVs, and
qualify actual above/below illumination as well as component vectors. See
/docs/runs/2026-12-08-codex-ue-light-facing.md. Saved profiles are not auto-migrated.

Sponsor requested native Sky Light after confirming the facing fix. Supersedes the
earlier first-pass exclusion of Sky Light: optional Sky Light tab uses a transient
16x16 linear white specified cubemap, movable USkyLightComponent, lower-hemisphere
clamp off and Real Time Capture off. Native Intensity Scale/Light Color only; no
custom environment picker, Lumen, reflection-method or occlusion change. Defaults
disabled; five new optional fields extend schema1. Python, GUI and native parser
fill only these documented optional defaults in memory, preserving existing files
and rejecting unknown/missing required fields. User saves may persist the extension.

December8 sponsor requested existing diffuse-derived roughness generation for UE.
Reuse src/assets/roughness_maps.py::pixels only; do not reuse Remix DDS publication
or its historical128MiB cache cap. New optional controls retain generator defaults:
enabledfalse,strength.5,black0,white1,invertfalse,gamma1; existing roughness is the
base. Per-profile source-image cache runs in the existing definition worker, with
no frame-loop imports or work. Derived BGRA files live in UE-private ue_roughness
associations, original images/content untouched. UE loads maps as linear data with
its existing origin correction, separately keyed from sRGB colour textures; material
selects scalar or map. Shared asset definitions inherit map associations. Enabled
preparation necessarily adds measured per-unique-texture work before that asset's
definition, not a global all-assets barrier. Disabled profiles do no generation;
no promise of independently progressive map arrival is added in this increment.
Per-race configuration is recorded for future design, not implemented now.

December8 sponsor requested live tuning, preserving settings and launch-time maps.
Add a GUI-owned Local named mapping per launch with random128bit session nonce,
versioned header, two bounded JSON slots, publication guards/checksum and receipt.
Carry its name explicitly across UAC/CMD/source supervisor to UE; no neutral scene
wire change. UI coalesces edits on a100ms timer (control delivery only, no game cap).
UE game tick checks a revision word and validates only changed requests; no file
polling, spin or graphics-callback waits. Keep last-good on bad/stale/disconnected
controls. Accepted changes update only affected categories: existing MID scalars,
sampler states without texture reupload, light properties (component recreation
only for type changes) and colour capture settings. New assets/worlds inherit current
live values; output ownership/depth/synchronization remains unchanged.

Shading is fixed for the run because Reference/Lit change material/colour-space
interpretation. All map-generation fields stay fixed. When a generated map includes
Roughness as its baked base, that scalar is fixed too; no new map or alternate map
interpretation is silently generated. UI disables those controls during play and
freezes them in the live payload; native independently rejects changes. Other fields
are live. Save remains explicit; live adjustments never overwrite the profile or
startup snapshot. Closing controls retains last applied look until renderer exits.

December8 sponsor requests untimed calibration with recording off. The existing settings window selects a separate development calibration session, retaining same cohort/recovery/live-control path. No 90second cue,285second deadline or aggregate diagnostic evidence reservation. Existing PLAY_SESSION=1/MaxSeconds=0 controller contract remains. Use non-diagnostic CohortSourceService (no readiness probes or admission capture), disable native gate diagnostics; retain only runtime/bootstrap/rollback working files. Reuse installed recording-off finalization to remove owned restored working data on exit; interrupted recovery stays until restoration, including early exit. Source tracking needed to render is functional, not diagnostic collection. Timed checkout remains explicit. No rendering/material/timing changes.

Live side-by-side comparison: optional disabled checkbox and separation in native units default16. Camera-right comes from inverse source view; shift UE instances left along normalized right while retaining source transforms. Comparison settings are sampled once with the captured source snapshot. A private UE export flag and checksummed native output descriptor version3 carry additive disposition with those pixels; default version2 replacement output is unchanged. Native gate commit reports Displayed=8 for committed comparison output; cache that disposition per owner/frame for both mesh lists and retain originals. No loose global control flag decides suppression. Older consumers reject the new descriptor. Comparison capability is opt-in in calibration; timed/default source paths refuse it. No wire layout changes or neutral scene changes. Build into separate staging outputs while sponsor session runs; do not overwrite active payloads.

Live ray-traced shadows: two optional false per-light Cast Ray Traced Shadows checkboxes preserve saved profiles. Existing Cast Shadows remains master. Use native SetCastRaytracedShadows(Enabled/Disabled); camera bUseRayTracingIfEnabled follows whether an enabled shadow-casting light requests RT. Existing light change mask updates camera and light live; no source assets/maps regenerate. Do not enable Lumen/reflections/AA or change global shadow project defaults. Verify engine5.8API/pinned source, actual returned pixels and native output provenance; unavailable hardware remains UE capability limitation, not a new fatal source check.

Fine-shadow diagnosis: actual RT vertex/index/section buffers alias full render LOD0 (19110vertices/indices,58sections). Native CVar API set/readback proves max normal bias0.1 removes bridge detail at current native-unit mapping;0.01 recovers15darker bridge-region pixels with fixed lights. Epsilon/denoiser/two-sided changes did not recover it in this saved scene. Add global native r.RayTracing.NormalBias numeric control, default0.01 (intentional corrective unexposed threshold), range0.01..1 with practical slider0.01..0.1, live change category32. This initial correction did not rescale geometry. Diagnostic-only explicit probe permits controlled native CVar overrides/readback and geometry alias audit; normal mode does none of those reads/files. Existing engine shader minimum0.01 remains, no shader patch.

Sponsor-approved follow-on: metric adapter units use FCA longitudinal span
15.897722721099854 as305m, one fixed1918.5137730147753cm/native-unit conversion.
Do not detect ship class or independently resize ships. A shared UE-only units
header governs geometry positions, affine translations, camera/projection distance
coefficient, light lengths, diagnostic offsets and receiver depth normalization.
Source identity/geometry/projection stay native; rotations/normals/UVs are unitless.
Private export version4 denotes raw UE centimeter depth; old v3 endpoints reject
mixed versions. Normalize with original p22/p23 plus the pinned conversion so the
native output wire and exact source matching do not change. Local-light lumens
scale quadratically to preserve current numeric tuning at enlarged distances;
angular/directional/Sky settings stay unchanged. Do not change saved profiles or
silently reset shadow bias. Requalify native foreground/depth and camera alignment.

Runtime qualification identified pinned RT culling mode3/radius30000cm as an
additional scale-dependent participation limit; the captured FCA is1.55km away.
Convert the prior30000source-unit radius once in the owned UE process, retain
culling mode/angle, and convert movable-light CSM coverage. Do not disable all
culling or scale numerical ray bias. Fixed-light diagnostic cases must prove
the mapped radius matches an unculled reference. Opaque directional ray length
is not controlled by Directional TraceDistance; leave unsupported hair/SSS and
distance-field features out of this correction.

Sponsor requests live culling control after zoom-dependent shadow observation.
Quality exposes native r.RayTracing.Culling codes0..3, Radius in cm and Angle in
degrees, preserving current3/57555412/1. Each Directional light exposes native
Dynamic Shadow Distance Movable Light in cm, current76740552, raster-only.
Optional fields normalize old profiles in memory; generated choice defaults must
support strings. Reuse masks32/1 and supported setters. Disable Radius/Angle UI
with culling0; disable raster coverage for RT. Qualify actual values/pixels and
unchanged assets, without claiming the sponsor zoom symptom resolved by metadata.


Zoom-shadow diagnosis (December9): pinned deferred lighting supplies false for
precomputed validity on hardware RT directional lights. The final-lighting fade
then uses r.Shadow.UnbuiltWholeSceneDynamicShadowRadius, default200000cm, not the
per-light CSM distance. With culling0/angle0 and unchanged lights, controlled
camera-depth sweep170k/190k/230kcm proves fading and complete loss at230k; changing
only the radius restores333shadow pixels. Keep captured source data unchanged.
Add the exact native CVar as live Quality field unbuilt_shadow_radius using bit32,
optional corrected default383702752cm (prior200000source-unit window converted).
Preserve explicit saved values and existing lights/materials/culling settings.
Native old200000 can reproduce the fade; slider10000..1000000cm plus full numeric
entry1..1e10. Reuse supported CVar setters, no shader/engine patch. Explicit
diagnostic-only control readback must not override production settings. Qualify
production-profile zoom sweep, live round trip and native insertion before checkout.

Sponsor accepts zoom persistence and requests original illumination maps. Serialize
available active secondary resources using captured flags0x20 and original hash/
resource binding, retaining neutral role evidence unchanged. UE-only emission
tables/group bindings explicitly select original secondary RGB as emission;
inactive/missing/unknown optional bindings omit emission while base ship remains.
Reference/no-profile path stays unchanged. Shared geometry and resident source
texture cache remain; the existing image-origin correction applies once.

SourceLit gets a standard-node Emissive Color branch: normalized black/white
levels, reciprocal-Gamma power, native Desaturation node, RGB tint and strength;
enabled and per-group availability gate the contribution. Original black remains
zero. Optional original-diffuse texture modulation is off; it never modifies
BaseColor or uses globally graded diffuse. Identity defaults, enabled/strength1,
white tint/desaturation0/gamma1/levels0..1. Reuse MID mask2 for all live emission
controls. Shader-safe level denominator; no texture generation or reload while
tuning. Bloom remains a whole-image effect, disabled; do not enable GI/Lumen.
Document self-lit emission separately from emission lighting other geometry.
