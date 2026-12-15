# Proposal

## Why

The sponsor requests reviewing parked whole-ship damage projection, physical scar
size and inherited fragment mapping against the implementation, with two materially
different alternatives. Current damage is already model-space, not hull UV0.
Sponsor approved an optional whole-hull field after visually rejecting A on December 11.

## What Changes

Evaluate A: ship-local blended triplanar, B: dedicated UV atlas with baked damage,
C: attached surface decals; retain D: existing dominant-axis projection with
continuous physical density as a lower-cost control. Keep A and D as comparisons. Add Volumetric, a continuous ship-space field with nested damage regions and original art detail.
All modes reuse original damage/SI resources, severity/repair and accepted controls.
Default remains SFC-derived; no implicit migration. Prove saved correspondence
before another capture. Separate a diagnostic alignment spike from production.

## Capabilities

### New Capabilities
- `optional-damage-projection`: Opt-in coherent physical-scale damage with stable owner and fragment mapping, without altering baseline settings or source assets.

### Modified Capabilities
None. Current source damage semantics and normal lifecycle remain unchanged.

## Impact

UE material/preparation adapter, per-binding mapping state and appearance UI;
neutral source only if an explicitly missing bind relationship is demonstrated.
No renderer-return change, new authored art, hit-location inference, bloom/noise
work, release change or default adoption. Default adoption requires visual and cost review. See design.md for evidence, alternatives and sources.

## December 11 artwork correction
Sponsor rejected the field's black filler and stretched interior detail.
Investigate and qualify actual damage artwork wrapped on connected hull surface,
with physical tile density, rotation and size, independently of original UVs.
Current optional modes remain comparisons. Do not substitute generated scorch
for source artwork or migrate saved profiles.

## Parked future extension — December12
Sponsor requested a plan only for optional damage cards with more stamps and
varied physical sizes. The proposed library/legacy compatibility design is in
[design.md](design.md#parked-future-damage-cards-and-stamp-libraries). It is not
part of current acceptance, authoring work, runtime changes or default adoption.

## Planned offline follow-up — December12
Plan an FCA union-skin painting proof across intersecting parts, with preserved
real gaps and unchanged visible mesh/settings. Reuse Epic geometry operations,
prove transfer back to source triangles separately and keep skin preparation
independent of initial base loading. No implementation or live integration starts
with this plan. See [offline proof](design.md#offline-fca-union-skin-proof).

## Phase 15 — Continue scars across intersecting parts

Compare shared and locally curved projections against the accepted fitted charts
on the original visible hull. A scar should continue from saucer to bridge where
the pieces actually meet. Keep open space, thin backs and unrelated nearby parts
clean. Allow paint concealed inside an opaque overlap when the exposed scar
continues across the joint. Use the saved FCA first and verify other shapes before choosing a method.
Keep full-model reconstruction parked. The existing method may win. Preserve
UE 5.8.4, user tuning, source assets and the base ship startup improvements.
See [comparison design](design.md#phase-15--local-damage-continuity).

Use a restricted hybrid in UE 5.8. Accept minor differences at normal viewing distances and natural wraps around connected rims. Preserve the existing mapping on unsupported hulls.

Curved mapping is optional. A separate, explicit preparation script owns all generated layouts within the wrapper. The ordinary mapping remains available without preparation.
