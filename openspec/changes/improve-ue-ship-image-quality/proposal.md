# Proposal

## Why

The December 22 side-by-side check found comparable outlines and clearer interior detail on dgVoodoo. Target visibly better still and moving imagery than that baseline. Audit the full path before further AA implementation.
Replacement ships have jagged outlines and fine markings shimmer. The first scaled gameplay check showed smoother outlines but visible steps remain. UE capture AA is disabled. The current return path already uses sample coverage at higher scales.

## What Changes

- Follow up the FCA saucer review with a reversible offline depth blend for internal creases. Review evidence before staging any player or inspector change.
- Long term, own rendering and presentation without requiring dgVoodoo2 or ReShade. Retain compatibility with either or both. Current launch prerequisites stay in force until the replacement path qualifies separately.
- Add optional spatial supersampling and coverage-aware insertion for UE ships.
- Retain optional depth-checked triangle coverage for outlines and overlapping parts independently of scale. Evaluate complementary SMAA on interior edges, shading and fine markings using matched player output.
- Investigate coverage-aware box and tent downsampling before SMAA. Keep the existing resolve available.
- Extend mip filtering and anisotropy with bounded texture mip bias, specular anti-aliasing, adaptive sharpening and shadow quality presets. Qualify each separately. Defer tone mapping to a separate review and preserve calibrated lighting.
- Expose presets and individual controls in the compiled player and mirror applicable changes in the inspector. Preserve existing profiles.
- With triangle coverage established, test internal SMAA first, then revisit UE native TAA and its motion and history requirements, then NVIDIA DLAA and AMD FSR Native AA. Compare qualified combinations across the whole ship in motion before choosing controls. Require offline evidence and review before staging. Vendor installation and production rollout require separate approval. Keep whole-scene rendering and SFC settings outside this change.

## Capabilities

### New Capabilities
- `ue-ship-image-quality` — optional ship rendering quality from player profile through native insertion.

### Modified Capabilities
None.

## Impact
UE capture, private GPU bridge, D3D11 insertion, appearance contract, inspector, launcher and qualification. GPU headroom and mixed-owner edge handling require measurement.

## Vendor trials after 3H.1

Reopen vendor native AA after the spatial comparison. Test NVIDIA DLAA first and AMD FSR Native AA second before requesting gameplay acceptance.

Audit the temporal integration before deciding on gameplay acceptance. Include conversion, history and the source of dark boundaries.

## First standalone scope after 3W

Ship modernization is the first release. Keep SFC responsible for the simulation, scenery, visible effects and UI. Retain 200% Adaptive with Triangle Coverage as the quality reference without changing saved defaults. After the completed DLAA edge-colour study, evaluate DLSS Super Resolution then FSR Super Resolution offline for faster ship delivery at comparable quality. Coordinate the results with the pending flicker checkout. Frame generation and vendor rollout stay out of scope. Proceed with spatial gameplay acceptance and the existing bundled roster and compiled launcher checks regardless of vendor availability.

After release, investigate the battlefield/UI boundary, skybox, planets and asteroids. Then consider a shared transient draw interface, weapons, shields, explosions, tactical overlays and full battlefield presentation. Revisit temporal AA, bloom and reflections with that evidence.

## Timing regression before acceptance

Restore packed loading for relocated player builds and reduce whole-ship flashes at Ultra. Keep saved profiles and fallback unchanged.

Reduce CPU work when many ships take damage together. Reuse each owner's existing damage textures during level changes and repairs. Test under the [bridge simulator](../add-sfc-bridge-simulator/tasks.md) before any player checkout.

Allow a one-second startup window on the first replacement request per mission. Consolidate duplicate receiver work and measure dispatch and GPU submission separately. Keep subsequent UE cohort waits at the fixed two-frame budget.
