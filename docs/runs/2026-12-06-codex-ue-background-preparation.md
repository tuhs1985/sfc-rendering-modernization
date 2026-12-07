# UE background asset preparation — December 6

Sponsor approved moving independent preparation out of the live update path.
Continue dirty `codex/ue-native-insertion` above c9e85ca in
`C:/Project/SFC-Modernize Engine`; preserve all existing edits. No Git actions.

## Working plan

1. Reproduce blocked live polling with deterministic delayed asset work.
2. Move Python decoding/loading/definition publication into bounded background
   preparation, preserving acknowledgement ownership and session/epoch checks.
3. Use pinned UE public task facilities for non-UObject definition/image parsing;
   collect completed results without waiting, then retain game-thread object
   creation and exact readiness/GPU completion. Existing ships keep updating.
4. Test delayed/fast jobs, failure, cancellation, retirement and shutdown; run
   focused existing checks, build/standalone GPU qualification serially, then
   prepare the same copied-game checkout. Record remaining limitations honestly.

No new refresh cap, prediction, relaxed matching, source payload, appearance or
Remix change. The recent 10 timeouts correlate with new captures; a specific
dominant stage is not yet measured. Async separation is authorized, not proof
of the eventual timing improvement.

## Agent assignment ledger

- UE read-only specialist: gpt-6.1-sol medium; inspect existing loader/admission,
  pinned engine public async patterns and lifetime hazards. No writable files,
  tests/build/GPU/game/receipts/process ownership, Git actions or nested helpers.
  Read `.agents/roles/ue-specialist.md`; return concrete minimal implementation
  advice and primary references. Lead owns all source/plan integration.
- Lead: sole writer; owns Python/UE changes, tests, docs and all serialized
  build/GPU/receipt/recovery resources. Freeze relevant sources during builds.
- This bounded independent review is intended to avoid off-thread UObject/API
  misuse while lead handles Python separation. Record elapsed/usage if available;
  do not infer aggregate efficiency from unavailable per-agent usage.

## Implementation / reference notes

- Parent: four jobs tied to four existing raw transfer slots; bytes copied on
  parent, validation/decode/image loading on workers, ACK and live binding install
  back on parent after current source session/PID/stop validation. No new IPC.
- Shared original images use per-file single-flight Futures; no cache lock held
  during I/O. Retired-only images may remain in bounded session cache for reuse,
  consistent with retained asset policy. No shared image eviction/refcount change.
- Definition publisher remains ordered/single-threaded but off the poller; at most
  one outstanding definition. Complete files precede parent catalogue publication.
  Retired owner completions cannot publish catalogue bindings.
- UE: existing LoadSFCScene runs in Async(EAsyncExecution::ThreadPool), up to four
  distinct-content jobs. Incoming descriptors are retained because NewAssets is
  a one-poll catalogue. Same content waits for its first preparation/admission,
  then uses existing metadata-only loading rather than redundant full image loads.
- All ready futures are checked; no Get/Consume before IsReady. Completion does
  not authorize rendering. Current session/PID/owner/revision/content/model/source
  and retirement rechecked before original game-thread Admit. UObject/resource
  creation and existing proxy/PSO/GPU readiness stay on their owning threads.
- EndPlay cancels pending/running work and drains it after stopping output, before
  module/reader/world teardown. Cancellation cannot interrupt an active OS file
  read; no normal tick waits. Temporary data for four independent UE loads can
  hold up to512MiB decoded pixels plus parse data, beyond the existing retained
  source budget; this is bounded CPU preparation memory, not output queue depth
  or VRAM allocation. Retained256MiB/source images128MiB/output128MiB unchanged.
- Parent uses Python threads: I/O overlap and C-extension work may run concurrently;
  pure Python decoding remains subject to the GIL. No process workers were added
  silently (or their protected process-start cost reintroduced).

Pinned primary references: Engine/Source/Runtime/Core/Public/Async/Async.h Async
ThreadPool dispatch; Async/Future.h IsReady/Consume/Wait; installed5.8.4 CL58902052.
Loader implementation SFCSceneData.cpp performs no UObject work. No new loader,
engine patch, relaxed verification, prediction or artificial refresh/admission cap.

Independent review: gpt-6.1-sol/medium, initial UE boundary review about5minutes
and follow-up safety review about5minutes; precise per-agent usage unavailable.
No writes/tests/build/GPU/game/Git/resources. Found missing commit-time source
header validation in parent; corrected before prepared-job install/ACK and covered
by changed-source delayed-completion regression. UE value capture/cancellation/
ready-only collection found consistent. No unsupported efficiency claims.

RED/GREEN: new Python delayed/fast/single-flight/reader tests initially failed
missing API; now32UE Python checks pass (7new preparation cases). Actual UE
automation first build failed on missing SFCAssetPreparation.h. Three actual
NullRHI automation tests now pass: out-of-order/retirement, four concurrent loads
with a fifth queued then cancelled, and real malformed-file failure. Explicit
stdout/absolute-log/report flags required to establish the report; an initial
quiet editor invocation was not accepted as test proof. One test selector for
its synthetic slow filename was corrected before final qualification. Shipping
build succeeded; Development/standalone/live qualification still in progress.

## Final standalone validation and remaining live question

- Both packages built successfully: Shipping102.53s cook/build, Development45.64s.
  Source hashes frozen across each build; no UObject work moved onto workers.
