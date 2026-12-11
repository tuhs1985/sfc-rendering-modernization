# UE live gate admission - December 6

Branch codex/ue-native-insertion at C:/Project/SFC-Modernize Engine, above pushed
c9e85ca. Existing dirty work preserved; no stage/commit/push/merge. Continue the
approved multi-ship increment. Source and renderer appearance/matching unchanged.

## Observed failure and correction to interpretation

Sponsor run20261206-180031-324831-in-game displays two ships in UE but no offset
ships in SFC. Source688frames/two assets; native706records, requests0/commits0,
361SubmissionChanged rejections ending frame181/owner2. Existing geometry counts
452/6370 both fit the8192 wrapper admission range; no demonstrated count-cap issue.

IMPORTANT: requests increments inside native_gate::acquire, AFTER receiver
prefilters. It does NOT count every call through SFCNativeInsertionV1. Earlier
wording that proved zero Acquire dispatches was too strong. Return adapter can
reject disabled output, unavailable peer, thread/ticket mismatch or source mismatch
before requests increments. Rejections ending at181 followed by source activity
through885 fit qualified calls then early receiver refusal, but this remains a
hypothesis. Old evidence does not name the failed predicate. No matching rule was
removed and the actual live-insertion behavior is not claimed fixed.

## Opt-in missing evidence supplied

New gate_diagnostics.h uses the existing56reserved recovery bytes, Header offset
200..255; NGD1 magic and nonblocking guard, no native wire/version/size change.
Separate hook, qualified-wrapper, Acquire-dispatch and receiver-call counts;
precheck/peer/source rejection counts and reason/detail bits identify the boundary.
Source diagnostics include scope/depth/owner/manager/caller/list/argument/current
frame/member/ticket predicate bits. Receiver diagnostics include enable/stop,
thread/ticket, peer/pool generation and source-row identity/frame/thread state.

Normal mode leaves these off. Explicit development cohort checkout sets
SFC_NATIVE_GATE_DIAGNOSTICS=1; native callbacks use bounded preallocated metadata
only, no allocation/wait/file access. Guard contention drops diagnostic events;
these counters are best-effort observations, never suppression/completion proofs.
Qualified includes primary/secondary wrappers, dispatches counts Acquire, while
receiver_calls includes Acquire/Commit/Cancel. Latest receiver refusal is retained
against incidental unselected wrapper events; frame/owner identify its scope.

Shipping compiles UE_LOG out. The explicit SFCDiagnostics+SFCReadinessProbe now
retains up to128transitions in one output-readiness.txt, including submitted and
completed export counts. Keeping history prevents shutdown's target-unavailable
notice hiding startup state. Only the development AdmissionCheckoutService adds
those flags. Normal Source/CohortSourceService defaults remain unchanged. No
images, trace, extra process or normal-play recording prerequisite is added.

## Focused verification

- Python parser regression first fails KeyError for missing admission_diagnostics,
  then passes.10native gate Python and25UE Python checks pass.
- x86/x64 native core1220checks each; actual M1 component129checks, including
  additive primary/secondary unchanged original arguments and counter production.
  Actual native component/return adapter rebuilt; component qualification refreshed.
- Both pinned UE packages rebuild successfully. No new engine/runtime/game copy.
- Actual receiver fixture deliberately disables output, then leaves the peer
  passive: receiver_calls2, disabled_rejected1, peer_rejected1, wait_requests0.
  This proves the old counter blind spot at the real receiver boundary.
- Packaged clean player, mixed6cohort, diagnostic2cohort each60commits, zero
  invalid/partial/misses after readiness in first diagnostic qualification.
  Readiness history128records/9348bytes, no image capture. Final binary receipt
  refresh runs again only because native diagnostic completeness changed.
- Independent read-only6.1Sol/medium audit corrected the request-counter inference;
  focused follow-up found no blocking safety issue. About10+3minutes reported,
  usage unavailable; no helper writes/tests/build/GPU/game/resources/children.
  Assignment ledger is in the December6 first-output readiness record.

## Next user-needed check

The exact live refusal still needs one observed run. Same development command:

~~~cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_additive_session.cmd"
~~~

