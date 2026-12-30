# Bridge CPU and GPU isolation • December 29

Base commit `0820732` on `codex/damage-layout-variants`. The [initial sweep](2026-12-29-bridge-simulator.md) left the cause of the fleet slowdown open.

## Offline tests

Task 3.1 added six tests. They reproduced missing accounting and grid options before implementation. All 12 tests in `test_bridge_*.py` then passed, including clock and identity mismatches, dropped/reset counters, coverage of the measurement interval, invalid GPU timestamps, missing fence evidence, timeout classification and the matched-area depth calculation.

## Instrumentation and pilot checks

The isolated process uses the established offscreen Shipping renderer, output consumer, native gate and profile. The additional observations are opt-in. No player or inspector shader, transport, driver profile, adaptive policy or installation changed. The simulator build generates diagnostic header copies only in its ignored build directory.

- The previously qualified receiver observes the packet, UE fence signal, return acknowledgement and publication. Join each steady frame by frame number, sequence and cohort hash within its own run. All CPU wall timestamps use QPC. A late observation can include scheduling, driver and queue time. A missing fence event is unknown. The deadline check uses the existing 33.3334–40 ms adaptive range and retains the actual per-frame budget.
- Use process kernel plus user time for CPU core equivalents. Windows GPU Engine counters report each PID's cumulative engine running time. Never add overlapping CPU threads to wall time or sum concurrent engines. Process samples every 100 ms include only the measured window. Device clocks and utilization are contextual. The first observer enumerated Windows threads on each sample. Repeating discovery took about 45 ms. The revised observer discovers threads once during warmup. Thread data is approximate and excludes late threads, while process CPU covers all threads. The revised observer itself used 0.028 cores at 32 ships in cost02.
- Sample the immediate D3D11 GPU timeline from the first commit to just before the last lease signal. Capture the end of the first owner's work separately. Exclude disjoint samples and use the query frequency. Read back after the timed window. Durations include any bubbles and scheduling between submissions. A marker **after** the final signal measured 16.79 ms at one ship in costpilot01 because it could wait for the next batch. Moving it before the signal in costpilot02 measured 0.41 ms, with whole-frame medians of 13.46 and 13.34 ms respectively. Exclude the faulty pilot from conclusions.
- In cost02, the 32-ship instrumented case verified all 32 owners with zero pixel discrepancies. The 148 complete frames had 148 valid insertion spans. The receiver joined 174 of 175 attempts. The final timeout lacked a receiver row at teardown. The standalone 64-ship case joined 128 of 128 attempts. The player cohort qualification remained valid.

## Repeated observations and controls

All trials used the pinned FCA scene, packaged offscreen Shipping renderer, 1920 × 1080 target, 200% scale, Adaptive interior AA, 8× Geometry AA and 16× anisotropy. The graphics profile digest starts with `dabc2be7`. Runs used the existing adaptive budget of 33.3334–40 ms. Startup and pixel verification are outside the measured window. Each grid sample lasts four seconds. Counts are full insertions or timeouts. A median or 95th percentile of completed work omits missed tickets and is never a frame rate.

### Original synthetic workload

In `cost02` replay delivered 227/227. The one, two, four and eight owner grids delivered 236/236, 236/236, 236/236 and 234/234. The following table reports **missed / attempted**. Controls leave the original game, scene and profile alone.

| Trial | 16 | 32 | 64 |
| --- | ---: | ---: | ---: |
| Control without new counters, control02 | 0/217 | 32/178 | 46/130 |
| Counters on, cost02 | 0/219 | 27/175 | 45/128 |
| Matched area, area02 | 6/193 | 36/177 | 48/105 |
| 12 extra seconds before sampling, settled01 | 0/222 | 39/188 | 48/139 |
| Matched area after 12 seconds, settledarea01 | 0/219 | 39/184 | 47/133 |

