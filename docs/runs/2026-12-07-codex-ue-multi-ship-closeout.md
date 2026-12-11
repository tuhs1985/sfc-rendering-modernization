# UE multi-ship insertion — evidence reconciliation and closeout

December 7, 2026 (America/New_York). Branch `codex/ue-native-insertion`, above
GitHub backup `d8b0fe2`. Sponsor authorizes reconciling existing evidence and closing
tasks 3.8/4.1/4.2/4.3, clarifying the latest exit was intentionally early.
No new game run, renderer change, commit, push, merge or archive in this closeout.

## Acceptance map

| Task | Evidence and disposition |
| --- | --- |
| 3.8 — Asset capacity and transport | [Budgeted source assets](2026-12-07-codex-budgeted-source-assets.md): x86/x64 native capture, actual ordered multi-slot transfer, exact hash/ACK/session identity, partial cancellation/reuse and scratch shutdown. `asset-stream-20261207-final2/qualified.json` retains actual 24,000-triangle / 2,880,332-byte x86 transfer with independently admitted second owner. Captured-FCA 24,000-triangle GPU replacement also passed. Actual NCL/fcl replacement is confirmed by run 20261208-041112 (1,111 insertions), then 20261208-043945 (3,870). [FCA record](2026-12-07-codex-fca-scene-budget.md) confirms all 49 latest bindings, including FCA and 31 fighters, with demand-grown caches. Closed for the configured source path; not an unlimited-format/8K gameplay claim. |
| 4.1 — Additive fleet checkout | [Live admission record](2026-12-06-codex-ue-live-gate-admission.md): sponsor accepted in-game two-ship offset placement in 20261206-195038. Additive 20261207-002942 admits 73 bindings / 15 shared assets, including late fighters and multiple same-model owners; 5,943 committed frames. [Viewport record](2026-12-06-codex-ue-dynamic-viewport.md): sponsor confirms alignment/visibility during menu/UI changes. The larger additive run has no separate all-owner pixel verdict; subsequent mixed/shared-model replacement gameplay supplies operational continuity evidence. Repeating the offset-only stage is unnecessary for this increment. Closed with this explicit combined-evidence basis. |
| 4.2 — Fleet replacement gameplay | [Replacement launcher record](2026-12-06-codex-ue-cohort-replacement-launcher.md): 20261207-041707 covers two missions, with sponsor-confirmed ships, shields and pause text; 3,768 committed frames, one readiness-boundary miss. Larger mixed/carrier run 20261207-042635 admits 70 bindings / 18 assets with 11,505 consecutive committed frames and zero requested misses. Latest 20261208-043945 has all 49 owners actually inserted/suppressed, including 31 fighters; one isolated requested miss and no invalid/partial output. Shared and late owners remain independent. Early normal exit uses process reclamation as explained below. Closed for supported intact-ship replacement; counters do not prove every pixel or every possible model. |
| 4.3 — Timings, limitations and handoff | Six preserved live raw streams and result hashes reconciled into `artifacts/ue-foundation/multi-ship-closeout-20261207.json`; comparisons below distinguish source-frame timing, first output, preparation and retained reuse. Contracts, ICD, diagnostics, status, handoff and existing Obsidian notes updated. Current regression and launcher checks pass. Closed without claiming universal sub-two-second all-ship readiness or feature parity with Remix. |

No new sponsor checkout is required to resolve the four scoped tasks. Earlier
unchecked/pending statements in dated run records describe their then-current
state; this evidence map is the current closeout disposition. Historical failures
and original raw reports remain unchanged.

## Early exit is a completed cleanup path

Latest run has `normal_game_exit=true`, `CHILD_EXIT code=0`, UE exit 0,
`error=null`, graphics proxy restored, protected settings/assets unchanged and
no controller left running. Sponsor confirms exiting early. Native controller
exit 8 is specifically the branch at `m1_controller.cpp` where the target exited
before a controlled in-process module removal could run. Windows reclaims the
process and its modules; `gate_clean_unloaded=false` truthfully records that live
unload was not demonstrated. It is not an asset failure or a lingering hook.

Existing coordinator `_normal_exit`, `_stop_workers`, `_snapshot` and
`exit_monitor.retire_controller` already handle this. Normal play already reports
`cleanup_mode=process-exit reclamation`. Therefore no production code fix or
controller success-code rewrite is needed. The earlier review warning is resolved
as expected early-exit cleanup. Keep exit 8/failed-unload facts in raw evidence;
never turn abnormal game exit, live-process rollback, leaked helpers or failed
restoration into success. Current exit tests exercise a real child process and
keep abnormal/no-receipt exits distinct.

## Descriptive live timing comparison

