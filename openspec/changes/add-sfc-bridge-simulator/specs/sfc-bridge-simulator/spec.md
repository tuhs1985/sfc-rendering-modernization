# Bridge simulator

## Purpose

Provide repeatable offline rendering workloads using the existing SFC bridge and local captures.

## ADDED Requirements

### Requirement: Recorded pose playback
The simulator SHALL replay recorded pose and camera updates with their relative timing through an isolated bridge and report the measured interval and playback fidelity.

#### Scenario: Valid source
- **WHEN** a matching local mesh and timed source rows are selected
- **THEN** the bridge consumes the recorded transforms in source order with fresh session identities and reports progression

#### Scenario: Invalid source
- **WHEN** identity, timing, size or geometry integrity checks fail
- **THEN** playback rejects the input before submitting it to UE

### Requirement: Reproducible scale comparison
The simulator SHALL run bounded synthetic fleets at 1, 2, 4, 8, 16, 32 and 64 owners and identify missing coverage and timing failures.

#### Scenario: Fleet sweep
- **WHEN** a developer runs the sweep
- **THEN** each count reports first full admission, steady frame timing, missed requests and actual membership or an explicit failure

### Requirement: Isolated evidence
The simulator SHALL protect user settings, qualification receipts and the game and separate synthetic conclusions from gameplay evidence.

#### Scenario: Diagnostic execution
- **WHEN** a trial completes or fails
- **THEN** its results stay in a distinct local diagnostic directory and the simulator neither launches SFC nor promotes a player qualification
