# UE paired presentation

## Purpose

Let a player use a single fullscreen UE window while the original SFC game runs the session. Preserve the [gameplay, performance and UI requirements](../../../../../docs/requirements/README.md) and allow direct comparison with the [existing presentation path](../../../../../docs/runs/2026-12-30-extreme-zoom.md#single-mission-regression).

## ADDED Requirements

### Requirement: Explicit presentation choice

The wrapper SHALL make paired presentation an opt-in experiment with an unchanged route back to normal play. It SHALL preserve the accepted installation, user profiles, driver settings, prepared assets and ordinary launcher defaults.

#### Scenario: Ordinary launch after a trial

- **WHEN** the player starts the ordinary untimed launcher after a paired trial
- **THEN** SFC presents through the existing path with the saved appearance and original recording policy
- **AND** no experiment helper, GPU vendor setting, editor or additional diagnostic tool is required

#### Scenario: Incompatible presentation path

- **WHEN** the candidate cannot establish a compatible display or recoverable session
- **THEN** it declines the trial with a specific reason and leaves native presentation available
- **AND** it preserves the player's settings and the original installation

### Requirement: One visible game session

The paired path SHALL present one fullscreen game window and preserve original simulation, mission state, menus, audio and readable tactical UI. Its native-image mode SHALL display SFC content with ship replacement disabled.

#### Scenario: Native reference reaches the screen

- **WHEN** the player proceeds from startup through menus into combat in native-image mode
- **THEN** the displayed scene follows the original game through camera changes with one audible game session
- **AND** the native ships, text, cursor and overlays retain the reference framing, contrast and ordering
- **AND** the game continues to advance while UE owns the foreground

#### Scenario: Changing the tactical view

- **WHEN** the player opens the fleet panel, hides the UI, restores it or changes the output size
- **THEN** the scene, pointer, targeting positions and text follow the corresponding game viewport without clipping, stretching or residual pixels

### Requirement: Input stays with the active game

The paired session SHALL deliver each intended game action once to SFC, preserve ordinary control behavior and stop forwarding game input when focus leaves the session.

#### Scenario: Controls and focus

- **WHEN** the player types in a menu, selects a target, drags, zooms, uses a hotkey and switches applications while holding a control
- **THEN** each action reaches the intended control once and the held control is released
- **AND** switching back restores normal input without a stuck action, duplicated cursor or commands issued while another application had focus

### Requirement: Coherent enhanced frames

Enhanced presentation SHALL combine only content from the same scene, view and game instant. It SHALL retain native depth ordering, UI readability and the selected ship quality. It SHALL never display a missing or duplicate hull as the result of a partial replacement.

#### Scenario: Interleaved native and enhanced content

- **WHEN** an enhanced ship crosses another ship during weapons fire, shield hits, damage, destruction or a camera turn
- **THEN** foreground and background effects retain the correct occlusion and the player sees one representation of each ship or piece
- **AND** targeting indicators, pause text and the tactical interface remain in their intended layers

#### Scenario: A matching contribution is unavailable

- **WHEN** a ship contribution is late, partial, from a previous view or from a different session
- **THEN** the presenter rejects that contribution and uses a complete matching native image when available
- **AND** if no complete current image is available it records the missed presentation and recovers without splicing mismatched images or hiding a stall as a success

### Requirement: Bounded timing and mission isolation

The trial SHALL keep the 50 ms startup allowance for the first second of each mission and the existing 33.33 ms steady allowance thereafter. Presentation SHALL respect the original frame start across handoffs and SHALL discard stale mission state.

#### Scenario: Pause and mission transition

- **WHEN** the player pauses, changes focus or resizes within a mission, then exits to the menu and starts another mission in the same SFC process
- **THEN** only the fresh mission rearms the startup allowance after the first mission
- **AND** each window returns to the steady limit after one second with no additional allowance for another handoff
- **AND** no ship, damage, input or image from the first mission appears in the second

### Requirement: Safe return to native play

The trial SHALL provide an accessible exit and recover safely from loss of a process, graphics device or frame source. It SHALL leave a playable native session or a clearly explained, recoverable stop.

#### Scenario: Host loss with SFC still running

- **WHEN** UE exits unexpectedly or stops producing a usable display
- **THEN** the player can regain a visible, controllable SFC window or safely end the trial
- **AND** recovery leaves unrelated applications alone and restores test-copy files only after SFC exits

#### Scenario: Normal shutdown and retry

- **WHEN** the game exits and the player starts another session
- **THEN** no old input capture, experiment window, shared frame or trial-only setting carries over

### Requirement: Comparable evidence before adoption

The evaluation SHALL compare the native and paired paths under matched gameplay and quality settings. It SHALL distinguish source frames, presented images, repeats, fallback and input delay, with a separate sponsor decision before any change to the default.

#### Scenario: Better clocks with stale output

- **WHEN** a candidate raises GPU clocks or reported presentation rate by repeating old images, delaying controls or reducing visual quality
- **THEN** the report exposes the trade-off and withholds acceptance
- **AND** missing or unverified gameplay results stay open independently of offline and packaged results
