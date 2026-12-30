# KCL activation and viewport verification

Live run 20261229-225455-194684-in-game. Join receiver-decisions.csv and receiver-timing.csv to NATIVE-GATE-001.bin by frame, sequence and hash. All 1,790 native offers had a publication, with 1,789 insertions. Two startup publications had no matching offer. All 350 changes between consecutive receiver rectangles matched native offers. They span 123 rectangles across the run, including intermediate UI animation frames. Native generation remained 1. Offer to pool median was 20.9229 ms with changes and 20.9182 ms without. The only miss was at the first KCL piece on frame 1576, during UI motion. Close viewport reallocation based on this and the [controlled tests](2026-12-29-maximum-viewport.md). Keep first-frame insertion separate.

KFF, KCA and KCL, parent revision 3, epoch 2. Pieces 2, 1, 4, 3, 0 first appeared on frames 1576 through 1580. All five preloads hit. The first two pieces appeared one frame late. The first offer reached receiver at 26.53 ms, ready fence observation at 34.86 ms and pool at 35.46 ms against 33.33 ms. No receiver rejection.

The service observed the first definition at +11.51 ms. Export was observed writing at +14.05 and still writing at +24.25 ms. Receiver admission at +26.92 and submission at +27.07 followed acquisition promptly. On 1577 the next definition appeared at +14.62 ms, the receiver saw the frame at +22.60 and the pool at +33.86 within its 35.61 ms budget but without the second piece. Publication and writing observations are samples. The live build has no precise UE thread split.

## Offline isolation

In an isolated Shipping copy, time registry, capture, export render command and RHI publication using buffered QPC records. Match by frame, sequence and cohort hash. Replay the captured three-ship order with synthetic escort positions, the first piece camera adjusted for width and a two-second settle. Use fixed 1920 width or replay 1720 through 1920 including 1810, 1867 and 1920 around first arrival. Same 200% quality, AA, assets, original 12 ms shared admission retry window and native deadlines. A preload hit says the resource is resident. It does not establish first-frame membership.

| Trial labels | First insertions | Feed to decoded | Catalogue | Export reserved | Receiver | Pool |
|---|---:|---:|---:|---:|---:|---:|
| uiProbe1–2, uiFixed1, 1 ms fixture | 15/15 | — | 8.10 | 10.53 | 18.29 | 24.43 |
| uiSession1–4, session intervals, packet just after poll | 12/20 | 7.31 | 12.08 | 13.69 | 19.16 | 26.42 |
| uiWake1–4, same phase with early wake | 20/20 | 2.64 | 6.88 | 9.40 | 15.07 | 22.06 |
| uiEarly1–2, session intervals, packet just before poll | 10/10 | 2.14 | 8.12 | 10.25 | 16.86 | 23.27 |

Medians in ms from offer except the feed interval, which includes scheduling and worker collection. Odd session, wake and early runs used moving UI, even runs fixed. The after-poll fixture intentionally incurs a full idle wait. It models a bad arrival phase and cannot estimate live failure rates. The early wake uses fixture knowledge of packet exposure. Preliminary uiBurst1–2 chose the sleep before feeding and missed that initial wait (6/10). Separate uiLate1–2 and uiLateFixed1 withheld the first two packets for at least 5 and 8 ms beyond owner observation. They inserted 10/15 including a miss at fixed dimensions.

Session versus wake medians from decode observation to catalogue were 2.10 and 2.06 ms. Completed asset processing through admission when recorded took 0.065 and 0.063 ms. Export reservation to render command took 4.97 and 4.92 ms including queued view work, then 0.57 and 0.51 ms to RHI publication. Publication to receiver was 0.011 ms for both, receiver to pool 7.13 and 7.14 ms. These are CPU observations including waits, not pure GPU execution. The long live writing interval was not independently reproduced. A tick can cross the retry boundary during admission and still omit a piece, as in uiSession4 step 11. Check actual membership independently of timestamps.

SourceReader.admit registers fragment jobs only after consuming a complete transfer. CohortSourceService.poll_interval shortens 5 ms to 0.5 ms for known jobs. An arriving packet can miss that first check. Next test a producer notification that wakes the service on BRK transfer availability, retaining polling for recovery, slot validation, owner identity, worker isolation and unchanged deadlines. Verify the same-frame snapshot includes the binding. Measure idle cost, five-ship replay and live writing tails before closing B8. No player fix staged.

## Repeat

Use project Python with tools/ue_wrapper/prepare_activation_probe.py in a fresh experiment directory (the script refuses reuse). Build the resulting artifacts/bridge-simulator/activation/src/ue_wrapper/SFCUEWrapper.uproject with UE 5.8 Build.bat SFCUEWrapper Win64 Shipping -Project=<absolute uproject> -WaitMutex -MaxParallelActions=2 -NoUBA. Run the script with --package. Reuse the retained package for additional runs. Build the x86 fixture with tools/ue_wrapper/build_bridge_simulator.ps1 -BreakSequence.

Run tools/ue_wrapper/replay_break_sequence.py <live run directory> <fresh label> --candidate artifacts/bridge-simulator/activation --ui moving --cadence session. Substitute fixed for moving, burst for session to model wake, or add --before-poll for the phase control. Run tools/ue_wrapper/report_fragment_activation.py <labels separated by spaces> for joined CSV. Logs are in artifacts/bridge-simulator/sequential. The two disposable Intermediate folders were removed after testing. Keep the package and raw traces.
