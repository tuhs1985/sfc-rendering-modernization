## Purpose

Let artists inspect an SFC model and compare candidate artwork without starting or modifying the game.

## ADDED Requirements

### Requirement: Read-only model viewing
The inspector SHALL display supported local models with original material associations and report missing inputs without modifying source files.

#### Scenario: Inspect a ship
- **WHEN** the artist opens a supported model from a launcher or file picker
- **THEN** the whole ship is framed with controls for orbit, pan, zoom and reset
- **AND** the artist can inspect material groups, texture names and unresolved references

#### Scenario: Invalid input
- **WHEN** an unsupported model is opened while another is visible
- **THEN** the viewer explains the failure and preserves the working view

### Requirement: Reversible art comparison
The inspector SHALL support temporary artwork previews with the camera held fixed and no writes to game assets or saved appearance settings.

#### Scenario: Compare an external texture
- **WHEN** an artist selects a replacement for a material and reloads it
- **THEN** the updated and original bindings can be compared at the same angle and restored

#### Scenario: Inspect a progressive card
- **WHEN** a compatible local artwork manifest is supplied
- **THEN** the artist can inspect damage stages and available channels independently
- **AND** unsupported shading and missing companion maps are identified

#### Scenario: Exit
- **WHEN** the artist closes the inspector
- **THEN** the tool releases temporary overrides and leaves the original files and active selection unchanged

### Requirement: Independent UE inspection
The inspector SHALL support an optional UE 5.8 render from the inspection camera with a selected appearance profile and SHALL preserve files, fast preview and camera if rendering fails.

#### Scenario: Inspect original materials
- **WHEN** an artist requests a render on a supported model
- **THEN** the inspector displays UE output with the selected lighting, emission, shadow and surface controls without launching SFC

#### Scenario: Inspect applied damage
- **WHEN** an artist previews a mapped stamp
- **THEN** the renderer keeps coverage, illumination, roughness and directional relief registered through rotation, reflection and repair across supported curved geometry
- **AND** unsupported features or mappings are clearly identified

### Requirement: Persistent UE inspection
The inspector SHALL offer a live UE session independent of gameplay and preserve the still workflow.

#### Scenario: Artist adjusts a ship
- **WHEN** the artist moves the camera and changes the stamp
- **THEN** the same offscreen UE process displays both updates in the inspector, supports unrestricted orbit through both poles without rebuilding the mesh for camera motion, and ends when the inspector closes

### Requirement: Live GPU transport
The inspector SHALL retain rendered colour on the GPU on a supported adapter and keep a working preview when sharing is unavailable.

#### Scenario: Artist orbits during live inspection
- **WHEN** new poses arrive before a frame can be displayed
- **THEN** pending work remains bounded, the viewer can skip obsolete poses and the full image does not travel through CPU memory on the GPU path

### Requirement: Temporary lighting rotation
The inspector SHALL orient the model using the captured reference heading and allow joint azimuth adjustment of UE lights without writing profile changes.

#### Scenario: Artist examines the same patch under different light
- **WHEN** the artist turns UE lights and resets the slider
- **THEN** the hull and camera remain fixed, live and still lighting agree and the starting light directions return

### Requirement: Local artist automation
An MCP client SHALL be able to operate an isolated visible inspector and receive renders without taking control of other windows or editing source assets.

#### Scenario: Review two edits
- **WHEN** an artist agent loads a model and artwork, places damage, changes lighting and captures two variants
- **THEN** both images are available for comparison with their settings and the inspector remains interactive

#### Scenario: Reframe a detail
- **WHEN** the agent pans the viewport horizontally or vertically
- **THEN** the inspector moves the focus as for a mouse drag without changing the scar anchor, orbit angles or zoom
