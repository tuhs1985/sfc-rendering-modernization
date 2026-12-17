# Design: damage projection options

## Status and protected baseline

Implementation approved December11: optional A/D comparison on
codex/damage-texture-followup from master30e40c0. Default/profile remain unchanged.
Saved calibration SHA7e71c7676ccbb7462732b399c6eb7e5d6ff22be1bbd2c167bcbed63271163f3a
unchanged. Existing SFC-derived default, feather endpoints, fade, roughness,
illumination and unrelated controls preserved. No silent save/migration on open.

## Current implementation, verified

src/assets/damage_mapping.py chooses a single projection plane per triangle using
its dominant raw polygon normal, projects original model-space positions, scales
by .1875 or .028125 according to native Y-bound span >7.5 and offsets .5. This is
separate UV1; diffuse UV0 remains original. src/transport/source_damage.py provides
that UV channel; SourceReader geometry identity includes its content, not owner.
BuildBridgeCommandlet.cpp samples all three damage tiers' colour/derived alpha,
original SI and damage-only roughness at UV1 inside an opaque material. Hull
transparency is not used. Severity/repair fades and fragment fixed-heavy selection
are established. Current projection is already independent of material UV islands;
changing diffuse UVs would address the wrong mechanism. Direction changes and
native two-bucket scale are the relevant limitations, not proven defects in UV0.

Fragments capture original whole-break-model bounds, not individual piece bounds.
Neutral per-binding metadata keeps parent/index/owner/family; independent visual
lifetime token is null, but child/session epoch is safe. UE scale is globally
30500cm/15.8977227211source units; never normalize every hull to the FCA size.

## Saved-data findings

Latest two-parent run062508 supplies intact3493positions and break3497positions
(3493unique) shared among all four partition packets. Intact Xspan15.89772 versus
BRK15.84141; analogous extents give intact/BRK ratio~1.0035546. No positions match
at four decimal places before scale. Vertex order does NOT match: same-index fit
fails badly. A bounds-derived uniform scale followed by nearest-position comparison
has max error5.70e-7source units for this FCA. This supports a possible scaled/
reordered correspondence, not universal topology equality, bind transforms or a
license to normalize every fragment. Original captures untouched; JSON audits in
artifacts/ue-foundation/damage-projection-research. No GPU/visual comparison yet.

## Sponsor squishing observation and follow-up audit

Sponsor reports occasional squished marks, previously attributed to diffuse UVs.
This is a visual observation, not a proven cause. On savedFCA6370nonzero stored
polygon normals,1376chosen-axis projection area ratios are below.8. Four valid
triangles have equal dominant X/Y and nearzeroZ: native strict > comparisons fall
through to XY projection, collapsing their UV area despite nonzero3Dtriangle area.
Actual cross products confirm zero or nearzero projected area. Their polygonindices
are6349,6350,6352,6353. This is a verified native-style projection degeneracy, not
proof these four small faces account for all perceived squishing. Controls must
also distinguish texture anisotropy, perspective foreshortening and image content.
The original SFC-derived mode must retain its exact mapping; optionD may use a
nondegenerate tie rule and continuous density as an explicit enhancement. Compare
D againstA so additional shader expense must earn visible improvement.
JSON evidence:projection-distortion.json and tie-faces.json in researchfolder.

## Alternatives

### A — ship-local blended triplanar (parked proposal; recommended prototype)

Compute three planar samples from one persistent ship-local damage frame and
blend by geometric normal direction. Convert local distances to physical units;
expose tile/pattern size independently of severity/coverage. A texture may contain
multiple differently sized scars, so metres per tile is exact; a single literal
metres-per-scar control requires an explicit image-feature definition/calibration. Use built-in material
expressions/functions where their semantics match; default world projection would
swim as ships move. Epic documents LocalAlignedTexture's normal input as
nonfunctional, so do not assume it supplies the required custom blended normals.
Use explicit object/rest coordinates and qualified projection weights where needed.

Benefits: handles arbitrary fallback meshes without new UV unwrapping, live scale/
rotation/offset controls, softer projection direction boundaries. Risks: blended
scar ghosting, opposite-axis orientation/mirroring, sparse high-intensity SI spots,
and extra texture evaluation in surface/ray-hit lighting. Three samples per map
can roughly triple damage texture-fetch work, NOT total frame cost; current graph
has up to9damage map samples (three tiers x colour/SI/roughness), so naïve A can
need27. Measure compiled graph and actual GPU before promising a speed estimate.

Blend alpha-weighted colour, SI and roughness contributions consistently per axis;
do not blend unmasked colours then multiply an averaged mask (black-border bleed).
Keep opaque hull coverage and existing feather generation; no duplicate surface.

### B — dedicated surface UV atlas and cached baked damage

Generate a dedicated non-overlapping damage UV layout once per unique mesh, then
bake the chosen damage field into it. Preserve UV0 and current source data; use
another adapter channel/cache key if required. Reuse engine UV generation tools
rather than add an unwrap implementation. Pinned5.8GeometryScripting MeshUVFunctions.h
contains AutoGeneratePatchBuilderMeshUVs and AutoGenerateXAtlasMeshUVs; its module/
shipping/performance dependencies still need qualification (not assumed free).

Benefits: cheap conventional surface sampling, controlled seam padding and atlas
resolution, suited to future prepared assets/mods. Costs: unwrap/bake startup time,
extra textures/VRAM per mesh or variation, atlas distortion/seams, rebakes for many
live projection changes. At2K RGBA8,9uncompressed maps are144MiB before mipmaps;
this illustrates a full untuned three-tier set, not proposed default allocation.
Per-ship unique bakes would undermine geometry/texture sharing. Share by mesh and
projection settings where possible; owner variation must be designed, not blindly
multiply caches. Parent-to-BRK UV transfer needs correspondence; simply unwrapping
pieces independently breaks continuity. Poor first choice for fastest live fallback,
strong candidate for prepared mods or a bake-after-approval optimization.

### C — sparse attached surface decals

Place a stable set of ship-attached scar projectors or decal meshes, exposing more
marks as severity rises and fading them during repair. Reuse original imagery;
extracting isolated scars or authoring new art is extra scope, not assumed here.
Placement is artistic unless impact positions are actually captured; current
source health data cannot identify hit locations. Need consistent owner isolation,
normal/depth clipping, thin-hull/backside rejection and breakup ownership.

