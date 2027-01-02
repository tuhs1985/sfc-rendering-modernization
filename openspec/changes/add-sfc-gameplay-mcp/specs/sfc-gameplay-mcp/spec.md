# Spec Delta

## Purpose

Let local development clients repeat SFC gameplay checks and correlate authorized actions with game images and measured rendering results. Preserve the [project requirements](../../../../../docs/requirements/README.md) and the player's control of the session.

## ADDED Requirements

### Requirement: Explicit test session ownership

The gameplay MCP SHALL default to observation, publish the capabilities of the selected source and confine live operations to one explicitly selected, verified local single-player test session. Starting the server SHALL leave games, saved settings, the inspector and ordinary play untouched.

#### Scenario: Open a saved trial
- **WHEN** a client selects a retained run
- **THEN** the server allows only evidence queries supported by that run and starts no game or renderer

#### Scenario: Request live access
- **WHEN** a client requests a test launch or connection
- **THEN** the server requires explicit trial authorization, successful preflight and a matching session identity before granting access
- **AND** it rejects an unrelated process, normal play, an unverified copy or a second controller without sending input

### Requirement: Traceable game observations

The server SHALL identify each observation by source, session, mission when known, frame or sample time, and freshness. It SHALL distinguish rendered observations from inferred state and identify missing, repeated, stale or unmatched data. It SHALL expose only game content.

#### Scenario: Inspect a tactical view
- **WHEN** the client requests an image, visible ships, camera and performance
- **THEN** it can identify the image stage, extent, viewport and corresponding observed owner identities, poses and available damage evidence
- **AND** the response flags unmatched samples and distinguishes current game images from repeats and loading panels

#### Scenario: Ask for information outside the capture
- **WHEN** a client requests a screenshot from a counters-only replay, hidden simulation state or an unavailable camera view
- **THEN** the server reports the limitation without substituting desktop pixels, a different frame or invented values

### Requirement: Reuse gameplay recordings

Development trials SHALL assess previously recorded or already planned evidence before requiring another gameplay run. Each authorized gameplay recording SHALL receive a documented reuse decision. The offline reader SHALL accept only reviewed, closed, identity-verified recordings and preserve the original test conditions.

#### Scenario: Reuse a translated work capture
- **WHEN** a reviewed native work run is selected by approved ID
- **THEN** a client can relate the camera, submitted ships, viewport, measured distance and recorded graphics attempts to the same verified native interval
- **AND** menus without ship observations remain separate, and unknown actions, pixels, clock joins and GPU results are never invented
- **AND** the server requires no live game, desktop input, change to settings or additional in-game recording

#### Scenario: A recording cannot answer a question
- **WHEN** clocks disagree, recovery is incomplete, a stream changes or the question requires an absent signal
- **THEN** the reader refuses invalid evidence or reports an unavailable channel as appropriate
- **AND** the run record identifies the gap and why a separate check is needed before asking for more gameplay

### Requirement: Bounded and revocable game control

Each input action SHALL require control enabled for this session, a fresh matching view, a qualified focused game route and a valid action identity. The server SHALL deliver an accepted action at most once and distinguish delivery from a verified game response. It SHALL never send system shortcuts or direct input to the desktop.

#### Scenario: Click a menu and retry
- **WHEN** a client selects a menu control in a qualified frame and retries the same request after a lost reply
- **THEN** the game receives at most one click and the client can recover the action status
- **AND** the server reports an unconfirmed result if no fresh observation establishes the expected transition within the bound

#### Scenario: Display or control changes
- **WHEN** the player takes over, another app gains focus, the view changes dimensions, a mission changes, the client disconnects or the game stops advancing
- **THEN** pending actions are cancelled and any held input is released on the original verified route where available
- **AND** stale commands stay invalid and resuming control requires a fresh view and explicit rearming

### Requirement: Repeatable gameplay evidence

A trial SHALL correlate bounded actions, fresh observations and measured results for each mission. It SHALL separate native-only display, enhanced admission and visible outcomes. Incomplete evidence SHALL remain unresolved.

#### Scenario: Forfeit and start again
- **WHEN** a test follows an FCA at maximum zoom before and after damage, pulls back, forfeits and starts a second skirmish in the same process
- **THEN** the report separates both missions, any focus interruptions, fresh frame intervals, available GPU clocks, deadline misses and fallback streaks
- **AND** it checks each enhanced startup allowance from actual counted requests and leaves enhanced timing unverified for native-only runs

#### Scenario: A skirmish diverges
- **WHEN** the expected target, damage stage or next menu cannot be verified before the trial limit
- **THEN** the server stops further actions, returns the last reliable observation and records the unresolved step without claiming success

### Requirement: Preserve normal play and recovery

The MCP SHALL preserve graphics quality, the existing 50 ms first second per mission and 33.33 ms steady deadline, normal recovery and the existing evidence limits. It SHALL be optional development tooling with no player dependency. Slow clients SHALL never hold up the game.

#### Scenario: The observer falls behind
- **WHEN** the client stops reading or the capture budget fills
- **THEN** diagnostics are bounded and omissions identified while game presentation and native fallback continue independently

#### Scenario: End the test
- **WHEN** a run ends or the MCP fails
- **THEN** the player retains a usable game or the existing recovery path, and cleanup touches only owned helpers and temporary test state
- **AND** restoration is verified after game exit and ordinary play remains available without the server
