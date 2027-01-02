# Extreme zoom, GPU clocks and submission timing, December 30

See the [single-mission regression diagnosis](#single-mission-regression) for the December 30 results and the [December 31 follow-up](2026-12-31-zoom-baseline.md#coverage-at-the-same-zoom) for the two-mission coverage comparison.

## Initial decision

Use one [timed two-mission zoom checkout](../DIAGNOSTICS.md#mission-startup-timing) for the next measurement. Keep the renderer, maximum-performance assignment, offscreen pacing, 200% scale, Adaptive interior AA, 8× Geometry AA, 16× filtering, lighting and damage unchanged. The first second of each mission still allows 50 ms per request. The steady limit remains two 60 Hz periods (33.3334 ms on the recorded 10 MHz clock). No driver, SFC, inspector or player rendering changes. A second mission reset and acceptance of zoom remain open.

The evidence points to two costs. More screen coverage raises the time until the receiver sees the GPU finish. Weapon lights also delay the point when UE hands off the frame. The large difference in available GPU speed between fullscreen gameplay and offline tests makes those costs harder to absorb. Only gameplay can settle whether focus or the presentation state explains the lower clocks. No evidence establishes a sudden downclock at the moment of fallback.

## Rechecked gameplay

The [overnight evidence](2026-12-30-mission-startup.md#gameplay-and-close-zoom) is from `artifacts/remix-runtime/runs/20261230-064335-740255-in-game`. Rejoined all 2,973 requests to the receiver by frame, sequence and hash, then matched each receiver output. The first 36/36 succeeded. Of 2,937 steady requests, 169 timed out. The FCA retained its prepared layout. The first 211 light-damage frames succeeded, followed by a cluster of 168 misses over frames 2191–2815, then 215 successes at the same damage tier. No continuous pose record exists for that run. The player identified the close-up.

| Gameplay group | Frames | Offer to receiver | Receiver submit to observed UE completion | Frame start to available image |
| --- | ---: | ---: | ---: | ---: |
| Before damage, no weapon light, inserted | 1,847 | 6.55 | 11.80 | 19.52 |
| First light damage, inserted | 211 | 6.64 | 13.20 | 21.12 |
| Close cluster, no weapon light, inserted | 457 | 6.37 | 21.85 | 29.11 |
| Close cluster, no weapon light, timeout | 138 | 7.10 | 26.88 | 34.89 |
| Close cluster, weapon light, timeout | 30 | 15.86 | 22.76 | 40.23 |
| After cluster, inserted | 215 | 5.96 | 12.36 | 19.35 |

All timing columns are independent medians in ms. The receiver's submitted timestamp follows its D3D11 flush. The observed UE completion interval includes queued commands, GPU work, scheduling and CPU wakeup latency. It cannot be interpreted as exact shader duration. The receiver admission and submission steps themselves took about 0.34 and 0.12 ms in the cluster. The final acknowledgment and publication took about another 0.51 ms. Of 169 misses, 141 had already passed the deadline when the UE fence was observed, 24 more crossed at publication and four had under 0.05 ms left at publication.

Two spans of source weapon activity, 2588–2603 and 2780–2793, account for the 30 lit misses. The other 138 cluster misses include the longest run of 24 without a weapon light. Outside the cluster 38 of 39 lit frames succeeded. These are source-bank observations. The independent export watcher sampled the descriptor in the Writing state for a median span of 11.78 ms with a weapon light versus 2.52 ms on unlit timeouts. These spans are lower bounds between first and last observations of a reserved slot. UE publishes the packet after queueing its copy and fence signal. The extra time precedes the receiver, and cannot be uniquely assigned to CPU, GPU queue pressure or a particular shader.

## Clock comparison

Matched recorded DXGI fullscreen requests from the ReShade logs to Windows wall-clock timestamps in the NVML samples across 14 usable December 29–30 runs. The comparison uses the last fullscreen-on request and its matching off request on that chain. Medians in the three seconds before the request were 2,610 MHz in all 14. In the 1.5–6 second interval after entry the medians were 705–855 MHz. In 13/14 a sample reached at least 2,500 MHz within 1.52 seconds after the off request with UE still alive. In 10 of those both SFC and UE still had process readings. One trace lacked a matching high sample before teardown. These are requested presentation transitions. The earlier logs did not observe focus, scheduling class or actual P-state.

On the latest run the clock was 780 MHz in menus, about 1,170 MHz before damage and 1,290 MHz in the close cluster. It reached 2,610 MHz 0.69 seconds after leaving fullscreen while both processes were still sampled. Memory remained at 10,501 MHz. The relationship to presentation is stronger than the relationship to a damage transition. The clock increased under close-up load.

Read-only NVAPI inspection found Prefer maximum performance on the active Shipping executable. SFC matched the Starfleet Command Orion Pirates profile, with no explicit power or foreground/background rate override among the queried fields. The older simulator name matched Zoom. A byte-identical copy under a neutral name still boosted. A second UE package (`max01`) has identical runnable payloads, including the same Shipping binary, but no matching application profile. Two file manifests differ. With 9.5 seconds of passive publication delay, the assigned path held 2,610 MHz before demand. The unassigned path fell below 900 MHz. Both boosted to 2,865–2,880 MHz under demand. This confirms the profile affects idle behavior offline. It does not establish that the same preference controls fullscreen play.

Short and long waits, a 27-second rendered settle, additional hidden D3D11 devices, separate hidden classic and flip swap chains and same-device hidden 1920 × 1080 presentation all failed to reproduce sustained low clocks. At 25, 40 and 60 requested frames/s with same-device presentation, median fixture costs were 21.12, 20.90 and 21.82 ms. Without presentation they were 21.24, 20.95 and 22.02 ms. These are pacing targets, not delivered FPS. No desktop focus change or fullscreen transition was attempted. The controls isolate request pacing and hidden presentation only.

## Paired offline coverage sweep

Used the actual FCA and KFF packets from the overnight run. Verified both source packet digests, both applied layout keys (`ba52e87096…` and `5549acbe1f…`), both owners' visible output, independent sample comparison, and the steady AA path. The camera and secondary position are synthetic. A pilot at distance 10 fully occluded the KFF and was excluded. The complete sweep used the same unobscured secondary location at all distances. The light control used a single fixed type-5 source with the recorded RGB and a range of about 4.28, three model-space units above the FCA origin along the game vertical. Weapon shadows remained enabled. These are four-second measured intervals after warmup.

| Synthetic depth | FCA state | Coverage | Median / p95 ms | UE 3D ms per request | Offer to receiver ms | Submit to observed completion ms | Misses |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 80 | Light damage | 0.66% | 14.35 / 16.00 | 7.84 | 6.29 | 6.76 | 0/235 |
| 14 | Light damage | 20.52% | 17.41 / 19.25 | 8.76 | 7.17 | 8.66 | 0/226 |
| 10 | Light damage | 32.02% | 19.16 / 20.55 | 10.11 | 7.14 | 10.65 | 0/209 |
| 8 | Undamaged | 36.68% | 19.88 / 21.36 | 10.00 | 7.42 | 10.91 | 0/200 |
| 8 | Light damage | 36.68% | 19.48 / 20.42 | 9.59 | 6.59 | 11.38 | 0/205 |
| 8 | Light damage and weapon | 36.68% | 25.53 / 27.80 | 20.06 | 14.75 | 9.15 | 0/156 |
| 6 | Light damage | 42.87% | 20.11 / 21.47 | 13.47 | 6.61 | 11.86 | 0/199 |
| 6 | Light damage and weapon | 42.87% | 26.01 / 27.15 | 19.69 | 14.44 | 10.03 | 0/154 |

Coverage uses the independently counted owner samples divided by eight samples per pixel in the 1720 × 1020 viewport. It is one static verification per case. UE 3D is an interval estimate from Windows cumulative 3D engine running time divided by the request rate. It includes other work in the process and can overlap receiver work. Do not sum the columns. The native commit timestamp query measured 0.77–1.87 ms across the sweep. Windows reported normal GPU scheduling class for all three processes, P0 and median graphics clocks of 2,865–2,880 MHz.

The table accounts for 1,584 measured requests. All joined to the new pose data and receiver timestamps. The same depth-8 FCA alone took 19.55 ms. In the other camera orientation used overnight, the same synthetic weapon control increased 21.66 ms to 26.88–27.02 ms. Thus weapon activity was expensive in both orientations. The new trace took 12.3–14.0 microseconds median per new pose and the separate child took 1.69–1.96 ms median per sample across the table. The startup-cadence control recorded 157 short intervals before returning to the longer interval.

Across all 52 completed controls there were 10 measured timeouts in 9,567 requests and zero measured AA bypasses. All 10 occurred on the older single-FCA controls, with 23.96–48.85 ms from offer to receiver even at high clocks. Separately, there were 21 warmup timeouts across the 52, including two before the depth-6 lit interval and one before the single captured FCA interval. This is evidence that occasional pre-receiver stalls are still possible. It does not reproduce the sustained live failure. Each trial was one mission.

## Reproduction and verification

Local ignored evidence is in `artifacts/bridge-simulator/power50`. From the repository root use the project Python runtime with `-B` and the local `clock-history.py`, `analyze.py` and `spans.py` scripts in that folder. The latter two join the overnight trace and completed simulator trials. The final sweep uses the `captured_pair_watch_probe` tags ending in `edge`. The pilot lacking secondary visibility has no summary. The test harness, input digests, timings, pose records and raw clocks remain local. The production renderer and inspector were unchanged.

All 128 resolved profile values match the gameplay capture. All 27 unique watched inputs retained their hashes. The focused zoom and performance tests passed. On Windows the repository suite ran 1,498 tests, with 1,495 passes, two skips and one stale local fixture error. The default `test_fca_contacts.FCAContacts.test_all_painted_contacts` reads a December 11 manifest pointing at the pre-migration texture folder. An isolated rerun using the same nine pairs and schema with the verified current root passed. The historical manifest and saved profile were left untouched. The sandbox had also denied several shared memory and hardlink fixtures. They passed on Windows.

The two-mission zoom, ordinary two-mission and normal untimed launchers passed read-only preflight before the following gameplay run.

## Single mission regression

The player saw flicker in fullscreen run `20261230-204600-307606-in-game`. The bridge timed out and showed the native ship while waiting for the UE image. The source damage scalar stayed zero, both ships remained undamaged and no weapon lights were active. The prepared FCA and KFF layouts were bound by frames 65 and 54 respectively. All 173 steady misses had a matching published result containing both owners. On a damaged ship the same switch also replaces the UE damage appearance for that frame.

### Where the deadline was lost

Of 1,133 offers, 958 inserted and 175 timed out. Startup used 50 ms on frames 36–67. Frame 45 has no matching receiver record. Frame 46 took 64.77 ms from offer to receipt and 79.48 ms from gate start to publication. Those two early misses remain separate from the zoom problem. Frames 68–332 passed 265/265 at 33.33 ms. At minimum camera depth 10, frames 333–1168 missed 173/836 (20.7%). Frames 544–572 missed 29 in a row, spanning 1.155 seconds between the first and last starts. The 1720 × 1020 viewport stayed fixed. All steady poses matched by frame, sequence, cohort hash and offer time. Three successful startup offers lacked a pose.

The [December 30 policy change](2026-12-30-mission-startup.md#what-changed) removed the old rolling 33.33–40 ms steady allowance. Reconstructed that rule and reproduced the original budgets on 41,570 offers across 14 earlier captures. On this run the former limit would have reached 38.782 ms for the first close miss and 40 ms for the other 172. **167 of 173 had native ready timestamps inside the former window.** Five lacked that timestamp and one was late. Three of the five had receiver publication within 40 ms. The x86 and x64 gate replays agree. This explains why the tighter cutoff exposes a long-standing cost. Replaying timestamps cannot guarantee identical delivery under different pacing.

Median offer to receipt went from 6.71 to 6.46 ms. The interval from receiver submission to observed UE completion grew from 11.82 to 23.54 ms and reached 27.64 ms on misses. This includes queueing, GPU work and observer wakeup. Of 173 misses, 141 were past the limit at observed completion, 28 crossed by publication and four had less than 0.02 ms left. Median gate start to publication grew from 19.83 to 31.13 ms. Windows 3D running time per request rose from 12.52 to 20.47 ms for UE, while SFC held at 2.26 and 2.24 ms and the receiver at 0.008 ms. These are interval averages from cumulative counters, not isolated shader times.

### Coverage at identical zoom

Reprojected the FCA's 6,370 triangles at 430 × 255 sample centers from the recorded transforms. The projected footprint varied from 25.7% to 79.7% as the camera rotated. Its correlation with the wait for observed UE completion was 0.899. The bands below describe this trace only. There is no 65% switch in the renderer.

| Estimated FCA footprint | Gameplay timeouts | Median live ms | Two-ship replay timeouts | Median offline ms |
| --- | ---: | ---: | ---: | ---: |
| Below 50% | 3/255 | 29.55 | 0/438 | 20.86 |
| 50% to below 60% | 40/442 | 31.55 | 1/757 | 21.72 |
| 60% to below 65% | 15/24 | 34.10 | 0/43 | 22.74 |
| 65% and above | 115/115 | 36.14 | 0/188 | 24.73 |

Gate start to available image, using one median per pose when the simulator issued more requests. Live p95 in the largest band reached 39.58 ms, about 6.25 ms over the allowed time. The earlier synthetic sweep did not cover the largest angles.

The local `artifacts/bridge-simulator/zoom51` lab holds the reconstruction, per-pose timings and simulator trials. Ten measured segments covered all 836 camera positions, first with the FCA alone (1/1,383 missed), then with both original transforms, identities and camera (1/1,426 missed). The latter missed at pose 1065 with 33.18 ms before receipt. All 1,426 matched pose and output records, both owners published and no steady AA bypass occurred. No two-ship warmup misses. Solo warmups and held-angle controls are separate. A pilot exceeded the observer's timestamp capacity and was replaced by shorter complete segments.

At frame 554 (77.4% footprint), held FCA medians were 24.98 ms undamaged and 24.88 ms with light damage. With both ships moving through 510–606, medians were 21.87 and 21.96 ms. The light-damage replay missed two of 161 requests at poses 534 and 588, outside the 29-frame live burst. The undamaged replay missed none of 161. Rechecked watched hashes for 21 solo and 20 paired inputs. The standalone simulator lacks SFC's live fullscreen presentation and workload.

### What remains open

SFC was foreground throughout all 372 combat samples. UE, SFC and the receiver retained [scheduling class 2](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/d3dkmthk/ne-d3dkmthk-_d3dkmt_schedulingpriorityclass). Median clocks increased from 1,185 to 1,320 MHz and reached 1,365 MHz during the worst second. Standalone medians were 2,865–2,880 MHz. P0 stayed active, peak readings reached 36 °C and 81.7 W of 285 W, and [NVML reason flags](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlClocksEventReasons.html) showed no thermal or power cap. After combat, focus changed for over eight seconds with clocks still at 780 MHz. They recovered to 2,610 MHz after SFC requested fullscreen exit. Focus alone does not explain this trace. The driver mechanism remains unproven.

The Shipping executable still has Prefer maximum performance. With approval, compare a reversible SFC-only profile trial against this baseline at matched coverage and verify restoration. Keep fullscreen, quality, settings and both deadlines fixed otherwise. The player ran one mission, so live second-mission rearming remains unverified. No power policy or rendering changes were made for this diagnosis.
