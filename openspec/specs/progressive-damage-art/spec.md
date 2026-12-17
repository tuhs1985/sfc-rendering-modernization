# Progressive damage art

## Purpose

Preserve recognizable SFC damage while adding distinct progressive scars for the UE5 preview.

## Requirements

### Requirement: Structural damage authoring
Every progressive stamp, including revisions of existing artwork, SHALL use an editable 3D source, registered baked passes and a separate 2D finish for each of its Light, Medium and Heavy tiers. Authors SHALL preserve numbered editable sources and the raw passes used for the finish. Independent scuffs SHALL remain 2D surface artwork outside the progressive rebuild. Fine overlays MAY be authored directly in 2D.

#### Scenario: Revisit an existing progressive family
- **WHEN** an artist revises a progressive stamp with an existing control
- **THEN** all three tiers receive the same authoring and review process, the control remains available for matched comparison and the independent scuff sheet stays unchanged.

#### Scenario: Revise the finish of a breach
- **WHEN** an artist adjusts soot or heat on a baked breach
- **THEN** the artist can revise the finish without changing the master geometry or stamp registration, and the exported heated stamp keeps recessed hardware visible against deeper glow.

### Requirement: Structural clay review
Before baking new or revised structural geometry, authors SHALL record an untextured clay review of each affected tier under opposing lights, including overhead and low oblique views and a check at the intended cell size.

#### Scenario: Evaluate structural relief before baking
- **WHEN** the artist reviews a structural tier in a single matte material without texture maps or emission
- **THEN** the artist checks that the damage reads at cell size, records any features dependent on silhouette or occlusion and revises geometry that would lose its defining shape on a flat receiver.

### Requirement: Registered damage progression
The pack SHALL provide light, medium and heavy transparent sheets at 1024 × 1024 with sixteen 256 × 256 cells per sheet. Each scar SHALL retain its identity, impact anchor, orientation and physical frame through all tiers.

The production pack SHALL preserve the approved A artwork and frame widths across all tiers. The widths SHALL be 36.32 m for `rupture-a`, 43.64 m for `phaser-a` and 29.60 m for `photon-a`, including transparent margins.

#### Scenario: Reserve the fourth row
- **WHEN** the three progressive families are exported
- **THEN** the manifest SHALL list twelve identities in rows one through three, and pixels in rows 768–1023 on every tier SHALL have zero alpha, zero emission, flat DirectX normals and neutral roughness and height.

#### Scenario: Expand the approved pilot
- **WHEN** an author fills the B–D cells in rows one through three
- **THEN** the first cell of rows one through three retains the corresponding A identity, width and anchor, and the decoded colour, alpha, emission, roughness, height and normal values for each tier match the approved Pilot-H07 cells.

#### Scenario: A rupture grows and repairs
- **WHEN** a reviewer cycles a fixed placement from light to heavy and back
- **THEN** the same tear widens around its original split and recedes without jumping, rotating or leaving residual glow.

### Requirement: Recognizable families
The artwork SHALL preserve the characteristic silhouettes of the three reference ruptures and distinguish phaser tracks from photon pits without relying on glow.

#### Scenario: Unlit comparison
- **WHEN** a reviewer disables illumination and compares the pilot on the same hull
- **THEN** the rupture follows the reference tear, the phaser leaves a directional groove and the photon leaves a compact crater with an irregular rim.

### Requirement: Photon A depth across viewpoints
Photon A Heavy SHALL read as a compact opening with an irregular attached rim and exposed structure displaced below the hull. Its apparent depth SHALL remain consistent across opposing views without a fixed perspective or a painted directional highlight.

#### Scenario: Inspect the cooled Heavy stamp
- **WHEN** a reviewer compares the exported stamp from opposing oblique viewpoints on the same hull with emission disabled
- **THEN** the supports read as recessed along the cavity wall, the rim stays connected to the hull and no detached shards or overlapping plate stack appears.

#### Scenario: Compare grazing light directions
- **WHEN** the camera stays fixed and the light moves between opposing grazing angles
- **THEN** highlights follow the relief while the opening and its displaced supports remain in the same position.

### Requirement: Preview isolation
The optional pack SHALL keep colour, opacity, illumination and roughness registered and preserve the existing no-pack appearance.

#### Scenario: Edge filtering and removal
- **WHEN** a reviewer views a scar at reduced size and then deselects the pack
- **THEN** the scar shows no neighbouring marks or opaque box and the original controls return unchanged.

### Requirement: Registered relief artwork
Each damage tier SHALL include a matching 16-bit height master and tangent-space normal sheet with a neutral exterior. Emission alone SHALL NOT create surface relief.

#### Scenario: Inspect the breach under moving light
- **WHEN** a reviewer lights the normal-mapped stamp from opposite sides with emission disabled
- **THEN** the torn edges and recessed beams respond to the light while soot stays flat and no raised ring outlines the breach.

### Requirement: Companion map conventions
New authored packs SHALL use identical pixel dimensions and stamp positions across all companion maps. Each stamp SHALL keep its rectangle and anchor across tiers. Normals SHALL use DirectX tangent space (Y−). Roughness and height SHALL be linear data. Colour SHALL include explicit alpha transparency. Emissive maps SHALL be authored independently of colour.

#### Scenario: Inspect an authored pack
- **WHEN** the artist overlays each companion on the colour sheet
- **THEN** all stamp anchors and details align without scaling or offsets, and opaque black recesses remain distinct from transparent margins.

#### Scenario: Verify material response
- **WHEN** the preview samples a known normal slope, a midpoint roughness and height patch, a bright cold edge and a dark emitting recess
- **THEN** the slope follows DirectX orientation, both midpoint samples stay linear, the cold edge remains unlit by emission and the recess emits according to its separate map.

### Requirement: Hull colour independence
Authored scars SHALL preserve underlying hull colour and markings across surviving plating. Scorch SHALL darken the underlying finish through alpha. Opaque breach interiors SHALL retain their own colours.

#### Scenario: Compare paint schemes
- **WHEN** the same stamp crosses a stripe on gray, green and custom hull finishes
- **THEN** the stripe remains visible through soot, disappears inside the breach and no surrounding patch of fixed hull paint appears.

### Requirement: Independent surface scuffs
The optional scuff sheet SHALL contain sixteen non-progressive surface marks in a four by four grid with the same companion registration as structural damage. Scuffs SHALL have zero emission and no open compartments.

#### Scenario: Review static scuff artwork
- **WHEN** the artist previews the sixteen scuffs at their approved scales in the standalone UE inspector
- **THEN** each mark has a single surface treatment with zero emission, exposed metal catches light selectively and soot remains matte.