Use the same two-ship skirmish. Once both ships appear in UE, wait briefly and
exit SFC normally; an early exit is fine. No shuttle, stress scene, timestamps or
on/off sequence needed. Originals stay visible. Next analysis compares native
admission_diagnostics with ue-source/output-readiness.txt before any behavioral
fix. This is diagnostic-only, not a performance comparison or task4.1 acceptance.

Continue to preserve ExtraFrame, exact session/frame/owner/resource identity,
current settings, copied-install recovery and existing evidence/resource bounds.
All work remains uncommitted; public Remix alpha unchanged. No game launched by
agent. No behavioral gate fix or successful live insertion is claimed.

## Final receipt refresh

Final frozen native source builds: x86/x64 core1220checks each and actual hook
129checks, including additive original counts with the probe enabled. Final
Shipping player additive, player replacement,6mixed cohort and2mixed diagnostic
fixtures each60commits/zero invalid/partial/post-first misses. Probe history
128records/9348bytes. The actual disabled/peer prefilter assertion remains2calls
and0wait requests. Current clean player/cohort receipts refreshed against final
native hashes and Shipping receipt. Both normal read-only launcher preflights,
10native-gate+25UE Python checks, strict OpenSpec and diff check pass.

Two intermediate direct native fixture compilations required adding its existing
Detours include/library; no dependency installed or runtime behavior changed.
All source/build/GPU actions serialized. No helper/UE/native fixture/receiver/
debugger/build process left running. No staging or commit. Exact live refusal
still needs the sponsor's next short run; the diagnostic gap, not the live gate
behavior, is what this increment fixes. Disable probes again for clean timing
qualification after the behavioral fix.

## Follow-up — actual producer slot metadata defect (December 6)

Sponsor run `20261206-191049-886266-in-game` exited normally in 58.063s;
source supplied 1711 frames and two assets. Native diagnostics show 3289 qualified
Acquire dispatches and receiver calls, all rejected at receiver_no_peer with
detail 0. No game pool was published. UE completed export frames, which the
receiver acknowledged without admitting. This supersedes the earlier unknown
condition and zero-request inference. Both meshes are below the old count guard.

The live producer initialized functional row word45 to zero. Its offer(index,row)
stamped only a by-value diagnostic copy, after direct anchor and cohort sealing.
UE qualifies_cohort correctly looks up row45 in the live owner table: every
non-slot-zero member was checked against a different owner and rejected before
GameOutputWriter bound the pool. The standalone fixture authored correct slots
and therefore hid the live integration defect. Previously working player-only
insertion used slot zero and did not exercise this relationship.

Fix: populate the existing owner-table slot before any functional publication,
using the existing lookup moved ahead of directSource.prepare; also stamp initial
fallback capture and debris rows. No receiver guard, ABI, timing, rendering,
texture, source coordinate, suppression or original asset behavior was relaxed.

Regression: actual LiveScene.observe/updatePersistent producer rows are passed
unchanged to existing UE admission. RED on old source: "actual live producer
cohort must pass existing receiver admission"; GREEN x86/x64 after correction,
including nonzero anchor, compacted rows and reused slots rejecting old epochs.
Two debris assertions cover independent and compacted fragment slots. Repeatable
command: tools/ue_wrapper/build_live_producer_tests.ps1. The test reserves 16MiB
stack for existing large frame structures, uses zeroed VirtualAlloc map fixtures,
and needs no GPU or game. Early fixture compilation exhausted constructor heap;
raw mapped storage and a test-only stack reserve fixed that test setup issue.

Validation and next checkout are recorded below when completed. Task4.1 remains
unaccepted until a live SFC run confirms insertion; standalone success is separate.

## Producer fix validation and next live check

- Actual producer -> unchanged UE admission regression passes x86/x64, including
  nonzero scheduling anchor, row compaction and recycled owner slots.
- Actual native build: 1220 core checks and 193 cohort-wire checks per architecture,
  pinned flush 12300 checks, actual hook 129 checks and corner snapshot checks.
- Debris hook/piece checks plus 7 actual transport and 4 replay-output tests pass;
  independent fragment slots remain correct after retirement/compaction.
- Corrected capture DLL and actual scene worker/shared-worker qualification pass.
- Clean Shipping player-additive, six mixed cohort and player-replacement GPU
  fixtures each commit60; invalid0, partial0, misses_after_first0. Evidence folders:
  producer-fix-20261206-player-fca, producer-fix-20261206-cohort and
  producer-fix-20261206-replacement below artifacts/ue-foundation/native-insertion.
  No readiness/native admission probes in these clean standalone qualifications.