Benefits: direct control of individual marks, natural future localized impacts,
no need to cover the entire hull with a repeated damage atlas. Costs: more draw/
projection work as scar counts grow; overlap/receiver filtering on close ships;
reassign or split projectors across debris without sliding. DBuffer handles colour/
normal/roughness, while Epic documents emissive as a separate pass. Our explicit
colour/depth/owner capture and Lumen hit-lighting/emission therefore need dedicated
proof; do not assume a decal visible in Editor reaches native insertion or GI.
Not a simple replacement for the existing shared opaque material layer.

### D — retain hard-axis projection; improve scale and control only

Keep one plane/sample path per face, add continuous physical pitch and a stable
owner transform/seed while retaining an exact SFC mode. Lowest change/fetch cost;
no UV unwrap or decal actors. It will not blend direction boundaries, so it cannot
promise the seam reduction of A. Useful visual/performance control and possible
sufficient solution if scale/repetition is the actual annoyance.

## Recommendation and phased plan

1. Agree option/objective: recommend A prototype versus unchanged baseline and D
control. B/C remain alternatives, not three implementations to build. First inspect
actual baseline seams and whether original images are tileable enough; no new art.
2. Qualify parent/rest/break coordinates using retained positions, polygons and
source transforms. Use recognisable diagnostic grid/axis marks across materials,
assembled pieces and their separation. FCA point-cloud agreement is encouraging,
not a bind proof. Only capture a narrowly named missing same-frame relationship
if saved data cannot establish it; do not request another broad combat survey.
3. Define per-owner damage frame/seed/physical size. Child inherits small mapping
state after parent retirement, not an entire retained parent asset. For column-
vector transforms at qualified bind time, C_i=inverse(P_bind)*F_i_bind maps piece
coordinates into the parent's damage frame. Preserve that fixed relationship as
F_i(t) moves. If assets differ geometrically, a qualified asset alignment must also
be accounted for; do not force an arbitrary fit. Do not derive C from an arbitrary
later separated pose or continually anchor to a dead parent's live transform.
4. Prototype an opt-in UE material mode with shared coordinate/mask treatment for
colour, SI, roughness. Projection is downstream artistic interpretation; source
geometry/UV/images/health and native heavy selection remain unchanged. Unknown
correspondence stays existing SFC-derived mapping per owner, no global scene stop.
5. Expose mapping choice first, physical tile length/metres, uniform scale, rotation,
offset and blend sharpness. Coverage is separate and bounded; severity remains game-
driven. Stable seed tied to session+owner epoch; shared mesh instances differ without
new mesh builds. Introduce further controls only if useful. Live affine parameters
via material/primitive data, never regeneration/rebuilding every frame. Preserve
all current saved values and defaults; explicit Save only. Preview only by reusing
existing captured-ship tool, not another app. Texture preparation stays launch-time.
6. Verify CPU invariants, saved mesh/material boundary and moving-camera GPU pixels,
source-to-native colour/depth/owner with black registry/UI/shields, then two-parent
breakup. Different-sized/shared ships, repair, transition among different tier images,
child retirement and disabled-mode exact restoration. Do not promise identical scars
between different original severity images. Existing source normals/UV0 stay exact.
7. Compare compiled shader samples, GPU timing at identical camera/profile/resolution,
CPU prep and RAM/VRAM, cold/warm late arrivals and fleet p95/p99. Use standalone
paired A/B alternating order, then one focused sponsor checkout if needed. The prior
69%GPU fleet result is NOT a budget guaranteeing room for3xtexture work. Explicitly
report any cost and choose A, D or bake path based on results, not preference alone.
8. Update source/appearance ICD only for actual interface additions, record fallback/
limits and accepted choice, update Obsidian and get acceptance before changing default.

## Research sources and limits

Epic texturing functions: https://dev.epicgames.com/documentation/unreal-engine/texturing-material-functions-in-unreal-engine?lang=en-US
Epic decals: https://dev.epicgames.com/documentation/en-us/unreal-engine/decal-materials-in-unreal-engine
Epic CustomizedUVs: https://dev.epicgames.com/documentation/en-us/unreal-engine/customized-uvs-in-unreal-engine-materials
Epic UV tools: https://dev.epicgames.com/documentation/unreal-engine/geometry-scripting-reference-in-unreal-engine

Public docs currently display5.9; version5.8URLs were inaccessible. Treat feature
availability as guidance, verify pinned5.8.4 source/compiled assets before use.
Local UE Runtime/GeometryScripting/.../MeshUVFunctions.h confirms generation APIs;
Developer/IUVEditorModularFeature.h is an editor launcher, not a shipping unwrap API.
CustomizedUVs can move linear affine math to vertex evaluation; nonlinear blends
must not simply be interpolated on sparse triangles. Engine functionality does not
by itself qualify our SceneCapture/raytracing/native-return path. No libraries,
engine upgrades, downloads, new assets or settings changes made during this review.

## Approved implementation detail

Mapping mode is launch-time (separate cooked SourceLit variants); tile metres,
rotation, offset, blend sharpness and stable owner variation are live MID values.
Default SourceLit retains its old graph and two UV channels. Optional variants
retain unmodified raw positions and geometric face normals in four extra adapter
UV channels; source UV0/UV1 and lighting normals remain unchanged. This avoids
world-position swimming and derivative normals in ray-hit shaders.

A geometry-only rest correspondence can define the artistic damage frame without
a captured world bind: source mesh vertices are not recentered during UE build.
For qualified matching FCA geometry, use rest C to map BRK local vertices to
intact rest vertices, then move each rigid mesh with its ordinary source pose.
This is not a claim about exact world-space continuity at the instant of birth.
Unmatched pieces retain SFC-derived mapping. Qualification runs once in existing
definition preparation, never in native/render callbacks; cache by geometry pair.
Binding-local metadata carries session/owner/parent/root seed and fixed rest C;
shared assets remain owner-independent, including after parent retirement.

The optional default physical tile is 100 metres (artistic prototype, not a new
SFC interpretation). D corrects dominant-axis ties; A alpha-premultiplies all
axis contributions consistently before existing tier/fade/material treatment.

