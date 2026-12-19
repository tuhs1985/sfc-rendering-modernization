## Purpose

Provide reliable development access to Unreal while preserving SFC inspection and independent [rendering qualification](../../../../../docs/requirements/README.md).

## ADDED Requirements

### Requirement: Verified editor connection

The workflow SHALL use one local SFC editor connection and verify the project and engine before changing editor state.

#### Scenario: Editor restarts

- **WHEN** the intended editor reopens
- **THEN** a client can reconnect, verify the target and rediscover tools without duplicate registration

#### Scenario: Wrong or unavailable editor

- **WHEN** the endpoint is unavailable, ambiguous or serves another project
- **THEN** the workflow reports the problem and makes no editor changes

### Requirement: Evidence before retirement

The workflow SHALL preserve unattended testing, failure reporting and reproducible evidence when consolidating interactive operations.

#### Scenario: Native replacement evaluated

- **WHEN** a client operation is proposed for retirement
- **THEN** equivalent results and failures must be demonstrated on matching inputs or the existing operation remains available

#### Scenario: Missing optional tool

- **WHEN** a requested tool is unavailable
- **THEN** the result identifies the missing capability without blocking unrelated tests

### Requirement: SFC preview fidelity

Preview comparisons SHALL identify damage source and stage and preserve saved profiles and original assets.

#### Scenario: Original-only editor preview

- **WHEN** an atlas layout is requested from an original-only preview
- **THEN** the developer is directed to inspector atlas playback without claiming visual parity

#### Scenario: Matched FCA previews

- **WHEN** identical scene, camera, lighting and damage inputs are available
- **THEN** both outputs can be compared using recorded input identities and any differences are reported

### Requirement: Discoverable guidance

The workflow SHALL expose stable SFC conventions with references to their authoritative sources.

#### Scenario: Fresh client

- **WHEN** a new session requests SFC rendering guidance
- **THEN** it can discover coordinate, material, damage and verification conventions independently of chat history

### Requirement: Player independence

Gameplay and packaged checks SHALL remain independent of editor automation and Codex.

#### Scenario: Editor closed

- **WHEN** normal play starts without the editor connection
- **THEN** existing startup prerequisites remain unchanged and no editor service or diagnostic recording starts
