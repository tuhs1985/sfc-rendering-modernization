# UE appearance profile

## ADDED Requirements

### Requirement: Configure and launch without editing source
The application SHALL offer a settings window with saved profiles, applicable
sliders/numeric entries, checkboxes/dropdowns, reset and Launch through the verified
copied-game path. Unsupported controls SHALL be clearly unavailable.

#### Scenario: User saves and launches calibration
- **WHEN** a valid profile is selected and Launch is pressed
- **THEN** validated values are frozen for the child and original files/preferences are preserved
- **AND** invalid profiles do not start SFC or overwrite the last valid profile

### Requirement: Appearance is adapter-owned and optional
The adapter SHALL apply real light/material/image controls without modifying source
assets or source identity, and SHALL preserve no-profile reference rendering.

#### Scenario: Lit or reference rendering is selected
- **WHEN** a profile chooses Lit or Reference
- **THEN** that actual material/capture path is used with explicit supported settings
- **AND** exposure is fixed and unimplemented effects are not silently enabled

### Requirement: Numeric output remains exact
Colour grading SHALL NOT affect physical depth, owner IDs or source/output matching.

#### Scenario: Captures alternate between colour, depth and owner IDs
- **WHEN** an appearance-enabled frame is captured
- **THEN** each numeric pass remains exact and complete colour settings are restored
- **AND** unmatched output continues native fallback without new timing limits

#### Scenario: Elevation lights the outward upper surface
- **WHEN** a directional source is above the captured ship plane
- **THEN** positive elevation illuminates the upper hull rather than its underside
- **AND** adapter handedness conversion preserves outward facing without modifying source data

### Requirement: Optional native Sky Light fill
The adapter SHALL expose native Sky Light enablement, Intensity Scale and Light
Color using a neutral specified cubemap without adding sky geometry or recapturing
the scene every frame. Existing profiles SHALL gain disabled Sky Light defaults
in memory and retain user values without rewriting their files on load.

#### Scenario: Tester enables surrounding fill
- **WHEN** a Lit profile enables Sky Light with key/fill disabled
- **THEN** the actual returned ship receives surrounding illumination and responds to Intensity Scale and Light Color
- **AND** source images/geometry, owner/depth output and native fallback remain unchanged

### Requirement: Optional diffuse-derived roughness maps
UE SHALL reuse the existing roughness generator with strength, black/white levels,
inversion and gamma controls, preserving original images and current settings.
Existing profiles SHALL default map generation off without file mutation.

#### Scenario: Tester enables generated surface variation
- **WHEN** a Lit profile enables a generated map
- **THEN** the original source image produces a separate linear roughness texture used by UE with matching UV orientation
- **AND** each unique texture/settings combination is prepared once outside frame updates, shared by instances and excluded from neutral source identity

#### Scenario: Existing settings remain in use
- **WHEN** a previous profile omits map fields or disables generation
- **THEN** its scalar roughness and other values remain unchanged and the generator does not run
- **AND** invalid enabled levels are rejected before launch without overwriting saved settings

### Requirement: Live tuning separate from persistent settings
The settings window SHALL apply supported lighting, scalar material, image and
filtering changes to a running session without restarting SFC or rewriting saved
profiles. Shading and generated-map inputs SHALL stay launch-time for that session.

#### Scenario: User adjusts and optionally saves
- **WHEN** the user edits a live control during a running session
- **THEN** UE updates the affected existing resources and subsequent rendered images reflect the value
- **AND** the launch snapshot and saved profile stay unchanged until an explicit Save

#### Scenario: Invalid, stale or disconnected control input
- **WHEN** a control update is invalid, stale, partially published or its owner stops
- **THEN** the previous accepted appearance and normal rendering continue
- **AND** no new frame-rate cap, map generation, texture reupload or file polling is introduced

#### Scenario: Generated map has a baked scalar input
- **WHEN** map generation was enabled at launch
- **THEN** its generation controls and baked Roughness base are immutable during that run
- **AND** independent specular/metallic/light/image controls remain live

### Requirement: Untimed calibration with recording off
The settings window SHALL launch calibration without an automatic exit timer or diagnostic capture. It SHALL retain necessary live source/render state and recovery data until safe restoration, then remove owned temporary session files. Existing timed diagnostic checkout SHALL remain separately available.

#### Scenario: Long calibration and early exit
- **WHEN** the sponsor tunes beyond the old checkout duration or exits early
- **THEN** tuning continues until normal game exit and the existing restoration/cleanup sequence runs without retaining diagnostic history