- Python10 native gate +25 UE tests, both normal read-only launcher preflights,
  strict OpenSpec validation and git diff --check pass. Native qualification now
  hashes both producer headers, in addition to the actual DLL. No UE rebuild or
  appearance adjustment was needed for this producer-only correction.
- One initial player fixture attempt used FFF instead of the required unique FCA;
  selection correctly stayed empty. Its bounded failure evidence is retained,
  and the correct FCA rerun passed. This was test input error, not another live
  gate defect. No admission rule changed to accommodate it.
- Storage preflight was about2MiB over the decimal20GB reservation. Removed only
  74 regenerable .obj/.ilk compiler intermediates (23170061bytes) from the verified
  ue-foundation root, excluding Shipping/Development. Logs, executables, captures,
  inputs and receipts retained. Exact inventory: producer-fix-intermediate-cleanup.json.
  Both preflights pass afterward; allowance unchanged.
- No owned UE/receiver/native fixture/compiler/linker remains. No SFC launched by
  agent; originals and tester ZIP unchanged. No staging, commit, push or merge.

NEXT SPONSOR CHECK: same start_cohort_additive_session.cmd command above, same
mixed two-ship scene. Confirm UE copies now appear beside originals in SFC, then
rotate/swap camera and exit normally. This bounded development checkout retains
admission diagnostics to verify real commits, not merely a working UE preview.
It is not a performance comparison. Disable those probes for the later clean
live timing acceptance. Task4.1 remains open and8/11 still means standalone work.

## Live confirmation — December 6 short two-ship additive pass

Sponsor run `20261206-195038-908891-in-game` (55.079s workflow) completed with
error=null, normal game exit and both source assets present. Sponsor saw the UE
ships in SFC, scrolled/rotated around them, and reported that they looked good.
Sponsor explicitly ended early while multitasking; no full-duration/endurance
claim is made or required for this focused regression check.

Native frame records confirm 1722 consecutive insertion frames, source198..1919,
covering owner epochs1 and2. There are no noncommits between the first and last
commit. Header records2241 per-member commits versus1722 committed frame records;
these are different counters, not dropped frames. Requested misses0, invalid0,
partial0, terminal recovery0, dropped records0.178 native-only startup records
precede first insertion (2.981s from first recorded Present to first committed
Present); one native-only record is after the final commit at exit. All39
SubmissionChanged recoveries end atframe20, and354 peer refusals end at197.
Neither persists after first insertion. Two stale discards caused no missed frame.

Diagnostic timing, not a clean performance benchmark: gate wait median4.571ms,
p955.990ms, p998.462ms; source-to-Present median15.411ms,
p9516.697ms, p9917.390ms, max29.454ms. Native elapsed median15.558ms,
p9516.884ms. Slot occupancy at most2, pending gate requests at most1. The last
Present-period sample includes a10.033s shutdown gap; it is retained in raw
statistics and must not be presented as an ordinary gameplay stall or measured
scanout/input latency. No repeated camera gap appears in this run's frame records.

Controller exit8 means the game process exited before controlled DLL removal;
its log and m1_controller.cpp confirm that path. This is not successful in-process
unload evidence. Game child exit0, UE exit0, no controller left running, proxy
restored, original critical files unchanged and protected launcher settings
unchanged. No owned game/UE/receiver/controller remains at review. No unnecessary
repeat build or gameplay run was performed for this documentation-only review.

The producer-slot regression is now live-confirmed fixed for this two-ship
additive case. Task4.1 is partially validated; shared-model and late-newcomer
additive coverage still need observations. Tasks4.2/4.3 remain open. Keep8/11
rather than claiming the entire multi-ship increment accepted. Next is broader
additive coverage, then zero-offset cohort replacement and clean timing comparison.

## Shared-model / late-newcomer checkout prepared