Derived again from retained 128-byte native records; hashes and metric definitions
are in the local reconciliation JSON. First output below is **first committed
Present minus first recorded Present**, not scenario click, launch time, exact
insertion timestamp, or readiness of every owner. Workloads/builds differ; these
are descriptive observations, not a controlled causal performance claim.

| Run / workload | First output | Committed frames | Requested misses / longest streak | Source-to-Present median / p95 / p99 |
| --- | ---: | ---: | ---: | ---: |
| 20261124-051041 — player baseline | 3.764 s | 2,202 | 0 / 0 | 15.360 / 16.441 / 16.874 ms |
| 20261206-195038 — two-ship additive | 2.981 s | 1,722 | 0 / 0 | 15.411 / 16.697 / 17.390 ms |
| 20261207-002942 — larger additive, 73 bindings | 0.800 s | 5,943 | 10 / 6 | 15.571 / 18.429 / 19.994 ms |
| 20261207-041707 — replacement, two missions | 0.793 s | 3,768 | 1 / 1 | 15.374 / 16.331 / 16.848 ms |
| 20261207-042635 — carrier fleet, 70 bindings | 0.392 s | 11,505 | 0 / 0 | 13.403 / 14.962 / 16.002 ms |
| 20261208-043945 — current fleet, 49 bindings | 0.431 s | 3,947 | 1 / 1 | 14.035 / 15.249 / 16.236 ms |

All six retain at most two output slots and one pending native gate request,
with zero invalid/partial commits or dropped diagnostic records. Latest active
Present intervals (first to last committed frame, retaining its one miss) are
median 16.667 ms, p95 17.591 ms, p99 19.198 ms, maximum 52.243 ms. Its single
requested miss is frame 104; insertion already started at frame 27. It is not
honest to label the run completely miss-free or universally seamless. The earlier
larger additive run's six-frame streak remains a historical limitation; later
replacement runs do not reproduce a repeated streak during ordinary camera use.

The two-mission run's long mission-transition gap and final exit's approximately
10-second callback spacing are not sustained rendering backlog. Mission-specific
active cadence is documented in the replacement record; output age and slot
occupancy stay bounded. Present callback timing is not display scanout or input
latency, and overlapping stage measurements must not be added together.

## Preparation and cached reuse

[Saved carrier comparison](2026-12-06-codex-ue-carrier-preparation.md) measures
actual asset production separately: one carrier 1,663.432 to 340.241 ms; 12 saved
transfers 2,278.041 to 647.972 ms; all 70 saved transfers 1,058.961 ms with four
workers. Definitions/images match exactly before/after. These are saved-file
fixtures, not live all-ship arrival times. First carrier publication in that
70-transfer fixture is 888.468 ms. Same-content owner publication is about 1 ms
versus about 56 ms for its first full definition.

Live reuse is independently visible: latest 49 bindings need only 13 UE geometry
and material builds, with 216 original images / 154,269,904 decoded bytes and no
asset rejection. Two-mission F-CA uses retained content for new owner epochs;
instances/identity remain separate. The logs do not isolate exact per-owner warm
swap latency; do not invent a warm-versus-cold startup speedup. Latest Python
preparation jobs total 4.841 summed worker-seconds (maximum 1.424 s), and publication
1.292 summed seconds; these are overlapping work totals, not scene wall time.

## Current verification and remaining boundaries

- 147 focused tests pass: 73 UE, 25 asset, 9 scene, 10 native gate, 12 startup,
  3 runtime support, 10 session-exit and 5 controller-shutdown tests.
- Current Shipping package and source-matched player/additive/replacement/cohort
  receipts remain qualified; `demand-cache-20261207-02-*` each has 60 commits,
  mixed six-owner FCA/NCL replacement 442 suppressions and zero post-first
  misses/invalid/partial results. No redundant build/GPU campaign for this
  documentation-only reconciliation.
- All three actual read-only gameplay launcher preflights pass. Exit tests include
  a real process boundary. Existing accepted game files/settings and public Remix
  alpha remain untouched. Diff/OpenSpec validation passes at closeout.

This completes the **intact-ship multi-ship insertion increment**, not the UE
wrapper, stable public DLL SDK or a UE alpha release. Weapon lights, damage,
break/destruction behavior, cloak/transparency and full background/effects support
remain separate UE work. Legacy Remix break support is preserved; current UE
launchers still disable that mode. Per-asset native format/configured byte limits,
scratch concurrency, GPU hardware and actual RAM/VRAM constraints still apply;
there is no default aggregate retained-cache ceiling. Original-size 4097x1 texture
and larger transfer fixtures do not qualify every 8K texture/mod.

Next: sponsor-requested Git backup/review when authorized, keeping this branch
unmerged; then select the next UE feature increment. No implementation or acceptance
of those follow-on features is implied by completing these four tasks.
