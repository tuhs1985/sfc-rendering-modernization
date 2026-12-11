# Spec Delta

## Purpose

Permit original SFC scene meaning to be supplied independently of native capture
records and renderer-specific presentation, with explicit ownership and lifetime.

## ADDED Requirements

### Requirement: Producer-independent original scene admission
The interface SHALL accept original asset/image associations, instance transforms
and camera from capture and direct producers without requiring direct callers to
manufacture capture records, native addresses, trace hashes or an SFC process.

#### Scenario: Synthetic direct ship
- **WHEN** a direct C/C++ producer supplies one textured ship and changing poses
- **THEN** the offline consumer receives original arrays/images and frame identity without a game root or capture packet
- **AND** UE can render the same admitted scene using its own adapter conversions

### Requirement: Defined input ownership and ordered publication
The interface SHALL define buffer lifetime, supported calling thread, versioning,
return status and shutdown behavior before exposing an experimental C surface.
Accepted inputs SHALL be library-owned before caller reuse, without renderer waits.

#### Scenario: Caller immediately reuses buffers
- **WHEN** an admission call accepts input and returns
- **THEN** caller reuse cannot change retained geometry, images or frame records
- **AND** rejected input neither transfers ownership nor partly commits a frame

### Requirement: Frames independent of ready or visible assets
The interface SHALL admit coherent empty/camera-only snapshots and asynchronous
resources, without requiring a selected ship or a newly visible draw.

#### Scenario: Camera precedes ship resources
- **WHEN** a camera-only frame is followed by an instance referencing a pending asset
- **THEN** frame and logical lifetime remain represented while preparation completes
- **AND** no unmatched original mesh is suppressed or artificial refresh limit added

### Requirement: Independent identities and explicit lifecycle
The interface SHALL distinguish session/world, instance identity/generation, asset
identity/revision and transport slots; shared assets SHALL NOT merge instances.

#### Scenario: Shared instances survive visibility and mission changes
- **WHEN** shared-model instances move offscreen, retire, reuse an ID with a new generation or undergo world reset
- **THEN** lifecycle follows explicit state and reused IDs cannot inherit retired poses
- **AND** eligible session asset resources remain reusable across mission reset

### Requirement: Backpressure preserves authoritative lifecycle
The interface SHALL expose backpressure/disconnection and a snapshot recovery path
without silently losing required creation/retirement state or blocking simulation.

#### Scenario: Slow consumer recovers
- **WHEN** a slow consumer misses intermediate transforms and later accepts a current snapshot
- **THEN** it converges to current instances and retirements without stale resurrection
- **AND** optional diagnostics do not become normal-path work

### Requirement: Scene input separate from presentation and capability layers
Scene admission SHALL be usable without native insertion. Producer data support,
consumer rendered support and transport capabilities SHALL be described separately.

#### Scenario: Offline and standalone consumers
- **WHEN** the same scene is consumed without native SFC output targets
- **THEN** no suppression ticket, D3D9 device or insertion deadline is required
- **AND** capability descriptions distinguish existing AST1 negotiation from unknown or unsupported scene families
