# Spec Delta

## ADDED Requirements

### Requirement: Preserve accepted source and appearance baseline
An optional projection SHALL leave original geometry, UV0, source images, damage
state, saved settings and the default SFC-derived appearance unchanged until explicit adoption.

#### Scenario: Existing profile opened
- **WHEN** an old profile lacks projection options
- **THEN** use the accepted SFC-derived mode without rewriting saved values
- **AND** disabling the candidate restores the accepted appearance

### Requirement: Stable physical damage mapping
An enabled candidate SHALL use a stable ship-relative frame and physical mark
scale, independent of camera, material splits and arbitrary per-piece bounds.

#### Scenario: Ship moves and breaks
- **WHEN** qualified fragments separate from a moving ship
- **THEN** mapping follows each piece without sliding or reseeding
- **AND** missing correspondence retains the qualified mapping for that owner

### Requirement: Coherent channels and source-driven lifecycle
Colour, layer mask, illumination and roughness SHALL use coherent projection.
Source severity, repair, native heavy-fragment selection and opaque hull coverage SHALL remain authoritative.

#### Scenario: Severity changes
- **WHEN** damage increases, repairs or transitions to destruction
- **THEN** retain existing state/fade behavior without whole-hull transparency
- **AND** do not claim that different original tier images contain identical scars

### Requirement: Measured optional cost
Candidate selection SHALL disclose preparation, shader, GPU and memory cost
against the same baseline workload before default adoption.

#### Scenario: Compare a candidate
- **WHEN** an option is evaluated
- **THEN** test actual native-return pixels and paired timing with unchanged calibration
- **AND** report unsupported paths and unmeasured behavior explicitly

### Requirement: Continuous volumetric coverage
Volumetric SHALL evaluate coverage from rest position alone at fixed settings, seed and tier. Colour, illumination and roughness SHALL share coverage and contribute nothing outside it.

#### Scenario: A burn crosses the saucer bevel
- **WHEN** adjoining faces share a rest point but differ in normal, material or UV
- **THEN** the field and damage detail agree there, including on qualified assembled fragments within capture precision

#### Scenario: Hull damage increases and repairs
- **WHEN** the source changes severity at fixed settings
- **THEN** each higher tier contains the lower tier's coverage, repair reverses that progression and clean restores original shading

### Requirement: Original artwork owns coverage
The artwork wrapping candidate SHALL derive coverage from the original damage
image and preserve its colour, illumination and roughness association. Empty
source regions SHALL leave hull shading unchanged, without invented filler.

#### Scenario: Scar spans a connected hard corner
- **WHEN** a qualified damage patch reaches adjoining hull triangles with unrelated UV islands or materials
- **THEN** source artwork follows the surface continuously at qualified physical size
- **AND** unresolved topology or chart cuts are reported rather than hidden by black coverage

#### Scenario: Differently sized ships
- **WHEN** the same physical scar size is used on a fighter and cruiser
- **THEN** preserve that physical size and derive the required distribution from surface area
- **AND** qualified fragments inherit parent mapping rather than resizing or reseeding

### Requirement: Adapt complete marks to available hull surfaces
The surface candidate SHALL attempt smaller complete source marks when its
nominal footprint cannot fit a narrow surface, and record effective scale.
It SHALL preserve current saved tuning and original artwork associations.

#### Scenario: FCA narrow surfaces
- **WHEN** nominal nacelle or pylon placements fold
- **THEN** retry compatible complete footprints and measure actual painted coverage
- **AND** disclose remaining gaps without claiming all-model support

#### Scenario: Different model shapes
- **WHEN** saved fighter, cruiser and carrier geometry is tested offline
- **THEN** report coverage, preparation time and unresolved chart boundaries for each independently

### Requirement: Evaluate damage distribution by visible contribution
The layout candidate SHALL account for original-art painted area and surface
spacing rather than using accepted mark count as its sole coverage objective.

