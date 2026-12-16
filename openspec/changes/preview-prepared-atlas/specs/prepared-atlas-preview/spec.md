## Purpose
Inspect prepared progressive damage independently of gameplay and manual artwork.

## ADDED Requirements

### Requirement: Prepared atlas stages
The inspector SHALL validate the selected hull and prepared sheets, preserve manual edits and show pristine through heavy with gameplay scar ages, UE relief, roughness and independent emission.

#### Scenario: Inspect and return
- **WHEN** the artist selects Pristine, Light, Medium or Heavy and returns to manual mode
- **THEN** the view and manual placement remain available

#### Scenario: Resident stage switch
- **WHEN** only the damage stage changes in live UE
- **THEN** the inspector reuses the GPU lookup, sheets and mesh, and acknowledges the matching frame without reloading the scene

#### Scenario: Invalid binding
- **WHEN** prepared data is absent or mismatched
- **THEN** report the failure without presenting fallback art as prepared damage

### Requirement: Repeatable screenshots
The local MCP SHALL expose atlas state and integer stage selection and save clean full-resolution PNGs from matching UE renders.

#### Scenario: Stage comparison
- **WHEN** the user selects a stage and requests a capture
- **THEN** the result identifies that stage and uses the current camera and lighting after rendering completes
