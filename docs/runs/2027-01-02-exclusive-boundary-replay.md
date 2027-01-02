# Exclusive rendering · Offline evidence before the next capture

January 2, 2027 UTC · [Atlas assessment](2027-01-02-exclusive-boundary-audit.md) · [Source controls](2027-01-02-exclusive-source-observer.md) · [OpenSpec](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md)

**The five offline checks passed. The installed recorder still cannot supply the new events.** Keep 3.1d.3e open. No live recording or rendering changes. All work below uses the separate [boundary observer](../../tools/ue_wrapper/exclusive/source_boundary.h), [x86 harness](../../tests/exclusive_boundary.cpp) and [offline reader](../../tools/ue_wrapper/exclusive/review_boundary.py). Preserve the legacy observer, real game, existing qualifications and old recordings.

## Results

1. The former surface identity is a framework pointer. The new reader checks the hardware receiver and takes two consistent samples of framework, device, front and back wrappers and their backing interfaces. Only local tokens reach the offline journal. Tests changed a backing behind a stable wrapper, changed the depth attachment, invalidated stale writes after loss, rejected a failed reacquisition and changed the pitch after a copy. A real observer still has to supply birth tokens for reuse at an identical address. A flip alone does not prove a wrapper swap.
2. Each submission keeps its original owner, role, piece birth, revision and effective state in a separate record keyed by scene and ordinal. The ordinal travels through the existing list intake, fan accounting and device result. Tests preserved two fragments with two passes each in the same device request. Equal placement inputs remained distinct. A duplicate ordinal failed.
3. Checked immediate triangle, line and point work, intermediate drains, 337 synthetic points split at the device and producer boundaries, hidden first-pass failure, failed device result and state disagreement. The hardware ordering check uses two observed application gates and a separate graphics-disable flag. A complete event sequence can describe a failed image. The tests cover retries, dispatch after begin failure, failed display with a post-hook, skipped display, and a missing end after successful begin. The camera check distinguishes mission, view, projection and viewport revisions.
4. Replayed the closed part of WORK-001. All 116 preparations were bound on the next indexed draw, 114 crossed intervals and 550,198 slot-zero bindings matched. The busiest interval prepared 83 targets. Retain all dependencies. Separately tested failed source lock despite outer success, partial content on new backing, cache advance before a failed bind followed by the same request, destination-dependent glyphs and a cursor write. The empty clipped sprite control left a nested lock outstanding and failed the mouse-guard exit check. The two unmatched buffer unmaps after the last display remain unresolved.
5. Compared the full and compact streams byte for byte through the independent Python encoder and decoder. Forced loss was rejected. The compact stream reduces storage at a small additional CPU cost. No per-frame driver or GPU speedup is claimed.

## Recorded placements and synthetic submissions

The reader checks both stream hashes per run and rejects malformed journals. Keep frame-associated, fault-free intervals with primary and end cameras, then primary entries with a valid transform, revision and no flags. Feed the original scene, ordinal, owner and revision into one synthetic triangle per eligible entry. Check the original identity labels and device pieces independently in order. Flush at 71 triangles or scene end. These are deliberately artificial drain points.

| January 1 UTC | Eligible | Repeats within scene | Simulated drains |
| --- | ---: | ---: | ---: |
| 03:57:59 | 14,447 | 0 | 8,080 |
| 05:03:25 | 570,444 | 351,093 | 11,943 |
| 05:49:51 | 815,533 | 390,403 | 15,568 |
| 06:23:30 | 6,419 | 0 | 3,263 |
| 18:14:15 | 9,318 | 0 | 4,788 |

All 1,416,161 placements, including 741,496 repeats, passed. The original recordings do not contain actual post-clip ranges, image leases or successful bindings. No live geometry or successful GPU execution is inferred.

## Recording cost

The x86 memory-only benchmark alternates full and compact recording over 41 measured iterations after two warmups. Each iteration uses 1,250 one-triangle placements plus synthetic surface events. The changing case applies new effective state and drains for each submission. Values in microseconds are median / 95th percentile. Timing excludes IPC, disk, driver calls, GPU waits and real source collection.

| Workload | Full µs | Compact µs | Full bytes | Compact bytes |
| --- | ---: | ---: | ---: | ---: |
| Shared state | 201.1 / 314.5 | 228.1 / 274.0 | 302,800 | 35,760 |
| Changing state | 250.3 / 265.5 | 319.3 / 351.2 | 451,320 | 52,760 |

The separate WORK-001 storage sensitivity test splits indexed lengths at 213 indices and assumes one changing state and list per chunk, with example surface records per interval. It projects 907,522 simulated submissions, 8,349,666 logical records, 52,661,360 encoded bytes and 5,273,888 archived bytes. This fits the existing 16,777,216 logical, 320 MiB physical and 32 MiB archive limits under those assumptions. The stress case repeated continuously would instead hit the logical cap after 1,486 complete intervals. Actual UI traffic, non-indexed primitives, texture history and teardown need a separate bound. Never truncate and qualify a partial run.

## What decomp established and what remains

The follow-up independently located the sphere, fragment, immediate model, grid, shield, drone and pause dispatches. Preserve temporary materials through the last pass. The fragment overlay can reuse the primary vertex selection. Accepted projected vertices have their own lifetime. A state or material change can submit earlier placements. Producer flushing at 336 inputs is separate from hardware batching. A true return can hide a skipped copy and a cache hit can hide a failed bind.

The graphics-disable setting is distinct from the application gate. The latter can be checked twice and its full writer set is still open. Decomp found a static empty-clip exit after a sprite lock, plus a potential unreclaimed screenshot copy on worker startup failure. Neither has been established at runtime. Projection storage and its viewport-derived transform are separate. Temporary camera restoration cannot validate all fields. Selection rectangles still have to reach the following mouse update.

Reticle and two shared effect associations have strong leads. Dust and the version-specific shield input remain plausible. All 13 unresolved associations remain hypotheses until the native loader, actual content generation, translated conversion and consumer agree.

## Reproduction and next decision

Run `tools/ue_wrapper/exclusive/check_source_boundary.ps1` from the project using PowerShell and the five retained January 1 journals. It builds only under the ignored source lab. The four new [Python checks](../../tests/test_exclusive_boundary.py) cover chunking, logical and physical exhaustion, malformed lengths and changed inputs. The 189 exclusive, 239 pairing and 85 gameplay MCP tests passed. The synthetic MCP receiver required the Windows user session. Both existing read-only launcher preflights passed. The new extended tags are private to this harness and must stay out of the qualified v71 channel.

**Next dependency.** Connect a separate, versioned diagnostic producer and reader to actual calls, returns and effective state. Preserve the compact controls, original layer timing, both surfaces, all preparations and fail-closed handling for unknowns. Verify operation ordering and execution independently, estimate total storage, qualify recovery and run that build’s own preflight before one combined passive control. Keep 3.2b, 3.3b, 4.1 and 4.2 open. No repeated gameplay with the current launcher is needed. Calibration, 200% Adaptive, 8× Geometry AA, 16× filtering and 50 / 33.33 ms deadlines are unchanged.
