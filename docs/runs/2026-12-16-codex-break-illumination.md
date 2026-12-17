# UE breakup illumination, December 16

The [change](../../openspec/changes/add-ue-break-illumination-flicker/design.md) is staged in local UE 5.8.4 Shipping. Previous package and receipt retained in artifacts/ue-foundation/flicker01/prior. Disable Power failure on breakup to use ordinary illumination.

## Timing and scope

The handoff retires the intact renderer. Start on the first qualified renderable fragment. The saved November 8 FCA revisions 4–11 decode to parents 1 and 2 in different arrival orders. The UE scene has poses but no explicit simulation pause bit. A world-local group keyed by parent epoch advances once per synchronized snapshot when a sibling pose changes. Unchanged poses consume wall time without advancing. A delivery gap contributes at most 100 ms on resume. This is a motion proxy. Completely stationary debris can freeze the effect. Camera-only changes should leave it still. A group clears when its expected children have retired or the world stops. Incomplete groups can remain until teardown.

The retained slot stores the emission image identity hash after material remapping. Per-component EmissiveTint modulates the calibrated hull before damage is added, with existing master controls downstream. Binding a new surface does not create a new parent clock. No native protocol, hook, geometry, map preparation or master gain change.

## Offline and packaged evidence

- C++ tests/ue_break_illumination_tests.cpp passed with MSVC. Checked stationary time, bounded resume, peak, repeatability, separate seeds and blackout. 22 Python profile tests, generated field check and window self-test passed. The prior profile set hash stayed 8ad401214eb8f37fed735424ca62f5080acb96cc9e4b0f0914890822dfb7bc53 before adding the separate test copy. Its only effective difference is enabling flicker. Both regional sheet bindings still resolve.
- Initial standalone live edit crashed before fixture state existed. The stack resolved to ApplyLiveAppearance. Guarded missing instance slots. The next test needed a longer normal window exit wait, now reusing close_projection_probe in the optional power check.
- Local flicker01/pixels3 uses the saved piece with diagnostic damage bounds and closer camera. The optional power fixture samples 0.6 s with 10 s and 0.5 s deadlines. Surge brightened 323 clean and 136 damaged pixels by more than three levels. Blackout matched zero hull tint within two levels. 547 damaged pixels remained brighter than the emission-off control. Restore matched normal within two levels. These are controlled material checks with original damage artwork, not live Progressive-01 frames.
- flicker01/brk-0 through brk-3 each passed 60 commits with two fixture owners. Installed native-insertion/power54-01 through 04 passed all four ordinary modes. flicker01/fleet-off and fleet-on each used six synthetic owners of the same piece, 60 commits, zero invalid or partial. First commit 1687 vs 1719 ms, median from first commit 6.173 vs 6.146 ms. One pair cannot establish a performance bound or a causal slowdown.
- Calibration preflight passed recording off. No SFC launch. Pending sponsor observation of the moving sequence, pause/resume, destruction of two ships, late maps, mission reuse, unaffected survivors and continued heat with Progressive-01.
