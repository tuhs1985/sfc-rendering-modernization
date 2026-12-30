# Tasks

Use the [paired presentation requirements](specs/ue-paired-presentation/spec.md) and [comparison matrix](design.md#decisions). Each phase records its results and unresolved limits before the next dependent phase. A missing prerequisite blocks that trial. Keep ordinary play and all saved settings intact.

## 1. Audit the handoff and establish the baseline

- [ ] 1.1 Pin the [native checkpoint](../../../docs/HANDOFF.md#december-30---native-presentation-checkpoint), installed binary hashes, profiles, prepared assets, device, display and protected test-copy files in a local manifest. Verify the untimed and [two-mission zoom preflights](../../../docs/DIAGNOSTICS.md#extreme-zoom-and-gpu-clocks) without starting SFC.
- [ ] 1.2 Trace one frame through native ship admission, UE completion, native overlays, pre-effects Present and display. Map keyboard, text, pointer, focus, sound, teardown and recovery ownership. Publish an annotated sequence in the run record with observed, inferred and missing boundaries marked.
- [ ] 1.3 Reproduce the [December 30 findings](../../../docs/runs/2026-12-30-extreme-zoom.md#single-mission-regression) offline. Verify both owners, 836 matched poses, 173 steady misses, two separate startup misses and the 50 ms to 33.33 ms transition. Test that the report detects stale and repeated frames.
- [ ] 1.4 Define A–E comparisons, input markers, quality hashes, display timing limits and pass criteria before collecting data. Record the existing driver policy. Only with separate approval, test the SFC-only power preference on the baseline and verify exact rollback. Otherwise document the unchanged control.
- [ ] 1.5 Record or verify matched baseline A and native-only B with sponsor gameplay after preflight. Confirm two mission starts in one process where measurable. Report unavailable controls explicitly. Keep the existing second-mission gate open until a real second transition has been observed.

## 2. Display native frames in UE without replacement

- [ ] 2.1 Evaluate existing RHI and GPU sharing facilities against the reverse direction. Record the chosen boundary, handle ownership, fences, formats, capacities and rejection rules in the [interface control document](../../../docs/D3D9_INTERFACE_CONTROL.md) as experimental. Pass x86/x64 descriptor and invalid-peer tests.
- [ ] 2.2 Exercise a standalone native GPU producer and UE consumer with alternating marked frames. Verify content and identity, colour transfer, black detail, edges, cursor and aspect from independent output captures. Check adapter mismatch, delayed release, full slots, stale handles, resize and device recreation.
- [ ] 2.3 Import the copied game's native frame in an isolated packaged UE host while preserving a visible recovery route. Verify startup, menus, tactical UI and effects against B with enhanced ships disabled. Record any unsupported capture order and verify no second colour transform or CPU pixel transfer in normal frame delivery.

## 3. Qualify one playable fullscreen window

- [ ] 3.1 Add an opt-in session entry and document the actual native and host window modes. Exercise the coordinator with test peers. Require a ready image and independent recovery route before hiding the native display. Verify failed startup leaves the normal launcher usable.
- [ ] 3.2 Exercise focused input in a controlled test window. Verify exactly-once key, text, mouse, drag, wheel and held-key release events across DPI, letterbox, viewport and focus changes. Check that unrelated applications receive no trial-generated commands.
- [ ] 3.3 Run the packaged native-image session with sponsor verification. Check one visible fullscreen window, advancing simulation, single audio, cursor, menu text, orders, targeting, pause, UI toggles, task switching, two missions and normal exit. Record user observations independently of counters.
- [ ] 3.4 Simulate lost frames, device reset and either peer exiting. Verify visible recovery or a controlled stop, no stuck capture, no orphaned helpers, protected file hashes and repeat launch. Publish the recovery procedure in diagnostics. Stop here if SFC cannot run controllably in the background.

## 4. Measure presentation before moving composition

- [ ] 4.1 Add bounded, opt-in timing from source and input through render, shared copy, import and presentation. Validate timestamps against distinct frame markers. Count drops, repeats, queue age and missed deadlines even when the visible refresh rate is high. Verify normal recording stays off.
- [ ] 4.2 Compare B/C in packaged fullscreen with the same native workload. Measure input response, CPU/GPU time, synchronization, video memory, clock changes and display cadence. Record the added cost and the limits of any input-to-present proxy.
- [ ] 4.3 Prove the D control cannot deadlock with paused, late or failed peers in a standalone test. Compare A/D with matching enhanced rendering if safe. Document any blocked comparison and leave the specific clock cause open when unproven.
- [ ] 4.4 Review matched evidence against the [decision rule](design.md#7-decision-rule). Record whether to proceed, revise or park. Keep native play available and withhold enhanced experiments if input, lifecycle or overhead fails the comparison.

## 5. Prove UE composition with native fallback

- [ ] 5.1 Capture or reconstruct a clean background, depth and ordered native foreground while retaining a complete matching native image. Check occlusion, transparency and restoration with independent reference frames. Document the separate layer contract before replacement. Park this phase if the layer split is unsafe.
- [ ] 5.2 Prove additive alignment offline, then exact single-owner and fleet replacement in the trial. Exercise shared models, late arrivals, repair, breakup and overlapping hulls. Verify one visible ship per owner, native shields, weapon effects, grid, black markings and legible UI at changed viewports.
- [ ] 5.3 Inject wrong identity, late completion, missing layers, invalid depth, partial membership, exhausted buffers and mission/device changes. Verify complete native recovery or a counted miss. Prove no duplicate draw, stale image substitution, queued extra deadline or extra mission grace.
- [ ] 5.4 Compare packaged player and inspector using identical ship inputs. Mirror any shared rendering changes and check manual stamps, atlas stages, image export and MCP where affected. Document player-only presentation differences and rerun ordinary launcher qualification.

## 6. Compare the complete candidate with the checkpoint

- [ ] 6.1 Replay the same 836 poses offline and in standalone GPU tests with both owners. Compare per-pose delivery and high-coverage tails, then test cold and warm fleet workloads, weapon lights, damage and sequential KCL fragments. Preserve failures and raw counts separately.
- [ ] 6.2 Run matched packaged A/E and available D/E trials with the original quality and absolute budgets. Verify the quality and settings hashes, timestamp joins, native fallback counts, input deltas, resource peaks and frame-time distributions from the design. Record any hardware or wrapper limits.
- [ ] 6.3 Obtain sponsor gameplay verification with two missions in one process, maximum zoom before and after damage, pullbacks, shields, UI changes and destruction. Correlate observed flashes with frame IDs. Verify the first second of each mission independently and review startup misses separately.
- [ ] 6.4 Publish matched baseline and candidate images and motion plus the performance comparison. Report unique tactical frame time separately from admission timing, check KPP-3 and gameplay/UI integrity, and identify untested machines and inconclusive results.

## 7. Decide and preserve the fallback

- [ ] 7.1 Record an adopt, revise or park recommendation with supporting results, sponsor disposition and any required retest. Demonstrate the unchanged native launcher and recovery after the final trial. Keep selection, merge and release separate from this decision.
- [ ] 7.2 Reconcile the [quality tasks](../improve-ue-ship-image-quality/tasks.md), 5Q.B8 and [roster delivery](../automate-library-damage-layouts/tasks.md). Verify open obligations remain visible, including 3Z.4m, 3Z.5, 3SR.5 and 4.3 wherever evidence is incomplete. Preserve quality review before roster packaging and release.
- [ ] 7.3 Update affected contracts, diagnostics, evidence record, handoff, status and dated Obsidian tracker. Refresh stale restart instructions, read back the entries, check links and run `openspec validate evaluate-ue-engine-pairing --strict`. Record unavailable destinations and any unresolved sponsor checks.
