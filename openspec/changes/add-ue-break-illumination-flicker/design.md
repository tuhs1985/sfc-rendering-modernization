# Design

## Context

Reviewed the saved BREAK-PIECE-001 binaries under artifacts/remix-runtime/runs on December 16. Subtract the kind 110 factory timestamp from the first matching 111 constructor and 112 indexed draw using the 10 MHz header frequency. Match ship, visual and parent epoch, then child and piece index. Each trace has four pieces and 32 indexed submissions. Times are milliseconds to the earliest child and earliest native submission, not display latency.

| November 7 FCA run | First child | First draw | Status |
| --- | ---: | ---: | --- |
| break-20261107-042142-337901 | 0.0814 | 2.2623 | Incomplete, corroboration only |
| break-20261107-044811-246216 | 0.0732 | 3.0837 | Finalized |
| break-20261107-050659-161275 | 0.0450 | 0.8466 | Finalized |

See [probe](../../../tools/break_probe/run_probe.py), [simulation evidence](../../../docs/runs/2026-11-07-codex-break-simulation-review.md) and [two-parent gameplay](../../../docs/runs/2026-11-08-codex-live-break-success.md). Earlier owner rows in these captures concern model setup. No reliable earlier destruction signal was observed in the recorded channels. This does not exclude an uncaptured simulation event.

## Goals / Non-Goals

Make power loss readable on the first UE debris frames. Do not predict death from hull state, prolong intact drawing, synthesize a new scene or wait for an optional texture. An intact surge would require separate evidence of an earlier owner-linked irreversible event and a renderable intact frame.

## Decisions

- The native factory in tools/m1_component/m1_component.cpp retires the intact render owner before child construction. A 60 Hz frame is about 16.7 ms. Use the existing qualified parent relationship in SFCSessionSubsystem and SFCSceneData. Start once at first renderable UE fragment, independent of atlas readiness. No new native event or protocol is planned.
- Key a sequence by session, mission lifetime and parent owner epoch. Use stable source illumination identity for a deterministic per-map pattern. Never key on shared material pointers, arrival order or damage atlas IDs. Preserve the start time through rebinding. Keep completed state until sibling admission is closed, then release it. Reset on mission/session teardown and clear stale material parameters before reuse.
- Proposed defaults when opted in are 2.5× peak (1–3×), a 250 ms surge, irregular pulses through 1.2 s and staggered extinction by 2.5 s. Scale phase boundaries with duration. Rate controls pulse spacing. Allow brief recoveries before cutoff only. Use smooth bounded transitions and no synchronized full-screen flashes. Verify a pause-aware source clock before implementation. If unavailable, resolve that gap before promising pause behavior.
- In BuildBridgeCommandlet multiply the hull-only Tinted branch before LitArt adds damage. Keep the multiplier neutral at 1 outside the effect. Preserve existing master and ray contribution controls. Use per-instance parameters with one shared value per source map on a parent. Never scale combined emission or change coverage. No texture regeneration, synchronous reads or additional GPU transfers.
- Keep controls optional in the existing appearance workflow. Clamp invalid input, preserve legacy profile loading and explicit save semantics. Keep recording off in normal play. Diagnostic traces are optional and bounded.

## Risks / Trade-offs

A first-renderable anchor trades alignment to the native explosion for a visible surge during slow fragment preparation. Check late pieces and cache reuse under fleet load. Bright peaks can clip in post-processing. Compare isolated hull and damage contributions before judging final appearance. A missing binding follows existing rendering behavior. Disabling the option restores the baseline. No release package, game files or inspector changes.