Final saved-data review found four valid tiny faces rejected by UE's default
normal epsilon and nine hard-axis BRK/parent plane differences caused by capture
rounding at equal dominant components. Normalize nonzero source cross products
after maximum-component rescaling; no size-dependent epsilon or lighting-normal
change. D treats relative dominant components within1e-5 as ties, X/Y/Z priority.
This is an explicit optional interpretation; baseline native strict ties remain
unchanged. A remains continuous near equal weights; D still has hard plane
boundaries and cannot promise universal seam-free art.

## December 11 approved revision — Volumetric

A was visually rejected. With the saved FCA and test settings, adjacent top
faces at the bevel change heavy coverage by up to 87 percentage points.
The top/rim material transition itself changes by under one point. The old
graph masks roughness correctly but partial coverage can show highlights.
Exact live screenshot parameters were not retained.

Reuse the qualified rest transform, metric tile, rotation, offset and root seed.
Evaluate a continuous multiscale scalar field per pixel without using normals,
hull UVs, world position or section identity. Nested thresholds grow one field.
Keep feather controls on its edge. Use original colour, SI and roughness as
interior detail over dark scorch, with continuous position-only sampling.
Coverage gates every channel once. No volume allocation, new capture, hit
inference or profile migration. Keep legacy fallback for unmatched pieces.

## Actual artwork wrapping — sponsor follow-up
The screenshot at 17:53 shows invented dark coverage and planar streaks. The
current volume gates detail without using its artwork alpha and combines tangent
projections without orientation attenuation. This is not accepted.
Prototype surface-local unfolded stamps from connected geometry. Preserve
original colour, feathered alpha, SI and roughness associations. Extract the same
scar region across tiers where the saved artwork proves correspondence.
Measure edge continuity, distortion, cycles, disconnected/nonmanifold surfaces,
fragment correspondence and preparation cost before renderer integration.
Place/scale using physical units; distinguish tile area/density from scar size.
No live-profile edits, full atlas assumption, whole-ship normalization or
invented filler. Surface correspondence requires a separate adapter parameterization
and cannot be inferred from same-position vertices at ambiguous shell junctions.

Sponsor selected launch-time layout on December11. Shading remains live.
Surface stamps is a separate optional mode. Prepared per-geometry UV and
scar region attributes reuse existing mesh/material submission. Root-relative
layout is canonical for shared geometry. Qualified fragments copy oriented
parent triangles. Source UV0, UV1 and original art remain unchanged.
Tile, rotations, offsets and variation are launch-locked in this mode.

## Adaptive placement — December 11
Sponsor approved Astra implementation on FCA and other model shapes offline,
with existing saved settings preserved. Retry smaller complete artwork
footprints when nominal footprints fold or stretch. Do not truncate visible
artwork at chart boundaries or reintroduce filler. Nominal tile density stays
a user input; actual fit scales and rejected candidates must be reported.
Source severity and shading stay unchanged. Verify actual painted coverage
per hull section; counts alone cannot establish nacelle/pylon coverage.

## Adaptive artistic review
Sponsor saw inconsistent density and odd scale in the latest checkout. Counts
and sampled seam continuity did not establish appearance. Exact-layout CPU views
show extreme size variance and underside-heavy coverage; five large marks carry
71percent of paint. Alpha-area/spacing/region-aware placement and alternatives
before shrinking are the next proposed comparison. Existing saved tuning stays
unchanged. See the linked visual review; no runtime fix or acceptance implied.

## Painted-area and spacing correction — approved December 11
Sponsor approved Astra implementation and offline comparison with settings intact.
Use actual painted-area contribution or a documented original-art proxy,
underserved surface neighborhoods and spacing; try alternate seeds/motifs before
shrinking. Keep nominal100m/Y30 and approximately current heavy painted area
for an initial controlled comparison. A higher count alone is not improvement.
Measure distribution, effective size range, edge continuity, deformation and
preparation cost across saved shapes. No black filler, image edits or tuning
migration. Qualified intact/fragment/shared-geometry behavior remains unchanged.

## Base-first damage delivery — sponsor approved December 11
Surface layout preparation must not gate base-model publication. Start fitting
asynchronously, publish base geometry/images independently, then send a qualified
immutable metadata sidecar through the existing catalogue generation. A late GPU
corner-map texture changes material coordinates without geometry/BLAS rebuilding.
Preserve source payload/ACK, owner/revision/session/content, current settings,
all other projection modes, and native fallback. Reject stale/retired/ambiguous
optional updates without disrupting a live base mesh. Deduplicate identical
parent revisions and retry when previously missing dependencies change.

## Approved startup CPU/scheduling refinement — December 11
Sponsor approved the read-only6.3review's recommendation: reuse existing verified
native FNV32/FNV64 functions in the normal UE service, then prioritize its actual
source anchor and retain pending definitions across repeated frames. Keep exact
checks, original packet/texture identity, negotiated budgets, source lifetimes,
settings, the single definition writer and four input preparation slots. Do not
change refresh caps, appearance, D3D/UE shaders or surface-layout generation.
The small native FNV32 helper currently accepts up to2MiB: larger negotiated
normal packets must retain an appropriate exact-checksum path, never gain a new
rejection from selecting the accelerator. Verify/preload the helper in passive
startup; an invalid dependency receipt must fail closed. Optional repeated-frame
skip must not hide retirement, pending work, source stop or new valid sequences.
Compare matching prewarmed fixtures (anchor first/last, shared/distinct data) and
record first-source/anchor catalogue, UE admission and native commit separately.

## Approved loading-path follow-up — December 11
The sponsor approved the Astra High review recommendations with Astra Medium
implementation and unchanged profiles. Correct diagnostic FCA damage bounds
using the established saved-data fixture, and assert actual mapped owners rather
than treating base admission as complete damage delivery. Retain old comparison
results with their scope limitation. Delayed streaming fixtures must actually
withhold the late member, with no change to game timing or source payloads.

Prioritize UE base bindings within the existing four preparation slots. Keep
single-flight first-content loads and at most one optional surface worker;
optional work requires its exact retained owner/revision binding. Reuse textures
only against immutable admitted descriptor identities, then revalidate the live
resource on the game thread. A stale reuse hint receives a bounded full-read
retry; workers never access UObjects and no second pixel cache is introduced.

