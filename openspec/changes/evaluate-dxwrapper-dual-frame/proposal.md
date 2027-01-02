# Evaluate DxWrapper for paired ship rendering

## Why

When a UE ship arrives late, players can see it switch to the original rendering. [Phase 5.1](../evaluate-ue-engine-pairing/tasks.md) is investigating how to keep a complete fallback while building a second scene. Translation can merge work from different ships. DxWrapper exposes the submitted triangles and drawing state before D3D9 draws them. Test whether that access makes safe separation simpler and fast enough.

## What Changes

- Plan an isolated, opt-in comparison with the current dgVoodoo2 route. Leave 5.1, its evidence, pending decisions and normal play intact.
- Prove compatibility and GPU colour and depth transport before investing in dual rendering. Reuse SFC ship identity and keep the calibrated UE appearance.
- Define a renderer-independent boundary and keep DxWrapper changes small, reversible and reviewable against upstream.
- Treat the recovered January–October notes as historical leads. Earlier Dd7to9 gameplay and failed Remix recognition establish neither current compatibility nor accurate dual rendering. The [offline controls](../../../docs/runs/2026-12-31-native-layers.md#comparison-results) concern the existing route only.

## Capabilities

### New Capabilities

- `paired-frame-translation` — Evaluate whether a translation backend can supply a complete original and a separately composable view of the same game instant while preserving visibility and recovery.

### Modified Capabilities

None. No changes to the paired presenter contract or the 5.1 acceptance decision.

## Impact

Potential future work touches the 32-bit capture DLL, translation adapter, shared GPU resources, UE consumer, simulator and test coordinator. Preserve the [two deliverables](../../../docs/requirements/README.md). Can the adapter preserve ordered transparency and UI under the original deadlines without a costly readback or unsustainable fork?

Planning only. No fork, install, launcher switch, live test, dependency removal, recalibration, release or native D3D12 implementation. Adoption requires a separate decision.