Reuse tools/ue_wrapper/start_cohort_additive_session.cmd; no duplicate launcher,
new mode, renderer build or timing change. Instructions and manifest focus now
request at least two same-model ships (e.g. two friendly F-CA plus an opponent),
then one shuttle or fighter launched after initial UE copies appear inside SFC.
Switch between identical ships and move/turn to exercise independent instances.
Watch whether the newcomer joins without dropping already-ready copies. Existing
90s tactical window and285s workflow ceiling remain; normal early exit allowed.
Originals stay visible, fixed offset and bounded diagnostic admission counters
remain, and the known public alpha/player-only launcher is unchanged.

Read-only preflight and two existing launcher/controller tests pass; diff check
passes. This is preparation, not shared/newcomer gameplay acceptance. Task4.1
remains open pending the run. No game started, commit or staging performed.

Latest completed run used about10MB of the next evidence reservation. Removed six
byte-identical intermediate raw readbacks (49766400bytes) only from historical
completed gpu-exchange/shipping-source-refactor-01/receiver; retained first/last
boundary frames, every unique image and all summaries. SHA256 comparison was
rechecked before deletion. Inventory maps removed files to retained identical
samples in native-insertion/shared-newcomer-cleanup.json. These were read-only
generated fixture files, removed using verified literal paths with Force. Current
inputs/receipts and all live run evidence remain;20GB allowance unchanged.

## Shared-model / late-arrival run — December 6 timing review

UTC-named run20261207-002942-624353-in-game is December6 local evening.
Workflow211.578s, error=null, normal child exit0, UE exit0, original/protected
settings unchanged, proxy restored, no controller left running. Controller8 is
game exit before controlled DLL removal, not controlled-unload success.

Observed scope:73 instance definitions admitted,15 geometry builds and15 material
sets,139 original images/54,485,200bytes,15 content assets/11,240,800bytes.73 is
total admitted definitions, not proven simultaneous visible count. Shared models
include three LDD, three FCV, two KCA and multiple fighter owners; each retained
model reused one geometry/material set. Source5711frames, native6002records,
no record drops/invalid/partial/terminal recovery. This is diagnostic additive
mode with all originals preserved; replacement correctness is not implied.

First native insertionframe60,0.800453s after first recorded Present (48 native-only
startup records). This is not click-to-launch time or a split asset/PSO benchmark.
5943committed frame records versus152713per-member header commits; different
counters.5953requested frame attempts,10timeouts (0.168%,99.832% success).49
unrequested native-only records are48startup and one final exit record. Six
stale discards; maximum slots2, pending gate1.

Timing rows (ms; median / p95 / p99 / maximum):

| Measurement | Median | p95 | p99 | Maximum |
|---|---:|---:|---:|---:|
| Pool ready from source-frame start |5.106|7.103|8.159|46.246|
| Gate entry to end |11.024|13.927|15.586|45.466|
| Insertion to native Present |3.885|4.779|5.769|10.160|
| Source offered to Present |15.571|18.429|19.994|56.598|
| Native frame start to Present |15.819|18.693|20.204|56.836|
| Active Present interval |19.067|22.290|24.301|61.056|

Stage measurements overlap and must not be summed. Active Present intervals are
between first and last committed frame,5952intervals/114.576459s =51.948FPS.
The final uncommitted Present has10.012s shutdown spacing, retained in original
raw stats but excluded from active cadence. Display scanout/input latency and
standalone UE GPU render time are not measured. Reference60Hz schedule drift is
elapsed cadence difference, not a25s queued output backlog; output age stays
roughly14..17ms by rolling medians, slots stay bounded. Prior two-ship median
interval16.662ms is a different workload and not an isolated overhead comparison.

Ten timeouts all in two new-resource capture bursts, times relative to first
recorded Present: frames198..203 at3.164..3.403s (six-frame span282.879ms),
frame206 at3.496s; then903 at17.627s,911 at17.827s and925 at18.179s. Early
LPFT and later GFT/GDD/RFT captures overlap those windows. This is a correlation,
not causal attribution or proof of a specific decoder/upload/PSO stall. All
remaining frames between commits succeed; later FFT captures at89.275s/90.588s
produce no timeout. Exact per-owner first-render timestamps and separate CPU
asset-prep/UE-upload/shader durations are absent; no file-mtime estimates used.

Data confirms shared-resource reuse and continued late admission, including beyond
the90s cue. Sponsor visual feedback for this larger run is still needed before
claiming no visible discontinuities or completing4.1. No new implementation,
build, capture run, stage/commit/push/merge. Existing appearance/timing untouched.
