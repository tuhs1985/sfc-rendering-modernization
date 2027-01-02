# Evaluate UE5 as the fullscreen presenter for SFC

## Why

At maximum zoom the original game sometimes displays a native ship while its UE replacement is late. In the [December 30 fullscreen run](../../../docs/runs/2026-12-30-extreme-zoom.md#single-mission-regression) the bridge missed 173 of 836 close views while a higher-clock two-ship replay of those poses missed one of 1,426 requests, making presentation ownership worth testing under real load.

## What Changes

- Preserve `codex/damage-layout-variants` at `8fc82b507353b5625100d5e5076f3a6189bb672b` as the comparison point. Evaluate a separate, opt-in path on `codex/ue-engine-pairing`. The ordinary launcher continues to use native presentation.
- Keep the original SFC process in charge of gameplay, simulation, menus, UI semantics, audio and saves. First display its native image in UE without enhanced ships. Prove one playable fullscreen window, including focus, controls, recovery and mission changes.
- Evaluate a UE-first variant of C. Show a usable UE loading screen before the verified game starts drawing, keep the native window available in the background for recovery and pass the finished image and focused input without a click to switch windows. Retain staged C as a control. Evaluate a private offscreen render target separately after startup and input are qualified.
- Compare one explicitly selected, brief native focus interval behind the UE loading screen with the strict UE-first control after a confirmed first-image stall. Record it separately. This diagnostic cannot qualify uninterrupted UE foreground ownership.
- Isolate the native end-of-mission pause in a separate UE-first diagnostic. Replace the last game image at the usual stall threshold, block input during the wait and require new native output to resume. Keep the original control and enhanced deadlines intact.
- Measure the cost of that handoff before attempting to compose UE ships, native scenery, weapons, shields and UI in UE. Compare the new path with the same image quality, mission timing, fleet, camera coverage and gameplay actions.
- End with an explicit adopt, revise or park recommendation for sponsor review. A higher GPU clock alone cannot qualify the change.

## Capabilities

### New Capabilities

- `ue-paired-presentation` — an optional UE-owned fullscreen output for the original SFC session, with matched-frame presentation, safe recovery and measurable comparison against native output.

### Modified Capabilities

None. Existing offline UE and damage-art requirements stand.

## Impact

The [two deliverables](../../../docs/decisions/2026-11-17-project-deliverables.md) remain the reusable renderer interface DLL and its UE5 wrapper. The experiment touches the native frame boundary, shared GPU resources, UE output, session coordinator and diagnostics. Preserve renderer-neutral inputs, existing [interface controls](../../../docs/D3D9_INTERFACE_CONTROL.md), [capability requirements](../../../docs/requirements/README.md) and inspector fidelity.

**Questions to settle.** Can the copied game advance with UE in front, accept each command once and supply correctly ordered layers? Can the host reduce visible fallbacks without adding lag? The observed clock gap does not establish a driver cause.

**Limits.** Planning authorizes no live run, driver edit, source port, UI recreation, full-scene replacement, dependency removal, release or change to defaults. Existing dgVoodoo2 and ReShade configurations remain compatibility cases. Keep the [ship quality review](../improve-ue-ship-image-quality/tasks.md) and [bundled roster work](../automate-library-damage-layouts/tasks.md) open in that order. A [direct scene producer](../add-direct-scene-producer/proposal.md) remains a separate option.