Retain validated preparation observations when a source frame precedes asset
admission. They may start geometry/material preparation after decoding without
another source frame, but may not become a new render pose or authorize insertion.
Revalidate session, owner lifetime and source binding. Instrument focused existing
diagnostic boundaries, preserve normal recording OFF and resource ownership.

## Surface coverage correction after sponsor rejection — December 11
The sponsor clarified density as visibly damaged hull area, not mark count.
Launch-only damage_surface_density=1.5 targets baseline alpha-weighted area×1.5;
damage_surface_scar_scale=1.25 grows existing complete scars25% linearly first.
Do not multiply the coverage target by size² a second time. Add adequately sized
complete scars only when the target remains unmet; report achieved area and
paired-size distribution separately. Defaults1/1 retain exact previous output.

Reserve conservative convex support from all nine original primary masks with
wrapped bilinear filtering and shader sample-coordinate partitions, not empty
circles. Immutable identity includes original hashes and feather thresholds.
Derive support lazily on the existing optional worker after base admission;
invalid artwork fails only optional mapping. Keep fold/stretch, retained-neighbor,
connected-patch and single-face guards. No shader/source UV or wire change.
Actual saved Y30 independent CPU estimates FCA+53%, HCA+51%, all36scars25%larger;
actual delayed/immediate Shipping and native regressions pass. Visual acceptance
remains11.3. See docs/runs/2026-12-11-codex-damage-density-correction.md.

## Approved packing experiment — December12
Sponsor approves Astra Medium alternate positions and rotations before shrinking,
settings unchanged and offline proof before gameplay. Prototype bounded joint
repacking using existing chart/source-alpha constraints and physical-size intents;
allow placement centers/orientations to change, not saved numeric controls.
Keep legacy default1/1 and baseline-relative density meanings. Test current1.5
and higher2/3targets as diagnostic copies, not profile writes; current1.5 may still
have no additional area because existing grown scars already satisfy its target.
Compare coverage/distribution, effective physical sizes, all-nine seams, retained
fragment mapping and deterministic optional-worker cost. Integrate only a verified
improvement; no speculative format/shader redesign, cap removal or first-model
blocking. Original source UV/artwork remains unchanged.

## Parked future: damage cards and stamp libraries

Recorded December 12 at sponsor request. This is a future implementation design,
not authorization to implement, a current acceptance requirement, or a reason to
delay the existing packing checkout. No runtime, saved tuning or artwork changes.

### Intended result and compatibility
Accept an optional artist-authored damage pack, such as one 1024×1024 card for
each existing light/medium/heavy damage level, containing varied pockmarks,
burns, tears and breaches. A card can contain different patch dimensions and
aspect ratios. Do not hard-code 1024, square cards or three patches. Source SFC
damage level/family, repair, fades and fixed-heavy destruction behavior remain
authoritative. Extra visual categories are not new SFC damage levels or evidence
of a particular weapon hit. Weapon-specific selection/hit placement is separate
work requiring a verified source relationship.

No selected pack means the exact existing original textures and interpretation,
including current source-driven family mapping and black-key feathering. Keep
all saved profile fields/values and current default unchanged; packs are opt-in.
Use a legacy adapter for the current nine BMP pairs, fixed diagonal three-patch
layout and associated masks/materials. Prove byte/UV/pixel parity before replacing
any legacy internals; retaining the existing path is acceptable for the first
implementation. Never resample or overwrite original game assets for this feature.

### Proposed authoring contract
Use a versioned pack description, initially JSON, with paths relative to the pack:

| Item | Purpose |
| --- | --- |
| Pack/version and stable stamp IDs | Explicit identity independent of list order or filename sorting. |
| Cards and dimensions | Primary artwork per tier; optional matching illumination/roughness maps. |
| Stamp rectangle, optional local support mask and anchor | Identify exactly one complete scar, including disconnected islands. |
| Nominal physical width/height and permitted size range | Physical metres independent of card resolution; preserve aspect ratio. |
| Eligible SFC families/levels and optional visual tags | Select appropriate art without inventing weapon/hit provenance. |
| Rotation choices/range and selection weight | Control variation and packing with deterministic choices. |
| Explicit alpha interpretation | Authored alpha or selected black-key policy; never silently guess. |
| Severity variant association | Link related patches across tiers without reseeding the whole layout. |

Metadata is authoritative for patch grouping. Optional connected-component tooling
may suggest rectangles, but detached sparks/details can belong to one scar and
touching artwork can contain several. Runtime must not guess those relationships.
An authoring helper/preview can follow later; it is not required for initial support.

Channels use the same local stamp coordinates, anchor, orientation and coverage.
Illumination/roughness are optional with explicit defaults using existing accepted
controls or generators. Standardize or explicitly describe companion alignment;
reject ambiguous dimensions rather than misregister light or shine. Keep colour
and illumination colour handling separate from linear masks/roughness. No generated
channel should leak into black/transparent areas outside a stamp. Existing damage
illumination, roughness, fade and feather settings stay intact.

### Preparation and packing
1. Discover the selected pack at launcher startup and prepare its source images,
   hashes, alpha support and reusable descriptors in the existing optional worker.
   Cache reusable card work independently of hull geometry. Never wait for it to
   publish an intact ship's usable base model or materials.
2. Compute support per stamp and its eligible severity variants, including filter
   margins. Avoid one global footprint that reserves unrelated artwork from all
   families. Keep the legacy union policy untouched on the compatibility path.
3. Once exact hull geometry is available, distribute complete stamps using their
   physical sizes and actual painted contribution. Try alternate positions,
   rotations and compatible patch shapes before shrinking. Mix large scars and
   deliberately smaller pockmarks according to pack metadata, rather than forcing
   every stamp into a single median area. Report actual coverage and sizes.
4. Preserve explicit density/size semantics. Define the custom pack's base coverage
   when selecting it; do not silently reinterpret saved legacy multipliers or
   let a higher-resolution image make scars larger in metres. No promise that a
   requested density fits every model; report qualified shortfall and cost.
5. Keep deterministic stamp identity/placement from retained geometry, pack content
   and launch settings. Camera changes, file enumeration, reused owners and
   severity changes must not trigger arbitrary reseeding. Tier-specific art can
   differ as existing art does; stable variant IDs/anchors make deliberate
   progression possible. Preserve accepted fading/repair behavior.

