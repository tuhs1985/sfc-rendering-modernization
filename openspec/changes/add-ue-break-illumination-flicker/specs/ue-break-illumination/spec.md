# Spec Delta

## Purpose

Keep destruction readable under REQ-VIS-001 of the [capability requirements](../../../../../docs/requirements/Starfleet%20Command%20Rendering%20Modernization%20Capability%20Requirements.md). Extend the existing [ship integration behavior](../../../complete-ue-ship-integration/specs/ue-ship-integration/spec.md) for qualified UE breakup only.

## ADDED Requirements

### Requirement: Qualified breakup starts one power failure

When enabled, the renderer SHALL start one bounded electrical failure sequence per destroyed ship on its first renderable, positively linked BRK fragment. It SHALL preserve normal native fallback and never delay the intact-to-fragment handoff.

#### Scenario: Destruction with staggered pieces

- **WHEN** several pieces arrive at different times for the same destroyed ship
- **THEN** the first shows a surge, subsequent pieces join the current phase, and neither a later texture binding nor a visibility change restarts the effect
- **AND** a piece arriving after blackout starts dark

#### Scenario: No confirmed destruction

- **WHEN** a ship takes heavy damage, repairs, cloaks, leaves view or retires without a qualified fragment, or the parent relationship is ambiguous
- **THEN** no electrical failure is inferred and ordinary drawing remains available

### Requirement: Hull emission fails independently

The effect SHALL modulate only existing ship illumination, respecting its color, coverage and enablement. It SHALL leave damage heat, other material inputs and unrelated lights unchanged.

#### Scenario: Powered debris with glowing breaches

- **WHEN** an illuminated ship breaks up with emissive damage
- **THEN** ship illumination may surge up to the configured peak, flicker irregularly and extinguish by the configured deadline
- **AND** damage emission retains its calibrated contribution throughout, including after blackout

#### Scenario: Multiple maps and owners

- **WHEN** two ships using the same model break apart while another survives
- **THEN** different illumination maps can fail at different times, the same map stays synchronized across sibling fragments, each destruction has independent timing and the survivor is unaffected
- **AND** missing or disabled illumination never produces new light

### Requirement: Optional tuning and lifecycle

Appearance SHALL offer enablement, peak multiplier, flicker rate and shutdown duration without modifying existing saved settings unless explicitly saved. The effect SHALL be off for profiles without these controls.

#### Scenario: Calibration and reset

- **WHEN** a player previews changes, disables the effect or starts another mission
- **THEN** disabling restores ordinary illumination, a new mission inherits no failure state, and unsaved tuning leaves the saved profile unchanged

#### Scenario: Paused destruction

- **WHEN** a player pauses during breakup and resumes
- **THEN** the visible phase remains fixed during pause and resumes without a second surge or wall-clock catch-up
