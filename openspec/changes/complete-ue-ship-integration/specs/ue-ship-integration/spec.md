# Spec Delta

## Purpose

Complete the supported ship's rendered appearance and combat lifecycle through a
renderer-neutral source interface and UE adapter, preserving native gameplay and
explicitly documenting unavailable or native-only ship behavior.

## ADDED Requirements

### Requirement: Coherent ship appearance baseline
The system SHALL preserve the sponsor's saved calibration and distinguish manual
lighting, self-lit emission, bloom, GI and reflections. Only qualified facilities
SHALL be exposed as working controls. Optional methods SHALL NOT silently alter
the accepted baseline or introduce a new temporal/timing requirement.

#### Scenario: Return to the accepted ship appearance
- **WHEN** the sponsor disables or restores an optional ship-appearance method
- **THEN** the corresponding pixels return to the retained baseline without losing source identity, rebuilding unrelated assets or rewriting saved preferences
- **AND** an unsupported method is reported explicitly instead of represented by an ineffective control

### Requirement: Correct spatial glow through native insertion
If bloom is enabled, its halo SHALL be correctly visible through the native
insertion path without corrupting opaque ship coverage, physical depth, black
markings, other owners or subsequent native effects/text. It SHALL remain a
separate image control from diffuse and emissive material parameters.

#### Scenario: Bloom reaches beyond a bright nacelle
- **WHEN** a bright mapped nacelle is rendered with qualified bloom and the camera moves past native shields and pause text
- **THEN** the glow is present without a hull-shaped cutoff or a black rectangle, and physical ship/foreground occlusion remains correct
- **AND** matching source/output identity and existing lease lifetime remain authoritative

### Requirement: Demonstrated indirect lighting and reflection support
Any supported GI/reflection mode SHALL demonstrate actual light transport or
reflection using the retained runtime geometry and active capture. Unsupported
representations or missing source geometry SHALL be reported, not simulated
implicitly with helper lights or claimed from profile/CVar acceptance alone.

#### Scenario: Emissive ship lights a receiver
- **WHEN** a proposed GI mode is evaluated with calibrated direct lights disabled and an emissive original ship beside receiver geometry
- **THEN** actual indirect-light pixels, camera/offscreen behavior and performance are measured independently of self-emission and manual Sky Light fill
- **AND** a mode that cannot support the current runtime path remains unavailable pending an explicit scope decision

### Requirement: Original game-driven light lifecycle
Qualified original scene and weapon light records SHALL retain source identity,
frame, original parameters and activation separately from UE enhancements. The
UE adapter SHALL maintain appropriate light objects and remove inactive/retired
lights without limiting the whole scene to the calibration rig's light count.

#### Scenario: Moving photon and persistent scene lights
- **WHEN** a photon travels and expires while original scene lights remain active
- **THEN** its UE light follows the qualified source trajectory and retires at the correct lifecycle event while the scene lights persist
- **AND** manual calibration overrides and unknown source properties remain explicit

### Requirement: Reversible original damage layers
UE SHALL apply qualified original damage images according to source damage state
and evidenced blending/key semantics. Damage and repair SHALL update a retained
ship without unintended whole-hull transparency, geometry rebuild or changes to
unrelated material settings.

#### Scenario: Damage increases and is repaired
- **WHEN** an owner crosses damage states and later repairs toward an earlier state
- **THEN** its layer follows both directions with the correct original association and solid base hull/registry
- **AND** unavailable optional damage resources preserve the usable base ship and other owners

### Requirement: Supported destruction fragment lifecycle
Supported break models SHALL preserve qualified parent/piece relationships,
motion, original images, caching and retirement. Intact and fragment replacement
SHALL follow the existing capture-first, matching-commit suppression contract.

#### Scenario: Two ships of the same class are destroyed
- **WHEN** both owners transition into qualified break pieces at different times
- **THEN** their independent fragments move and retire correctly while sharing reusable assets and keeping native explosions/UI normal
- **AND** unsupported or late pieces do not stop unrelated owners or leave a stale enhanced intact hull

### Requirement: Bounded integrated coverage and reusable input
Ship completion SHALL be based on an evidence-backed coverage matrix, including
camera/viewport changes, shared/late ships, combat state and multiple missions.
New source semantics SHALL be independently readable without UE/Remix. Unknown
cloak/formation/LOD behavior SHALL NOT silently suppress the native rendering.

#### Scenario: Carrier battle crosses mission and camera boundaries
- **WHEN** a mixed carrier scene changes views, receives new fighters and later starts another mission
- **THEN** supported ships retain correct appearance/lifecycle and recover normally without artificial small object caps or growing queues
- **AND** unsupported owners retain explicitly documented native behavior, normal play remains untimed/recording-off and cleanup permits relaunch

### Requirement: Explicit bloom deferral preserves ship scope
The ship integration increment SHALL keep UE bloom disabled and report it as
unsupported/deferred. Its incomplete return-path work SHALL NOT block remaining
ship integration after the sponsor's December 9 scope decision. A later bloom
increment SHALL reuse the qualified signal/visibility findings and establish its
own presentation contract before activation.

#### Scenario: Continue ships after bloom investigation
- **WHEN** the rejected glow candidate requires a broader presentation path
- **THEN** continue GI/reflection qualification and ship combat lifecycle work
- **AND** preserve the current calibrated profile and native insertion behavior
- **AND** leave bloom implementation unchecked until separately implemented

### Requirement: Independently scale ray-traced emission
The UE adapter SHALL preserve primary-camera map emission and existing saved
values while offering an optional live ray-traced emission multiplier default1.
It SHALL disclose that the native switch affects both Lumen hull lighting and
ray-traced reflections; it SHALL NOT claim a GI-only control or modify source
images, geometry, lights or neutral source records.

#### Scenario: Increase hull illumination without brighter visible map
- **WHEN** the sponsor increases Ray-Traced Emission Multiplier with Lumen GI
- **THEN** retained material instances update without rebuilding assets
- **AND** only the native ray-evaluation branch receives the extra multiplier
- **AND** the primary-camera emission expression remains unchanged

#### Scenario: Open an existing calibrated profile
- **WHEN** a saved profile lacks the new field
- **THEN** interpret it as1 without rewriting the file or changing other values
- **AND** preserve the existing visible emission at any saved Emissive Strength

### Requirement: Damage roughness independent of intact hull
The UE adapter SHALL derive optional damage-only linear roughness from original damage RGB during launch preparation and share it across instances. Original source images, illumination and saved settings SHALL remain unchanged. Controls SHALL disclose their artistic colour inference and launch-only lifetime.

#### Scenario: Hot damage and repair
- **WHEN** damage appears, changes severity and is repaired
- **THEN** independent damage roughness follows the same mask and fade, while intact hull retains its original roughness
- **AND** a missing optional map uses a matte damage fallback without dropping the ship
- **AND** a read-only original/map preview does not require UE or alter the selected texture