The present one-chart-per-triangle representation still limits packing. More
stamp variety can help narrow surfaces, but cards do not themselves fix this
limit or guarantee overlapping scars. Layered/baked accumulation is a distinct
future decision, justified only by measured need.

### UE adapter and lifecycle work when reopened
Generalize the current three-region/256-pixel assumptions in damage_surface.py,
damage_footprint.py and DamageProjectionMaterial.h into library descriptors and
stamp-local coordinates. Plan a versioned optional mapping sidecar carrying the
pack content identity and stamp references, with an explicit legacy discriminator.
Do not silently change the meaning of existing region values or reuse an old
cache key. Qualify shader/material binding and required cooking together. No
neutral capture/DLL/D3D9 wire extension is assumed necessary for this artistic
library; reassess only if a concrete missing relationship is found.

Derive sampling from actual dimensions and clamp/filter within each patch with
qualified gutters or equivalent isolation. Prevent neighbouring stamps from
bleeding across rectangle edges or mip levels. Do not inherit the legacy whole-
atlas Wrap policy blindly for a new card. Mask, colour, SI and roughness must
agree at hull seams and on qualified fragments.

Key prepared sources by content hash, manifest/schema, image dimensions, alpha
policy and material-generation settings; key hull maps by geometry identity,
library identity and launch layout settings. Keep frame/session/owner validation
and the current exact native-output matching unchanged. Qualified break pieces
inherit parent stamp IDs/coordinates rather than generating a new independent
pattern. Unsupported correspondence retains the existing documented fallback;
this feature must not hide the known first-fragment mapping handover.

Validate bounded manifest/image sizes, duplicate IDs, rectangles, companion
associations and resource memory from actual dimensions. Avoid arbitrary stamp
count caps. Pack failure must leave original damage support available without
stopping the scene; bad optional entries should be diagnosed and omitted only
where a coherent remaining pack is possible. Never suppress unmatched originals.
Release optional pack resources with the existing session lifecycle. Keep original
art/captured assets out of Git; redistribution of any future custom art needs its
own provenance and license.

### Staged future implementation and acceptance
1. Reopen this parked design as a separately scoped change; establish an example
   card/manifest with sponsor artwork and define alpha/physical-size conventions.
2. Build the library reader and legacy adapter; prove existing nine textures,
   profile values and pixel/mapping behavior unchanged with no pack selected.
3. Prepare/cache generic stamp masks and descriptors at launch; test a 1024 card,
   non-square cards, many varied patches, missing companions and malformed entries.
4. Extend the optional packer for explicit size/shape choices; compare several
   hull shapes offline using actual alpha area, patch sizes, rotation, coverage
   distribution, seam continuity, memory and preparation time. Retain base-first
   delivery and existing fallback protections.
5. Qualify the UE material/map binding with a diagnostic contact sheet showing
   distinct stamp IDs and channels, then actual original and custom artwork.
   Test filtering/gutters, orientation, non-square layouts, severity/repair,
   sharing, fragments, parent retirement, cancellation and immediate/delayed maps.
6. Measure startup/card preparation separately from first hull readiness, optional
   mapping and frame/GPU cost. Prepare a bounded copied-game comparison only after
   offline/Shipping/native checks pass. No settings migration or default adoption
   until the sponsor accepts it.

First restart action: inspect the sponsor's sample cards and draft the minimal
manifest and exact legacy compatibility fixture. Leave active tasks 11.3/12.5
and the current density-2 checkout as they are. This design is parked in Obsidian
under **Custom damage cards and stamp library**.

## Offline FCA union-skin proof

Planned December 12 at sponsor request. Sponsor subsequently authorized starting
the offline proof with Astra up toHigh as required; no gameplay or normal-path
adoption is included. Sponsor observes that modelers normally intersect parts rather
than booleaning them together. Treat that as the working authoring pattern, then
verify actual FCA intersections from saved data. Real gaps must remain empty.
Keep all current settings, source artwork, visible geometry and baseline fallback.

### Question the proof must answer
Can a temporary exterior painting surface make one complete original damage scar
continue across intersecting/disconnected FCA parts, then reproduce that scar on
the unchanged visible mesh without bridging real openings or stalling base load?
Two separate gates are required: a valid painting skin, and accurate transfer
back to the original mesh. A successful union alone does not establish the latter.

### Existing technology and scope
Prefer a triangle-based self-union of a diagnostic copy of the assembled rest
mesh, resolving actual intersections and discarding buried interior faces. This
matches intersecting-part authoring more closely than a convex hull or loose
shrinkwrap. Use Epic's existing GeometryCore FMeshSelfUnion / Geometry Script
ApplyMeshSelfUnion; do not invent a new general mesh-boolean library.

References checked against pinned UE5.8.4 source:
- Engine/Source/Runtime/GeometryCore/Public/Operations/MeshSelfUnion.h provides
  FMeshSelfUnion, shared-edge welding, numeric tolerances, cancellation and a
  CreatedBoundaryEdges result. Its Validate currently returns Ok without proving
  inputs, so independent topology checks remain necessary.
- Engine/Plugins/Runtime/GeometryScripting/Source/GeometryScriptingCore/Public/
  GeometryScript/MeshBooleanFunctions.h exposes the wrapper. Its self-union
  options default to hole filling, flap trimming and simplification: explicitly
  disable those for the first proof. Do not let defaults close legitimate gaps,
  delete thin hull details or change the comparison geometry.
- [Epic FMeshSelfUnion reference](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/GeometryCore/FMeshSelfUnion)
- [Epic Apply Mesh Self Union reference](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/GeometryScript/Booleans/ApplyMeshSelfUnion)
Web API routes were not fully retrievable during this session; installed pinned
headers, not newer upstream defaults, govern the proposed options. No engine
upgrade, live plugin activation or package dependency is authorized by this plan.

### Stage 1 — Freeze and characterize the saved FCA
Use the existing neutral FCA packet and source images, not a new game capture.
Record input hashes, metric conversion, connected components, open/non-manifold
edges, winding and triangle intersections. Keep material/UV splits separate from
geometric connectivity. Locate a verified saucer/bridge-base intersection and a
second overlap such as a pylon join if the packet supports it; do not label a
nearby but nonintersecting pair as joined merely from appearance.

