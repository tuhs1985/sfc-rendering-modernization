# KCL first-frame qualification

## Live baseline

Run 20261230-053313-093978-in-game inserted 2,122 of 2,125 offers. Startup frames 39 and 44 reached the pool at +35.66 and +42.43 ms. Investigate these separately. KCL pieces 2, 1, 4, 3, 0 arrived on frames 1763 through 1767. Four inserted immediately. Frame 1764 (sequence 1746, output 1728, mask 15, viewport 0/30/1920/1020) reached the receiver at +17.11 ms. Qualification failed at +17.39 ms before ready was observed at +28.84 ms. There was no pool publication. The second piece appeared the next frame.

The old decision record identifies only the cohort predicate. The specific historical branch is unproven. Earlier packet wake can let UE return a sealed cohort before the independent worker publishes its new owner. The producer test previously read pending memory. Switching to the consumer's mapped owner read reproduced rejection before the worker ran.

## Correction and controls

Publish first fragment activation and retirement to the guarded owner table inside the existing nonblocking mailbox before cohort sealing. Older sequences cannot overwrite newer publication. Keep worker logging, normal pose updates, and rejection of missing, retired or recycled identities. Receiver decisions record the failed check, expected owner, slot and observed owner. No admission relaxation, graphics changes, extra wait, or change to 33.333 ms deadline or 12 ms retry budget.

Offline sequence evidence lives under artifacts/bridge-simulator/sequential. Parent-first replay uses recorded fragment poses and initial viewport changes with reconstructed escorts. It exercises the installed receiver and Shipping renderer. The native producer is covered independently by the mapped-memory test.

| Replay | First insertions | Pool times for five arrivals in ms |
| --- | --- | --- |
| owner48late, deliberately withheld second owner | 4/5 | 22.582, rejected, 30.340, 23.112, 21.739 |
| owner48ok, published owner | 5/5 | 21.816, 21.789, 24.806, 20.303, 23.048 |
| owner48installed, moving viewport | 5/5 | 23.764, 23.288, 24.615, 23.747, 26.392 |
| owner48fleet, five ships with KFTS | 5/5 | 25.683, 25.588, 30.798, 24.752, 23.495 |

Only the negative control fell back at step 12. It reported owner_empty for 2147483650 in slot 3, observed 0. Recovery occurred at step 13. The pre-existing first-use Geometry AA bypass remains a separate question.

Six native test executions across x86 and x64 and 65 Python tests passed. Native component build, all four offscreen qualifications and both transfer52 and untimed preflights passed. Of 106 tracked files, only the receiver, four qualifications, two package manifests and receipt changed. Renderer and profiles matched. Rollback and checks in artifacts/ue48. Retired the verified duplicate candidate package.

## Live retest and safety audit

Run 20261230-060412-222355-in-game, transfer52, KCA/KDD/KCL. Joined each definition's first source frame to break-membership.json, receiver-decisions.csv and NATIVE-GATE-001.bin by frame, sequence and hash. Each piece appeared in the returned mask on its first pose. The independent native_owner_counters in result.json show exactly one insertion per frame from that pose through 2140 inclusive, with zero unavailable or omitted. Break preload recorded five hits and no misses.

| Piece | First frame | Revision | Pool ready ms | Inserted ms | Native insertions |
| --- | --- | --- | --- | --- | --- |
| 2 | 1761 | 4 | 25.919 | 27.137 | 380 |
| 1 | 1762 | 5 | 24.741 | 25.817 | 379 |
| 4 | 1763 | 6 | 26.504 | 27.475 | 378 |
| 0 | 1764 | 7 | 25.051 | 26.397 | 377 |
| 3 | 1765 | 8 | 26.265 | 27.400 | 376 |

Times from native gate start. 2,103/2,105 offers inserted. Two isolated one-frame fallbacks 0.25 and 0.35 seconds after the first offer. Frames 48–2140 all inserted. The gate logged five stale slots, zero invalid, partial or dropped records. Three publications preceded the first offer and two arrived late. Slot counts alone do not establish additional flicker. No pixel recording to judge visual perception. Normal game exit preceded controlled removal (controller 8). Renderer exited 0, proxy restored, protected files and launcher settings unchanged, final report complete.

| Frame | Received ms | Admission span ms | UE ready observed ms | Pool ready ms |
| --- | --- | --- | --- | --- |
| 44 | 28.376 | 0.774 | 36.330 | 36.839 |
| 47 | 22.718 | 0.442 | 35.867 | 36.457 |

All 2,108 receiver decisions published. The interval between receipt and admission includes packet validation, GPU fence setup, source checks and slot reservation. Median 0.422 ms, p95 0.499 ms, maximum 1.114 ms. Neither overrun fits the 33.333 ms budget even subtracting the whole interval from pool readiness. No isolated check timings. Fence observations are CPU timestamps and cannot attribute delay solely to GPU execution.

### Safety boundaries

- Keep packet bounds, device, target generation, handles, fence ordering and slot leases in ue_output_receiver.cpp and d3d9_game_receiver.h. They govern separate processes and resource lifetimes.
- Keep current frame, pose, viewport, depth and identity comparisons in ue_game_output_contract.h. Guarded owner reads prove liveness independently of the sealed source snapshot. An empty or changing row differs from positive proof of retirement. The producer correction addresses the observed race mechanism. No receiver retry justified from this run.
- Consolidate redundant work only within the same immutable snapshot. multi_scene_wire.h read validates the source checksum, ue_game_output_writer.h copies the frame, then ue_game_output_contract.h calls source_scene_view.h valid and explicitly hashes again. The last hash is redundant even for direct callers. First benchmark eliminating that final hash and reusing the anchor lookup. Keep validation on independent reads. The two frame validators differ on damage validation.
- native_insertion/cohort_contract.h checks manifest and asset identity on the game side. d3d9_game_receiver.h can retain SFC for an omitted member. m1_component.cpp checks each draw ticket before suppression. A rejected included member is different. Shared color and depth may already hide other geometry. Dropping a manifest entry alone cannot reconstruct those pixels. Keep whole-output rejection for inconsistent published data. Prefer excluding unready members before UE draws and testing overlapping owners before changing fallback semantics.
- Prioritize startup measurement from native offer to receiver arrival and from GPU submission to observed completion. Keep quality and deadlines fixed. No runtime changes in this audit.