#### Scenario: Broad surface and narrow surface compete
- **WHEN** a source mark cannot fit a candidate location
- **THEN** evaluate alternative locations or motifs before reducing the mark
- **AND** disclose actual scale and coverage of each tested surface neighborhood

#### Scenario: Compare revised placement
- **WHEN** the revised layout is evaluated offline
- **THEN** preserve the profile and compare painted-area balance, size range and continuity using the same model and artwork
- **AND** do not claim improvement based only on total count or total paint

### Requirement: Optional layout preparation does not gate base models
The Surface stamps adapter SHALL publish usable base geometry and textures
independently of optional layout completion and SHALL apply a late qualified
mapping without rebuilding source geometry or changing saved appearance values.

#### Scenario: Layout preparation is delayed
- **WHEN** a valid base model is ready and its optional layout worker is blocked
- **THEN** the base catalogue is published without waiting, and a later matching
  immutable metadata update can bind the map while current tracking continues.

#### Scenario: Parent revision repeats or optional data is stale
- **WHEN** several retained parent revisions contain identical geometry
- **THEN** they are not treated as distinct ambiguous parents; genuinely ambiguous,
  stale-session, retired-owner or mismatched-layout updates keep the base intact.

### Requirement: Startup CPU work preserves exact transport checks
The normal UE consumer SHALL use existing verified native checksum facilities
where supported, preserve the current checksum algorithm and source identities,
and retain exact validation for larger negotiated packets. Definition scheduling
SHALL prioritize the active source anchor without discarding other pending owners
or requiring another source frame before queued preparation can progress.

#### Scenario: Matching native checksum acceleration
- **WHEN** a valid or corrupted supported packet is processed by either checksum implementation
- **THEN** both implementations agree on the checksum and existing admission or rejection.

#### Scenario: Anchor appears after another owner in draw order
- **WHEN** multiple valid definitions are pending and the source anchor is last in draw order
- **THEN** its pending request is prepared first when the single writer is available, while remaining current requests continue even if no new frame arrives.

### Requirement: Base-owner preparation is independent of optional updates
Cached base bindings SHALL take priority over queued optional surface work.
Exact retained texture identity MAY avoid repeated pixel reads, with game-thread
revalidation and a bounded complete-read retry on a stale reuse hint.

#### Scenario: Optional work and a same-content late owner
- **WHEN** an optional map is running and another valid owner needs cached geometry
- **THEN** its base metadata can prepare within existing worker capacity without waiting for the optional job
- **AND** that owner's optional work waits for its exact base binding.

#### Scenario: Decode completes after the last visible frame
- **WHEN** a validated source observation precedes its asset admission and no new frame arrives
- **THEN** preparation can proceed from the retained observation after exact association checks
- **AND** output still requires current source pose and matching native insertion authorization.

#### Scenario: Retained texture hint becomes invalid
- **WHEN** a worker omits pixels using an admitted descriptor but the game thread cannot find that exact resource
- **THEN** retry through full pixel loading at most once, preserving identity checks and native fallback.

### Requirement: Independent painted coverage and scar size
Nondefault Surface coverage SHALL target original-art visible painted hull area
relative to the baseline, independently of requested linear scar growth. The
candidate SHALL grow complete baseline scars before adding adequate marks and
SHALL report achieved area and paired size separately. Defaults SHALL preserve
previous arrays and statistics. Original-art support derivation SHALL occur on
the optional worker without delaying base-ship admission.

#### Scenario: Larger scars already satisfy coverage
- **WHEN** coverage1.5 and linear size1.25 can fit complete baseline scars
- **THEN** retain grown scars without demanding50% more individual placements
- **AND** qualify actual source-alpha coverage at the saved profile and retain
  visual acceptance as a separate sponsor check

