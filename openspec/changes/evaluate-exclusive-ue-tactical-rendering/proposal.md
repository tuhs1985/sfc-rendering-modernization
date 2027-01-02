# Evaluate UE5 as the exclusive tactical 3D renderer

## Why

At maximum zoom, a late UE ship can visibly switch to native graphics. The next investigation asks whether SFC can keep running the battle and original interface while UE draws the whole tactical world from scene data.

## What Changes

- Prioritize the exclusive rendering proof. Preserve the [5.1 checkpoint](../../../docs/runs/2026-12-31-native-layers.md#decision-after-the-source-check) for recovery and comparison. Use [DxWrapper](../evaluate-dxwrapper-dual-frame/tasks.md) during the immediate proof only for a demonstrated translation obstacle.
- Start with a frame that has a camera and zero ships. Establish a passive source and verify recovery offline before changing a live draw.
- Use the existing independent UE replay as the starting point. Checkpoint on the work branch. Review CONTACT-004 once, then attempt selective suppression and connect a minimal live UE scene before pursuing full effects coverage.
- Keep experiment B independent. Test native tactical 3D suppression behind a plain background with SFC simulation, visibility decisions, controls and HUD active. Establish exactly what the game still supplies.
- Measure live delivery, flicker and latency against the current replacement path before restoring missing effects incrementally. Complete experiment A using recorded observations and later matched trials. Reconstruct one complete encounter in UE without native world image inputs. Verify the original HUD over changing backgrounds.
- Evaluate DxWrapper as SFC's long-term DirectDraw and Direct3D compatibility layer for every outcome, including early termination of the proof. Record the recommendation before architecture review. Adoption requires a separate decision.
- Require independent results, a component reuse and retirement assessment, and a signed-off migration scope before production work. The [design](design.md) identifies the first increment and conditional path to release.

## Capabilities

### New Capabilities

- `exclusive-tactical-rendering-proof` — Evaluate scene continuity, native suppression, independent UE reconstruction and safe recovery for a bounded tactical encounter.

### Modified Capabilities

None. The [existing pairing work](../evaluate-ue-engine-pairing/tasks.md) retains its own acceptance criteria.

## Impact

Preserve the [reusable DLL and UE wrapper deliverables](../../../docs/requirements/README.md). The proposed work involves the x86 source, scene transport, simulator, paired window, UE runtime, original UI and isolated test coordinator. Reuse the current ship library and visual calibration. The current source depends on ship draws and the paired display consumes a completed image. Both dependencies require qualification.

The decision covers investigation order. Production adoption, automatic fallback changes, direct simulation extraction, dependency removal, file deletion, new defaults and release packaging require later decisions. All implementation tasks start open.