The 12 seconds are extra rendering **before** sampling. No ticket gets extra time. For both settled trials the preparation queue drained before the sample and every owner had an atlas. Matching area moves the grid in depth. Verification observed 105,162 / 108,936 / 105,972 covered pixels compared with 105,162 / 222,810 / 449,764 at fixed depth. It holds approximate pixel coverage constant, while triangle count, screen distribution, object size, number of insertions and the synthetic damage schedule can still change. The 16-ship matched and standard grids are identical. Their variation is evidence against a hard threshold.

### Where the time goes

Figures below come from `settled01`. CPU is average occupied core equivalents. GPU engine activity is the Windows 3D counter for that process. Device utilization is a separate median. The insertion spans cover the same submissions at different boundaries. They overlap and cannot be added together.

| Owners | UE CPU | Prep / coordinator CPU | Native CPU | Receiver CPU | UE / native 3D | Device | Native submission wall, median | Insertion GPU, median |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 3.00 | 0.12 | 0.11 | 0.02 | 59% / 13% | 68% | 1.14 ms | 3.36 ms |
| 32 | 2.86 | 0.21 | 0.17 | 0.02 | 34% / 19% | 65% | 2.07 ms | 6.25 ms |
| 64 | 2.67 | 0.20 | 0.16 | 0.04 | 28% / 22% | 55% | 2.96 ms | 10.83 ms |

At 64, matching area still cost 10.61 ms on the insertion GPU timeline. In settled01 the first owner cost 0.47 ms and the remaining 63 averaged 0.164 ms each within the median split. The [receiver](../../tools/remix_runtime/d3d9_game_receiver.h) reuses filtered color, then calls the viewport [compositor](../../tools/remix_runtime/ship_replacement_compositor.h) once per accepted owner. That cost limits throughput. The same ticket has to become ready **before** its insertion can run. A slow insertion can affect a later request, but cannot directly cause its own upstream timeout.

### Startup CPU work

`settled01` recorded one distinct pack and 16, 32 and 64 successful validations. At 64 owners the same 75,500,563-byte legacy card file went through [card_header](../../src/rendering/ue/damage_lookup.py) 64 times via [deferred library lookup](../../src/rendering/ue/deferred_library.py). That is 4.50 GiB of logical validation reads and 6.19 CPU seconds across workers over the whole run. Physical disk reads were not measured. At 32 owners it was 2.25 GiB and 3.25 CPU seconds. At 64, coordinator CPU fell from 1.77 cores during the early cost02 sample to 0.20 in settled01. The misses persisted. Keep this separate from steady rendering and from estimates for compact packs or a prepared mod.

## Pinpointing the recurring stall

The passive export watcher matched the same frame, sequence, cohort and output, inside the offer-to-receipt window. Unreal reserves the slot after [building the capture](../../src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private/SFCGameOutput.cpp). It stays in Writing until the RHI queues the export and fence signal. These are sampled lower bounds on the time in Writing. They do not identify an individual shader or function.

| watch02 | First observed Writing, delivered / late | Observed Writing span, delivered / late | CPU cycles on earliest active UE thread, delivered / late |
| --- | ---: | ---: | ---: |
| 32 | 2.97 / 26.14 ms | 5.10 / 5.20 ms | 17.1 / 35.6 million |
| 64 | 4.34 / 38.38 ms | 11.89 / 12.36 ms | 10.4 / 36.1 million |

At 64, 45 of 46 timeouts had matching receipts. In 44, the observer still saw Writing beyond the deadline. The final missing receipt remains unknown. Median polling interval was 2.46 ms, maximum 3.67 ms. In watch01 the same split at 64 was 4.43 / 43.78 ms to first sighting and 15.19 / 15.05 ms in Writing. The separation is already present before the first observation. At 32 an offer can still arrive just under budget and then run out of time during the GPU fence wait.

