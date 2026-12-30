# Spec Delta

## Purpose

Prepare reusable curved damage layouts for installed SFC models through one explicit action while preserving ordinary play, model identity and user settings.

## ADDED Requirements

### Requirement: Complete library inventory

The wrapper SHALL account for every model file under the selected copy's model root without prior play, saved developer captures, manually assigned geometry identifiers or external editor installation.

#### Scenario: First preparation

- **WHEN** the user selects Prepare & enable on a previously unseen installation
- **THEN** the launcher shows progress and reconciles every discovered path to prepared, reused, inherited, partial, unsupported, excluded or failed status with a reason where applicable
- **AND** one malformed or unsupported model does not prevent processing the rest

#### Scenario: Changed library

- **WHEN** a model is renamed, added, replaced or removed between jobs
- **THEN** unchanged compatible layouts are reused and stale associations cannot select the wrong layout

### Requirement: Verified geometry correspondence

The wrapper SHALL apply a layout only to a verified correspondence between prepared and rendered geometry, including source corners, physical scale and applicable layout inputs.

#### Scenario: Variants and fragments

- **WHEN** the same name describes different geometry, multiple detail levels exist or a break model appears
- **THEN** each matching variant uses its own verified mapping and only qualified pieces inherit parent damage
- **AND** ambiguous geometry uses ordinary fallback independently

#### Scenario: Spatial transfer during breakup preparation

- **WHEN** a BRK mesh differs in scale, vertex order, normals or artwork coordinates
- **THEN** explicit preparation SHALL use a verified positive uniform rest transform and oriented surface correspondence to transfer intact damage coordinates, preserving the selected parent variant and atlas
- **AND** a changed triangulation may interpolate only within a single proven parent face
- **AND** ambiguous, reversed, disconnected or new interior faces receive no projected scar, and an unqualified fragment retains ordinary fallback
- **AND** a uniquely verified fragment inherits every matched hull face regardless of its share of the fragment, with fallback for zero matches

#### Scenario: Fracture materials are independent of damage

- **WHEN** a fragment uses diffuse or active illumination textures absent from its intact parent
- **THEN** explicit preparation SHALL resolve those materials independently and prepare enabled roughness using existing policies
- **AND** the background worker SHALL reuse verified images after intact publication without projecting scars onto new cut faces
- **AND** stale or unresolved resources SHALL bypass speculative loading only for dependent fragments without changing the live identity check or parent layout

- **AND** existing compatible caches remain readable and gameplay performs no spatial search or atlas rebuild

### Requirement: Automatic surface continuity

The generator SHALL continue painted damage across verified exposed intersections independently of material and UV seams while preserving physical gaps and original geometry.

#### Scenario: Compound hull

- **WHEN** a scar reaches overlapping shells, an adjoining fairing or a strut
- **THEN** the same artwork continues across the verified exposed surfaces with consistent mask, colour, roughness and illumination
- **AND** nearby disconnected surfaces receive no continuation merely due to proximity

#### Scenario: Unsolvable region

- **WHEN** a region cannot be mapped without unacceptable distortion or conflicting artwork
- **THEN** the generator preserves valid coverage elsewhere and reports the local limitation

### Requirement: Visible coverage at selected size

The generator SHALL optimize visible coverage for each supported family and damage level with stable placements independent of camera movement and without silently changing scar size or saved preferences.

#### Scenario: Cross-design baseline

- **WHEN** coverage is calibrated against the FCA and evaluated on previously unseen hulls
- **THEN** report visible coverage by level separately from total mesh area, estimated exterior area and stamp count
- **AND** compare estimates against independent views, flag infeasible small hulls and disclose limitations of open or intersecting geometry

#### Scenario: Coverage qualification

- **WHEN** an independently sampled view set is evaluated
- **THEN** the result reports target and achieved coverage for each level and flags any shortfall outside the documented tolerance
- **AND** buried paint cannot satisfy the target

#### Scenario: Repair and repeatability

- **WHEN** damage progresses, reverses and returns to the same state with unchanged inputs
- **THEN** the same layouts and matching illumination and roughness are restored

### Requirement: Recoverable wrapper-owned preparation

The wrapper SHALL keep generated data, temporary files and recovery state inside wrapper storage and preserve the previous usable selection on incomplete publication.