Keep the sponsor's current saved profile values byte-identical. Copy settings
read-only into diagnostic evidence when needed; do not alter density, size,
rotation, feather, roughness, emission or lights. First isolate one deliberately
positioned diagnostic scar across a verified join; whole-hull random packing is
not the initial success criterion.

### Stage 2 — Construct a conservative painting skin
1. Copy the rest geometry into a development-only dynamic mesh with source
   triangle/part provenance. Run the existing self-union with newly cut
   intersection edges welded, optional hole filling/flap trimming/simplification
   disabled, and recorded numeric tolerances tied to input precision/scale.
2. Validate the new exterior adjacency at the intended intersection. Measure
   created boundaries, missing surfaces, thin-feature retention and deviation
   from the original assembled exterior. Do not treat an empty or merely
   successful-return result as usable. Report coplanar/open/inverted cases.
3. Preserve actual separation exactly within numerical tolerance. Do not apply
   morphology, arbitrary distance stitching, convex wrapping or automatic hole
   repair. A genuinely disconnected nearby part remains separate for this proof;
   near-contact joining is not silently inferred from the sponsor's general rule.
4. Validate real FCA open-space corridors with fixed ray/segment probes and
   silhouettes from above, side, below and an oblique view. Include synthetic
   intersecting solids, separated thin surfaces, a narrow gap, an open mesh and a
   through-hole as controls. Component counts alone cannot prove gaps survive.

If the FCA cannot produce a usable surface without destructive repair, stop at
that specific input/topology relationship. A voxel/winding-field wrap is a
separate measured alternative, not an automatic fallback: its resolution can
bridge gaps or erase details. Do not tune gap-closing tolerances to force success.

### Stage 3 — Stamp on the joined exterior
Use the existing surface-chart approach on the proxy, retaining physical scale,
original alpha support, fold/stretch and continuity rules. First use a labelled
checker/gradient to reveal orientation and continuity across the new adjacency,
then the actual original damage/SI/roughness channels. Do not manufacture black
filler or change the hull's opacity. Measure samples on both sides of the union
seam, visible mark dimensions, distortion and gaps. Keep proxy-only and original-
mesh results separate. One successful joint is not universal model support.

### Stage 4 — Transfer to unchanged real triangles
Retain or reconstruct verified correspondence from proxy triangles back to
source triangle IDs and barycentric coordinates. For original visible surface
samples, resolve the appropriate exterior patch by provenance and constrained
projection; an unconstrained global nearest-point query can jump across a real
gap or onto the wrong side of a thin hull. Diagnose ambiguous or missing matches.

A union can introduce an intersection edge inside an original triangle. The
current three-corner UV/one-region representation may not express that piecewise
mapping. Explicitly compare corner interpolation with dense surface samples.
If it fails, evaluate a development-only per-triangle/per-texel lookup or dedicated
damage bake rather than pretending three corners suffice. That would be a
separate versioned adapter/shader change before any future live integration.
Do not tessellate or replace the visible model to make this proof pass.

Return colour/alpha, illumination and roughness through the same qualified
correspondence. Test seams after transfer, not just on the proxy. Keep buried
interior samples distinct from exposed ones; do not make them visible or paint
across empty space. Source diffuse UVs and geometry stay exactly unchanged.

### Stage 5 — Prove preparation remains optional
Build/cache the geometry skin and correspondence only after source geometry is
available, on isolated optional work. Preprocess known artwork independently at
launch. Cache immutable results by geometry content/revision, algorithm/version,
tolerance/quality parameters and applicable source/library settings. Never key
geometry correspondence to camera/owner pointers. No preparation wait, file IO or
allocation is added to native rendering callbacks or base-asset publication.

Extend the existing actual publication-boundary fixture: block skin/correspondence
work while confirming base geometry/textures and current tracking still advance;
then release it and accept only the matching immutable optional update. Include
failure, cancellation, owner retirement, session/revision changes and shutdown.
The present accepted mapping remains usable while optional skin work is pending
or fails. Do not claim performance safety merely because a thread exists: measure
CPU contention, peak RAM, cache reuse and separate base versus skin-ready times.

Record cold and cached skin generation, correspondence, stamping/bake and total
optional time separately; no invented target or performance pass from a single
number. This proof does not authorize GPU/process startup architecture changes.

### Stage 6 — Offline acceptance and decision
Deliver before/after views of the unchanged FCA showing:
- Continuous diagnostic and actual damage across the verified saucer/bridge join.
- Real openings, thin parts and exterior silhouette preserved.
- Aligned colour/alpha, illumination and roughness without black filler or shine
  outside the damage; no dependence on source UV seams/material boundaries.
- Measured proxy-to-original errors and a clear verdict on current sidecar
  sufficiency versus a specifically required richer mapping.
- Timings/memory, cancellation and blocked-preparation base-first evidence.

Use a compact metrics report, mapping/provenance evidence and a small set of
representative images; retain original packet/artwork/settings hashes. No broad
capture campaign, new game copy, tuned appearance or live run is required to
make this offline decision. Do not advance to gameplay until this evidence passes.

Qualified break pieces should inherit the intact ship's correspondence/painting,
not wrap or restamp each fragment independently. Use the retained four FCA pieces
as an offline feasibility check, including newly exposed interior faces and
parent retirement. If correspondence is missing, report the exact blocker and
keep the existing fragment fallback. Resolving the already observed first-piece
mapping handover is not assumed to follow automatically from an intact skin.

**First executable step when implementation is authorized:** inspect and annotate
the existing FCA intersections/openings, then create an isolated development-only
self-union fixture with a crossing diagnostic scar. Do not change the normal
launcher or saved profile to begin this proof.

### Sponsor alternative: negative-mold extraction
During implementation the sponsor suggested subtracting the assembled ship from
an enclosing box, then using the resulting surface. Record this as an alternative
construction of the painting proxy: extract the cavity boundary and discard the
box's exterior, with cavity orientation mapped back appropriately. It still
requires correct classification of the intersecting/open tool geometry and does
not by itself solve input topology or proxy-to-original transfer. Preserve real
openings and distinguish unwanted box boundaries from ship surfaces. Continue the
already-started direct self-union first; do not silently expand this into another
full implementation campaign.

