# SFC gameplay MCP • Development verification

[OpenSpec](../../openspec/changes/add-sfc-gameplay-mcp/tasks.md) · [Local commands and result fields](../../tools/ue_wrapper/gameplay_mcp/README.md) · [Rendering handoff](2027-01-01-exclusive-operations.md#next-passive-control)

## 1. Recorded evidence

The reader supports the main rendering investigation offline. Keep the renderer, inspector, coordinator, trial launcher and recovery files intact. A recorded finding never authorizes a live action.

A fresh stdio process per source reproduced [the December control](2026-12-30-engine-pairing.md#matched-native-presentation-runs). Both complete tactical metrics dictionaries and both independent mission audits matched exactly. The comparisons used `paired_compare.report` and `audit_missions.audit` reading the original folders. Reproduce with the local commands above and the retained-run tests below.

| Reviewed source | Result |
| --- | --- |
| B, 20261231-073416-134253 | 5,500 unique returns. Focused tactical images 2,489 and 2,328. Remaining 683 outside or on boundaries. Review required. |
| C, 20261231-073621-616628 | 5,311 unique returns. Focused tactical images 1,896 and 2,480. Remaining 935. Separate 29,009 repeats, 14 startup panels and 4,947 transition panels. Partial at final retirement. |
| A, 20261230-204600-307606 | One window. 32 startup and 1,101 steady offers. 175 fallbacks. Longest run 544–572 inclusive. No conclusion on visible flashes or another mission. |
| 005, 20270101-062330-635729 | 6,419 numbered primary placements. Retired frame 1,922. Owner 3 starts drawing at 2,288 before its first prepared offer at 2,292. The gap has no borrowed pose. |
| 005, 20270101-054951-183832 | 816,027 numbered primary placements plus five before the numbered clock. 498 submissions lacked a revision. 32,466 matched fragment pairs from 33 children of eight parents. The first fragment frame was 5,793. |

In the fresh recording check the largest source took 3.55 seconds to open, verify and report. The others took 0.17–0.96 seconds. This is one cold process per report, unrelated to frame time. Process exit samples lack creation ticks. They can close an already verified lifetime but cannot open or resume it. The second roster's first draw is verified by the independent return marker and higher owner epochs. The old prepared-only reader would skip the first four draws.

**Verification** used the documented interpreter with `-B -m unittest discover -s tests -p "test_gameplay_mcp*.py"`. All 12 initial tests passed including the retained trials. The instrumented [separate client](../../tests/test_gameplay_mcp_client.py) failed the peer on any attempted Python network, process launch, file mutation or connection to the editor, inspector or coordinator during replay. Closed pipes, reconnect, changed selection, invalid schemas, oversized messages, ambiguous JSON, corrupt poses, hard-linked files and altered capture identities were exercised. The project-only hard-link test used an ordinary Windows process. Local-only cases skip on machines without the private captures. These checks have no live session, player input or active graphics effect.

## 1.1 What the clocks prove

The 005 [sealed source reader](../../tools/ue_wrapper/gameplay_mcp/primary.py) now includes the original layer records. Recompute their summary and check process, thread, frequency, order, losses and matching receipt. Bound every route between consecutive post-overlay stamps. Bind only an ordered, complete primary scene with stable camera and matching resolve. Verify a present offer against that scene. The two bundles now cover 3,553,650 and 69,497,538 bytes. Retained tests reject missing or shifted bounds, changed camera, late offer and duplicate interval.

| Recording | Native intervals | Stamps | Primary evidence |
| --- | ---: | ---: | --- |
| missions-005 | 4,197 | 4,198 | Battle one spans 563–2,485. Battle two spans 2,854–4,194. Frame 2,288 has a measured interval even without an offer. |
| fleet-005 | 12,724 | 12,725 | All primary scenes have strictly increasing, distinct bounds. A submission is still subject to occlusion. |

These are intervals on the source side. Frame 2,140 remains unavailable. There is no ground truth for pixel ownership or scanout. In B and C the available return clock alone cannot establish identity. A sweep across 4,819 B and 4,378 C offers found four pairs of updates sharing their surrounding returns in C. Frames 4,045 and 4,046 both fall between returns 4,418 and 4,419. The other pairs begin at 4,048, 4,051 and 4,054. `get_performance` reports the surrounding returns, signed offsets and offer count with `matched=false`. Never join by nearest timestamp.

## 1.2 Reusing the native graphics test

The [standard workflow](../../tools/ue_wrapper/gameplay_mcp/README.md#native-operation-replay) starts with the original closed recording. The independent renderer review still decides what the graphics data can establish. The MCP server reads pinned bytes offline only. Added no in-game hook, screenshot, keyboard logger, live control or runtime dependency.

| Retained control | Intervals | Recorded draw ranges | Matched conversions |
| --- | ---: | ---: | ---: |
| Hidden test | 6 | 19 | 5 |
| Hardware translator | 90 | 495 | 90 |
| Projected ships | 40 | 265 | 40 |
| Timed projected ships | 336 | 1,902 | 336 |
| Total | 472 | 2,681 | 471 |

[Replay tests](../../tests/test_gameplay_mcp_work.py) match the frozen checks for all four. A generated journal exercises the v52 presentation, v65 model and v68 operation formats together through a fresh isolated client. It confirms one exact frame-to-interval match, unknown owner and pixel results, and rejection after changing the stream. Further cases cover frame zero, no matching scene, viewport state across pages and intervals, signed offsets, unknown contexts, duplicate owners, gaps, changed viewports, altered clocks and stale review data. A synthetic two-second near span breaks at a viewport transition. A 90° test turn is distinct from a translation.

On the existing `missions-005` capture a fresh client recovered seven model placements on frames 43, 1,832, 2,288 and 3,234. Inverting the view to recover the camera position independently gave distances within 0.001 SFC units. Owner 2 measured 80.650 and 37.345 in the first mission. None of those measurements proves a particular keypress or an absolute zoom limit. The earlier capture has no v68 operations.

**Control reference.** The accepted and test copies of `Assets/Specs/bindings.ini` match (SHA-256 `a6950008545be55abbba5d9f2ace7dd4a698d0ca5cf8ea4ef4d4fa92e3ac9f11`). Both OP readmes agree. Use [OP controls](../../tools/ue_wrapper/gameplay_mcp/README.md#orion-pirates-test-controls) over the general SFC II manual where camera names differ. The installed corrections document covers weapons. No OP-specific full manual was found in those installs. No proprietary document or settings file is copied into the repository.

**Verification after the extension.** All 81 gameplay MCP checks passed. A separate 37 checks passed for the player, inspector, development tools and release layout, with one live editor test skipped. The 1,413 manifest entries and all 593 protected files verified. Calibration, B, BRK, the one- and two-mission scene checks and WORK-001 passed preflight. Neither SFC nor UE launched during preflight. No client, renderer or user setting changed.

## 1.3 First native work replay

The fresh stdio client verified the [January 1 native capture](2027-01-01-exclusive-operations.md#first-native-work-recording) as `work-001`. The 32,291,070 bytes of named private inputs are pinned by combined SHA-256 `8a0db668ef452e6e7a161e5fa73b5c704b0a280aa0723b8ad29306e5af59eddb`. Files remain in the original run. No alternate game installation, recapture, desktop access or profile change was used.

The strict renderer rejects two final buffer unmaps. This ID carries a separate observation-only review. The [retirement check](../../tools/ue_wrapper/gameplay_mcp/work.py) requires ordered and complete records, verified outstanding maps at the last Present, exactly one unmap per open buffer and subsequent destruction. A known creation followed by an unexplained unmap, mixed frame, incorrect time, duplicate, missing close, write or draw in the tail fails replay. Two initial maps remain unwitnessed. `graphics.retirement.strict_review_passed` and `suppression_allowed` remain false. This is not a rendering approval.

Recheck from the repository using the [documented interpreter](../../tools/ue_wrapper/gameplay_mcp/README.md#read-a-recorded-trial).

```powershell
$run = '20270101-181415-254161-in-game'
& $py -I -B "$gp/review_work_source.py" --audit-retirement $run
& $py -I -B "$gp/client.py" work-001
& $py -B -m unittest discover -s tests -p 'test_gameplay_mcp_work.py'
```

Independent results agree on 5,352 intervals, 4,788 primary intervals, 642,863 draw ranges and 5,347 matched conversion sequences. The [client test](../../tests/test_gameplay_mcp_work.py) matches frames 3, 550, 3,415, 4,534 and 4,790 by both frame number and native interval, including the wide viewport and the first five fragments. The five nonstandard intervals report no exact primary frame. No interval 5,353 is fabricated from the shutdown events. Input, specific panel intent, pixel contents, GPU completion and damage level remain unknown. 85 gameplay MCP checks passed. Another 37 player, inspector, editor and release checks passed with the live editor test skipped.

**Zoom.** This test did not include maximum zoom. A long span near a ship's own minimum distance can be an unchanged camera. Applying the [existing centered-depth test](../../tools/ue_wrapper/pairing/paired_review.py) (10 ± 0.001 in SFC units) found zero maximum-zoom samples in this run. The earlier `native-b` offers 2,075–2,497 and `paired-c` offers 3,493–4,110 contain continuous two-hull maximum zoom for 7.032 and 10.283 seconds respectively. They suffice for separate camera replay. Neither contains the new operation trace. No claim of combined close-zoom graphics coverage or live MCP control. Include that view in the next otherwise necessary capture.

## 2.1 Coordinator mirror

[The optional adapter](../../tools/ue_wrapper/gameplay_mcp/supervisor.py) inherits the one C transition and timing trial. It uses that coordinator's own preflight, game copy, focus checks, passive trace, exit watcher, performance worker and recovery. It requires distinct verified executable paths and held process lifetimes. No additional bridge reader or command on the original bus. The optional client only reads a nonblocking latest-value copy. If the copy is busy, record a dropped observation. Exit, lost ownership, stop, error or trace failure disables observation. The game coordinator still owns cleanup. A launch grant is not transferable.

The [isolated client](../../tests/test_gameplay_mcp_supervisor.py) exercised a synthetic peer, one-time selection, stale requests, loss, process lifetime checks, teardown and explicit reattachment rejection. The producer skipped a held slot without waiting. A panel or display-only update cannot reuse camera data. The fixture's damage level is explicitly synthetic and keyed by frame, sequence, owner and revision. No claim about real game damage or a pause label follows. A reported source number is not an exact offer-to-presentation join.

The existing C preflight and `& $py -I -B "$gp/feed.py" --check-c` both passed under the normal Windows account. No game or display session began. The default MCP has no launch capability. The opt-in, separate local development entry point must only be used for a supervised single-player run. No gaming session, armed input, GPU capture or paired action was qualified at this step.

## 2.2 Standalone image identity

The [D3D11 test producer](../../tests/gameplay_mcp_gpu.cpp) has no window. It publishes a marked source, polls a single staging copy without waiting and discards expired or resized samples. The [stdio client check](../../tests/test_gameplay_mcp_graphics.py) decoded the PNG and compared every channel and pixel with the independently generated reference. Physical sizes included 640×360, odd pitch 641×361 and 1920×1080. RGBA, BGRA and resolved four-sample surfaces matched. In a [second check](../../tests/test_gameplay_mcp_pixel_join.py) all twelve buffers matched the earlier private packaged UE controls under `ue-exclusive/operations/background/proof/20270101-0726*`, allowing only the four designated ID pixels on single-sample surfaces. Multisample identity used the event, not an embedded number.

The old ticket was explicitly retired on a mid-copy resize. The next request matched its new dimensions, image, generation, camera, owner and damage. Stopped subscribers, a held publication, busy staging, expired samples, duplicate records, cross-owner damage, oversized captures and exhausted tickets all failed closed. The separate observer age bound leaves the renderer deadlines unchanged. This test authorizes on-demand pixels only for the standalone generated source. No UE display or game was started by the image client.

## 2.3 Sampling and cost

[Matched source script](../../tools/ue_wrapper/gameplay_mcp/benchmark.py) · [Drop and limit checks](../../tests/test_gameplay_mcp_benchmark.py)

Each resolution has three orders rotating off, counters and requested images through the first, middle and last slots. A fresh hardware device and producer process per arm draw the same marked pattern and record one pose per step for 210 steps at a nominal 60 Hz. No GPU sync wait or forced high priority. The off arm keeps the source trace and the same pace. Only images do staging copies. The reader is separate. Timestamps use the same local performance clock. Each requested frame must match the counter's frame, sequence, owner, revision, pose, synthetic damage level, view generation, camera, viewport and offer tick. Captures come from one synthetic source. They do not join two clocks from a game by guessing.

Initial 640×360 run `082706-975376` returned 24/24 exact requests and 630 counter samples per enabled arm. Increasing to 1920×1080 in `082842-154393` returned 12/12 but the synchronous encoder missed 14 counter publications. Moving compression off the reader in `083002-952662` returned all 12 and all 630. The producer still paid a median 3.652 ms on the 12 following copy steps. Avoiding an extra array copy and moving pixel conversion to the receiver reduced that to 1.469 ms in `083158-560269`. The optimized pair also matched every encoded image digest. Changing resource sizes and colors does not alter the underlying source. Windows wake and producer cost are measured independently. Report all trials, including misses.

**Timing** for the final instrumented pair. Elapsed CPU-side step time includes submission, any readback and publishing. Intervals are between step starts. Times are milliseconds. These are neither GPU rendering times nor measurements of the full game. The 33.33 ms reference is a diagnostic comparison only. No ship deadlines are implemented by the fixture.

| Resolution and observer | Step median / p95 / p99 / max | Interval median / p99 / max | Producer / reader working set MiB | Counter samples | Images |
| --- | --- | --- | --- | --- | --- |
| 640×360 off | 0.107 / 0.225 / 0.587 / 1.964 | 16.661 / 21.066 / 28.269 | 64.24 / 30.83 | — | — |
| Counters | 0.155 / 0.253 / 0.306 / 0.449 | 16.656 / 20.749 / 28.220 | 64.54 / 30.86 | 630 / 630 | — |
| Requested | 0.152 / 0.277 / 0.504 / 2.440 | 16.675 / 18.533 / 24.411 | 66.45 / 31.68 | 630 / 630 | 24 / 24 |
| 1920×1080 off | 0.110 / 0.177 / 0.228 / 0.561 | 16.655 / 22.039 / 28.145 | 74.23 / 30.13 | — | — |
| Counters | 0.142 / 0.225 / 0.293 / 2.329 | 16.679 / 17.407 / 27.461 | 78.87 / 30.16 | 630 / 630 | — |
| Requested | 0.168 / 0.841 / 2.411 / 16.127 | 16.666 / 21.960 / 33.773 | 90.46 / 45.94 | 629 / 630 | 12 / 12 |

Working sets are maxima of three end samples. Local DXGI usage at those samples was 10.57 MiB and 33.07 MiB across the respective arms. CPU totals varied at coarse Windows accounting resolution. The full-size observer used a median 234 ms of CPU per 3.5 s trial with images compared to 125 ms with counters. Image age through encoding had median and worst values of 21.693 and 24.504 ms at 360p, 51.393 and 54.355 ms at 1080p. Median step immediately after each request was 0.317 and 1.627 ms respectively. No producer publication or staged request dropped in these runs. The reader can skip intermediate counters, recorded independently. Return age excludes client processing and monitor scanout.

**Unresolved timing.** In the first optimized 1080p set a 43.508 ms gap followed step 42 with images enabled and a 35.685 ms gap followed step 28 with observation off. A subscriber missed one counter. In the instrumented repeat the one 33.773 ms interval followed frame 83. Wake lateness rose from 0.465 to 17.571 ms. The adjacent steps cost 0.105 and 0.187 ms. No readback was scheduled near that gap. The 16.127 ms step was elsewhere at frame 108. Capture requests were at 10, 62, 114 and 166. These observations alone do not establish the cause of the wake delay or exclude indirect load. The strict full-size comparison remains incomplete. Preserve its failed result. The matching 360p repetition passed. Keep pixels limited to the 640×360 development fixture. Require a separate paired trial before relying on counters or images in gameplay. Original frame quality and 50 / 33.33 ms budgets remain unchanged.

The first seven local JSON records are under `artifacts/ue-gameplay-mcp/bench/20270101-*`. Initial controls are listed above. The 360p companion to the first optimized full-size run is `083233-547503`. Final instrumented files are `083341-674806Z.json` and `083416-668677Z.json`. Recomputed the seven summaries, checked all 120 requested image digests across the revisions and reconciled captured, dropped and missed totals. Nothing in this change enables player capture or control.

**Repetition.** A fourth small run `090407-349696` again returned 24/24 exact images with 630/630 samples in each enabled arm. Median and worst age were 21.585 and 23.216 ms. Three later full-size repetitions `090836-206619`, `090926-445670` and `091000-992053` completed with 36/36 exact images, 1,890/1,890 samples per enabled arm and maximum start interval 29.434 ms. Median ages were 51.626, 51.882 and 51.990 ms with worst 55.550 ms. Recomputed all 11 reports and matched 180 image digests by extent and request. The earlier losses remain in the evidence. This does not qualify full-size live capture.

## 3. Isolated controls and recovery

[Commands, supported actions and limits](../../tools/ue_wrapper/gameplay_mcp/README.md#exercise-an-isolated-controller) · [Independent receiver](../../tests/gameplay_mcp_route.cpp) · [Saved transition tests](../../tests/test_gameplay_mcp_transitions.py)

Only the explicitly selected synthetic controller accepts actions. A child process owns the sender, receiver and unrelated witness windows on an unselected private Windows desktop. It uses the existing paired input route and a simulated foreground owner. It refuses real foreground use. Process lifetime, peer, session, mission, view, fresh source and explicit arming must agree. Bound the gesture to the image content, then validate the receiver's own scaling. A later publication must verify the intended effect. The receiver's watchdog releases held input independently. A lost response closes the channel. Only the terminal receipt can establish cleanup. Neither reconnection nor a new request silently retries an action.

The interruption tests exercise focus loss, takeover, resize, stale output, new mission, cancelled waits, duplicate and conflicting requests, peer loss and ambiguous delivery. Receiver hold expiry is 200 ms. A separate silent-parent test kept stdin open for the full 60-second expiry. The receiver exited after 2,348 publications with zero held controls, unrelated deliveries or errors. The counters mirror also rotates its view generation when routing permission changes. A fresh publication cannot make an old picture fresh.

**Historical host evidence.** Thirteen sealed packaged sessions passed the handoff checks, six with transition evidence. In the first gap example control remained off when images 101 and 102 returned after a 10.037 s gap. It was active by the later pre-stop sample at 118. The packaged first-image fixture returned 108 distinct images with 527 repeats. The eight original 192×192 click patches agreed with the pointer check and native corner references. Inputs at images 19, 35, 50, 65, 94, 97, 100 and 103 had marked responses at 21, 36, 51, 66, 96, 99, 102 and 105. Release-to-return median 15.080 ms, range 3.907–17.581 ms. Those events predate this controller. They prove neither a live MCP click nor actual menu selection. A positive packaged UE control test, physical takeover and native sound remain open.

## 4. Offline scenario and release boundaries

Fresh [rehearsal](../../tools/ue_wrapper/gameplay_mcp/rehearsal.py) processes used only generated battle state on the isolated receiver. Both reports are under `artifacts/ue-gameplay-mcp/rehearsals`.

| Receipt | Outcome | SHA-256 |
| --- | --- | --- |
| 20270101-091404-154603Z.json | 20 verified operations over two missions through second Forfeit. 12 presses/releases, 8 wheel events, 2 drags. | `e11f8287c1d466253fe09b3ca0672c1406e84645f046fe9ed6c3a0f8a16bae19` |
| 20270101-091404-884764Z.json | Cancellation left orbit as the last verified result. No repeat. 5 presses/releases, 1 drag. | `4dd914e681bfc624ca698f2ab1571ad9d76f289275f710032a7de2e5e23d8876` |

The script enters battle, pauses, resumes, orbits, targets and checks maximum zoom before and after scripted damage, pulls back, then forfeits. The second battle requires fresh state and a new arm. Both receivers closed with zero holds, leaks and errors. The user desktop never received these actions. Neither case started a game.

**Measured comparison.** `enhanced-two` is the separate December 31 direct replacement trial `20261231-130448-440498-in-game`. The independent mission audit matched with 3,563 pose offers and 3,554 counted admissions. The roster retired at 1,453. Frames 43, 48 and 50 have admission results without camera records. No budget mismatches. Fallback counters cannot establish visible flicker.

| Mission | First pose / counted / steady | 50 ms requests / fallbacks | 33.33 ms requests / fallbacks |
| --- | --- | ---: | ---: |
| 1 | 17 / 32 / 66 | 34 / 2 | 1,388 / 367 |
| 2 | 1,928 / 1,928 / 1,965 | 37 / 0 | 2,095 / 163 |

The older direct route reset its deadline. The passive 005 replay can compute two windows, but cannot verify that behavior under a new enhanced renderer. The paired C route has no measured enhanced gate.

**Isolation.** The 71 gameplay MCP tests passed with the local fixtures and recordings present. In parallel fresh clients, the inspector and gameplay servers advertised disjoint tools. The inspector stayed closed and the replay retained its selection. Player, inspector, editor development and release checks passed 37 tests with one additional live editor case skipped. The player staging guard now rejects both the developer code directory and its evidence directory. Rechecked 97 allowed modules, 22 renderer entries, 17 art entries and all 1,413 existing player file hashes. The player, Shipping and paired host trees have 1,414, 27 and 26 files outside Saved. No gameplay MCP source, tool or evidence found. No rebuild, registration, live execution, inspector behavior or settings change.

**Readiness check.** 133 exclusive renderer and 231 pairing checks passed. All 593 files in the control manifest matched. Untimed calibration, native B, BRK fleet, the two passive 005 launch modes, WORK-001 and the separate read-only C adapter passed their preflights. Neither SFC nor Unreal was started for those checks. Both OpenSpec changes passed strict validation. No live control was qualified or enabled.

**Next.** Use the existing native replay to investigate rendering first. Any later live observation or input test needs its own preflight, focused host qualification, player supervision, recovery verification and permission.