### Requirement: Live comparison reference
Calibration SHALL offer a live side-by-side toggle and adjustable camera-left separation without rebuilding assets. Original mesh visibility SHALL follow the disposition attached to each completed image, with consistent primary/secondary behavior. Existing profiles SHALL default comparison off without being rewritten.

#### Scenario: Toggle and separate during calibration
- **WHEN** the sponsor switches replacement to comparison, changes separation and switches back
- **THEN** current source/camera identity remains authoritative, comparison outputs retain original meshes and committed replacement outputs use existing suppression

### Requirement: Live ray-traced shadow calibration
The settings window SHALL expose Cast Ray Traced Shadows independently for key and fill lights. Cast Shadows SHALL remain the master switch. Capture SHALL enable ray tracing when an active shadow-casting light requests it, using native UE controls. Existing profiles SHALL default the new switches off without rewriting saved settings.

#### Scenario: Compare ray-traced shadow softness live
- **WHEN** the sponsor enables ray-traced shadows and adjusts the light source size
- **THEN** returned shadow pixels update without rebuilding source assets, and disabling the option restores conventional shadows without changing GI, reflections or AA

### Requirement: Native-scale fine-shadow tolerance
Lit calibration SHALL apply and expose native r.RayTracing.NormalBias with corrective default0.01, independently of lights, geometry and physical-scale conversion. Bias changes SHALL apply live without rebuilding assets. Explicit diagnostics SHALL report actual native values and RT/render geometry relationships before attributing missing detail to bias or proxy geometry.

#### Scenario: Recover bridge-region detail with fixed lights
- **WHEN** normal bias changes0.1 to0.01 in the qualified saved FCA scene
- **THEN** bridge-region shadow detail increases with identical light values and shared full render/RT geometry, and restoring the control restores the image within measured dither tolerance

### Requirement: FCA-calibrated UE metric scene
The UE adapter SHALL use one fixed conversion from the sponsor's full FCA length
15.897722721099854 native units to30500centimeters. It SHALL convert geometry,
transforms, camera/projection distances and distance-based lighting consistently,
preserving original source data, relative ship sizes and saved profile values.
Private raw-depth consumers SHALL reject incompatible unit-contract versions.
Native returned depth SHALL retain SFC's original projection interpretation.

#### Scenario: Metric rendering with native insertion
- **WHEN** a captured ship and camera are rendered using metric adapter units
- **THEN** projected positions and normalized depth agree with the source scene within measured numerical tolerance
- **AND** comparison, local lighting and native foreground occlusion remain coherent without modifying source assets or settings files

### Requirement: Live shadow culling controls
Calibration SHALL expose native RT culling mode, radius and angle plus separate
per-Directional-light movable raster shadow distance, preserving old profiles and
current defaults. Controls SHALL apply live without rebuilding assets.

#### Scenario: User tests spatial exclusion
- **WHEN** the user selects culling0 or adjusts radius/angle during calibration
- **THEN** actual native settings and shadow pixels reflect the controls with existing last-good handling and synchronization
- **AND** help distinguishes native units, mode semantics and raster-only coverage from an unverified zoom diagnosis


### Requirement: Directional final-shadow fade at metric scale
Lit calibration SHALL apply and expose native r.Shadow.UnbuiltWholeSceneDynamicShadowRadius
live, using corrected383702752cm default for profiles without an explicit value.
Existing saved tuning and source data SHALL remain unchanged. The control SHALL
remain independent of RT instance culling and per-light raster coverage.

#### Scenario: Shadow persistence across the former2km cutoff
- **WHEN** a fixed-light camera sweep passes1.7km,1.9km and2.3km with culling0
- **THEN** the corrected production setting preserves actual RT shadows where the native200000cm setting fades them out
- **AND** live radius changes restore pixels without rebuilding assets or rewriting the launch profile

### Requirement: Independent original-map emission
Lit UE rendering SHALL bind available active original secondary ship images to
Emissive Color through explicit adapter interpretation, retaining neutral source
evidence, original pixels/UVs and required base rendering. Optional failures SHALL
omit emission without rejecting an otherwise usable ship.

#### Scenario: Tune self-lit details independently
- **WHEN** a ship has an active captured secondary image and the user adjusts live emission strength, tint, desaturation, gamma or black/white levels
- **THEN** self-lit pixels respond without editing diffuse, regenerating images or reconstructing geometry, and disabled/restored settings reproduce the corresponding images
- **AND** optional original-diffuse modulation defaults off, legacy profiles keep existing values, missing maps do not emit, and no GI or bloom method changes implicitly
