# UE multi-ship output

## Purpose

Qualify multiple retained SFC ship instances in one coherent UE output and
authorize native replacement only for the exact rendered source members.

## ADDED Requirements

### Requirement: Source assets use explicit preparation byte budgets

Opted-in consumers SHALL accept valid model/image detail within negotiated startup
memory budgets instead of inherited fixed triangle counts or arbitrary image axes.
Source image dimensions/pixels SHALL remain unchanged. Native format/hardware
limits, exact session/owner/revision identity and native fallback SHALL remain.

#### Scenario: Model exceeds one transfer slot
- **WHEN** a valid asset fits the configured asset budget but exceeds2MiB
- **THEN** the negotiated asset-stream capability sends bounded ordered chunks
- **AND** no binding is published until complete validated assembly
- **AND** capture callbacks do not allocate, wait or perform file work

#### Scenario: Larger texture or asset exceeds the configured budget
- **WHEN** preparation cannot admit its original bytes within the configured limit
- **THEN** only the affected asset stays native and its reason is explicit
- **AND** cancellation releases incomplete transfers and preparation reservations
- **AND** legacy consumers without capability negotiation keep their existing wire


### Requirement: Coherent multi-owner output

The UE consumer SHALL render ready supported ship instances using one sealed
source frame and camera, preserving each owner epoch, revision, transform and
original resource associations. Output membership SHALL describe only the
instances actually admitted to that capture.

#### Scenario: Different ships and shared models move together
- **WHEN** one source frame contains different ships and multiple owners sharing a model
- **THEN** each admitted instance appears at its own current transform with the common camera
- **AND** shared geometry and images remain retained rather than rebuilt per instance

### Requirement: Exact completed membership authorizes suppression

A replacement commit SHALL bind its completed colour, depth and coverage to
the exact source session/frame/sequence, rendered members, asset identities,
output identity and device/target generation. Only members of that committed
output SHALL authorize original mesh suppression.

#### Scenario: One owner is not ready
- **WHEN** a source frame includes a living owner whose required asset or render state is unavailable
- **THEN** that owner remains native and is excluded from output membership
- **AND** other ready owners remain eligible without waiting for it

#### Scenario: Membership or pixels belong to a different output
- **WHEN** membership, source state, target generation or completed-image provenance does not match
- **THEN** the output cannot authorize new insertion or suppression

### Requirement: Existing native cohort ordering and lifetime remain authoritative

Multi-ship output SHALL enter the established native insertion boundary,
preserve capture before suppression and native foreground depth/text behavior,
and retain its GPU read lease through all authorized member uses.

#### Scenario: Several member submissions share one completed image
- **WHEN** their original mesh wrappers are reached in the same source frame
- **THEN** the native consumer uses the same immutable completed cohort
- **AND** it suppresses only qualified member submissions after successful commit

### Requirement: Owner lifecycle is independent of visibility

Living offscreen instances and shared assets SHALL remain retained. New epochs
and asset revisions SHALL not inherit stale instance authorization. A scheduling
anchor SHALL not be treated as player ownership in cohort mode.

#### Scenario: An owner retires and another joins
- **WHEN** authoritative source state retires one member and publishes a new owner epoch
- **THEN** the old member cannot be revived by late work
- **AND** the newcomer becomes eligible independently once its own resources are ready

### Requirement: Work and diagnostic limits remain bounded

The consumer SHALL retain configured per-transfer/preparation and output budgets,
two-slot output ownership, ExtraFrame deadline and nonblocking source receipt.
Aggregate retained caches use the separate demand-grown policy below. Optional
recording SHALL not limit the lifetime of functional asset admission or normal
play. Missing output before commit SHALL retain native drawing.

#### Scenario: A consumer is slow or a late ship arrives
- **WHEN** the consumer falls behind, disconnects, or a ship arrives after an optional recording window
- **THEN** obsolete output is discarded without extending the native deadline
- **AND** late functional asset receipt remains active for the session lifetime

#### Scenario: New asset preparation is slow
- **WHEN** independent source decoding, image loading or definition parsing is still running
- **THEN** live receipt/camera/pose processing continues without waiting for the slowest preparation job
- **AND** completed jobs are revalidated against current source lifetime before admission
- **AND** engine objects and live catalogue/scene updates remain on their owning threads
- **AND** cancellation/teardown cannot publish results into a stopped or different session

### Requirement: Multi-ship behavior is explicitly enabled

The new mode SHALL remain separate from qualified player-only behavior and
the existing Remix alpha. Unsupported rendering families SHALL stay native.
Multi-ship suppression SHALL follow demonstrated additive multi-ship insertion.

#### Scenario: Start the existing player-only launcher
- **WHEN** the user starts the preserved player-only checkout
- **THEN** it retains its documented selection, timing and zero-offset replacement behavior

#### Scenario: Unsupported native effects or transparent geometry are present
- **WHEN** their source path is outside qualified ship membership
- **THEN** they remain on the existing native path without new suppression authority

### Requirement: Tactical viewport changes preserve independent native lifetime

The UE consumer SHALL adapt to tactical viewport shrink, expansion and origin
changes without requiring native target recreation. Raw export allocation epochs
SHALL be distinct from native target generations. Exact source and GPU lease
validation SHALL remain required.

#### Scenario: Fleet menu opens or UI is hidden
- **WHEN** only tactical layout changes while the independently observed native target remains unchanged
- **THEN** raw exports retire/recreate through their existing handshake while the matching native pool retains its outstanding read leases
- **AND** pending layout changes coalesce to the latest source description without stale output authorization

#### Scenario: Native resource extent or device changes too
- **WHEN** the actual native target changes during tactical layout updates
- **THEN** old native output leases drain before native resources are recreated for the new target generation
- **AND** unmatched output never suppresses original drawing

### Requirement: Asset-specific resource issues preserve ready scene participation

The consumer SHALL interpret secondary bindings using the source material activation
flag and attempt valid primary/base resources independently of optional secondary
availability. Unusable required base resources SHALL prevent only that asset's
replacement admission, preserving exact transfer and identity validation.

#### Scenario: Material has inactive secondary words
- **WHEN** source group flag 0x20 is clear and raw secondary words are nonzero
- **THEN** those words remain explicit inactive evidence rather than required texture references
- **AND** validated geometry and primary images remain eligible for base rendering

#### Scenario: One required primary is unavailable
- **WHEN** a validated matching transfer cannot prepare its required base image
- **THEN** its consumed slot is acknowledged without publishing a replacement binding
- **AND** existing ready owners and later slot generations continue while that owner stays native
- **AND** protocol/session/revision failures are not silently treated as successful asset admission

### Requirement: Retained caches grow with scene demand

Retained original-image and source-asset caches SHALL have no default aggregate
byte ceiling. Zero session limits SHALL mean demand-grown retention; positive
limits MAY explicitly opt into restricted admission. Per-file decoding, temporary
working-storage, protocol identity and hardware constraints remain independent.

#### Scenario: A valid fleet exceeds an earlier cache total
- **WHEN** individually valid new assets exceed the historical retained-cache totals
- **THEN** default source preparation and UE admission continue allocating on demand
- **AND** original source geometry and images are neither resized nor discarded solely for that total
