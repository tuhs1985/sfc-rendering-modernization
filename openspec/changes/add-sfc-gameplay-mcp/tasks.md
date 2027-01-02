# Tasks

Use the [gameplay MCP requirements](specs/sfc-gameplay-mcp/spec.md) and [design](design.md). Each stage retains its own evidence and updates the implementation checkpoint before dependent trials. Keep unsupported operations disabled.

## 1. Local protocol and offline observation

[Recorded results, limits and fresh client checks](../../../docs/runs/2027-01-01-gameplay-mcp.md#1-recorded-evidence)

- [x] 1.1 Build the separate development stdio entry point and capability discovery. Exercise initialization, tool listing, invalid parameters and disconnect through a real client process. Verify no network listener, game launch, inspector change or settings writes.
- [x] 1.2 Implement read-only access to approved retained runs. Check known B/C frame counts and mission boundaries against the [December 31 comparison](../../../docs/runs/2026-12-30-engine-pairing.md#matched-native-presentation-runs). Test missing pixels, repeated images, fragments, corrupt traces, mismatched sessions and rejected paths.
- [x] 1.3 Document supported sources, response fields and unavailable results. Follow the documented replay from a fresh client and compare its report to the existing mission audit.
- [x] 1.4 Add the standing gameplay reuse check to the project rules and this change. Record supported signals or the specific gap before asking for another run.
- [x] 1.5 Extend offline inspection to EXCLUSIVE-WORK-001. Test the native interval join, model range, camera motion, viewport changes, missing data, malformed trials and limits without changing the recorder. [Four controls and closed-source client checks](../../../docs/runs/2027-01-01-gameplay-mcp.md#12-reusing-the-native-graphics-test).
- [x] 1.6 After normal exit, independently review the [same native test](../../../docs/runs/2027-01-01-exclusive-operations.md#next-passive-control), verify a fresh MCP replay against it and record the reviewed ID or concrete limitation. Keep live control and renderer approval independent. [Verified `work-001`](../../../docs/runs/2027-01-01-gameplay-mcp.md#13-first-native-work-replay) for offline observation. Strict renderer review still rejects the shutdown tail.

## 2. Isolated live observation

[Synthetic coordinator and separate preflight](../../../docs/runs/2027-01-01-gameplay-mcp.md#21-coordinator-mirror)

- [x] 2.1 Connect to the coordinator through an explicit trial selection. Test preflight rejection, wrong process lifetime, normal play, duplicate controller, lost peer and restart with synthetic sessions. Check only owned resources are released.
- [x] 2.2 Qualify on-demand image reads with a standalone GPU producer. Compare marked source and returned pixels, frame identity, orientation, viewport and age. Exercise stale slots, resizing, backpressure, stopped consumers and capture limits.
- [x] 2.3 Join available ships, camera, damage and timing to the selected source. Compare observation off, counters only and requested images on the same workload. Document timing tails, drops, resource use and which operations qualify without changing graphics or deadlines.

## 3. Packaged input and recovery

- [ ] 3.1 Implement an opt-in control route for the paired host and verify it against an isolated packaged test window. Cover coordinate mapping, scaling, menu clicks, bounded keys, drag, zoom, duplicate requests and ambiguous outcomes. Verify receipt and observed result independently.
- [x] 3.1a Exercise the shared input route in a [private synthetic receiver](../../../docs/runs/2027-01-01-gameplay-mcp.md#3-isolated-controls-and-recovery). Check coordinate transforms and a second observer of the result. Compare the eight saved packaged clicks separately. The receiver has no live game target.
- [ ] 3.2 Exercise focus loss, player takeover, changed viewport, mission turnover, hangs, disconnect and cancellation during held input. Require released controls, no delivery to unrelated windows, explicit rearming and independent recovery.
- [x] 3.2a Prove independent release on the isolated receiver and [replay packaged focus and transition evidence](../../../docs/runs/2027-01-01-gameplay-mcp.md#3-isolated-controls-and-recovery). Leave physical takeover, foreground and real host interruption unqualified.
- [x] 3.3 Document the supported actions and capability matrix. Replay the interruption procedure from a fresh client. Confirm unqualified native modes reject actions and no background control or system shortcuts are possible. Scope covers the [isolated controller](../../../tools/ue_wrapper/gameplay_mcp/README.md#exercise-an-isolated-controller) and rejection on unqualified sources.

## 4. Supervised gameplay and handoff

- [ ] 4.1 After authorization and read-only preflight, verify the focused paired route on the test copy with the player. Confirm menu selection, targeting, camera, pause, takeover, sound and clean exit. Keep failures open and retain observation if control is unreliable.
- [ ] 4.2 Exercise the two-mission FCA versus Klingon sequence with bounded waits. Verify zoom before and after damage, pullback, Forfeit, fresh roster and the second mission. Check an interrupted sequence stops with the last verified step and no replayed action.
- [x] 4.2a [Rehearse the complete and interrupted scripts](../../../docs/runs/2027-01-01-gameplay-mcp.md#4-offline-scenario-and-release-boundaries) with generated events and a new grant for each mission. No live actions.
- [ ] 4.3 Compare the report with source logs and player observations. Use the [enhanced control](../../../docs/DIAGNOSTICS.md#enhanced-two-mission-control) only through an independently qualified route or player input. Check both measured startup windows and steady deadlines. Record unavailable evidence and retain separate pairing and quality decisions.
- [x] 4.3a Recompute [both historical A mission budgets](../../../docs/runs/2027-01-01-gameplay-mcp.md#4-offline-scenario-and-release-boundaries), reconcile the [005 native intervals and B/C ambiguities](../../../docs/runs/2027-01-01-gameplay-mcp.md#11-what-the-clocks-prove) and keep actual admission separate from observed appearance.
- [ ] 4.4 Verify recovery after game exit, protected files, saved profiles, ordinary launcher preflight, independent inspector operation and a player package free of MCP dependencies and evidence.
- [x] 4.4a [Check the existing package and separate inspector](../../../docs/runs/2027-01-01-gameplay-mcp.md#4-offline-scenario-and-release-boundaries). Reject gameplay MCP inputs during staging. Verify unmodified launch preflights independently. Confirm full game recovery after any later live trial.
- [ ] 4.5 Update the owning contracts, diagnostics, run record, handoff, repository status and dated Obsidian tracker. Read back links, limits and unresolved sponsor checks. Run strict OpenSpec validation and check the diff.
- [x] 4.5a Record the developer-only checkpoint, [reproduction steps](../../../tools/ue_wrapper/gameplay_mcp/README.md) and remaining gates. Keep the final live review open.
