# Exclusive tactical rendering • Passive operations and offline recovery

[Design](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/design.md) · [Scene source](2026-12-31-exclusive-scene.md) · [Preserved 5.1 findings](2026-12-31-native-layers.md)

[January 1 results and remaining limits](#first-native-work-recording)

## Acceptance and order

Use the native recordings as controls. The game and launcher stay unchanged. Keep this proof under `artifacts/ue-exclusive` and leave earlier builds, qualification and all channels used in production alone. No live draw may be removed by this work.

1. Verify the two-battle return and primary scene identity with the recorded camera and sealed offers. Exercise stale requests, missing data, pause, loss and recovery against independently expected decisions. Separate simulated device failure from live recovery. Limit the visibility claim to recorded model submissions in the measured encounter. A primary list cannot certify other graphics work.
2. Reconcile every retained display and outer scene, including backgrounds before the first ship and before the second. Separate source models from translated work and actual execution. An unknown, invisible or mixed operation counts even when it changes no final pixels.
3. Build a passive, bounded operation observer, qualify it in isolated D3D11 and translated fixtures and compare its event ledger with independent measurements. Distinguish destination-dependent UI, clears, offscreen versions, copies, resource mapping, queries and readbacks. Enumerate omissions. Only a fully known offline fixture can test selective omission.
4. Test a plain background offline with the same UI over the reference and omission cases. Verify traversal, destination-aware writes, clip, transparent and mixed geometry, inset and hidden targets, and intentionally failing controls. Exercise loss, timing, input and cleanup without sending a real game command. No live suppression until the independent evidence and recovery checks pass.
5. If native evidence is insufficient, prepare the smallest passive capture that can discriminate between the remaining hypotheses. Keep the original control, evaluate remaining offline compatibility questions, then work on the separate SFC MCP change only when no rendering work can continue independently.

## Native two-mission result

`20270101-062330-635729-in-game` used the unchanged EXCLUSIVE-SCENE-005 observer with the two-mission option. SFC rendered. The first roster retired at frame 1,922. The next intact sample appeared at frame 2,292 with higher owner IDs. The gap between sampled poses was 16.53791 s. The 365 intervening outer scenes and 368 display intervals are different clocks. Five of the intervening scenes already had the new background. There was no device change.

| Observed item | Mission 1 | Mission 2 |
| --- | ---: | ---: |
| Ship scenes, including pre-clock | 1,923 | 1,341 |
| Numbered frames | 1–1,922 | 2,288–3,628 |
| Display ordinals with ships | 563–2,485 | 2,854–4,194 |
| Intact owner / asset revision | 1 KFF, 2 FCA | 3 FCA, 4 KFF |
| First direct submission | 0 and 3 | 2,288 and 2,393 |
| First ready sample | 6 and 16 | 2,292 and 2,394 |
| Alternate geometry | SPACE28, 1,926 draws | SPACE31, 1,346 draws |
| Poses recorded | 1,917 | 1,337 |
| First steady publication | 65 | 2,353 |
| Native intervals, median / p95 / p99 / worst (ms) | 16.650 / 18.215 / 19.589 / 24.725 | 16.654 / 18.249 / 19.657 / 22.043 |

All 3,264 ship views matched the installed camera and display. All 3,254 sampled camera values matched and there were no missing model revisions or capture failures. The published subset had 11 pending draws. The original 6,420 primary calls accounted for one pre-clock, seven unpublished, four unsampled, eleven waiting, one after the early seal and 6,396 ready. The passive journal retains even the draw after seal. All four exported meshes matched the local index. The second Klingon first appeared 105 source frames after the FCA. Its readiness lag was only one more frame.

The same 32-bit producer crossed both missions. Ten overlapping packaged UE batches with graphics disabled included the turn through the menu and rejected all nine negative cases. All 6,419 numbered positions across 3,263 frames matched with no missing, rejected or late primary packet. The first and second missions respectively had 3 and 4 pre-offer frames, 61 and 61 startup frames, and 1,858 and 1,276 steady frames. Deadlines were measured at the source, 50 ms for the first second from each first publication and 33.33 ms otherwise. This is offline data fidelity. No enhanced live timing, active unload or device-loss claim follows.

The game exited normally before component removal. No controller remained. Restoration, critical originals, launcher settings and the pinned 593 files passed. No missing sequences, abandoned or orphaned observations. Private evidence under `artifacts/ue-exclusive/fleet-review/20270101-062330-635729-in-game` includes `startup.json`, `origins-reviewed.json`, `operations.json` and `instances-full.json`. Ordered packet SHA-256 `3edc4f6b4a99987afeee5ccfc5085d8768d697eceb12378241ff72ebf1504c9a`.

## Recorded operation counts

[review_operations.py](../../tools/ue_wrapper/exclusive/review_operations.py) verifies the original observer, timing, model, target and display records before measuring callbacks. Run with the Windows project Python and the in-game directory names from this table. Every model-bearing scene joined a unique display with the known pair of conversions and a CPU mapping interval. Of the scenes with intact ships, zero had equal wrapper and pre-conversion draw counts. Even an equal count would not prove correspondence.

| Recording | Displays | Draw callbacks | Before packing | Conversion draws | Outside paired route | Primary scenes with target changes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `20270101-050325-518376-in-game` | 13,099 | 5,231,215 | 5,205,085 | 16,544 | 9,586 | 32 |
| `20270101-054951-183832-in-game` | 12,724 | 7,981,515 | 7,956,070 | 17,398 | 8,047 | 35 |
| `20270101-062330-635729-in-game` | 4,197 | 409,488 | 401,100 | 6,544 | 1,844 | 6 |

The last recording had 3,264 ship displays and eight with only the alternate model callback, three at the first startup and five at the second. A further 919 displays had an outer scene with no model calls and six had no matching outer scene. Do not label these as empty combat. The first display carried route error 276 outside both battles. Seven displays used the previously identified single-operation transition signature. The nine paired routes with flags 14 included three background-only routes. Flags identify a depth or target binding change, not its contents. The CPU read-to-write interval on 3,272 paired routes measured 1.503 ms median, 1.897 ms p95, 2.443 ms p99 and 3.864 ms worst. These are elapsed intervals, not isolated CPU or GPU costs.

The v52 counters do not bind individual draws to their inputs or destinations, expose all calls or confirm execution on the GPU. They cannot distinguish a hidden world contribution, a same-value CPU write, a UI dependency or a mixed batch. Keep live suppression disabled.

## Turnover and loss controls

[Recovery runner](../../tools/ue_wrapper/exclusive/verify_recovery.py) and [x86 fixture](../../tests/exclusive_recovery.cpp) use a private D3D12 WARP software device. A queue signal completed before removal. The device reported `887A0005` during an outstanding publication. A new device passed its queue test. The packaged UE reader with graphics disabled returned the expected results for all 12 requests across the loss, pause, viewport change, timeout, mission change and stale asset. The test did not remove the hardware device or exercise a live UE driver reset. [Existing receiver controls](../../tools/ue_wrapper/exclusive/verify_replay.py) also passed on both 64-bit readers, 86 packaged requests and eight callback cases.

The x86 mission timer replay used 3,256 witnessed publications, the original counter frequency and a synthetic one-tick request lead. It opened grace on frames 4 and 2,292. There were 61 startup requests in each interval. The first steady requests were 65 and 2,353. All budgets matched 50 ms for the first second and 1/30 second thereafter. Removing retirement or reusing owner 1 prevented the second reset despite a 10.050 s gap. This is a replay of timing policy, not a measurement of the enhanced live gate.

One negative control shows why the full roster matters. The first mission retired owners 1 and 2, but only 1 led a sampled publication. Substituting 2 as the second leader fools a timer given leading owners alone. [Roster validation](../../tests/test_exclusive_recovery.py) rejects both a retired leader and a stale staged member. The actual second leader was 3. Keep the independent roster check. Do not infer a production regression from this synthetic substitution.

Reproduce from the root with the documented interpreter. Evidence stays under `artifacts/ue-exclusive/operations`.

```powershell
& tools/ue_wrapper/exclusive/build_operations.ps1 -Target Recovery
& $py -B tools/ue_wrapper/exclusive/verify_recovery.py 20270101-062330-635729-in-game --packaged
```

## Hidden graphics controls

The baseline [layer observer](../../tools/ue_wrapper/pairing/layer_survey.h) and every prior receipt stay intact. The separate [v67 observer](../../tools/ue_wrapper/exclusive/operation_survey.h) journals immediate D3D11 callbacks in source order on the presenting thread. Bindings identify resources with process-local numbers, not addresses. PS slots 0 and 1 are in each draw and changes to the other 126 slots are recorded separately. Multi-target output beyond two surfaces, contexts other than the immediate one, unsupported commands, losses, clock mismatches and unknown dependencies matter even if the display is correct. Map modes say nothing about which bytes changed. A binding says nothing about which shader paths sampled it. The journal records attempts, never GPU completion.

The first hidden fixture correctly raised an incomplete-tail warning. Its independent program checks two pixels after the sixth Present. The revised [reader](../../tools/ue_wrapper/exclusive/operation_trace.py) saves the entire tail and accepts only the precise audit copy, read and unmap from that final backbuffer in this controlled test. Destruction is counted separately. Unexpected tail work fails. On `20270101-065447-123815-work-fixture` the revised private binary saw 80 operations and all six display boundaries. It detected one extra target on frame 2, rejected a copy from the wrong but numerically identical plane on 3 and identified the missing depth surface on 5. Five routes reached the correct backbuffer. Seven native Presents include the first registration boundary. No image was displayed and no input forwarded.

## Source suppression on the hardware translator

[The test-only source filter](../../tests/exclusive_span.h) prechecks a complete list of typed ranges. It refuses stale epochs, overlaps, gaps, unsupported roles and a declared read from discarded world content. On refusal, the original stream runs untouched. Accepted intervals still traverse the same source and apply state. Mixed lists submit only their established UI range. These labels come from the fixture. There is no classifier or omission switch in the game observer.

The [isolated Device3 application](../../tests/exclusive_hal.cpp) exercises the pinned local translator, two opposite range orders, three viewport layouts, three destinations, clipping, depth-overlapping inset geometry, transparency, a shield, a 565 surface lock and a glyph with varying shadow order. It includes a destination XOR and a same-value write. A [separate statistics query](../../tests/exclusive_hal_observer.cpp) brackets translation through unpack. GPU sample comparisons and diagnostic reads stay outside the measured work. The existing independent UI reference has its own submission recipe.

- The initial nine combinations produced only three distinct UI results. Tightened the proof to require nine and moved the geometry across the viewport boundaries. All 90 rerun cases completed with nine distinct filtered results in `operations/hal/test-9l1fa0ub`.
- All nine selective cases matched the independent reference in all 442,368 colour/depth sample pairs across pre-HUD and post-HUD targets. The 27 stale, incomplete and dependent streams matched the full control. All nine subsequent full scenes matched again.
- Directly drawing to a private offscreen target and copying it left the image and the translated journal count unchanged. The GPU reported 14 instead of 12 triangles every time. A clipped extra submission changed geometry counts but left pixel invocations and all samples unchanged. The wrong side of a mixed list kept the expected geometry counts and changed samples. All 27 deliberate errors were detected.
- Early observations stopped at the first two texture slots. The translator actually left ten further slots bound on these views. The expanded journal found no extra binding to a resource written in the observed interval. This does not prove absence of older inputs or unobserved shader dependencies.

## Recorded projection check

[Project eight prepared views](../../tools/ue_wrapper/exclusive/recorded_operations.py) from the two-mission run. Reuse the local reader, authentic primary mesh positions, UVs, observed backface selection, viewport and poses. Use synthetic colour, a shield, independent UI and destination-dependent surface editing. [This application](../../tests/exclusive_recorded.cpp) deliberately joins part of a hull and the foreground on one indexed call in both orders. It tests 8× samples at 1920 by 1080. This is a native translation test. It does not render UE, measure live delivery, or reproduce native material or HUD classification.

| Interval | Game frames | Sources |
| --- | --- | --- |
| First | 6, 16, 964, 1922 | KFF then FCA |
| Second | 2292, 2394, 2960, 3628 | FCA then KFF |

In `operations/ships/test-qdq_yv1t`, all 40 cases passed. Each of the eight selective views matched its UI-only reference before and after HUD writes. All 265,420,800 colour/depth sample pairs agreed. All eight stale cases and eight recovery views matched the full reference. The filter skipped 66,822 indices. The source and hardware agreed after accounting for the two four-vertex conversion strips. The full reference used 22,354 primitives and 33,783,689 pixel shader invocations across the eight frames. The selective case and the independent plain reference each used 80 primitives and 33,280,344 pixel invocations. Submission boundaries differed. Eliminating most triangles changed very little full-screen pixel work. Counts do not measure elapsed time.

## Bounded operation recorder

The current **EXCLUSIVE-WORK-001** test uses the qualified 005 scene source, unchanged v52 counts and a separate v68 command stream. It adds first vertex or index, signed base vertex bits and first instance immediately before each draw. One [producer](../../tools/ue_wrapper/exclusive/work_pipe.h) writes 48-byte events to a 262,144-entry ring in the test process. The reader receives only complete display prefixes during the run. It collects the retirement tail after normal exit. The worker compresses locally with a 64 MiB cap, 8,388,608 events maximum. A full ring records loss and never waits. Any loss, other thread, unsupported input or clock mismatch disqualifies the affected inference. No payload, mapped memory, game pointer, key, colour or depth sample crosses this channel.

- The [cross-process pressure test](../../tools/ue_wrapper/exclusive/verify_pipe.py) preserved 4,194,304 events and a one-event tail exactly across 16 wraps. Peak pending 40,960. The 201,326,640 bytes compressed to 18,680,606. With the reader stopped, the existing prefix remained exact and all 1,024 further events were counted as lost.
- Current [qualification](../../tools/ue_wrapper/exclusive/verify_operations.py) `b958f8322571eb1a932965b64a1e809088f0e2d44db61b7b6901b0fed13be000` covers 203 inputs. The hidden fixture `20270101-071548-640241-work-fixture` had 99 recorded operations across six displays, five expected conversions and the same wrong source. The 90 hardware cases in `hal/test-r21oe_xr` and 40 projections in `ships/test-2_munc4d` repeated the earlier results. The [independent clock comparison](../../tools/ue_wrapper/exclusive/work_join.py) accounted for 472 intervals and 2,681 draw ranges including 336 monitored timing trials. The associated timestamps do not identify the owner of a translated draw.
- A separate join of the original source with v52 checked 8,272, 8,699 and 3,272 model intervals in the three recordings in table order. Each began before or at the first translated draw, ended after it and finished before or at the first resolve. This tests the time bounds used for v68, without attributing a single draw to a model. A real simultaneous v68 recording is still needed.

## What skipping world work costs

The [paired measurement](../../tools/ue_wrapper/exclusive/operation_cost.py) used the same eight projected views, full scene, UI reference and selective omission, each with and without diagnostic logging. Six-way order rotated, with two warm-up rounds then 12 measured rounds per view. Of 672 trials, 96 paired sets remain. No artificial delay in this series. The GPU clock measures **elapsed** time, which includes gaps and CPU coordination. The CPU interval goes through the conversion marker, before gathering results. Never add overlapping CPU and GPU times.

| Trial | Full CPU median | Full GPU elapsed median | Paired CPU difference | Paired pre-conversion GPU difference | Paired total GPU difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ships/test-vwxl5vku` | 6.204 | 17.365 | −0.287 | −0.019 | +0.075 |
| `ships/test-nkqu_rbn` | 5.497 | 17.137 | +0.072 | −0.021 | −0.360 |
| `ships/test-rjyfuwnv` | 5.979 | 16.743 | −0.132 | −0.029 | +0.015 |

Times in milliseconds. Differences are medians of paired selective minus full, both with logging disabled. In the final test the GPU interval before conversion was 0.596 ms median. The paired total GPU difference reached +8.517 ms at p95. The CPU surface lock took 5.012 ms median. The two GPU copy markers were 13.988 ms apart. Samples outside the application ranged from 210 to 2,610 MHz. The tiny pre-conversion gain did not establish an end-to-end speedup.

[Submission pressure](../../tools/ue_wrapper/exclusive/operation_load.py) used the actual median and 95th percentile translated draw counts. The fixture draws tiny quads and changes state to keep those calls distinct. Both callback registrations stay installed. The comparison toggles v52 and v68 recording together and verifies equal pipeline counts. It excludes installing or removing add-ons and does not model full fleet shading. `overhead/test-5p2vfk8o` recorded 1,215,650 events, peak 13,707 pending, 5,972,495 bytes compressed.

| Workload | Calls | Paired CPU submission increase, median / p95 (ms) |
| --- | ---: | ---: |
| Two-mission median | 125 | 0.168 / 0.264 |
| Two-mission p95 | 132 | 0.175 / 0.245 |
| Fleet median | 894 | 1.175 / 1.599 |
| Fleet p95 | 1,250 | 1.640 / 2.230 |

80 retained pairs per level after four warm-ups. A small skirmish is sufficient and keeps measurement cost down.

## Surface readiness and frame pacing

[Arrival timing](../../tools/ue_wrapper/exclusive/operation_gaps.py) starts each interval at the prior display callback. Keep only immediately consecutive complete conversions. Durations below are medians in ms. The last column shows the correlation of time to the resolve with the following wait, across all pairs and separately within the 15–18.5 ms display band.

| Native recording | Pairs / in band | Time to resolve | Resolve to CPU read | Time to CPU read | Correlation, all / in band |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fleet 050325 | 8,211 / 7,076 | 8.175 | 5.944 | 14.346 | −0.274 / −0.948 |
| Fleet 054951 | 8,698 / 7,690 | 10.324 | 4.062 | 14.496 | −0.224 / −0.883 |
| Two battles 062330 | 3,270 / 2,989 | 2.428 | 12.018 | 14.476 | −0.075 / −0.704 |

The individual medians need not sum. Selecting a tight frame duration makes a negative correlation more likely by construction. The full population is much less correlated. The same approximate CPU readiness time at quite different draw loads warrants a controlled check.

In `arrival/test-odgmjq_q`, place a 0, 3, 7 or 12 ms wait either before beginning or inside the **synthetic** 125-call application. All 672 cases produced the same pipeline counts. Each of the eight conditions retained 80 samples. With the delay before work, the median GPU span between copies fell from 13.25 to 7.71 ms at the 7 ms setting, then rose to 16.95 ms at 12. Meanwhile the CPU resolve-to-read span went from 4.40 to 3.57 to 3.45 ms. With the delay inside, the corresponding GPU spans were 13.45, 7.33 and 17.29 ms. CPU spans were 4.06, 3.51 and 3.44 ms. Including the wait, the CPU got slower in both cases. The two-copy interval includes scheduling and idle time. It is not a measured cost of copying the image. Do not deduct it from the live budget or add a wait to the game.

## What a translated draw leaves out

[The two-order check](../../tools/ue_wrapper/exclusive/boundary_operations.py) used the unmodified projected application and one test variant. Only the position of the HUD icon within a single source packet changed. Both used the same bounded [vertex check](../../tests/paired_vertex_probe.cpp) in the offline observer. It reads the actual index range, accounts for binding offsets and base vertex and expands vertices before reuse. The reads are synchronous. None of that code runs during gameplay or timing tests.

| Recorded frame | First HUD index, original | First HUD index, variant |
| --- | ---: | ---: |
| 6 | 732 | 648 |
| 16 | 0 | 216 |
| 964 | 9,432 | 9,342 |
| 1,922 | 0 | 216 |
| 2,292 | 8,736 | 8,640 |
| 2,394 | 0 | 216 |
| 2,960 | 9,789 | 9,738 |
| 3,628 | 0 | 216 |

In `boundaries/test-jpimgz51-test-ka14li97.json`, the complete v68 event payloads matched for **all 40 pairs** after excluding the timestamp field. All eight original views and all eight variants had a mixed translated draw. The second reader compared 134,508 expanded indices across full, UI-only and selective cases. It rejected the other order in all 16 full views. All independently typed UI outputs matched the eight-sample colour and depth reference. Offsets, viewport, resource identities and counts cannot identify a HUD range inside a batch, even when the translated commands look identical. This is an ambiguity proof with a synthetic HUD. It does not assert that SFC combined either list this way.

[Record actual returns](../../tests/exclusive_accepted.h) in both private Device3 applications. The [reviewer](../../tools/ue_wrapper/exclusive/accepted_operations.py) requires an intact ordered list, source identifiers, exact boundaries, successful API returns, the expected range per packet, matching index totals and an independent check against the true translated vertex stream. Source roles originate in the test application. Failed or unknown calls cannot grant ownership. No extra flush. The bounded record is written after the instrument closes.

`accepted/test-ri24gdir-test-wx9m0ypd.json` contains the independent return runs. In **each** run, 1,074 successful source calls produced 185 translated indexed draws and 201,186 indices, including 720 UI indices. Translation removed 935 source boundaries and added 46. All 24 mixed source calls still had a mixed destination. Both orders matched the correct cuts. Only 46 of the 185 translated callbacks arrived inside a contributing source call. Three came during a different call and 136 outside every such call. These timings are diagnostic observations under vertex inspection, not a distribution of SFC flush behaviour.

The [005 source](../../tools/ue_wrapper/exclusive/native_observation.h) records model list entry and the earlier enrollment decision. It lacks the precise list return, pending count at both ends and accepted graphics ranges. [Earlier work on batch intervals](2026-12-31-native-layers.md#offline-reconstruction) supplies a formula for a single indexed stream. The [effect recorder](../../tools/effect_probe/effect_native.h) measures one selected append, including a possible intervening flush. It cannot certify the entire stream. Preserve those controls. For an eventual source record, require a verified stream per device and target, current owner or interface role, both post-clip bounds, acknowledgment of every actual draw and no unexplained gaps. An unresolved operation retains the original frame. Do not substitute timing, previous poses, total indices or a GPU readback in play.

## Packaged recovery checks

The first offscreen trial in `background/proof/20270101-072320-969086-msaa` correctly refused a missing presentation backbuffer, code 7. A headless render cannot test a real window. Run [the existing packaged receiver](../../tools/ue_wrapper/exclusive/background_checks.py) and synthetic producer in their own unselected [Windows desktop](../../tools/ue_wrapper/exclusive/background_window.py). There is no focus switch, SFC launch, player input or input injection. Only the two test children may be terminated by the fixture.

- `background/20270101-072628-901352-rgba-series.json` passed 14 scenarios. Twenty verified 640 × 360 frames matched all 4,608,000 pixels, including four RGBA, four BGRA, four MSAA, two before resize, two before target recreation and four after recovery.
- Stale generation, different session, wrong adapter or device, invalid handle, early shutdown and either peer disappearing never advanced a bad frame. Resize and recreation showed only their two good predecessors. A deliberate producer death returned error 9. Killing the isolated receiver made the producer exit with status 7. The next fresh MSAA pair passed.
- [Independent readback](../../tools/ue_wrapper/exclusive/review_background.py) also verified the original eleven foreground and gap cases against the same packaged receipt `7d7a0982733b1b1636667f11f9e5eb04b6defe56251b611bf3246ee3a14d74ed` and matching supervisor inputs. Focus takeover showed 27 of 30 frames. The normal gap showed 117 of 118. The release, input block during the gap, fresh click, stale timeout and shutdown outcomes matched. These were retained foreground tests. We did not switch the user's foreground application to repeat them.
- The isolated 32- and 64-bit input controls passed 37 checks each including four DPI settings. The private WARP loss test above used a different recovery boundary. These checks qualify the reusable components only. No live suppressed interval, reset of a physical device or combined presentation claim follows.

## Rechecking the isolated tests

From the active root use the [documented Python](../../README.md). Set `$ex = 'tools/ue_wrapper/exclusive'`. To review the retained controls use the commands below. Nothing in this block launches the game. Use the Windows user session for the x86 mapping tests. A restricted session returned code 1 when opening the private mapping. A repeat under the original account passed on the same executable.

```powershell
& $py -B -m unittest discover -s tests -p 'test_exclusive_*.py'
& $py -B -m unittest discover -s tests -p 'test_engine_pairing_*.py'
& $py -B "$ex/verify_operations.py"
& $py -B "$ex/operation_load.py" review artifacts/ue-exclusive/operations/overhead/test-5p2vfk8o
& $py -B "$ex/operation_gaps.py" controls
& $py -B "$ex/operation_gaps.py" review artifacts/ue-exclusive/operations/arrival/test-odgmjq_q
& $py -B "$ex/boundary_operations.py" review test-jpimgz51 test-ka14li97
& $py -B "$ex/accepted_operations.py" review test-ri24gdir test-wx9m0ypd
& $py -B "$ex/review_background.py" 20270101-072628-901352-rgba-series.json
& tools/ue_wrapper/exclusive/check_operations.cmd
```

For a new build, preserve the existing fixture receipts and stop on a changed dependency. Use `build_operations.ps1` with each of `-Target Span`, `Pipe`, `Survey`, `Hardware` and `Ships`. The pressure receipt is create-once. Use `verify_pipe.py` on a new build or check the retained receipt with `verify_operations.py`. For the four main trials run `stage_operations.py hidden`, `hardware_operations.py run`, `recorded_operations.py run` and `operation_cost.py`. Pass their four folder names in order to `verify_operations.py --qualify` only after manual review. It rechecks the binaries, inputs, dependencies and results before publishing the private pointer. The older launcher and scene recorder are never requalified by this procedure.

Optional development tests, in order, use `build_operation_load.ps1` and `operation_load.py run`, the same build script with `-Arrival` and `operation_gaps.py run`, `build_boundary_operations.ps1` and `boundary_operations.py run`, then `build_accepted_operations.ps1` and `accepted_operations.py run`. The last two applications use the slow, fixture-only vertex reader. `background_checks.py` requires a desktop session for private synthetic windows. No readback test is a performance run.

## First native work recording

The January 1 trial `20270101-181415-254161-in-game` is sufficient to select the next source measurements. **Do not repeat it for the missed zoom.** Native SFC rendered and presented the game. UE did not run. The observer never suppressed work. The client exited normally, restoration and launcher checks passed, and all 593 protected files matched after exit. This is passive evidence only. [MCP replay](2027-01-01-gameplay-mcp.md#13-first-native-work-replay) is independently available.

### Coverage

| Evidence | Observed |
| --- | --- |
| Display | 5,353 source timestamps delimit 5,352 closed intervals. Both independent counters agree on all 642,863 attempted draws and their ranges. The stream contains 4,291,772 events through the final Present and 259 later events. No reported drops, cross-thread events or unsupported operation kinds. |
| Scene | 5,349 scene records. 4,788 with primary ships, six with only other models, 555 with no model callbacks. Three additional intervals have no scene record. |
| Primary ships | Frames 3–4,790 join intervals 562–5,349 one to one. All 9,319 submitted positions have valid transforms. All 4,785 available offers agree with the camera. The nine owner-list differences are exactly the owner 2 readiness wait on frames 5–13. No unaccounted placement, pose change or mixed camera pass. A first submission can lack a ready revision. |
| Other models | 4,794 alternate-view submissions. All 1,120 scene flags of 130 coincide with frames 3,415–4,534 containing `missile.mod` (2,234 placements). Five distinct child IDs from one parent first appear on frame 4,534. Each has an indexed and overlay witness on all 257 frames through 4,790, totaling 1,285 pairs. Neither source identity nor submission proves visibility. |
| Camera | 59.6651° maximum departure from the initial viewing direction. 27 recorded viewport changes include sliding intermediate sizes. These are not keystroke counts. Owner 2 stayed 80.6504–80.6505 SFC units from the camera. |
| Timing | Across 4,787 consecutive intervals between primary frames, the native presentation callback gap was 16.663 ms median, 18.311 ms p95 and 23.759 ms maximum. The 10,017 ms gap was at interval 5,351 after the last ship. This measurement excludes loading and cannot establish UE timing or absence of visible flashes. |

### Unresolved graphics work

- The 5,347 complete conversion sequences include all 4,794 model intervals and 553 more. Outside those sequences, interval 1 contains an extra draw between CPU staging and copy-back. Intervals 434 and 5,350–5,352 have a shorter copy, map and resolve route. All five exceptions are outside ship work. Keep their seven draws unclassified. Do not extend a battle-only decision to menus or shutdown.
- Of 642,863 draws, 10,694 belong to identified packing and unpacking steps. 632,162 precede those steps. 4,794 are before the first model wrapper, one full-size six-vertex draw per model interval. 627,368 are within scene scope. In every primary interval the translated count differs from the wrapper count, by 112–264. There are zero individually certified owner spans.
- The two principal color targets (43 and 51) alternate over a common depth target (44). In 23 intervals, 116 four-vertex draws instead write 116 newly created, depthless targets. Each follows an upload to its input and each output is subsequently bound at texture slot 0 on an indexed scene draw in the same interval. 114 are bound again later. These look like texture preparation. A binding does not prove a shader read. Preserve the dependencies, including earlier contents and partial writes. Resource IDs are local to this recording.
- [The 3.1d review](2027-01-01-exclusive-surface-routes.md) reconciled geometry candidates, the earlier pause evidence and all 116 preparations. Independent hardware checks preserved the synthetic UI across deferred reuse. Actual accepted ranges and surface edits remain unavailable. Keep 3.1d and 4.1 open.

### Shutdown and replay limits

The frozen [strict reviewer](../../tools/ue_wrapper/exclusive/review_work.py) stops on `Unbound work after last display`. Its non-fixture rule allows only destruction events. The first disputed events are buffer unmaps 73 and 74 after the last Present. Both IDs (124 and 125) have witnessed final maps in interval 5,349, unmaps about 81 ms after Present 5,352 and subsequent destruction. The entire tail contains two unmaps and 257 distinct destruction events. There is no further recorded draw, copy, map or Present. Each buffer's earliest observed action in interval 556 is also an unmap. Its initial mapping is unknown. Do not assume the recorder saw resource creation or all earlier operations.

The independent [offline review](../../tools/ue_wrapper/gameplay_mcp/review_work_source.py) checks the original bytes including the tail, both receipts, scene and presentation clocks, source counts and individual ranges. The existing strict verdict stands. No replacement receipt was issued. See [reproduction and limits](2027-01-01-gameplay-mcp.md#13-first-native-work-replay).

The normal untimed launcher passed post-run preflight. At that point another WORK capture would exceed the 20,000,000,000-byte evidence limit by 15,331,832 bytes at review (19,243,514,360 used plus 771,817,472 reserved). Keep the original captures and address capacity before a future live recording. No deletion, archiving or allowance change for this review. [The subsequent archive and checks](2027-01-01-exclusive-surface-routes.md#reproduction-and-retention) restored the existing preflight margin.

## Next passive control

The [first recording](#first-native-work-recording) is complete. The launcher below is retained for reference. No repeat requested. For a future authorized capture, first verify storage and run the read-only preflight from an elevated Command Prompt with SFC closed.

```bat
cd /d "C:\Project\SFC Modernization\SFC-Modernize Engine"
tools\ue_wrapper\exclusive\check_operations.cmd --execute
```

One short **native** FCA versus Klingon skirmish, about 20–30 seconds of combat. Orbit, zoom all the way in, hold the view about two seconds, then pull back. Pause and resume, hide and restore the interface with `D`, open and close Fleet, then fire. Quit normally and let the launcher finish. No need for a fleet, breakup, repeated missions or a UE window. No suppression, GPU readback or input forwarding. This is the first real measurement of operation ranges, targets, CPU mappings, prior writes and the conversion route alongside the 005 camera and ship clock. It cannot classify all mixed ranges, prove GPU execution, recover UI commands from pixels or qualify gameplay by itself.

Use `& $py -B "$ex/review_work.py" <closed-run-name>` on the finished evidence. Preserve the raw record even on rejection. Review the first abnormal interval and shutdown tail explicitly. Map work to the scene, conversion or unresolved group. Look for renders to other targets, binding or viewport changes, prior contents and copies. Verify restoration and settings first. A count or timing match cannot authorize removal. Reuse [the earlier pause study](2026-12-31-native-layers.md) only as separate evidence about the sampled pause label. Obtain accepted source spans, independent UI semantics and corroborated execution before any suppression. Keep A and the long-term compatibility decision in their specified order.

Reuse the same closed recording for [offline MCP inspection](2027-01-01-gameplay-mcp.md#12-reusing-the-native-graphics-test). The [OP control reference and review commands](../../tools/ue_wrapper/gameplay_mcp/README.md#native-operation-replay) are for the developer. The player needs no extra software or separate test. Keep unmeasured keypresses and pixel results unknown.

**Storage.** To fit the full reservation, archived only the verified closed October support bundle from `artifacts/player-replacement/run215` to `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\ExclusiveScene-20270101\player-replacement\run215`. All 88 entries and 85,492,572 archive bytes verified. ZIP SHA-256 `3a55dcf9ffaa2c4fff39686036f0614f77c55ca239e47555c6c464d8d127febf`. Kept the local receipt, live evidence, settings and active binaries. Compressed the unqualified 36,506,168-byte initial test readback in `hal/test-l7dzkk1t` to a 359,848-byte ZIP after confirming the pinned controls do not reference it. Verified the uncompressed hash before removing that temporary duplicate. Neither archive is needed at launch.