#### Scenario: Artwork cannot qualify
- **WHEN** bounded original-art loading or footprint qualification fails
- **THEN** preserve base-ship rendering and report optional mapping failure
- **AND** do not modify captured geometry, original UVs or source images

### Requirement: Bounded rigid repacking preserves successful scars
When Surface coverage remains unmet, the candidate SHALL try alternate centers
and orientations before reducing physical scar size. Existing successful marks
SHALL keep their motif and physical size. An extra pass adding no complete mark
SHALL restore the preceding layout. Optional preparation SHALL remain independent
of base admission and preserve existing source-alpha continuity checks.

#### Scenario: Higher coverage leaves blocked candidates
- **WHEN** requested paint exceeds the grown baseline and ordinary additions
- **THEN** bounded rigid repacking may free reservations and reuse only fully
  qualified patches that do not conflict with current marks
- **AND** unchanged default and already-satisfied profiles retain exact outputs

### Requirement: Qualify an offline exterior painting proxy before adoption
An offline FCA proxy experiment SHALL preserve the original visible geometry,
real gaps and saved appearance, and SHALL distinguish proxy continuity from
accurate transfer to original triangles. Optional proxy preparation SHALL NOT
become a dependency of usable base-model publication.

#### Scenario: Intersecting FCA parts and a separate real opening
- **WHEN** a diagnostic scar spans a verified part intersection on the temporary
  exterior and is transferred back to the original mesh
- **THEN** compare continuity, physical size and all material channels across
  the join while preserving the separate opening and original silhouette
- **AND** report unsupported corner-map interpolation rather than claiming
  success based only on the temporary proxy

#### Scenario: Exterior preparation is blocked or invalid
- **WHEN** the optional skin or correspondence worker is blocked, fails or is cancelled
- **THEN** base publication/tracking and the accepted fallback remain usable
- **AND** a late update requires the existing exact geometry/session association

### Requirement: Phase 15 local damage continuity
The comparison SHALL use identical damage art, placement, scale, rotation and
appearance settings across the current chart and both local alternatives.
A candidate SHALL demonstrate continuity on original visible surfaces before
runtime adoption and SHALL preserve source geometry and saved preferences.

#### Scenario: A scar crosses two intersecting components
- **WHEN** a single stamp reaches a verified exposed intersection
- **THEN** measure correspondence on both sides after original triangle interpolation
- **AND** report distortion, omitted regions and any differences in the common mask
  for colour, illumination and roughness against the fixed baseline

#### Scenario: Opaque parts intersect within an original triangle
- **WHEN** the same scar continues across both exposed surfaces of the joint
- **THEN** paint occluded inside the opaque overlap SHALL be allowed
- **AND** buried area alone SHALL NOT disqualify a placement or require clipping
- **AND** an exposed back, unrelated part or real gap SHALL remain protected

#### Scenario: Nearby geometry must remain clean
- **WHEN** the projection also reaches a true opening, exposed reverse side or disconnected part
- **THEN** reject any transfer across that gap or onto an unintended receiver
- **AND** retain existing mapping where receiver identity or representation is ambiguous

#### Scenario: Optional preparation cannot delay a ship
- **WHEN** a selected method is slow, cancelled, invalid or completes after retirement
- **THEN** initial base publication and insertion remain independent of damage fitting
- **AND** reject stale work and verify repair and fragment handling before adoption

#### Scenario: Qualified curved layout in UE
- **WHEN** a deferred surface request matches a verified curved layout
- **THEN** accept connected rim wrapping and minor seam differences subject to gameplay review
- **AND** preserve ordinary mapping on invalid or missing entries without delaying base publication

#### Scenario: Optional offline generation
- **WHEN** preparation has not been explicitly enabled, is incomplete or is disabled
- **THEN** use the existing fallback even when older proof files exist
- **AND** only an explicit preparation script SHALL create or update curved layouts inside the wrapper data directory
- **AND** launch and gameplay SHALL NOT generate curved layouts or write generated damage data to the game root
