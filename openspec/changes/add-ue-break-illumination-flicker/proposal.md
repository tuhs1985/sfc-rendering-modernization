## Why

Powered windows and engine strips can remain steadily lit as a ship breaks apart. The requested effect is a brief power surge, uneven flicker and eventual blackout confined to the ship's own lights. Burning damage must keep its existing heat.

## What Changes

- Add optional UE electrical failure for qualified BRK fragments. Coordinate sibling timing while allowing individual illumination maps to fail differently.
- Expose enable, peak gain, flicker rate and time to blackout in Appearance. Preserve saved calibration. Initial tuning and default-off behavior are proposed for review.
- Start on the first renderable fragment. Two complete FCA traces establish a native handoff but give no evidence of a usable intact lead-in. Exclude prediction, holding the intact model, new hooks, damage rebalancing, bloom and additional light sources.

## Capabilities

### New Capabilities

- `ue-break-illumination` covers the visible destruction sequence, isolation and optional controls.

### Modified Capabilities

None.

## Impact

UE fragment lifetime tracking, per-instance materials, appearance profile validation and the configuration window. Reuse the existing parent identity and separate damage emission. Preserve native fallback, timing, prepared artwork, original assets, transport and the Remix release. See the [ship integration plan](../complete-ue-ship-integration/tasks.md) and [breakup evidence](../../../docs/runs/2026-12-16-codex-progressive-release.md#regional-coverage-and-breakup).
