# Spec Delta

## Purpose
Preserve the existing replacement and fallback guarantees while improving ship edge and texture quality.

## ADDED Requirements

### Requirement: Offline Super Resolution comparison
The project SHALL evaluate DLSS Super Resolution then FSR Super Resolution against the current 200% spatial return path without changing saved preferences or introducing a release dependency.

#### Scenario: Reconstruction executes
- **WHEN** the backend runs on the ship capture
- **THEN** the comparison SHALL demonstrate actual reconstruction dimensions, current-frame ownership and depth, matched motion and still quality, and paired delivery and fallback measurements before recommending a candidate

#### Scenario: Unavailable or unsafe reconstruction
- **WHEN** execution cannot be verified or the candidate fails visibility or quality checks
- **THEN** the report SHALL identify the limitation, verify the spatial fallback and allow the remaining offline and baseline gameplay checks to proceed

### Requirement: Independent rendering with optional graphics tools
New ship AA work SHALL introduce no runtime dependency on dgVoodoo2 or ReShade. The future independent renderer SHALL support operation without either and coexistence with each and both, preserving user configuration.

#### Scenario: Qualifying the future presentation path
- **WHEN** qualifying replacement of today's required graphics path
- **THEN** verify all four tool combinations separately for startup, correct ship depth, stable motion, UI order, single presentation and clean recovery, with independent controls for overlapping effects
- **AND** keep current prerequisites until replacement is qualified and report unsupported versions without rewriting user files

### Requirement: Guarded internal depth blend
An experimental crease blend SHALL operate on original ship colours only inside a continuous same-owner footprint, preserving alpha, coverage, identity and returned depth.

#### Scenario: Uncertain internal crossing
- **WHEN** depth is invalid, the fit is ambiguous, a gap or owner boundary intervenes, or the surface is flat
- **THEN** retain the existing result and avoid a second filtering pass

### Requirement: End-to-end quality decision
The project SHALL evaluate detail, motion, overlap, cost and return integrity before adding another AA method.

#### Scenario: Comparing ship quality with dgVoodoo
- **WHEN** the native ship shows better internal detail in gameplay
- **THEN** isolate losses with matched offline FCA inputs, document reference limits, compare feasible rendering paths and identify the next measured experiment
- **AND** require a matched gameplay review before claiming superiority or changing defaults

### Requirement: Spatial ship quality
The player SHALL offer native and higher spatial sampling without changing native projection, output size or UI.

#### Scenario: Partially covered hull
- **WHEN** a ship covers only part of a pixel
- **THEN** only covered samples contribute ship colour and depth, without importing surrounding clear colour or another owner's depth

#### Scenario: Invalid or changing resources
- **WHEN** the viewport changes or resources cannot be matched safely
- **THEN** retain native rendering until coherent colour, owner and depth are ready

### Requirement: Material quality
The renderer SHALL support filtered hull detail without interpolating ownership or damage lookup IDs.

#### Scenario: Oblique hull
- **WHEN** enhanced filtering is selected
- **THEN** eligible hull textures use mip levels and requested supported filtering while numeric lookup data remains exact

### Requirement: Preserved appearance
The compiled launcher SHALL support quality presets and custom settings independently of artist calibration.

#### Scenario: Existing profile
- **WHEN** an existing profile has no new fields
- **THEN** preserve its prior appearance, preparation identity and saved bytes until explicit save

#### Scenario: Player testing
- **WHEN** a user changes quality and launches
- **THEN** apply the launch snapshot, retain untimed play and diagnostics off, and make the same supported rendering options available for inspector comparison

### Requirement: Ship reconstruction and surface controls
The player and inspector SHALL expose qualified downsampling, adaptive sharpening, specular anti-aliasing, texture mip bias and shadow presets independently of ship anti-aliasing, preserving existing settings when omitted.

#### Scenario: Resolve a mixed pixel
- **WHEN** supersampled colour is reconstructed across a boundary
- **THEN** the output respects each original sample's visibility, depth and owner, excludes incompatible colour and uses the current resolve when unsupported

#### Scenario: Tune surface quality
- **WHEN** adjusting sharpening, specular filtering, mip bias or shadow quality
- **THEN** preserve numerical lookup values, native overlays, calibrated lights and tone mapping, and avoid writing profiles or rebuilding ships on launch

### Requirement: Temporal feasibility evidence
Before SMAA work the project SHALL document capture history, fractional edge behaviour and the compatibility of shared inputs with DLAA and FSR Native AA.

#### Scenario: Evaluate an isolated capture
- **WHEN** evaluating temporal colour reconstruction
- **THEN** distinguish requested AA from actual history, keep owner IDs and depth exact, and identify missing motion, reset or coverage evidence before claiming support

#### Scenario: Evaluate a vendor backend
- **WHEN** a vendor runtime is absent or the capture path is unverified
- **THEN** record prerequisites and gaps without changing the installed engine, user profile or available player modes

### Requirement: Fractional ship visibility
The return SHALL apply coverage once and admit colour and depth only for samples with matching visible ownership. Each AA backend SHALL use the same visibility contract.

#### Scenario: Two ships in a single pixel
- **WHEN** subpixel regions of two owners and the native background share a pixel
- **THEN** use the nearest valid depth at each sample and preserve untouched background samples without mixing IDs or multiplying coverage into colour a second time

#### Scenario: Missing coverage or incompatible generation
- **WHEN** a coverage record cannot be paired safely
- **THEN** use the qualified existing path for a coherent frame or retain native drawing when that frame is unavailable

### Requirement: Ordered AA qualification
The project SHALL retain qualified triangle coverage, evaluate SMAA on internal edges, revisit native TAA motion and history, reassess DLAA and FSR Native AA after native TAA, then compare viable combinations on whole-ship quality, motion stability, GPU time and memory.

