## Why

Artists need to see how new textures sit on a real SFC hull without playing a mission or changing installed artwork. The existing editor preview supports orbit and damage inspection on prepared fixtures. Opening arbitrary disk models and inspecting external artwork remains unverified.

## What Changes

- Add a separate, development-only model inspector with a local launch command, file selection, orbit, zoom, framing and an asset summary.
- Preview temporary texture replacements and compare the same view against original materials. Accept explicit artwork paths from the separate art project.
- Start with a textured FCA and a second hull. Add damage progression and optional channel inspection after the basic model view works.
- Exclude game injection, editing original files, mesh export, live launcher changes and automatic art publication.

## Capabilities

### New Capabilities

- `model-inspection` covers offline model viewing and reversible material comparisons.

### Modified Capabilities

None.

## Impact

Development tooling and a local inspection input contract only. Keep the reusable model data independent of the preview backend. No public SDK, runtime protocol or alpha package changes. The art proposal and uncommitted damage readers live in separate worktrees. Neither is an installed dependency.

## Approved extension, Phase 4

Use the existing UE 5.8 backend for on-demand artwork inspection. Include selected appearance profiles, ray-traced shadows, emissive and Lumen controls, damage roughness, normal detail and curved mapping. Preserve fast local inspection and all original assets. Do not connect to SFC or change shipping behavior.

Add an optional persistent UE 5.8 preview alongside still rendering in the standalone inspector.

Improve interactive camera response with GPU sharing, using the current embedded transport as the comparison and fallback.

Expose the inspector to a local art agent over opt-in MCP stdio for visual review.

Support native MOD polygons in offline desktop and MCP inspection through the shared disk reader. Keep the existing triangle interface and model library restrictions.

Decode the packed vertex and piece fields in FCA_BRK.MOD for assembled static inspection. Keep the existing MCP boundary and the previous mixed-polygon work.
