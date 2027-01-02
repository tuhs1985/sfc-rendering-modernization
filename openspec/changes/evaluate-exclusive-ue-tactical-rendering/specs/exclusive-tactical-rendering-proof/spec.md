# Exclusive tactical rendering proof

## Purpose

Establish whether SFC can supply a tactical scene with native world rasterization suppressed and whether UE can reconstruct the recorded encounter with the original interface.

## ADDED Requirements

### Requirement: Independent scene continuity
The proof SHALL deliver a coherent camera, viewport, visibility set, resource revisions and frame identity independent of ship count.

#### Scenario: Empty view and return
- **WHEN** the last visible ship leaves, the camera moves, the viewport changes and a ship returns
- **THEN** valid empty frames advance with the current view and the eligible returning ship appears exactly once without concealed or retired objects

#### Scenario: A ship draws before its asset is ready
- **WHEN** a ship is submitted after a roster snapshot or before the renderer has its asset
- **THEN** retain its current submission identity and available transform independently of asset readiness, distinguish unpublished, unsampled and waiting owners, and mark unresolved visibility incomplete without reusing an older pose

#### Scenario: Fleet recording reaches a diagnostic limit
- **WHEN** a fleet exceeds a bounded diagnostic stream or a stream cannot be saved
- **THEN** the passive recorder retains independent evidence after exit, identifies missing or dropped records and refuses to qualify incomplete visibility
- **AND** repeated submissions stay distinct from unique owner IDs, with no change to production capacity, presentation or asset pacing

#### Scenario: A visible formation shares an owner
- **WHEN** a frame contains several independently submitted positions for one current owner
- **THEN** keep the owner and its revision unique and retain each confirmed primary draw in submission order with its current transform and frame-local ordinal
- **AND** reject duplicate owner definitions, ambiguous repeated draws, incomplete membership, stale or contradictory identity and unsupported versions
- **AND** never use a roster position as evidence of a draw, carry a departed position forward or infer a persistent fighter ID from order

#### Scenario: Two battles share one game session
- **WHEN** a passive capture spans Forfeit and a second battle
- **THEN** require retirement of the first roster, fresh owners in the second and separate, ordered camera and display records
- **AND** keep the menu outside the tactical intervals, reject earlier owners or fragment parents and never count a gap, pause, resize or device change alone as a mission
- **AND** report offline startup timing separately from the enhanced live admission deadlines

#### Scenario: Missing or incompatible inputs
- **WHEN** a record is missing, incomplete, incompatible, stale or crosses a mission or device boundary
- **THEN** the consumer reports the cause, rejects invalid state and distinguishes the failure from a valid empty view

### Requirement: Independent live suppression
Experiment B SHALL demonstrate continued SFC simulation and scene production with native tactical world rasterization suppressed after offline and packaged recovery checks pass.

#### Scenario: Multiple producers in one submission
- **WHEN** clipping, a material change or an inline drain splits or combines owners during a traversal
- **THEN** the passive observer distinguishes skipped, empty, failed and successfully appended ranges, including pending work from earlier producers and separate material passes
- **AND** the reviewer requires observed device results, attachment and resource generations, preserved preparation for later consumers and independent execution evidence before omission
- **AND** the game retains the single traversal that updates selection, effects and UI even when the trial later excludes world rasterization

#### Scenario: Matched control and trial
- **WHEN** the same encounter milestones are exercised with native world drawing enabled and suppressed
- **THEN** the trial preserves camera updates, visibility, targeting, clicks, combat progression and mission transitions
- **AND** a pass requires corroborated evidence of zero executed native world draws including hidden targets and no unclassified work during exclusive intervals

#### Scenario: Unsafe or incomplete frame
- **WHEN** a mixed operation cannot be separated, a world dependency is unknown, a timeout occurs or control is lost
- **THEN** the trial records the failure, discards incomplete presentation and safely returns to a complete native frame or ends with verified recovery

#### Scenario: Repeated placement and storage under a stable framework
- **WHEN** one owner submits multiple placements or the back image changes without a device change
- **THEN** the evidence distinguishes each accepted placement and image lifetime through the device result and CPU writes
- **AND** unknown state, lost observations, or a stale mapping prevent qualification even when the outer call returns success

### Requirement: Independent world reconstruction
Experiment A SHALL reproduce the recorded encounter in UE without native world image inputs and account for every visible family in the reference.