#### Scenario: A part crosses the same ship in motion
- **WHEN** a nacelle or strut moves over hull detail
- **THEN** preserve per-sample visibility and prevent SMAA from blending across incompatible depths even when both parts share one owner
- **AND** compare fine markings, internal edges and silhouette separately at fixed scale with triangle coverage held constant

#### Scenario: Optional interior filtering
- **WHEN** evaluating SMAA for the player and inspector
- **THEN** demonstrate its effect against a matched unfiltered control offline and obtain review before staging
- **AND** if qualified, keep it independent of triangle coverage, scale and texture filtering with a bypass for missing settings or unsafe colour taps

#### Scenario: Independent interior AA modes
- **WHEN** a user chooses Adaptive or Bends only in the player or inspector
- **THEN** run one selected interior filter before coverage, preserve the silhouette setting, scale, sampling, preparation identity and native depth, and report the effective mode
- **AND** if the field is absent or Off, bypass the filter without allocating its intermediates
- **AND** changing quality presets or using a temporary launch SHALL leave the saved profile unchanged unless explicitly saved

#### Scenario: Backend unavailable
- **WHEN** hardware or capture support is absent
- **THEN** record the limitation, avoid advertising an unverified mode and keep the existing return usable

### Requirement: Independent ship anti-aliasing
The player and inspector SHALL offer Off and depth-checked triangle coverage independently of ship render scale and texture filtering. Absent values SHALL mean Off. Changing presets or scale SHALL preserve the AA selection.

#### Scenario: Change AA alone
- **WHEN** a user toggles triangle coverage at 100%, 125%, 150% or 200%
- **THEN** only ship anti-aliasing changes, with no preparation, calibration change or profile write unless explicitly saved

#### Scenario: Side-by-side AA parity
- **WHEN** the player changes AA or separation during side-by-side comparison
- **THEN** the UE copy uses replacement filtering and triangle coverage at the position of that returned frame
- **AND** retain the original SFC ship and clear the offset on return to replacement

#### Scenario: Live comparison during replacement
- **WHEN** the player changes either AA choice during a session, including a session started with both Off
- **THEN** apply both choices together on a subsequent coherent ship frame without restarting or writing profiles
- **AND** keep one selection across all owners sharing that output, acknowledge actual application and retain safe fallback during geometry upload
- **AND** leave scale, quality sampling and generated assets unchanged

#### Scenario: Ship boundaries and overlays
- **WHEN** a filtered edge touches empty space, another owner, an occluder, a shield or the HUD
- **THEN** preserve native sample coverage, ownership, depth and draw order, exclude unrelated colour and leave native overlays unfiltered

#### Scenario: Unavailable filter
- **WHEN** triangle coverage cannot run safely on a coherent frame
- **THEN** use the existing unfiltered return at the requested scale and report the effective mode in diagnostic checks
- **AND** retain native SFC fallback when the underlying frame is invalid

### Requirement: Vendor capture qualification
The offline evaluation SHALL attempt DLAA then FSR Native AA before gameplay review and retain spatial fallback for unsupported paths.

#### Scenario: Vendor plugin available
- **WHEN** a native AA plugin is present
- **THEN** verify actual processing on the ship colour view, resets, identity, depth, overlap, motion, detail, GPU time and memory against 200% Adaptive with Triangle Coverage before promotion
- **AND** report unsupported paths separately from measured results

### Requirement: Temporal audit evidence
The project SHALL verify temporal inputs and boundary behavior before promoting DLAA.

#### Scenario: Isolated ship capture
- **WHEN** the vendor executes on the ship view
- **THEN** compare converted motion and jitter against known movement and check the effect of resets on boundary colour and visible ownership

### Requirement: Ship-only first standalone

The first standalone SHALL retain the qualified spatial ship path and native fallback without requiring a temporal plugin, native background capture or UE battlefield replacement.

#### Scenario: Close the graphics review
- **WHEN** the bounded edge-colour trial is evaluated or recorded as unavailable
- **THEN** proceed to spatial gameplay acceptance with the original SFC scene and UI intact
- **AND** require combined roster, launcher and sponsor verification before distribution regardless of the trial result

### Requirement: Stable ship replacement under load
The player SHALL retain verified packed loading across relocation and bound UE replacement waits without accepting mismatched frames or changing user settings.

#### Scenario: Relocated package
- **WHEN** a verified packed renderer moves with its receipt
- **THEN** the player uses matching packed textures and retains compatibility fallback for unsupported renderers

#### Scenario: Mission startup and steady replacement
- **WHEN** the first qualified UE cohort replacement request arrives in a mission
- **THEN** the player SHALL allow 50 ms from frame start for requests in the first second and two 60 Hz periods thereafter, retaining native rendering on timeout or identity failure

#### Scenario: Same mission continuity
- **WHEN** an owner changes, a ship arrives, a fragment spawns, a viewport changes, or a wait wakes
- **THEN** the gate SHALL NOT restart the window or renew an issued deadline, and a subsequent mission SHALL have its own window

#### Scenario: Diagnostic checkout
- **WHEN** bounded diagnostics are enabled
- **THEN** the checkout distinguishes startup and delivery timing and reports unavailable measurements explicitly

#### Scenario: Fleet damage changes together
- **WHEN** owners change levels or repair with the same bound materials, damage family and library generation
- **THEN** the renderer SHALL update each affected owner's transition in that request without reassigning the unchanged damage textures or extending the frame deadline
- **AND** duplicate states SHALL retain transition progress

#### Scenario: Damage resources change
- **WHEN** an owner receives new materials, a different surface layout or family, or a refreshed library
- **THEN** the renderer SHALL bind the current resources before using them, preserving original-texture fallback and immediate fixed heavy damage on qualified break pieces