For watch02, compare complete observations inside the first 12 ms of a request with at least 8 ms between samples. Median observed spans were 10.46 / 10.63 ms at 64. UE process-wide cycles were 151.8 / 37.9 million. The earliest active thread accounts for almost all of the late group activity while timely frames spread work across threads. Sample counts were 81/82 deliveries and 46/46 timeouts at 64, 146/147 and 37/39 at 32. No symbol or thread name was available. This is evidence of concentrated CPU work before export, without proving the specific call stack. [Thread cycles](https://learn.microsoft.com/en-us/windows/win32/api/realtimeapiset/nf-realtimeapiset-querythreadcycletime) and [process cycles](https://learn.microsoft.com/en-us/windows/win32/api/realtimeapiset/nf-realtimeapiset-queryprocesscycletime) are activity counts only. Never convert them to elapsed seconds.

### Why the original stress fixture overstated the problem

[SourceTimingFixture](../../tools/remix_runtime/source_timing_fixture.h) reads `game_output::Pool::stats.drawn` at byte 512. The receiver increments that field for **each successful owner commit**. The fixture changes the damage stage for everyone every 100 such draws after its initial offset. The 64-ship case can advance 64 ticks in a single returned frame. Misses in turn delay the next change. That feedback loop is absent from actual SFC damage input.

Reconstructing the counter from successful owner counts in settled01 placed all 39 misses at 32 and all 48 at 64 on the predicted shared changes. This motivated the direct measurements below. The simulator now samples the actual source damage before submission and records changes after the timing boundary. The normal receiver, source fixture, game and Shipping binary are untouched. The isolated native build also checks the pool offset at compile time.

## Damage controls

Rebuild the simulator as described in [diagnostics](../DIAGNOSTICS.md#fleet-cost-controls). For a retained cost case, run `python -B tools/ue_wrapper/bridge_costs.py artifacts/bridge-simulator/runs/sync02/64` with the documented Windows interpreter. It replays the accounting and checks any available damage-event groups by frame, sequence and distinct owner/revision pairs. It reads files only.

| Workload | 32 ships, missed / attempted | 64 ships, missed / attempted |
| --- | ---: | ---: |
| Inherited draw-count stress, legacy01 | 39/183 | 48/132 |
| Same damage without event logging, quiet02 | 8/186 | 47/133 |
| Fixed medium, medium01 | 0/233 | 1/183 |
| Synchronized medium to heavy and back, sync01 / sync02 | 4/210 | 6/161 |
| Same progression spread by owner, stagger01 / stagger02 | 0/217 | 0/123 |

At 16, medium01 returned 235/235. All 32 and 64 cases in this table had all atlas lookups at the first sampled worker checkpoint and no queued surface preparation there. The 64-ship synchronized and staggered rows use the 20-second repeats because the 12-second runs still had one pending lookup and additional binding events. Full sample lengths depend on throughput. The first **120 requests** of each matched pair are an equal-work comparison.

- Each ship changed twice, confirmed by both source rows and applied events, with no dropped events in the paired runs. At 32 both patterns sent 64 changes. Simultaneous changes missed twice, staggered missed zero. At 64 both sent 128 changes. Simultaneous changes missed at offsets 0, 1, 60 and 61. Staggered missed zero. The repeat burst at 120 again missed that request and the next one. This is a stress input control, never a proposal to defer real damage.
- The event bracket from the first to last owner was 21.84–26.66 ms at 32 and 43.81–54.04 ms at 64 across the full synchronized windows. Those are elapsed intervals on the UE update path, including diagnostic overhead and any preemption. They exclude the first owner's work up to its event and include no symbol-level breakdown. In legacy01 all 39 full-fleet changes at 32 and all 45 at 64 missed. Three more 64-ship misses occurred without a new change. Counts at 64 come from the source and gate. The 2 MiB UE diagnostic log had filled before the sample and reported 5,458 dropped events over the run.
- Logging matters near the limit. The 32-ship watch02 and quiet01 pair with 12 seconds of settling and the same observer missed 39/186 and 10/182 respectively. At 64 both missed 46/128, although quiet01 still had library work. In the fully settled quiet02 repeat all 45 full-fleet changes at 64 missed with logging disabled. At 32 only 8 of 47 missed. Do not subtract timings as an exact cost per file write. The original draw-based stimulus depends on prior success, the cap can stop file writes and the observer adds overhead.
- The existing adaptive policy chose different budgets. At 64 the first 120 tickets had a median 33.33 ms in sync02 and 40 ms in stagger02. Check readiness on a common reference too. From gate start to receiver pool publication, four synchronized and three staggered requests exceeded 33.3334 ms. Three synchronized and zero staggered exceeded 40 ms. Worst times fell from 74.28 to 36.23 ms, while median latency rose from 19.84 to 26.90 ms. At 32 both had 33.3334 ms throughout the first cycle. Maximum publication time was 43.80 versus 18.98 ms. A burst is expensive even when average throughput is good. Spreading updates does not guarantee 60 FPS.

### Implications

The simulator exposed **two separate scaling costs**. The recurring timeouts are dominated by the CPU-side burst when many ships change tier together. The steady insertion cost on the GPU grows with accepted owners even at similar aggregate area. The separate startup validation cost can consume multiple cores. None of these results establish why any specific live battle frame was missed.

Next, isolate repeated texture and parameter assignments in [ApplyOwnerDamage](../../src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private/SFCWorldDamage.cpp) from the transition weights. It revisits every owned material and all three tiers when the tier changes. A controlled variant could reuse an unchanged binding while still applying weights on the original frame. Require invalidation on new assets, material instances, family, layout and library generation, with repair, breakup and late arrival coverage. Compare all three damage schedules before considering player integration. Independently assess shared validation of identical, immutable pack data and a single owner-aware compositing pass preserving identity, depth and AA. No runtime fix, player settings, submission deadline or quality changes are part of this investigation.

## Final repeat, limitations and validation

`final01` on the rebuilt diagnostic executable returned 228/228 on replay and every measured ticket at 1–16 owners. At 32 it missed 35/148. The **early** 64-ship sample missed 71/89, with 60 on unchanged damage, 10 on shared changes and one on a partial change. Only 35 atlas hits were in the final receipt, the device median fell to 2,610 MHz and cumulative preparation JSON work was 7.47 seconds versus 3.32 in cost02. This result is retained. It cannot be explained by damage bursts alone, and the clock observation is correlation only.

Repeating the same early window with system sampling gave 44/105 and 47/106 misses in `cold64a` and `cold64b`. Respectively 33 and 32 coincided with shared damage changes, 11 and 15 occurred with unchanged damage. The two repeats had 31 and 32 atlas hits by the end, median GPU clocks at 2,880 MHz, median host CPU at 46.5% and 44.6% across 24 logical processors and at least 11.1 GiB of RAM available. Host totals include other applications. These are new service launches with OS caches left intact. The extreme slowdown did not repeat. Compare first-admission work, background packing and eventual readiness separately. Do not project the controlled post-preparation result onto the first few seconds of play.

Verification on this i7-13700KF and RTX 4070 Ti:

- Recomputed all 55 retained cases from cost02, control02, area02, settled01, settledarea01, watch01, watch02, quiet01, medium01, sync01, stagger01, legacy01, sync02, stagger02, quiet02, final01, cold64a and cold64b. The 51 instrumented cases produced 8,505 valid completed insertion GPU spans. Nine source requests lacked receiver timing. No extrapolation for those missing events. Process sampling covered at least 95% of each measured window. Do not pool miss rates across these intentionally different stimuli.
- All cases verified visible owners and a native reference frame, with one shared geometry, no steady AA bypasses, no interior bypasses and no triangle initialization errors. Warmup has separately recorded bypasses. Checked per-request bounds, original diagnostic executable retained under `bin/pre-damage-control-4E676834.exe`, rebuilt simulator, pinned inputs, profile, Shipping, receiver and qualification digests. Replacement cohort qualification passed. Temporary trial directories and processes drained. The named run results total 80,733,730 bytes in the separate ignored simulator tree.
- 44 automated tests passed (26 simulator, 2 stage timing, 12 performance and 4 export watcher). No SFC launch, desktop interaction, package replacement, driver changes or cleanup. Read-only timed preflight still needs 44,656,707 bytes more headroom within the existing UE evidence limit. The simulator does not count against this limit.
