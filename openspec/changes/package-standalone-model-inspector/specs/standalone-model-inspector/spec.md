# Standalone model inspector

## Purpose

Let artists inspect their own SFC models and artwork on a clean Windows PC without development tools or a running game.

## ADDED Requirements

### Requirement: Two portable editions

The distribution SHALL offer Full as the default Windows download with the fast viewer, MCP and UE preview, and Lite as a smaller Windows download with the fast viewer and MCP.

#### Scenario: Choose a standalone download

- **WHEN** a user extracts either ZIP by itself
- **THEN** fast viewing and MCP work without the other archive
- **AND** Full includes the matching UE runtime while Lite clearly identifies UE features as unavailable

### Requirement: Independent offline launch

The Windows x64 application SHALL start under a standard user account from a relocated folder, offline, without a repository, Codex, system Python, separately installed .NET, compiler, Unreal Editor or game installation.

#### Scenario: First launch without libraries

- **WHEN** the user starts the extracted application on a clean machine without any content configured
- **THEN** a usable empty viewer offers Open and explains how to choose local data
- **AND** no installer, build, network request or game process starts

#### Scenario: Move the application

- **WHEN** the user relocates the package to a read-only path containing spaces and Unicode characters and launches it from another working directory
- **THEN** local model inspection works and writable state stays outside the application folder

### Requirement: Read-only local inspection

The viewer SHALL preserve the existing model-inspection contracts for direct MOD open, drag and drop, local texture resolution, camera control, temporary material edits, manual stamps, repair, comparison and explicit image export.

#### Scenario: Inspect stock geometry

- **WHEN** the artist opens a triangle model, a mixed polygon model or a model with packed piece IDs
- **THEN** the fast view retains source materials, normals, UVs, winding and assembled geometry without writing to the source directory

#### Scenario: Recover from unavailable content

- **WHEN** a configured library moves, a texture is missing or a replacement MOD is malformed
- **THEN** the viewer identifies the affected input and offers a way to choose another
- **AND** a failed model replacement retains the previous usable view

### Requirement: Reversible inspection modes

Both editions SHALL offer Textured (default), Clay, Clay + Wireframe, Normals, Material ID and Break Pieces. Switching modes SHALL preserve camera, framing, visible groups, texture overrides, lighting angle, stamp placement and selected damage stage without editing input files or saved profiles.

#### Scenario: Examine shading without hull artwork
- **WHEN** an artist chooses Clay or Clay + Wireframe
- **THEN** a neutral grey surface replaces hull diffuse and illumination maps, with adjustable colour, roughness, studio light rotation and imported or faceted shading
- **AND** returning to Textured restores the previous materials and edits

#### Scenario: Inspect topology and normals
- **WHEN** a native quad with vertices 16, 3, 4 and 6 is viewed in Clay + Wireframe
- **THEN** visible triangle edges include the 16 to 4 fan diagonal and hidden edges stay occluded
- **AND** Normals shows the selected directions using a documented colour convention, handles invalid directions explicitly and tolerates degenerate faces

#### Scenario: Identify boundaries
- **WHEN** the artist selects Material ID or Break Pieces
- **THEN** stable unlit colours and a labelled legend identify each original material slot or break piece
- **AND** FCA_BRK shows four assembled pieces even where materials are shared, while a model without separate pieces reports that limitation

### Requirement: Independent clay studio

Clay and Clay + Wireframe SHALL offer independent studio lighting by default or the current profile. Studio changes SHALL preserve Textured lighting and saved profiles. Both UI and MCP SHALL expose sky strength, rotation, matte or satin presets, spotlight softness and optional UE controls for a shadow-casting spotlight and a soft ground shadow. Both shadows SHALL default off and unsupported controls SHALL report limitations.

#### Scenario: Matte studio lighting
- **WHEN** the user selects Clay or Clay + Wireframe
- **THEN** the default matte material has roughness 0.95, specular 0.10 and zero metallic
- **AND** UE uses an even neutral skylight with adjustable local shadow depth, optional rotatable sky variation, Lumen GI, reflections disabled and no direct lights except the optional spotlight

