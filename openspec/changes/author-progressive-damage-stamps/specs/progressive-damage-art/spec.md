# Spec Delta

## Purpose

Preserve recognizable SFC damage while adding distinct progressive scars for the UE5 preview.

## ADDED Requirements

### Requirement: Registered damage progression
The pack SHALL provide light, medium and heavy transparent sheets at 1024 × 1024 with sixteen 256 × 256 cells per sheet. Each scar SHALL retain its identity, impact anchor, orientation and physical frame through all tiers.

#### Scenario: A rupture grows and repairs
- **WHEN** a reviewer cycles a fixed placement from light to heavy and back
- **THEN** the same tear widens around its original split and recedes without jumping, rotating or leaving residual glow.

### Requirement: Recognizable families
The artwork SHALL preserve the characteristic silhouettes of the three reference ruptures and distinguish phaser tracks from photon pits without relying on glow.

#### Scenario: Unlit comparison
- **WHEN** a reviewer disables illumination and compares the pilot on the same hull
- **THEN** the rupture follows the reference tear, the phaser leaves a directional groove and the photon leaves a compact crater with an irregular rim.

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

#### Scenario: Structural damage changes
- **WHEN** a hull with a scuff transitions between light, medium and heavy structural damage
- **THEN** its scuff keeps the same identity, anchor, size and intensity without opening into a breach.