#### Scenario: Interrupted preparation

- **WHEN** preparation is cancelled, interrupted or runs out of storage
- **THEN** the prior selection remains usable, verified work can resume and game files and saved appearance profiles remain unchanged

#### Scenario: Library scale

- **WHEN** the prepared library exceeds the previous selection file size
- **THEN** the user can still retrieve qualified entries throughout the library without silent truncation

### Requirement: Deferred optional use

The wrapper SHALL use matching prepared layouts after base model publication at default and customized settings and SHALL never generate curved layouts during startup or play.

#### Scenario: Unavailable or disabled layouts

- **WHEN** a layout is absent, stale, corrupt, disabled or slow to read
- **THEN** initial model display continues without waiting and ordinary mapping remains available without affecting other ships
- **AND** normal recording settings remain unchanged

### Requirement: Offline roster census

The development workflow SHALL inventory unique eligible ship, pseudo-fighter and station models and report geometry, exposure, placement and cost measurements before automatic library preparation.

#### Scenario: Fighter exclusions

- **WHEN** a path occurs only on the fighter roster
- **THEN** report it as excluded from damage preparation
- **AND** retain a path referenced by a qualifying ship or PF row regardless of name, size or a shared fighter alias

#### Scenario: Roster with shared and special assets

- **WHEN** multiple roster rows refer to one model and special objects share the model directory
- **THEN** the census measures each eligible path once, reports exclusions and failures separately and preserves existing settings and prepared layouts
- **AND** the report distinguishes disk measurements from verified runtime correspondence

### Requirement: Damage independent of source triangle density

The prepared damage path SHALL support multiple distinct scars on one source triangle and preserve physical scar size and coverage within documented tolerance when only source tessellation changes.

#### Scenario: Sparse and dense versions of the same panel

- **WHEN** the same physical placements are evaluated on equivalent surfaces with different triangulations
- **THEN** independent views show equivalent coverage at each level without changing the original game mesh or relying on artist UV seams

#### Scenario: Cosmetic damage in returned output

- **WHEN** prepared damage appears, fades, repairs or transfers to qualified fragments
- **THEN** the visible damage remains attached to the intended surfaces and preserves underlying hull depth and ownership
- **AND** an unavailable prepared representation falls back without delaying initial ship display

#### Scenario: Oversized station
- **WHEN** the offline generator prepares a station with starbase artwork and longest span greater than 305 metres
- **THEN** scar width and placement spacing scale with the square root of the span divided by 305 metres
- **AND** atlas resolution may change independently without resizing placed scars or changing saved settings

### Requirement: Stable layout variants
The wrapper SHALL preserve a verified layout choice for each owner lifetime and retain ordinary fallback if no compatible choice exists.

#### Scenario: Repeated ships
- **WHEN** independent owners share one model with multiple compatible layouts
- **THEN** the wrapper prefers unused variants and retains each selection across camera changes, damage and repair
- **AND** matched fragments inherit their parent selection

### Requirement: Optional damage artwork
The generator SHALL support distinct stamp dimensions and aligned artwork across damage stages without requiring custom cards.

#### Scenario: Card selection
- **WHEN** an artist selects a valid pack
- **THEN** placement uses the physical footprint of each stamp and aligned sampling for its colour, mask, illumination and roughness

#### Scenario: Custom ship placement and coverage
- **WHEN** a valid sheet is prepared for a supported hull
- **THEN** the solver SHALL choose sites, spacing, rotation and mapped extent using the selected stamps' physical dimensions and alpha at all three stages, independent of stock placements
- **AND** it SHALL measure staged area coverage with overlap counted once and preserve verified stock fallback and saved settings
- **AND** a prior substitution-based cache entry SHALL NOT satisfy a fresh custom preparation

#### Scenario: No pack selected
- **WHEN** no custom card is selected
- **THEN** original damage artwork and existing profile settings remain in effect

#### Scenario: Partial sheet and material refresh

- **WHEN** a pack declares three stamps on a partially filled sheet
- **THEN** preparation SHALL use only those stamps with their authored alpha and physical sizes across all tiers
- **AND** a change only to illumination or roughness SHALL refresh the artwork without rebuilding placement
- **AND** a changed footprint SHALL invalidate its derived mapping

