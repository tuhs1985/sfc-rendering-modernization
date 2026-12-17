# Tasks

[December 16 offline and packaged results](../../../docs/runs/2026-12-16-codex-break-illumination.md). Implementation staged. Motion-based pause and multi-parent lifecycle still need live review.

## 1. Verify the trigger and clock

- [x] 1.1 Compare recorded FCA handoff, construction and native draw order. [Timing evidence and decision](design.md#context).
- [ ] 1.2 Replay the two saved FCA parent lifetimes through the current receiver. Verify a stable illumination identity, first renderable fragment boundary, pause-aware clock and retirement scope. Record any missing signal before changing transport.

## 2. Implement the optional effect

- [ ] 2.1 Test then implement deterministic surge, pulses and blackout with separate parent and map identities. Cover staggered arrival, simultaneous destruction, repair, ambiguous parents, pause, reuse and mission changes.
- [ ] 2.2 Apply only to per-instance hull emission. Preserve damage, master controls and fallback. Verify rebinds cannot restart the effect or affect surviving instances.
- [x] 2.3 Expose enable, peak, rate and duration in Appearance. Verify live disable, bounds, old profiles, explicit save and unchanged saved calibration.

## 3. Verify and close

- [ ] 3.1 Offline, compare enabled and disabled timelines for saved pieces and synthetic missing maps. Check no added base preparation wait and bounded cleanup.
- [ ] 3.2 Standalone GPU, compare fixed-view hull-only, damage-only and combined pixels through surge and blackout. Include late atlas upgrades, shared materials, two simultaneous parents, a survivor and native fallback.
- [x] 3.3 Rebuild the UE development package, refresh insertion qualifications and verify untimed recording-off launch preflight. Compare first-piece readiness and fleet timing to disabled. Keep optional diagnostic runs separate.
- [ ] 3.4 Obtain sponsor gameplay review in the verified copy for visible surge, differing maps, pause, permanent blackout, sustained damage glow and no fallback flash. Keep pending until observed.
- [ ] 3.5 Update appearance documentation, owning contracts, run evidence, handoff, repository status and dated Obsidian tracker. Read back and validate. Keep untested cases explicit.
