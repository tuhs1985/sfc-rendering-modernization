## Why

The appearance launcher can prepare two retained examples. Its inputs still include recorded packets, hand-selected contacts and FCA stamp locations, so adding another ship requires engineering work. One explicit preparation action should handle the installed library and subsequent mods.

## What Changes

- Transfer intact damage UVs onto verified breakup surfaces during explicit preparation, including ships with changed texture coordinates. Retain the existing fallback for unqualified fragments.

- Run a read-only full roster census before bulk layout generation, covering ships, pseudo-fighters and stations and accounting for excluded scenery and specials.
- Establish a mathematical baseline on FCA and test its transfer to other shapes. Separate surface area, visibility and artwork coverage before choosing a placement policy.
- Inventory every model under the selected game copy's model root, classify variants and report an outcome for each file.
- Prepare directly from installed models and artwork without prior gameplay. Match disk geometry to runtime corners and retain qualified fragment inheritance.
- Compare a dedicated damage lookup atlas built from an independent analysis surface with batched UE mesh decals on FCA and XSS before choosing how to render prepared damage. Evaluate a hybrid for localized effects separately.
- Automate contact discovery, curved placement and visible coverage tuning at the selected scar size. Use the current FCA as a comparison fixture.
- Qualify complete automatic surface generation before final packing. Preserve independent rotation and compare alternate layouts to the same hull reference.
- After the UE comparison, support opt-in damage cards with varied artwork and sizes. Preserve the original nine artwork pairs when no pack is selected.
- Extend the existing Prepare & enable action with progress, cancellation, resumable incremental work and a readable result summary.
- Keep prepared data inside the wrapper. Preserve existing settings, initial model publication, ordinary stamps and per-model fallback.

## Phase 5.3 — player preparation and distribution

Extend the approved preparation step to reusable UE ship assets. Provide one player action for automatic enhancements, optional mod overrides and a compatible fallback for missing assets. Build and verify the launcher before distribution. Review the whole workflow with a desktop UI specialist perspective, including first use, everyday play and advanced calibration. Keep the current game and inspector compatible.

Reduce the installed library footprint without changing damage appearance, runtime fallback or saved settings. Estimate storage using measured layouts when available. Keep new storage formats compatible with existing libraries.

Benchmark independent CPU workers for the explicit roster build. Evaluate optional GPU acceleration only for measured bottlenecks, with the CPU path retained on every machine.

After ship image quality acceptance and before the first standalone release, ship verified precomputed damage layouts with the mod for the supported roster. Players can use matching layouts immediately. Keep the accelerated preparation action for changed and additional ships. This does not imply distribution of original models or a fully converted ship library.

## Capabilities

### New Capabilities

- `damage-layout-library` — offline generation, qualification, storage and consumption of reusable damage layouts across the installed model library.

### Modified Capabilities

None. The pending `evaluate-damage-projection` change owns the original optional mapping proof.

## Impact

Affects the appearance launcher, offline model and texture readers, surface preparation, layout index and deferred UE lookup. A reusable MOD reader and exact corner matching require proof. No editor or Blender installation, live capture campaign, game file changes, new rendering interface, artwork changes or automatic generation at launch. No claim of universal geometry support.

## Phase 4.3 artwork choice

Offer original SFC art and an optional local damage pack during explicit preparation. Keep the three-stamp Pilot-02 case and use the selected sheet, including Progressive-01, to drive ship placement and coverage from the first candidate. Preserve the original path without a usable pack. No game launch or artwork authoring is part of preparation.

## Fracture artwork

Prepare and preload BRK-specific textures without coupling original fracture art to inherited exterior damage.
