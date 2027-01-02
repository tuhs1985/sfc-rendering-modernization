# Proposal

## Why

A short zoom or mission transition test still needs someone at the keyboard to reproduce the action and describe what flashed. The paired wrapper already sees game images and routes input, so a local Model Context Protocol (MCP) server could let Codex repeat a skirmish and link observations to specific frames.

## What Changes

- Propose a separate, opt-in `sfc-gameplay` development server for the verified SFC test copy. Begin with saved runs and live observation. Add session management and game input only after isolated checks.
- Expose source-labelled frames, observed ships and camera, performance and fallback evidence. Provide bounded game actions and verify outcomes against fresh observations.
- Qualify a repeatable two-mission FCA versus Klingon test covering maximum zoom, damage, Forfeit and a second start. Preserve a player review for visible quality, feel and audio.
- Evaluate each planned gameplay recording for offline replay. Reuse the original test's evidence after exit. Start with the [passive work capture](../../../docs/runs/2027-01-01-exclusive-operations.md#next-passive-control) and avoid a separate MCP playthrough.

## Capabilities

### New Capabilities

- `sfc-gameplay-mcp` lets a local client observe, exercise and report on one authorized SFC test session without taking over the desktop.

### Modified Capabilities

None.

## Impact

**Verified starting point.** The [native display trials](../../../docs/runs/2026-12-30-engine-pairing.md#matched-native-presentation-runs) carried native images through two missions. The [inspector MCP](../../../tools/model_inspector/README.md#local-mcp-for-the-art-project) controls a separate viewer. Neither supplies a gameplay MCP today.

**Scope and assumptions.** Reuse the coordinator, bridge telemetry, paired display and inspector protocol conventions. Support local single-player tests only. Whether focused SFC accepts each automated action reliably remains open. Enhanced rendering and paired native display have different capabilities.

**Exclusions.** No edits to the accepted game, simulation state, profiles or graphics defaults. No desktop automation, multiplayer, background input, change to pairing acceptance or player distribution. The [project deliverables](../../../docs/requirements/README.md) remain unchanged. This proposal authorizes no implementation or test launch.
