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

### Requirement: UE owns presentation from startup

The opt-in UE-first trial SHALL show a fullscreen UE loading view before the verified native child runs. It SHALL keep the game available for independent recovery, isolate all display changes to the paired session and preserve the original handoff and ordinary launch paths.

#### Scenario: The native game activates before graphics initialization

- **WHEN** the verified child creates its top-level game window and requests activation before the first graphics device
- **THEN** the startup guard SHALL apply at creation on that child's UI thread only
- **AND** a native foreground event before the first source image SHALL count as a takeover even when the host stops on the same sample
- **AND** a vacant foreground after a veto MAY be offered back to the loading host once, without overriding another application or enabling premature input
- **AND** a missed creation, launch cancellation or failed return SHALL leave the original game available without continuing to claim focus

#### Scenario: A separate diagnostic briefly grants the verified child focus

- **WHEN** the operator selects the brief focus experiment and the first game image has stalled for two seconds under UE
- **THEN** UE MAY give the verified child one opportunity to acquire Windows focus behind its visible fullscreen loading panel for up to one second within the existing startup budget
- **AND** the launcher SHALL warn about direct keyboard input and the bridge SHALL forward no input during this interval
- **AND** only the participating foreground child MAY offer focus back once after another game presentation
- **AND** the bridge SHALL verify foreground UE, a new game image after return and matching clients before enabling input
- **AND** timeout, unexpected activation, a lost peer or a switch away SHALL end the experiment without taking focus from another application
- **AND** results SHALL distinguish the temporary grant from unrestricted takeovers and from a strict UE-first pass

#### Scenario: Native startup requests fullscreen

- **WHEN** the verified game creates a probe surface, initializes the game image and requests fullscreen
- **THEN** UE remains the visible presenter without a native click, an Alt+Tab or repeated foreground requests
- **AND** only the paired game's real output is eligible for emulated fullscreen
- **AND** input begins only with a qualified image, matching client geometry and foreground UE

#### Scenario: The client loads between its first two images

- **WHEN** the operator explicitly requests the UE-first loading check and the second native image takes longer than two seconds
- **THEN** UE SHALL keep a visible loading view within the original startup budget without counting it as new game output or forwarding input
- **AND** the ordinary two-second image watchdog SHALL apply after the second distinct image and on every unmodified control run
- **AND** cancellation, lost focus during loading, peer failure or startup timeout SHALL retain an independent native recovery path

#### Scenario: A menu action precedes a pause in native output

- **WHEN** the operator explicitly adds the transition check to the brief focus diagnostic and a healthy, fully displayed stream stops after a recent completed selection
- **THEN** the two-second watchdog SHALL replace the stale game image with a waiting view, release held controls and suspend forwarding without requesting focus
- **AND** only two distinct, validated new game images and aligned, focused clients SHALL enable input again
- **AND** cancellation, a lost foreground or client, invalid transport, another stale image or twelve seconds from the last image before the gap SHALL end the wait without extending it
- **AND** the trial SHALL report wait outputs separately, preserve the ordinary stall response for unrelated gaps and never infer a mission reset or change a ship deadline from a pause

#### Scenario: The display cannot be established or is lost

- **WHEN** either peer or the controller fails, the game cannot keep drawing or the trial cannot match the display
- **THEN** it declines startup before gameplay or releases controls and restores visible native operation without waiting for another frame
- **AND** no unrelated window is activated, hidden or moved by recovery

#### Scenario: Switching applications during UE-first play
- **WHEN** the verified native game supplies the fullscreen UE-first session
- **THEN** only UE SHALL represent the game in Alt+Tab during pairing
- **AND** SFC SHALL keep drawing and receiving authorized input while a native return restores its original task-switching behavior without waiting for a new image
- **AND** ordinary play, staged C and unrelated windows SHALL retain their own task-switching behavior

#### Scenario: Native activation during exit
- **WHEN** SFC becomes foreground after UE-first controls were armed
- **THEN** input forwarding SHALL stop immediately
- **AND** the report MAY classify a single terminal focus event as shutdown only with a matching source teardown, a timely verified normal child exit and no intervening native play or other fault
- **AND** an unexpected takeover, a startup failure or a later manual quit SHALL remain distinguishable from normal shutdown

### Requirement: Input stays with the active game

The paired session SHALL deliver each intended game action once to SFC, preserve ordinary control behavior and stop forwarding game input when focus leaves the session.

#### Scenario: Controls and focus

- **WHEN** the player types in a menu, selects a target, drags, zooms, uses a hotkey and switches applications while holding a control
- **THEN** each action reaches the intended control once and the held control is released
- **AND** switching back restores normal input without a stuck action, duplicated cursor or commands issued while another application had focus

### Requirement: Coherent enhanced frames

Enhanced presentation SHALL combine only content from the same scene, view and game instant. It SHALL retain native depth ordering, UI readability and the selected ship quality. It SHALL never display a missing or duplicate hull as the result of a partial replacement.

#### Scenario: Calibrated ship appearance survives the presentation change

- **WHEN** phase 5.1 establishes the visual references for paired composition
- **THEN** the evaluation SHALL use successful direct UE ship replacements from prior calibrated runs (A) as the ship appearance baseline and require equivalent or better quality without retuning
- **AND** it SHALL compare native scenery, foreground ordering, effects and UI against matched native controls (B) and verify the complete current native fallback remains intact
- **AND** if a matched UE image is missing or a replacement cannot be confirmed, the evaluation SHALL mark that comparison unverified until a matched reference is available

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
