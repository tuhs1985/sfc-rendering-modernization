# Ship replacement timing investigation

## What the recorded gameplay establishes

The [combined checkout](2026-12-26-ship-super-resolution.md) has three fallback events after the first insertion. Match frame, sequence and cohort within run 20261226-195316-843438-in-game. The native gate's previous present to next gate start interval includes game work and any intervening stalls. It is not a CPU scheduling trace.

- At 17.56 s the 244.96 ms gap predates the request for frame 787. UE output 714 belongs to frame 786 and 715 to 789. The receiver log is continuous across those output numbers. SFCGameOutput.cpp assigns Producer.Submitted + 1 and SFCOutputProducer.cpp increments only on submission. Thus 787 and 788 never got their own UE submissions. Whether UE missed the source snapshots or declined them is unresolved. Frame 789 reached the receiver at 39.46 ms.
- At 56.09 and 78.32 s the gaps before the frame were 0.83 and 1.38 ms. Both offers took about 0.14 ms from gate start. Receiver entry took 22.23 and 32.03 ms from offer. The remaining work to pool publication took 12.65 and 1.38 ms. Both missed the 33.333 ms budget. Arrival at the receiver includes UE work, scheduling and handoff. It is not a measurement of IPC alone.
- The three matched misses had the three longest offer-to-receiver intervals among 4,616 joined requests after startup. Median 5.97 ms, p99 10.71 ms. Output numbers 715, 2799 and 3731 do not immediately follow 32-row receiver flushes. The second model's saved files appeared at 44.60–44.99 s. Neither model arrival nor a particular camera action is established as causal. No evidence ties this earlier run to the LLM currently loaded.

## Offline evidence

Rejoined 26,924 measured offers across the [16 qualified zoom trials](2026-12-26-zoom-regression.md) plus full-sr30. All seven misses were at outputs 151–164 and 2.234–2.844 seconds into the measured interval, while distant. This is a useful reproduction window, not proof of a fixed timer. Full-sr30 reached the receiver at 51.45 ms, with the pool available at 58.15 ms from offer. The original report uses frame start for its slightly larger values.

The new tools/ue_wrapper/export_watch.py helper uses a read-only view of the version 4 export mapping. It verifies the renderer child, session and QPC frequency. No event handles, slot writes, waits in the renderer, priority changes, graphics changes or deadline changes. It samples every ~2 ms for up to 330 seconds or 140,000 iterations. Phase 1 is reserved while UE queues copies and a fence signal, 2 is published awaiting acquisition, 3 is acquired and 4 is complete. These are sampled observations. A missing phase is inconclusive. A long gap before phase 1 may also reflect delayed sampling. The observer can itself affect CPU scheduling.

The isolated Windows fixture in artifacts/scheduling31/fixture used the project channel and separate processes. With one 40 ms delay at a time, both repeats correctly identified Writing, Published and Reading respectively. These checks do not measure the real GPU or actual UE scheduling. Three observer tests, two existing stage timing tests and eleven performance monitor tests passed. All 53 baseline hashes matched. Diagnostic preflight passed.

## Instrumented GPU follow-up

Eight offline Shipping sweeps, 13,960 measured requests. The starting device had 10,668 MiB free. Each generated profile matched rim28/flash.json, with packed textures, 200%, Adaptive, 8x Geometry AA, depth blend and 16x anisotropy. All six initial readbacks per sweep passed and no invalid or partial results were reported. All 53 protected hashes matched. No runtime, priority, graphics or deadline policy change.

| Local rim29/full- trial | Requests | Misses | Start to ready median / p95, ms |
|---|---:|---:|---:|
| watch1 | 1783 | 1 | 15.56 / 21.58 |
| control31 without observer | 1751 | 11 | 15.62 / 22.48 |
| watch2 | 1770 | 0 | 15.14 / 22.05 |
| watch3 with 4 s pause before measurement | 1773 | 2 | 15.84 / 22.39 |
| watch4 with cadence and gap probes | 1548 | 0 | 18.92 / 20.69 |
| watch5 requesting no thread lag | 1789 | 0 | 16.23 / 20.42 |
| watch6 requesting no thread lag | 1774 | 1 | 15.42 / 20.65 |
| watch7 | 1772 | 1 | 15.32 / 20.56 |

Percentiles exclude missing readiness timestamps, misses include them. Each observed trial sampled every measured request at least once. From watch2 onward a separate QPC heartbeat records idle polls as well. Phase times are observations, not exact transitions. These trials cannot determine whether the observer affects the frequency of rare events.

- At output 166 in watch1, UE was still writing at 40.69 ms and the receiver entered at 40.74 ms. In watch2, 3, 6 and 7 the first Writing sample around outputs 156-159 arrived 19.31-29.41 ms after offer despite regular polls. The receiver entered within 1.9 ms of the last Writing sample in those cases. Focus on source pickup, UE tick and work before export reservation. There is no evidence here for tuning the receiver wake or extending the deadline. Shipping does not expose precisely which pre-reservation operation stalled.
- The control missed once early plus ten consecutive requests at 35.093-35.515 s in the cropped phase. Outputs jumped from 1534 to 1536. At most one submission for ten requests. The receiver only logs reserved game pool slots, so no stage breakdown for that burst. This is an offline reproduction of a burst, not proof of the same cause in gameplay.
- In watch3 a four-second input pause produced an immediate miss with Writing observed at 2.16-31.57 ms. The later spike still occurred at output 158. In watch4, limiting the synthetic source to 30 Hz for the first 6.5 s and injecting nine 245 ms pauses from 8 s onward produced no misses. First frames after the short gaps reached readiness in 18.9-23.2 ms. The existing adaptive policy selected above 33.333 ms on 15 frames (maximum 34.595), but every frame fit 33.333 ms anyway. No pacing adjustment proposed.
- The process-only no-lag flag did not eliminate the spike. Shipping did not emit a console-variable confirmation, so do not infer an effective override. Keep normal scheduling.

## Next gameplay evidence

Local artifacts/scheduling31/check.cmd passed read-only preflight. Use --execute with the FCA and Klingon, hold at distance five seconds, then hold maximum zoom for about 20 seconds, pull back and repeat, switching targets. Note mission times for flashes. Exit normally. Run tools/ue_wrapper/report_export_watch.py on the resulting run directory and verify export-watch.log, export.csv and export-qpc.bin. A missing sample alone proves nothing. No gameplay acceptance yet. Obsidian sync pending.