#### Scenario: First independent ship view
- **WHEN** a closed native observation supplies primary placements and a camera before suppression is ready
- **THEN** exercise the real UE renderer on cleared targets using the matched model revisions, view, projection and viewport without requiring another live run or MCP control
- **AND** save reviewable output, distinguish missing inputs from empty space and report incomplete world or interface coverage separately from the full encounter verdict

#### Scenario: Recorded battle
- **WHEN** the camera moves through firing, shield impact, damage and destruction
- **THEN** UE shows the correct environment, ships, ordered effects and fragments at matched milestones without native world colour, masks or depth
- **AND** missing or unclassified contributions prevent a pass

#### Scenario: Reference isolation
- **WHEN** the comparison harness varies withheld native world images while the recorded inputs stay fixed
- **THEN** the reconstructed world is independent of those images and the input inventory identifies the origin of every contribution

### Requirement: Original interface continuity
The proof SHALL preserve SFC interface behaviour and alignment over changing destinations and through transitions.

#### Scenario: Changing destination
- **WHEN** the underlying image changes during pause, targeting, grid, HUD and fleet panel transitions
- **THEN** original UI operations produce the expected output on each destination with correct viewport alignment and no embedded native world pixels

#### Scenario: Destination-dependent drawing and lifetime
- **WHEN** a CPU edit can leave an old packed value unchanged or a mapped resource crosses the last display
- **THEN** preserve the original operation and its order on the intended background, including earlier 3D UI, cache and cursor work
- **AND** distinguish logical locks, physical access and translated map lifetimes from initialization through shutdown
- **AND** unexplained writes, unmatched boundaries or missing evidence preclude qualification

#### Scenario: Return to menus
- **WHEN** the player forfeits, enters a second mission and exits
- **THEN** input reaches the intended view with correct cursor alignment and the new mission excludes all retired state

### Requirement: Long-term graphics compatibility decision
The evaluation SHALL report DxWrapper suitability for SFC's legacy graphics duties independently of the immediate need for translation support and the feasibility of dual rendering.

#### Scenario: Exclusive proof succeeds with the current provider
- **WHEN** both experiments succeed without using DxWrapper
- **THEN** architecture review still includes the DxWrapper compatibility evaluation, comparative costs, maintenance findings, recovery evidence and dependency disposition

#### Scenario: An experiment stops or uses DxWrapper early
- **WHEN** an experiment fails, remains inconclusive or requires a translator intervention
- **THEN** the review accounts for every remaining compatibility check, identifies blocked evidence and distinguishes early fixture results from full compatibility
- **AND** neither an early intervention nor the recommendation changes the default provider

### Requirement: Connected passive observation

The dedicated diagnostic SHALL preserve native rendering, input and settings, record source and translated evidence independently and refuse to certify visibility or omission from observer success alone.

#### Scenario: One native control supplies multiple observations
- **WHEN** the operator explicitly runs the qualified diagnostic on the pinned test copy
- **THEN** the session links the source record, original scene, translated work and passive MCP evidence to the same run and distinguishes observed outcomes from unresolved operations
- **AND** coverage gaps, lost records, changed inputs and incomplete shutdown cannot pass the separation gate

#### Scenario: Offline or normal launch
- **WHEN** the diagnostic runs without an explicit launch request or the normal launcher is used
- **THEN** neither path enables the new observer in a running game

### Requirement: Incremental live integration

The experimental pathway SHALL test a minimal live battle before completing optional effect coverage and SHALL retain the existing replacement path for rollback.

#### Scenario: First integrated view
- **WHEN** the narrow suppression and recovery checks pass and the supervised trial is authorized
- **THEN** connect the matching camera, ships, lighting and environment to UE with SFC simulation and interface active
- **AND** record missing visuals separately from unsafe or unknown dependencies, which still require recovery
- **AND** compare delivery, flicker and frame costs against replacement before restoring effect families incrementally
- **AND** retain separate A and B verdicts and the required DxWrapper evaluation even if the integrated trial stops early

### Requirement: Comparable evidence and isolation
The evaluation SHALL preserve settings, existing quality and deadlines, isolate the proof from normal play and report both outcomes independently.

#### Scenario: Timing and recovery
- **WHEN** a second mission starts or the trial ends
- **THEN** timing evidence distinguishes the 50 ms first second of each qualified mission from the 33.33 ms steady deadline and reports all misses
- **AND** exit checks establish restoration of test files, input, focus and settings

#### Scenario: Proof review
- **WHEN** either experiment completes or encounters a blocker
- **THEN** the report identifies pass, fail or inconclusive evidence for each experiment, all unresolved dependencies, retained controls and a disposition for each affected component
- **AND** combined live performance, default selection and component removal require separate evidence and approval