#### Scenario: Optional selection fails

- **WHEN** an artwork pack is missing, invalid or incomplete
- **THEN** the launcher SHALL explain the failure, preserve the previous selection and allow original SFC damage
- **AND** disabling the optional library SHALL leave the game, saved profiles and previous supported workflow usable

### Requirement: Prepared UE enhancements and selectable overrides

The wrapper SHALL offer an explicit incremental build for installed assets, use verified prepared resources during play, and restrict conversion to assets with no usable prepared equivalent. The wrapper SHALL preserve original game files, profile settings and previously working prepared data across a failed build.

#### Scenario: Prepared ship enters play

- **WHEN** matching prepared geometry, textures, materials, damage and breakup resources exist
- **THEN** gameplay loads them without repeating offline generation and verifies live ownership before replacing any drawing

#### Scenario: A mod changes one asset

- **WHEN** the player changes an override or replaces an installed model
- **THEN** the resolver prioritizes valid selected overrides and reuses unaffected generated resources
- **AND** unavailable or incompatible data uses a bounded fallback for that asset with native drawing retained when necessary

#### Scenario: Preparation is interrupted

- **WHEN** a build is cancelled or cannot finish
- **THEN** the previous selection remains usable and the launcher reports completed, reused and remaining work

### Requirement: Compiled player launcher

The distributed launcher SHALL run without a compiler, development checkout or Codex runtime. It SHALL distinguish normal play, preparation, mod selection and advanced tuning, and preserve saved profiles unless the user explicitly saves.

#### Scenario: First use and repeat use

- **WHEN** a player opens the extracted launcher
- **THEN** the launcher shows readiness, the active selection and available build or play actions without compiling or silently rebuilding assets
- **AND** the player can inspect progress, cancel a build and recover from missing data without manually editing configuration files

### Requirement: Compact prepared storage

The builder SHALL estimate shared data once, distinguish ship and station layouts and use measured sizes where available. The reader SHALL preserve existing libraries, artwork, original fallback and material identity.

#### Scenario: Prepared pair upgraded

- **WHEN** the player prepares the FCA and LPFT with two layouts and Progressive-01
- **THEN** the library SHALL avoid redundant floating-point crops and store eligible roughness as a single channel
- **AND** all four bindings and rendered input bytes SHALL match the prior preparation
- **AND** offline preparation and load timing SHALL be checked before deployment without changing saved settings

### Requirement: Reproducible roster acceleration

The builder SHALL retain CPU-only preparation and qualify any accelerated path against the same cold inputs and deterministic outputs before deployment.

#### Scenario: Independent jobs run concurrently

- **WHEN** multiple layouts are prepared for unchanged geometry, artwork, settings and variant seeds
- **THEN** the verified layout and atlas bytes SHALL match serial preparation
- **AND** cancellation or worker failure SHALL preserve the previous selection and prevent publication of partial results

#### Scenario: Optional GPU path cannot complete

- **WHEN** acceleration is unavailable, fails validation or loses its device
- **THEN** discard the incomplete result and keep CPU preparation available without changing saved preferences

### Requirement: Precomputed roster layouts and selective preparation

The first standalone mod SHALL supply verified damage layouts for its declared supported roster. The launcher and inspector SHALL use the same identity rules. Launch and gameplay SHALL never generate layouts or require GPU compute. Explicit preparation SHALL retain accelerated generation with CPU fallback for changed and additional assets.

#### Scenario: Clean installation and repeat use

- **WHEN** installed hulls match the pack and the player has no local library
- **THEN** the player and inspector resolve the same verified variants without invoking layout workers
- **AND** repeat launch and shading-only adjustments reuse placement without changing profiles or game assets

#### Scenario: Roster diverges

- **WHEN** a hull is edited, a hull is added or a placement dependency changes
- **THEN** unmatched entries use the existing fallback until the player requests preparation
- **AND** explicit preparation schedules only affected entries and retains valid bundled and local variants

#### Scenario: Unusable content or interrupted update

- **WHEN** a payload is missing, corrupt, incompatible or outside the add-on, or an update fails or is cancelled
- **THEN** the resolver rejects unsafe or incomplete results and retains the last compatible selection or SFC fallback
- **AND** unrelated hulls remain usable and no output is written outside the add-on