### Offline proof disposition — December12
The local saucer/bridge-base union and source-face constrained piecewise painting
reference succeed without altering visible geometry; wholeFCAdoes not. Open
sheets leave577unclean edges in the whole union. Current corner storage yields
small but nonzero UV/alpha seam errors. Retain these as explicit gates, not a
successful whole-skin implementation. See the [proof record](../../../docs/runs/2026-12-12-codex-fca-wrap-proof.md).
No live path, new renderer requirement or saved setting was changed. Choosing
conservative local support versus another whole-exterior method, and accepting
approximation versus a richer transfer format, require a scoped next increment.


## Established wrapping comparison — December 12

Sponsor authorized beginning a planned, bounded comparison after pointing out
that slicers already handle overlapping model parts. This refines the existing
offline proxy proof; it does not authorize live adoption, profile migration,
visible mesh replacement, or shipping a new geometry dependency.

### Goal and candidates

Find the simplest existing operation that gives original damage artwork a
continuous painting surface across intersecting ship parts while preserving real
gaps, thin visible details and original rendering geometry. Judge the result on
the unchanged original triangles, not just on a watertight proxy.

1. **Installed UE voxel solidification:** use pinned GeometryCore
   `TImplicitSolidify` in the isolated WrapProof project. Inspect the actual
   `FVoxelSolidifyMeshesOp` caller for its assumptions. Do not enable shell
   thickening, closing, smoothing, decimation or tune winding thresholds merely
   to hide failures. This is a low-dependency control, not a presumed solution:
   it uses fast winding numbers and may repeat the whole-union classification
   failure. Prove orientation with the existing closed-cube control first.
2. **CGAL Alpha Wrapping:** principal alternative for imperfect triangle soups;
   an enclosing surface with explicit alpha/offset parameters. Source/dependency
   and license qualification comes before a separate development-only reference
   executable. The package is GPL/commercial licensed; do not link, copy or bundle
   it into the MIT application/UE plugin during this experiment. A development
   reference does not decide redistribution or future product licensing.
3. **Qualified local exact union:** retain the existing successful saucer/bridge
   proof as the accuracy/cost control, not an automatic whole-ship fallback.

UE `FWrapMesh` is topology-preserving deformation onto a target, not an exterior
union or automatic hole-aware shrink-wrap. Do not select it by its name alone.
Slicer overlap handling establishes precedent, but a successful set of printable
layers does not establish continuous 3D paint correspondence.

### Ordered execution and decision gates

**Gate A — dependency/source audit.** Record exact local engine source hashes,
upstream algorithm documentation, license, build dependencies and portable
runtime implications. Existing proof, original model packets and all settings
remain unchanged. Audit the saved fixture resolution before allocating fields.
No new game copy, capture, Shipping build or dependency installation for this gate.

**Gate B — bounded geometry controls.** Extend the development-only fixture with
an explicitly selected solidify operation in a separate source file rather than
changing the meaning of self-union output. Reuse overlap, separate-gap, through-
hole and open-sheet inputs and compare original triangles and silhouettes.
Add a practical gap ladder alongside the existing tiny-gap stress case; do not
replace or weaken that stress case. Report which openings disappear at each
resolution. Begin with 128 and 256 cells along the longest axis; permit one 512
case only if earlier results demonstrate a useful fidelity/cost trend. Negative
results terminate that candidate; do not launch an unbounded resolution sweep.
For alpha wrapping, derive alpha/offset from measured feature/gap sizes, recording
actual values in native units and metres; test a bounded three-pair sweep, not
adaptive retries until a picture looks acceptable.

**Gate C — saved FCA.** Only a candidate that passes the relevant controls runs
against the full FCA. Use the raw triangle soup where supported; use the existing
representation-only fan split only when required by a manifold input container,
with exact source correspondence retained. Compare all components, saucer rim,
bridge joins, thin pylons and nacelle gaps against the source at fixed views and
ray probes. Report unsupported tiny details explicitly. Never remove source
triangles, fill real gaps or change visible mesh to obtain a pass. A coarse proxy
is acceptable only if actual transfer remains correct at those original surfaces.

**Gate D — paint transfer.** Reuse the labelled diagnostic and actual damage,
illumination and roughness maps across a qualified join. Approximate wrappers
lack exact boolean face provenance: explicitly implement and qualify constrained
projection with normal/side/component checks and rejection of ambiguous matches.
Do not feed nearest face IDs into the existing exact-provenance validator or
silently use unconstrained nearest points. Compare dense original-triangle samples
and silhouettes with the earlier piecewise reference; quantify UV/channel errors,
paint beyond support, physical scar size and cross-gap leakage. Current corner
storage and multiple regions remain a separate unresolved representation gate.

**Gate E — resource/lifecycle decision before runtime work.** Report per-stage
cold/cached time, peak working set/private bytes, retained proxy/correspondence
bytes and disk output. Measure idle process baseline separately; do not call a
subtracted peak an exact allocator attribution. One worker, one model at a time;
no GPU needed for geometry controls. For the experimental runner, stop an owned
case after 60 seconds or if private bytes exceed its idle baseline by 1 GiB;
record timeout/resource failure rather than raising limits automatically. Retain
at most 512 MiB of new fixture output, with any isolated rebuild scratch limited
to 3 GiB and removed only after exit/path validation. These are experiment bounds,
not shipped ship/model/texture/cache caps. No full engine build/cook.

Only if geometry and transfer pass, prototype one immutable cache per unique
geometry/revision plus algorithm/quality/version and mapping inputs. Share it
across owners, not per camera/frame. Release solver scratch. Extend actual base-
publication tests with blocked, failed, cancelled and obsolete optional work;
base geometry/textures and tracking must advance independently. Measure CPU
contention before claiming that a background worker protects startup. Fragment
inheritance and the existing destruction mapping handover remain separate gates.

### File ownership and verification

- Existing `tools/ue_wrapper/wrap_proof/` owns isolated UE fixture orchestration;
  a prospective `WrapSolidify.cpp/.h` owns the new operation only.
- `tools/ue_wrapper/qualify_wrap_skin.py` and its focused tests own topology,
  gap, silhouette and identity checks; retain old union cases unchanged.
