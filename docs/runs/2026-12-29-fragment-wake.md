# KCL first-frame notification checkout

## Change and scope

Follow-up to [the activation probe](2026-12-29-fragment-activation.md). The native scene worker could wait ten milliseconds before noticing a captured piece. The supervisor could then wait another five milliseconds before starting decode. The existing faster worker cadence only applied once a job had entered the queue.

A completed BRK capture now signals an auto-reset worker event after the ready flag. The worker also checks the original stop handle first. After publishing a fragment slot generation it signals a second auto-reset event tied to the random scene name and the same current-user security descriptor. There is no extra data in the notification. Consumers still drain and validate the original slots, identities, epochs and acknowledgements. Events may coalesce. Missing notifications retain polling. Pending jobs retain the original 0.5 ms cadence. An ordinary kernel timeout measured 16.38 ms for a requested 5 ms here, so idle waits also arm a private high-resolution timer (5.30–5.34 ms observed). No system timer setting change.

The timed trace adds bounded queue observations and cumulative wake counts to break-membership.json. These are poll-end observations. A wake does not identify a particular fragment. No per-frame disk output or extra waiting in the graphics path. The installed renderer, receiver, appearance, AA selection, 200% resolution, 12 ms admission retry and native frame budgets are unchanged.

## Native worker

The x86 fixture exercises the real scene worker, streamed slot and acknowledgement loop with 24 synthetic pre-encoded 8 KiB packets per condition and a Python receiver. The interval starts immediately before the ready flag and ends after receiving the payload. It excludes capture, encoding, file writes, normal engine loads, rendering and draw decisions.

| Notification | Median ms | Maximum ms |
|---|---:|---:|
| Neither | 17.976 | 37.717 |
| Sender only | 3.185 | 23.193 |
| Consumer only | 16.250 | 19.554 |
| Both | 0.036 | 0.081 |

All four controls transferred 24 packets with clean shutdown. The idle test host can round the native ten millisecond timeout up to a system tick. Do not subtract the synthetic difference from live frame times. Build tests/m1_fragment_wake.cpp using vcvars32 and cl /std:c++17 /EHsc /W4 /WX /O2 /MT /arch:SSE2 /DSFC_NATIVE_LIGHT_DISCOVERY. Put sender.exe and the object under artifacts/bridge-simulator/<fresh label> and run tools/ue_wrapper/verify_fragment_wake.py <label>. Evidence label native47.

## GPU replay

Use the same [three-ship UI](2026-12-29-fragment-activation.md) and [five-ship](2026-12-29-five-ship-kcl.md) captures with replay_break_sequence.py. The fixture signals the real event after publishing a slot with --cadence event. Use --cadence session for the after-poll control. The producer here is a fixture. These tests do not run SFC.

| Replay | First insertions | Median offer to pool | Worst |
|---|---:|---:|---:|
| Instrumented five-ship polling, wake47E/F | 7/10 | 26.64 ms | 28.33 ms |
| Instrumented five-ship event, wake47C/D | 10/10 | 22.55 ms | 31.35 ms |
| Instrumented event including UI controls, wake47A–D | 20/20 | 22.84 ms | 31.35 ms |
| Installed Shipping event, wake47Ship1–4 | 20/20 | 21.58 ms | 27.70 ms |

A and B use moving and fixed UI. C and E use --five-ship. D and F add --keep-kfts. Ship1–4 use A, C, D, B respectively without --candidate. All 20 installed pieces hit the preload cache. Queue observation to catalogue publication took 3.61 ms median and 4.40 ms maximum. Existing Geometry AA bypass still occurs as new meshes arrive on steps 11–15, then recovers on 16. The first ship_triangle::Cache lookup requests asynchronous upload and returns no geometry, so collect cannot select coverage for the whole cohort yet. Track independently. No geometry or shading shortcut introduced.

Across 1,402 measured positive-step frames in A–F there were no whole-frame fallbacks. Reservation to UE publication took 4.45 ms median, 7.00 ms p99 and 11.74 ms maximum. Publication to receiver acquisition took 0.010 ms median and 0.20 ms maximum. Receiver submission to observed ready took 6.81 ms median, 7.76 ms p99 and 11.30 ms maximum. The longest UE interval occurred on B step 22 with pool delivery at 17.80 ms. The slowest arrival was C step 13, reserved at 13.34, published at 19.17, submitted at 19.73, ready observed at 31.03 and pool at 31.35 ms. The waits can overlap. The ready interval includes scheduling and fence observation. The result improves median headroom but cannot rule out live submission stalls. Join report_fragment_activation.py rows using frame, sequence and hash.

## Qualification and live gate

Native component and scene tests passed. All four Shipping single/cohort additive/replacement qualifications renewed under artifacts/ue47. Rollback manifest verified. 64 targeted Python tests passed. Timed transfer52 and normal calibration preflights passed. Keep 5Q.B8 open. Run the 90-second transfer52/check.cmd --execute with the KCL visible and escorts if convenient. Compare queued_ns, observed_ns, published_ns, first pose and actual inserted IDs, receiver decisions and pool time. Report first-frame membership separately from whole-frame fallback, viewport and AA readiness. No game run by the agent.
