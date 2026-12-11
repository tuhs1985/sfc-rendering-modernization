# Configure UE appearance before launch

## Why

The validated ship replacement is deliberately unlit. Sponsor requests an actual
settings window and a calibrated lit/material/image baseline before weapon lights.
The December8 appearance-controls audit governs candidate dependencies.

## What Changes

- Add a Windows configuration window with profiles, sliders, dropdowns, checkboxes,
  numeric entries, group reset and Launch through the existing verified launcher.
- Add strict versioned launch-time profile validation/snapshot, preserving defaults
  when no profile is selected. No per-frame file parsing or source mutation.
- Add a cooked Default Lit material and configurable manual key/fill lights, base
  surface parameters, manual exposure/colour grading and basic filtering. Keep the
  proven unlit reference path available and no-profile behavior unchanged.
- Keep unqualified bloom/GI/reflection/temporal/illumination-map controls visibly
  unavailable, not fake active sliders; source light following/weapon events later.
- Preserve exact colour/depth/owner provenance, capture restoration and fallback.

## Capabilities

### New Capabilities
- `ue-appearance-profile`: launch UI and immutable appearance profiles for calibrated UE rendering.

### Modified Capabilities
None: source and output wire contracts remain unchanged.

## Impact

UE adapter/material/capture, explicit development launch tools and focused tests.
No Remix defaults, game files, engine patch, queue/timing or release change.