#### Scenario: Compare studio shadows
- **WHEN** the artist enables either shadow option or both and returns to Textured
- **THEN** the model, damage, framing and original profile lighting remain intact and the ground is absent
- **AND** studio settings return on switching back to Clay

### Requirement: Damage on clay

Both editions SHALL support manual stamps on clay and an independent damage visibility toggle. Full SHALL support prepared stages, registered relief, roughness and independent damage emission on UE clay, plus separate ambient occlusion and contact shadow controls on supported hardware.

#### Scenario: Compare damage and repair
- **WHEN** an artist hides and restores damage, changes prepared stages in Full or returns to manual mode
- **THEN** the manual anchor, scale, orientation and camera remain intact
- **AND** hiding damage suppresses all damage channels without clearing placement or changing stage
- **AND** repair leaves no residual damage emission, relief or roughness

### Requirement: Inspection controls through MCP

The viewer SHALL expose every inspection control to MCP, report effective settings and capabilities and associate each capture with the applied view. All 13 existing tools SHALL remain compatible.

#### Scenario: Compare matched views
- **WHEN** a client sets clay controls and immediately captures two different views in sequence
- **THEN** the UI reflects each change and each clean PNG has accompanying metadata for its actual settings and camera, including in A/B slots
- **AND** the client receives a matching frame or an explicit error, never a previous view labelled as current

#### Scenario: Unavailable or invalid controls
- **WHEN** an update contains an unknown mode, invalid range or unsupported setting together with valid settings
- **THEN** MCP rejects the entire update without changing the view or slots, and the desktop identifies unavailable features

### Requirement: Isolated automation

The packaged local MCP service SHALL preserve all 13 existing tools and argument contracts, use explicit user-approved libraries and isolate each client from other sessions.

#### Scenario: Configure a local art client

- **WHEN** the client connects and lists tools before opening a model
- **THEN** discovery works without starting a viewer or renderer and reports available capabilities
- **AND** the first valid model request opens a dedicated viewer whose comparison slots and helpers close on explicit close or disconnect

#### Scenario: Reject unauthorized access

- **WHEN** a request lacks a configured root or escapes it directly, through a link or through a referenced artwork file
- **THEN** the service rejects the request with a useful error and leaves other sessions and user files unchanged

### Requirement: Packaged UE preview

On a supported machine with the matching renderer present, the application SHALL provide independent UE stills and live preview, lighting and profile controls, manual damage, the four prepared stages and full-resolution captures without launching the game or editor.

#### Scenario: Compare prepared damage

- **WHEN** an artist loads a matching local atlas and selects Pristine, Light, Medium and Heavy
- **THEN** live stage changes reuse the resident scene and retain camera and lighting
- **AND** a requested capture corresponds to the selected model, stage, view and resolution, and returning to manual mode restores earlier edits

#### Scenario: Detect an invalid atlas

- **WHEN** an atlas is incomplete, belongs to another source or changes during loading
- **THEN** the viewer rejects it explicitly and never labels manual or stale artwork as the requested stage

#### Scenario: Renderer unavailable or interrupted

- **WHEN** the renderer is absent, incompatible, fails to start or exits unexpectedly
- **THEN** fast inspection remains usable, the reason and recovery action are visible, and MCP requests for unavailable output return errors without substituting fast images

### Requirement: Safe package lifecycle

The distribution SHALL identify its version, supported components and required prerequisites, exclude private inputs and developer tools, and preserve user content and settings across updates, rollback and removal.

#### Scenario: Side-by-side upgrade

- **WHEN** a new version fails verification or the artist switches back to a previous version
- **THEN** the previous installation remains runnable with its matching renderer, saved preferences, libraries and captures intact
- **AND** no active art client configuration or game file is rewritten

#### Scenario: Clean distribution check

- **WHEN** a release candidate is inspected before distribution
- **THEN** a manifest identifies the build, files, checksums and notices, and no proprietary game assets, private profiles, local captures or development checkout are required or bundled
