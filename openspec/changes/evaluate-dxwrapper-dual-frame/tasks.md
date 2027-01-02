# Tasks

Work only in the isolated proof described in the [design](design.md). The [translation requirements](specs/paired-frame-translation/spec.md) govern acceptance. Record evidence at each gate. If a prerequisite fails, preserve the control, document the failure and go to the decision and recovery tasks. Leave untested items open. No task here changes [phase 5.1](../evaluate-ue-engine-pairing/tasks.md) or authorizes adoption.

[Exclusive rendering milestone 6](../evaluate-exclusive-ue-tactical-rendering/tasks.md#6-required-dxwrapper-evaluation-for-long-term-compatibility) reuses section 1 and the maintenance checks in 7.1 for a required compatibility review, even if the exclusive proof succeeds unaided. Record that verdict there. Sections 2–6 below qualify the separate dual-frame proposal and require their own evidence.

## 1. Establish compatibility and controls

- [ ] 1.1 Record the upstream revision, build tools, loaded module identities and local hashes. Pin the current launcher, test-copy configuration, prepared assets, calibrated profiles and 5.1 comparison inputs. Separate historical reports from reproducible controls.
- [ ] 1.2 Define matched scenes, measurement intervals and comparative acceptance limits before collecting results. Include normal and sustained maximum zoom, mixed fleets, two mission starts, viewport changes and damage. Keep 200% Adaptive, 8× Geometry AA, 16× filtering and the existing absolute timing policy.
- [ ] 1.3 Build unmodified x86 DxWrapper and exercise Dd7to9 in an isolated offline harness with shadow and emulated surfaces. Check device creation, texture updates, locks, blits, flip, reset and shutdown. Record the actual backend and formats. Keep Ex and On12 off for this control.
- [ ] 1.4 Verify opt-in staging, rejection of conflicting or unpinned modules, interruption recovery and restoration on a disposable fixture. Require a clean normal-launcher preflight and matching protected hashes.
- [ ] 1.5 After offline checks, obtain sponsor gameplay evidence using only the verified test copy. Check menus, campaign map, combat, cursor trails, focus return, scenario transitions and clean exit with unmodified DxWrapper. Restore and verify the control after exit.

## 2. Prove GPU transport before translator changes

- [ ] 2.1 Define the minimal versioned provider contract in the existing renderer interface. Exercise a simulated provider and recorded 5.1 fixtures. Reject incompatible versions and missing capabilities. Keep wrapper classes, graphics handles and device lifetimes behind adapters.
- [ ] 2.2 Run a standalone x86 producer and x64 consumer on the same adapter. Compare GPU colour conversion and depth export or independent visibility against known samples, including occluders, fine edges, sample coverage, colour space, resized viewports and reversed depth conventions.
- [ ] 2.3 Exercise bounded slots, completion signals, producer and consumer loss, resource retirement, resize and device reset. Verify rejection of stale generations and absence of blocking readback, CPU pixel transport or extra waiting in the delivery path.
- [ ] 2.4 Repeat the transport proof across the actual packaged UE process boundary. Record image, depth, cost and memory evidence. If necessary, isolate D3D9On12 in a separate control and verify which backend ran. Park the proof if no route preserves quality and deadlines.

## 3. Attribute submissions without altering original draws

- [ ] 3.1 Add a minimal optional adapter at the pinned translation boundary. Prove disabled pass-through against the unmodified build. Exercise indexed, non-indexed and other observed draw families and reject unsupported work in the alternate path.
- [ ] 3.2 Reuse the SFC recorder for owner, revision, frame and both list entries and returns. Correlate accepted post-clip indices and pending triangles with successful submissions. Distinguish active replacement decisions from passive observation.
- [ ] 3.3 Extend the offline interval tests for mixed owners, shared meshes, first-append flushes, split lists, intervening draws, clipping, missing returns and rejected submissions. Verify no forced flush, suppressed original draw or wait for UE.

## 4. Produce and verify both scenes offline

- [ ] 4.1 Mirror all work before omitting anything. Track resource versions, transient buffers, render targets, clears, viewport and post-call state. Exercise shadow writes, destination reads, blits and rotating surfaces. Verify original colour and depth before and after alternate work.
- [ ] 4.2 Compare immediate mirroring, bounded replay and sharing the unchanged prefix. Record any infeasible variant and why. Require independent colour and depth at divergence and reject unknown dependencies.
- [ ] 4.3 Remove only confirmed selected ranges. Repeat the [5.1 omission comparisons](../../../docs/runs/2026-12-31-native-layers.md#comparison-results) with independent full and omitted references, repeated originals, mixed packets, separated hulls, coincident owners and changing textures. Report repeat variation separately from original-image corruption.
- [ ] 4.4 Reproduce ordered transparent contributions and destination-dependent UI over a changed background. Check alpha blending, foreground overlap and same-value writes. Reject the alternate if correct placement cannot be established. Two colour images alone do not pass.

## 5. Qualify UE composition and recovery

- [ ] 5.1 In the standalone simulator, verify additive alignment followed by one selected FCA and then a fleet. Check late arrivals, shared models, repair, breakup, missing resources and overlapping hulls. Require one visible representation per owner or fragment.
- [ ] 5.2 Compare packaged output and motion with confirmed calibrated direct UE replacements for ships and matched native controls for scenery, shields, weapons, grid, pause text and fleet panels. Record provenance, reconstructed evidence and missing comparisons. Preserve the player's calibration.
- [ ] 5.3 Inject wrong identities, partial frames, invalid depth, late output, queue exhaustion, lost focus and device or mission changes. Require the complete current native fallback or a counted miss, with no duplicate, stale substitution or hidden retry.
- [ ] 5.4 Verify 50 ms for the first second of each qualified mission and 33.33 ms thereafter from original frame start. Test two missions in one process. Pause, resize and new owners must not restart grace.
- [ ] 5.5 If shared rendering changes, mirror them in the inspector and verify matching output, manual damage placement, atlas progression, capture and applicable MCP controls. Otherwise document why the change is player-only.

## 6. Compare the packaged paths

- [ ] 6.1 Run matched offline and packaged comparisons of dgVoodoo2, stock DxWrapper, disabled adapter and dual rendering. Separate translator cost from alternate rendering and UE handoff. Label synthetic, packaged and gameplay evidence separately.
- [ ] 6.2 Report median, p95, p99 and worst delivery, unique frame cadence, fallback counts and streaks, input delay, queue age, CPU and GPU costs and peak RAM and VRAM. Identify timing proxies, unmatched workloads and missing measurements.
- [ ] 6.3 Only after the offline and packaged gates pass, preflight the approved test copy and request sponsor gameplay verification. Check sustained zoom, control response, UI transitions, effects, fleet destruction, focus, mission reset and exit. Record the visual verdict separately from telemetry.
- [ ] 6.4 Restore the test copy after verified exit. Recheck protected hashes, ordinary launcher and the existing dgVoodoo2 and ReShade controls. Record compatibility limitations without changing defaults.

## 7. Decide and document

- [ ] 7.1 Inventory upstream patches, confirm a clean rebuild, rehearse updating the adapter against upstream and review component licenses and redistribution obligations. Check that no proof binaries, settings, captures or development tools enter release packaging.
- [ ] 7.2 Compare fidelity, latency, reliability, rollback and maintenance cost against the agreed criteria. Recommend adoption for separate approval, further investigation or parking. List failed gates and unverified hardware. Keep the current implementation and phase 5.1 decision intact.
- [ ] 7.3 Record the results in the owning contracts, linked run record, handoff, repository status and dated Obsidian tracker entry. Read them back, verify links and restart instructions, validate the change and confirm the original controls remain available.
