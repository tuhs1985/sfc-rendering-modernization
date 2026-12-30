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

### Requirement: Isolated CPU and GPU measurements
The simulator SHALL distinguish CPU work and GPU activity from elapsed waiting and insertion intervals using bounded observations from the same measured workload, without changing graphics settings or the gate deadline.

#### Scenario: Instrumented fleet
- **WHEN** the developer enables cost measurements
- **THEN** results separate process CPU, GPU engine activity, submission, receiver fence observation and native insertion, identify missing or unreliable observations, and account for misses independently of successful frames

#### Scenario: Controlled comparison
- **WHEN** reporting scaling conclusions
- **THEN** repeat larger fleets, compare against controls with instrumentation off and similar aggregate visible area, verify owner coverage and quality, and distinguish observed costs from unproven causes

#### Scenario: Isolate the synthetic damage clock
- **WHEN** damage progression is correlated with missed tickets
- **THEN** compare the inherited workload with fixed and source-paced damage, record actual transitions, and separate optional event logging from the rendered damage without editing game settings

#### Scenario: Compare isolated damage updates
- **WHEN** a developer selects a candidate build for a matched damage comparison
- **THEN** the simulator SHALL check the local Shipping receipt and renderer digest and leave the installed build and player qualifications untouched
- **AND** verification SHALL match the full settled cycle to each owner's prepared layout, revision and requested level, reject incomplete telemetry, and distinguish timeouts from other incomplete frames