- Repeatable `test_preparation.ps1 -SkipBuild` passes7parent+3actual UE task/file
  tests;32existing/new UE Python cases pass. The wrapper verifies real fresh report
  counts, not merely editor exit0. Default invocation builds editor tests first.
- Actual GPU/file/worker boundary Shipping player, mixed/shared6, late2,
  player-replacement and five-phase cohort replacement each60commits, invalid0,
  partial0. Development mixed6 also60commits/invalid0/partial0. Late release occurs
  after20existing commits and finishes without post-first misses. Shared6builds
  only2geometry/material sets; lifecycle phases12commits each,6bindings/2builds.
- Shipping mixed6 has2single-frame post-first misses; five-phase lifecycle has5
  single-frame misses. No zero-miss blanket claim. Player/late/replacement and
  Development6 have0post-first misses. GPU fixtures include diagnostic readbacks
  and cold outliers (~173..186ms); previous fixtures had~272..307ms outliers.
  These are not live SFC frame timing or controlled performance comparisons.
- Six-member sample: UE worker total488.346ms/max408.301ms, game-thread admission
  total18.135ms/max15.518ms. Parent job sum12.340s/max3.986s and definition writer
  sum0.562s/max0.324s. Sums overlap/contain waits on shared preparation and differ
  from wall time. Distinct interfaces/stages must not be added together. These
  counters identify remaining work; no under-one-second full-fleet claim.
- Late-member harness initially read an all-zero native header before child
  initialization; fixed the fixture's passive wait, not runtime acceptance rules.
  Rerun succeeds. Functional package/native receipts refreshed against real new
  sources, including new background module/definition publisher dependencies.
- Next-run reservation was147516629bytes over allowance after recent stress and
  these tests. Removed30byte-identical historical intermediate raw readbacks
  (248832000bytes), keeping first/last frames, all unique images, summaries and
  retained equivalents. Exact hash inventory native-insertion/background-cleanup.json.
  No live capture or current qualification input removed;20GB allowance unchanged.
  Cohort and player replacement read-only preflights now pass.

NEXT: same larger shared-model/late-arrival skirmish with
`tools/ue_wrapper/start_cohort_additive_session.cmd`. Compare recorded first
insertion, early newcomer timeout clusters and new worker/admission stage totals
against20261207-002942-624353-in-game. Current settings, offset, ExtraFrame,
90s cue and285s workflow bounds unchanged. No agent SFC launch. Sponsor gameplay
and actual timing improvement are unverified. Public Remix alpha unchanged;
all changes remain unstaged/uncommitted on codex/ue-native-insertion.

## First live comparison — rejected output target, December6 evening

Run20261207-015524-579683-in-game (UTC name, December6 local) stopped after164.485s
with parent error "UE inspection window closed". The decisive UE receipt is
ue-source/rejected.txt: "Output target generation did not advance". UE exit0 does
not override that explicit rejection. Do not classify this as an asset-worker
exception or a normal completed test.

34definitions/10geometry-material sets admitted, rejected assets0,34parent jobs,
122images/50,028,752bytes,9,678,720asset bytes. UE background loading sum999.610ms,
max435.139ms; game-thread admission sum29.236ms/max16.416ms. Parent prep sum14.002s,
max2.909s; definition writer sum0.786s/max0.202s. Aggregate job durations overlap
and are not wall time; workload differs from prior73-definition case.

Raw native records:26original,1timeout(frame28),3893inserted(frames29..3921) and
69disconnected(frames3922..3990). First insertion0.495s from first recorded
Present. No gap between first and last insertion. Header3964requests/100436
per-member commits; invalid0/partial0/dropped0/terminal recovery0. Header misses1.
Summary longest_requested_fallback69 includes disconnection outcomes, not a
69-frame loading-timeout streak. Successful resource epochs3and4 were observed,
so at least one resource transition worked before the rejection.

Exact failing branch: FSFCOutputProducer::Reconfigure rejects when changed
SameTarget description does not advance resource_epoch or identity.target.
SameTarget includes native extent/device/generation AND capture viewport origin/
extent/cohort flag. BeforeCapture assigns both resource_epoch and identity.target
from native Target.generation, while capture viewport comes from source camera.
A viewport change without native target recreation can therefore reproduce this
logic mismatch. That remains a hypothesis for the live event: old/new tuple was
not recorded, so do not assert which field changed or weaken matching. Ask sponsor
about menu/HUD/camera/window actions. Next investigation should reproduce a
viewport-only change in the existing standalone target fixture, contrasting it
with qualified real resize; persist the old/new tuple at a rejection if needed.
No renderer reconfiguration fix or new discovery run performed this review.

### Recovery registration fix

Parent reported proxy rollback deferred because SFC was still running at its
stop. Later game exit is confirmed by process absence and controller log; child
exit code was not retained, so no normal-game-exit claim. The existing recovery
allowlist omitted the new UE-COHORT-ADDITIVE-001 probe, leaving this otherwise
qualified transaction unrecognized. RED test reproduced that omission. Added
only the exact known probe, preserving full_support_qualification/provenance/hash/
protected-setting checks; unqualified and unknown modes still reject. Two new
registration tests GREEN, all34UE Python checks pass. Actual recovery through
src/runtime/session_recovery.py succeeded; recovery.json verifies proxy/config
restored and game_absent_verified=true while preserving historical result.json.
No user game assets/settings changed. Functional component receipt refreshed
without unnecessary native/UE rebuild; read-only cohort preflight passes.

Await sponsor action context for target issue. Main output-generation failure is
unfixed. No staging/commit/push/merge, no game started by agent, alpha unchanged.
