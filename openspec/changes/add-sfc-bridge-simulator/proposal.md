# Proposal

## Why

The fleet checkout fell from 51 to 33 FPS while device utilization stayed near 73%. Manual battles vary. A repeatable source lets us isolate bridge costs without taking over the game.

## What Changes

- Replay recorded source data and timing where available and label reconstructed input explicitly.
- Exercise synthetic grids of 1 through 64 owners against the same native coordinator and UE Shipping renderer. Compare startup, steady delivery and missed requests.
- Separate processor work, GPU engine activity and elapsed delivery stages in the simulator. Repeat the high-count cases, check instrumentation overhead and control for visible area before attributing fleet slowdown. Preserve the adaptive deadline and rendering quality.
- Separate synchronized damage changes and diagnostic logging from ordinary fleet rendering. Retain the original workload for comparison.
- Keep game simulation, interception of legacy draw calls and an interactive inspector frontend outside this increment.

## Capabilities

### New Capabilities
- `sfc-bridge-simulator` covers reproducible diagnostic inputs and measurement.

### Modified Capabilities
None.

## Impact

Standalone fixture, development tools, tests and run documentation only. Preserve production ABI, quality, settings, qualifications and game installation. No distribution of captured content.