- `tools/ue_wrapper/wrap_mapping.py` owns exact union provenance; approximate
  wrappers need a separately qualified correspondence mode, never relaxed checks.
- A prospective `benchmark_wrap_candidates.py` owns serial process lifetime,
  measurement, absolute deadlines, output bounds and cancellation. Test it with
  small deterministic stand-in processes before using UE/CGAL.
- Keep reports under existing ignored wrap-proof evidence, with versioned inputs,
  hashes and compact images. Do not add wrappers to release manifests or runtime
  imports during the proof. No user settings, source geometry/UVs or art changes.

First implementation step after Gate A: add the isolated solidify control and
bounded runner, verify cancellation/measurement, run controls, then decide whether
whole FCA is warranted. If winding classification or gap fidelity fails, retain
the failure and advance to the separately qualified alpha-wrap reference. Present
cost/accuracy evidence before proposing GPU material or normal-play integration.

Sources: [Cura overlap handling](https://support.ultimaker.com/articles/Knowledge/1667418045074),
[CGAL algorithm](https://doc.cgal.org/latest/Alpha_wrap_3/index.html),
[CGAL package/license](https://doc.cgal.org/6.2/Alpha_wrap_3/group__PkgAlphaWrap3Ref.html).
The pinned local UE source audit is recorded in
[the comparison checkpoint](../../../docs/runs/2026-12-12-codex-wrap-candidate-plan.md).


### Executed candidate disposition
UE128 controls reproduce the open-sheet inside/outside problem. The isolated
official CGAL6.0.1reference preserves the opening and, at finer settings, practical
gaps. Finer open-sheet output reaches610744triangles/25.42s/611MiB; the single
full raw FCA resource-characterization run at.02alpha/.0002offset native units
hits60swithout producing output,733MiBprivate peak. This is diagnostic, not
whole-model acceptance; the tiny-gap stress case remains unresolved. Stop the
global sweep. Original-triangle transfer/cache/lifecycle tasks remain blocked.
A bounded local-junction strategy or preconverted data is a proposed subsequent
choice requiring evidence, not automatic fallback. Settings/runtime unchanged.
[Measured results](../../../docs/runs/2026-12-12-codex-wrap-candidate-plan.md#executed-comparison--same-day-continuation).


### Research alternatives, not selected behavior
Sponsor requests an evidence-based option review including the existing method.
[Research](../../../docs/runs/2026-12-12-codex-damage-continuity-research.md)
compares shared per-scar affine projection, local joined/ExpMap charts, native UE
decals, coordinate bakes, coarser/local proxy and authored preconversion. Current
charts remain baseline; the affine case may fit existing corner storage while
curved/partial/multiple fields may not. No implementation, relaxed gap semantics,
new dependency or candidate adoption is authorized by the report. Proposed next
experiment fixes art, placement, scale and settings to isolate mapping differences.
Existing task completion remains unchanged; unresolved global/transfer/lifecycle
requirements are not silently waived.

## Phase 15 — Local damage continuity

[Research](../../../docs/runs/2026-12-12-codex-damage-continuity-research.md)
and the measured full-wrap timeout motivate a separate local experiment.
Tasks 13–14 retain their original evidence and incomplete gates. A local result
cannot qualify a global proxy. No global proxy is needed to test this approach.

1. Freeze the FCA content identity, saved profile hash, source artwork, tier,
   tile, orientation, physical extent and seed. Record a diagnostic placement
   crossing the verified saucer/bridge joint. Reuse exactly that placement for
   the three methods. Report forced placements separately from natural packing.
2. Measure the existing unfolded chart on welded edges. For the shared planar
   case, transform points on both receiving surfaces into the same ship-local
   tangent frame. Clip by stamp bounds and verified exterior connectivity.
   Distance alone never establishes connectivity. Record grazing stretch and
   reject hidden or opposite surfaces rather than painting through the hull.
3. For the curved case, split a temporary local patch at the intersection,
   join only verified exterior edges and unfold across the bend. Map results
   back to the original triangle corners. Compare interpolated output on both
   sides with the higher resolution reference. Mark split faces, conflicting
   stamps and partial coverage that cannot fit the current storage explicitly.
4. Check the bridge, flat control, saucer rim, nacelle/pylon join, thin back
   and real gap. Compare matched boundary samples in source texels and the
   missing or excess painted area on each receiver. Include unassigned cells.
   Report physical scar dimensions, distortion, coverage by region and leakage.
   Use the same feathered mask for colour, illumination and roughness.
5. Count paint inside an opaque overlap separately. It is acceptable if the
   exposed scar continues and the buried portion remains concealed. Reject
   paint across real gaps, visible back-side leakage, altered hulls,
   mismatched channels and stale bindings. Compare cold and cached CPU cost,
   peak and retained memory and stored bytes. Run serially under the existing
   bounded offline harness. Stop a failed case and retain its reason. Compare
   promising cases on other captured hull shapes with the same tuning.
6. Prefer the simplest verified improvement over existing charts. Use a local
   fallback for ambiguous joins. Retain current charts everywhere if neither
   improves continuity without unacceptable distortion or cost. Record the
   comparison before changing runtime code.
7. For a selected candidate only, qualify actual UE 5.8 interpolation, filtering,
   damage progression, repair, overlapping owners and fragment handover. Use
   the existing asynchronous preparation path. Test blocked fitting, cancellation,
   retirement, reuse and late completion with a matching asset/session. Compare
   base publication and first insertion with fitting disabled. Live checkout
   follows those checks. No profile migration or default change during the proof.

Prepare curved layouts offline for measured intersections. Reuse original corner storage and the existing deferred worker. Bind cached layouts to exact geometry, configuration and artwork. Use ordinary charts on a miss, mismatch or malformed cache. No editor work, cache read or fitting on the initial ship path.

## Offline curved layouts

Keep generated layouts, temporary files and the active selection under the wrapper data directory. Publish only complete validated sets. Read only the selected set in deferred gameplay. No game-root output, launch-time generation, implicit legacy discovery or profile migration. The development script uses qualified saved inputs. A future drop-in build must carry or supply equivalent inputs before claiming end-user generation support.

Expose the explicit preparation and disable actions in the appearance launcher under Damage projection. Keep one script implementation and run it outside the UI thread. Save & Launch remains independent.
