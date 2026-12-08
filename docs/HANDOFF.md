# SFC Modernize — model handoff

Sponsor-facing current work and parked items: [status tracker](STATUS.md).
Diagnostic tools, triggers, limits and known pitfalls: [diagnostic reference](DIAGNOSTICS.md).
The tracker is a sponsor-facing summary; the newest authoritative checkpoint below controls technical work.


## Current checkpoint — December7 UE multi-ship increment complete (16/16)

Sponsor requests reconciliation/closeout and confirms latest early exit. All four
remaining tasks3.8/4.1/4.2/4.3 are complete on retained live/CPU/GPU evidence.
[Acceptance map and timings](runs/2026-12-07-codex-ue-multi-ship-closeout.md):
actual NCL/FCA/31fighters,49/49latest owners inserted, mixed/shared/late models,
two missions with correct shields/text, adaptive viewport and chunked larger assets.
147focused tests and three current launcher preflights pass. No new gameplay,
build or source-code change needed for closeout. Raw reports remain untouched.

Controller exit8/clean_unloaded=false on intentional normal game exit means
process-exit reclamation, not failed cleanup; proxy/files/settings restored,
controller exited. Preserve that distinction rather than rewriting native success.
Latest first committed Present0.431s after first recorded Present (not all-owner
readiness), source-to-Present median14.035ms/p9515.249ms; one isolated requested
miss, no invalid/partial output. Output slots2/pending request1 remain bounded.

December8 sponsor requests commit/push of this validated increment to
codex/ue-native-insertion, preserving the unmerged branch. This checkpoint travels
with that backup commit; prior GitHub backup was d8b0fe2. Public Remix alpha is
untouched. Next action after verified push is selecting the next UE increment. Lights/damage/breaks/cloak/background
coverage and stable SDK/UE release remain separate; do not claim the wrapper done.

## Previous checkpoint — December7 fleet confirms FCA and31fighters loaded

Run20261208-043945-946155-in-game:49/49bindings admitted; every owner has native
insertion/suppression receipts. FCA3831insertions; all31FFT/HFT/IFT/KFT/ZFT fighter
owners inserted. Both aggregate session limits0;147.12MiB images exceeds old128MiB
cap without any asset preparation/UE rejection.3947committed frames,1requested
miss,0invalid/partial. Original files/settings unchanged and proxy restored.
Controller exit8: target exited before explicit module removal (not loading fault);
no controller left running. [Evidence](runs/2026-12-07-codex-fca-scene-budget.md).
Loading is verified from receipts; no independent full-scene visual claim. No new
source edits/commit; wider OpenSpec gameplay gates stay open.

## Previous checkpoint — December7 demand-grown retained caches

Sponsor rejected merely increasing fixed cache ceilings. Retained image/source
limits default to zero (no aggregate cap), coherently in TOML/Python/UE; positive
values are optional restrictions. Assets allocate on demand and remain shared.
Per-file/scratch/native/protocol/hardware checks are unchanged.73UE/7budget tests
pass. Shipping rebuild and all four GPU/native modes pass (60commits each; mixed
FCA/NCL442suppressions,0invalid/partial); three launcher preflights pass. See the [FCA record](runs/2026-12-07-codex-fca-scene-budget.md) for package
qualification. Repeat the same fleet launcher for live acceptance. No commit.

## Previous checkpoint — December7 FCA shared-cache default corrected; live recheck next

Run20261208-041112 includes working NCL replacement (1111inserted/suppressed).
FCA owner14/revision24 and10later fighter bindings lacked shared image-cache space:
the scene hit134152400of134217728bytes. FCA pylin.bmp is only1MiB. All45saved packets
now admit original images:19assetsets,264images,166852816imagebytes and31377360
estimated geometry bytes, zero unavailable bindings.

TOML/Python/UE defaults now512MiB retained images/1GiB estimated source, on demand;
individual-image128MiB and other budgets unchanged. Session exhaustion reports
used/incoming/limit separately, and diagnostic checkouts notify once per binding.
71UE/24asset/9scene checks and rebuilt Shipping mixed FCA/NCL60-frame native/GPU
replacement pass; all preflights valid. [Evidence](runs/2026-12-07-codex-fca-scene-budget.md).
Next repeat the same fleet for corrected live appearance. No game assets/appearance/
timing changes. Work remains uncommitted above GitHubd8b0fe2 on codex/ue-native-insertion.

## Previous checkpoint — December 7 budgeted/chunked assets implemented; NCL checkout next

Sponsor approved capacity correction for future model/texture mods. Startup-frozen
asset-preparation.toml replaces inherited UE count/image-axis assumptions with byte
budgets;16MiB combined asset default, larger values configurable. AST1 capability
uses reserved base160 and extended descriptors on existing four2MiB slots. Partial
ACKs release copied chunks only; final ACK follows whole consumption. Native buffers
are preallocated; callback paths do not grow them. Python/UE/catalogue/native gate
accept the coherent larger bounds. Original images and appearance remain unchanged.
Independent review's diagnostic-only premature-anchor issue is corrected.

Real x86 source worker -> Python larger-than-slot transfer passes alongside another
owner; x86/x64 NCL-count and budget-bound capture tests pass. Packaged Shipping
player/fleet modes and24,000-triangle2.92MiB chunked cohort replacement pass60frames
with zero post-first misses/invalid/partial. Original-size4097x1 texture passes GPU
colour/depth comparisons. [Detailed implementation/evidence/limits](runs/2026-12-07-codex-budgeted-source-assets.md).
Current alpha is untouched; no new game copy/archive; all changes uncommitted.

Next: run tools/ue_wrapper/start_cohort_replacement_session.cmd with the same NCL
and other ships, camera/menu changes, shields/text and late fighters. Confirm its
visible replacement and review retained owner counters. Actual NCL appearance is
not claimed from larger synthetic fixtures. Task3.8/gameplay acceptance remain open.
Source16-bit position indices/current256-group coverage and legacy break variants
remain explicit limits; budgets do not promise unlimited RAM or8K gameplay.

## Previous checkpoint — December 7 NCL exceeds inherited geometry capacity

Run `20261207-223637-948521-in-game` now provides native per-owner counters.
All29 published owners replaced; FBCH owner6/revision8 inserted/suppressed6,445
times with no unavailable results. Sponsor identifies the native-only ship as
Federation NCL. Shiplist maps it to fcl/fcl.mod; that file has13,988 triangles and
41,964 corners, exceeding capture8,192/32,768. No FCL asset reaches UE. Native
capture returns Count and latches owner failed until identity/LOD changes.
This limit predates the FBCH fix (present at c9e85ca). Decoder, native suppression
and UE definition import independently repeat those limits. The actual mesh packet
is1,763,000 bytes before refs, below2MiB, but native preallocated-array memory must
be accounted for when coordinating a capacity fix. No capacity/runtime changes
made this review. [Exact evidence and required boundaries](runs/2026-12-07-codex-ue-fbch-live-review.md#next-live-run--ncl-exceeds-inherited-geometry-limits).
Next correct those limits coherently and qualify NCL plus existing fleet paths;
do not ask for another discovery run to re-establish this blocker. Uncommitted
shutdown diagnostics from the previous increment remain; GitHub d8b0fe2 unmerged.

## Previous live review — December 7 FBCH admitted; reported missing model unresolved

Run `20261207-220907-198229-in-game` includes FBCH owner10/revision17.
All 50 definitions were admitted by UE with zero asset rejections/unavailable
assets; the earlier secondary-field preparation failure is absent. Fleet native
insertion continues (4,234 committed frames; one readiness miss). Sponsor reports
a model did not load, identity not yet confirmed. Aggregate admission/frame counts
do not establish that owner's pixels or suppression. Per-owner counters exist in
native shared memory but are not retained by the current live report. Next join
the reported owner through eligibility/subset/native insertion rather than assume
another texture failure. [Evidence and limits](runs/2026-12-07-codex-ue-fbch-live-review.md).
Sponsor clarifies one ship stayed native while other replacements worked.
Development checkout now saves existing per-owner insertion/suppression/unavailable
counters once after stop, joined to model names under
`source_inspection.native_owner_counters`. No per-frame logging, renderer/wire or
appearance change. Seven focused tests (actual shared mapping included), full
60-test UE discovery, replacement preflight and strict OpenSpec validation pass.
Repeat the same larger scenario with the unchanged launcher; counter absence is
inconclusive, not a diagnosis. No new commit; gameplay acceptance pending.

## GitHub backup — December 7

Sponsor authorized committing and pushing the accumulated approved work to
`codex/ue-native-insertion`, without merging. Workflow instructions are committed
separately from the UE integration checkpoint. Current tester alpha is unchanged.
Fresh verification: 85 focused Python tests, ten x86/x64 CPU contract executables,
three read-only launcher preflights and strict OpenSpec validation pass. These do
not replace the pending live FBCH/larger-fleet checkout described below.
Local research attachments, machine-memory notes, generated binaries, game assets
and captures are excluded from this backup. No history rewrite or release update.

## Technical checkpoint — December 7 FBCH loads; asset failures isolated; live checkout ready

The saved FBCH is valid for current base rendering. Its four failing groups have
flags 0x03 (secondary flag 0x20 clear). Native collection already skips those words;
Python wrongly treated inactive values as required textures. Reader now respects
the flag, tries valid primary images and retains per-binding secondary_evidence.
Saved FBCH prepares and renders through actual packaged GPU/native cohort output.
[Implementation, exact root cause and fixtures](runs/2026-12-07-codex-ue-asset-isolation.md).

Genuine required-resource failures are now per asset: validated consumed transfer
ACKs without publishing that owner, other ships and subsequent slots continue.
Stale identity/session/checksum and other fatal errors are preserved. Failed image
futures no longer pin decode tracebacks or prevent later retry. Native IDs do not
split portable shared content; per-revision evidence stays separate. Memory budgets,
source arrays/UVs, appearance, worker count, ExtraFrame and wires unchanged.

56 UE / 10 native / 16 startup / 3 runtime checks pass. Actual mapped-slot bad/good/
reuse proof passes. All 18 saved failing-run assets admit, including FBCH, within
existing budgets. Final packaged player/cohort additive/replacement and six-good-
plus-one-unavailable GPU/native fixtures each 60 commits, zero post-first misses/
invalid/partial. Current mode receipts and all launcher preflights pass. No owned
helpers remain. No SFC started by agent; live appearance/timing still needs sponsor.

Repeat the larger failing scenario including FBCH, camera/menu/UI, shields/text and
late fighters. Same 90-second cue and existing command:

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_replacement_session.cmd"
```

Approved follow-up 3.7 complete; 12/15 includes that added task. Gameplay 4.1–4.3
remain open. Dirty work preserved above c9e85ca on codex/ue-native-insertion;
no stage/commit/push/merge. Public Remix alpha unchanged.

## Historical checkpoint - December6 FBCH association failure aborts fleet preparation

Run20261207-045126-291816-in-game is PARTIAL. Parent error "Unresolved fresh image
association" from saved asset16/owner12/assets/models/fbch/fbch.mod. Four groups
reference secondary ID7582116 not present in captured resources; primary IDs resolve.
Exact check exists in HEAD and saved packet reproduces with no texture-file I/O
(metadata-only _image substitution). Not a sized-read regression or UE crash:
parent catches preparation exception and shuts UE down normally. [Exact evidence,
reproduction and limitations](runs/2026-12-06-codex-ue-carrier-preparation.md).

14completed definitions/11assets; completed prep max356.789ms versus previous2.697s,
but workload differs and failed job is absent from completed totals. No full-fleet
visible-time qualification; FCV definition not admitted. Native765commits/2008mesh
suppressions,0invalid/partial/dropped. Normal game/UE exit, proxy restored and all
checked hashes/settings unchanged; no helpers remain. Original result retained.

Next: qualified asset-specific failure isolation so unsupported FBCH stays native
without aborting other ready ships, plus offline investigation of its missing
secondary relationship. Preserve exact capture/ACK/source/session/revision/lease
rules; do not swallow arbitrary fatal errors or guess materials. Saved asset16
suffices for regression; no new gameplay discovery needed. Current image-read fix
retained; no code change in this review.11/14, gameplay acceptance remains open.
No stage/commit/push/merge; newer work unstaged/uncommitted on codex/ue-native-insertion
above c9e85ca. Public Remix alpha unchanged.

## Historical checkpoint - December6 carrier preparation improved; live timing check needed

Saved carrier/fleet replay identifies oversized image reads as the dominant avoidable
cost. Each image requested128MiB+1 although all59carrier originals total8.44MB. Reads
consume~1.29sCPU; sized bounded reads~4.6ms in actual preparation. SourceReader now
uses opened-file fstat size+1 with existing budgets and change rejection. No source/
native wire, worker count, appearance, engine or scheduling change. [Exact stages,
worker comparison and evidence](runs/2026-12-06-codex-ue-carrier-preparation.md).

Measured actual reader+publisher: single carrier1.663s->0.340s; first12mixed transfers
2.278s->0.648s, byte-identical definitions/images. All70saved transfers:1.059s,
18assets/167images, threeFCVcarriers ready by0.898s. All92published image payloads
match live originals. Fixture t0 makes all inputs ready; OS cache not reset, no
concurrent SFC/UE; not an end-to-end visible-loading guarantee.

Worker question:1/2/4workers give firstcarrier0.689/0.772/0.888s but whole70finish
1.275/1.175/1.059s. Keep4: matches fournativeinput slots; moreexecutor workers alone
cannot consume more transfers. Python contention/cache waits prevent applying the
isolated0.340s to every ship in a busy fleet. Preconverted UE mod remains longer-term.

Four file regressions RED/GREEN;44UE/10native/16startup tests pass. Actual packaged
GPU/native player additive/replacement and6owner cohort additive/replacement each
60commits,0post-first misses/invalid/partial. Current receipts refreshed from real
runs, component offline qualification and all3read-only launcher preflights PASS.
No owned helper remains. Sponsor needed to repeat larger battle and judge own-carrier
swap (~4s previously) plus stability/newcomers/menu/UI/nativeforeground. Same command:

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_replacement_session.cmd"
```

Approved task3.6completed;11/14 includes that added follow-up. Broader4.1..4.3 remain
open; prior two-mission visual pass retained. No SFC launched by agent, no stage/
commit/push/merge; all newer work unstaged/uncommitted above c9e85ca on
codex/ue-native-insertion. Public Remix alpha/settings unchanged.

## Historical checkpoint - December6 large mixed fleet continuous; carrier prep delay identified

Run20261207-042635-946003-in-game:70bindings/18sharedassetsets admitted,0rejects;
11,505consecutive native frame commits28..11532,0requested misses/invalid/partial,
360,042suppressed mesh submissions. Active59.94FPS; source-to-Present median13.40ms/
p9514.96ms. Normal game/UE exit, proxy restored, accepted/copied hashes and launcher
settings unchanged. No owned helpers remain. [Full evidence](runs/2026-12-06-codex-ue-cohort-replacement-launcher.md).

Sponsor sees own ships swap at~4s. First any-ship insertion0.384s is a different
metric: small LDD definitions came first; FCV carriers publish3.17..3.21s after
first definition. Carrier owner7 geometry/resources already captured at frame19,
but prepared definition snapshots frame202; file timestamp gap~2.82s. Significant
pre-UE preparation interval is established. Queue wait vs decoding/image I/O vs
publication is not isolated by aggregate stage sums/maxima. Parent maxprep2.697s,
UE worker max419.5ms, owning-thread admission max18.47ms; no unproven summed critical
path or GPU-stall claim. No code/performance fix yet.

Next consume pending sponsor visual feedback for larger fleet/late arrivals; then
profile this saved carrier asset through existing preparation boundaries to split
queue/geometry/images/publication. No new gameplay discovery needed by default.
Startup/per-owner readiness remains distinct from stable current-source frame timing.
Checklist10/13;4.1..4.3 acceptance remains open. Existing larger replacement launcher
unchanged, prior3.06GBduplicate cleanup retained allcurrent/live inputs. No stage/
commit/push/merge; all newer work unstaged/uncommitted on codex/ue-native-insertion
above c9e85ca; public alpha unchanged.

## Historical checkpoint - December6 two-mission UE replacement passed; evidence cleaned

Run20261207-041707-249413-in-game: sponsor confirms two missions, correct ships,
shields and pause text. Real suppression6,898mesh submissions;3,768inserted frames.
First mission2,640consecutive commits; second1,128consecutive after one readiness
miss.404native-only records between them are confirmed mission transition/prep,
not ordinary-camera flicker. No invalid/partial/dropped/terminal errors or rejected
UE receipt.5bindings share3assets (KFF/F-CA/KDD), with0asset rejects.
[Exact live phases and cleanup](runs/2026-12-06-codex-ue-cohort-replacement-launcher.md).

First insertion0.788s from first recorded Present. Active segments each~60FPS;
source-to-Present median15.37ms/p9516.33ms. No speedup causality or scanout claim.
Normal game/UE exit, proxy restored; all accepted/copied critical hashes and
launcher settings unchanged. Controller8 means process exit before controlled
hook removal; no in-process unload claim. No owned helper remains.

Requested cleanup removed3,057,709,056logical bytes of8,446SHA256-identical prepared
BGRA copies in143superseded standalone experiment folders. Current/unique inputs,
all reports and live captures retained; deleted-to-retained inventory in artifacts/
ue-foundation/prepared-image-cleanup-20261206.json. Next-run reservation now has
3.043GB headroom within existing20GB allowance. All3read-only launcher preflights pass.

Next: larger six-ship mixed/shared replacement battle, with late shuttle/fighter,
cameras/menu/UI and native foreground effects. Do not repeat the two-mission test
unless a new issue warrants it. Existing command below, same90second cue/ExtraFrame.
Task4.2 still needs broader fleet/late coverage; checklist10/13 remains open.
No renderer edits, stage/commit/push/merge; all newer work unstaged/uncommitted on
codex/ue-native-insertion above c9e85ca. Public alpha unchanged.

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_replacement_session.cmd"
```

## Historical checkpoint - December6 multi-ship replacement launcher ready

Sponsor confirms aligned/visible ships through menu/UI changes; focused viewport
checkout accepted. Authorized dedicated cohort replacement launcher is implemented
using existing zero-offset cohort service/native commits. Only exact rendered and
committed members suppress native meshes; unready/unsupported members stay native.
Existing player replacement/offset launchers and appearance unchanged. No UE/native
renderer rebuild or new wire/timing policy. [Implementation and evidence](runs/2026-12-06-codex-ue-cohort-replacement-launcher.md).

New6launcher tests GREEN;40UE/16startup-recovery/3runtime/10native-gate checks pass.
Actual Shipping GPU/native fixture:6owners/twoassets,60commits/835suppressed mesh
submissions,0post-first misses/invalid/partial. Separate cohort replacement receipt
binds current package/source/binary hashes. Exact qualified recovery mode registered;
existing offline component receipt refreshed. All new/preserved launcher preflights
pass. No owned game/UE/receiver helper remains. No live replacement acceptance yet.

Sponsor test now required: familiar two-ship skirmish first, then six mixed/shared
ships. Look for one aligned ship per position; camera/menu/UI, shields/pause text,
and a late shuttle/fighter. Exit normally at90-second cue or earlier. Same285-second
ceiling, ExtraFrame and bounded evidence. Broader mission/newcomer coverage remains.

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_replacement_session.cmd"
```

OpenSpec task4.2 implemented launcher portion only;10/13 unchanged,4.1..4.3 open.
All newer work unstaged/uncommitted on codex/ue-native-insertion above c9e85ca.
No stage/commit/push/merge. Public Remix alpha unchanged.

## Historical checkpoint - December6 live adaptive viewport run reviewed

Run20261207-040339-514324-in-game: sponsor exercised fleet-menu open/close and
UI hide/show with camera movement. No target-generation rejection or runtime error.
1,819 consecutive inserted frames208..2026, requested misses0/invalid0/partial0.
Two instances reuse one geometry/material set. Live adaptation stays operational;
sponsor confirms alignment and visibility throughout. Exact action tuples not saved.
[Detailed live review](runs/2026-12-06-codex-ue-dynamic-viewport.md).

First insertion3.318s after first recorded Present; active58.41FPS, source-to-Present
median15.36ms/p9522.16ms. No startup speedup claim; differing workload/conditions from
prior0.495s case. Final10.031s shutdown spacing excluded. Parent/UE worker and owning-
thread admission timings remain separate in the run record. No renderer changes.

Normal game/UE exit, proxy restored; accepted/copied critical hashes and launcher
settings unchanged. Controller8 indicates process exit before controlled removal,
not in-process unload. No owned helper remains. Focused viewport checkout accepted.
Next review remaining shared/newcomer and prepare cohort replacement acceptance rather
than repeat discovery. Checklist10/13;4.1..4.3 remain open. All newer work unstaged/
uncommitted on codex/ue-native-insertion above c9e85ca; no commit/push/merge.

## Historical checkpoint - December 6 adaptive tactical viewport; live checkout ready

Sponsor confirms fleet-menu viewport shrink and UI-hide expansion. Reproduced the
saved generation rejection and separated UE capture-layout epoch from native target
lifetime. Private endpoints now version3; source/native wires unchanged. Raw exports
recreate for changed viewport; independently verified unchanged native pools retain
GPU leases. Real native resize still drains/recreates. Immutable allocation snapshots
and coalesced pending layouts avoid asynchronous recreation races.

Shipping/Development UI fixtures each60commits across five phases,0invalid/partial,
0post-first misses, native generation1/no recreation. Combined UI+real resize60commits,
1isolated miss, generation2/one recreation. Player/mixed6/replacement regressions each
60commits/0post-first misses;6051GPU lease checks, x86/x64 CPU suites and34+10Python
checks pass. Read-only cohort preflight, strict OpenSpec and git diff checks pass.
No SFC gameplay claimed. [Implementation and exact evidence](runs/2026-12-06-codex-ue-dynamic-viewport.md).

Next: sponsor launches the existing command below, waits for UE copies inside SFC,
opens/closes fleet menu and hides/shows UI repeatedly with camera motion. Preserve
same offset, settings, ExtraFrame and90second tactical window. Live acceptance remains
open; no renderer speedup claimed. Checklist10/13 includes approved viewport follow-up;
gameplay4.1..4.3 open. Work remains unstaged/uncommitted above c9e85ca on
codex/ue-native-insertion. Public Remix alpha unchanged. No owned helpers remain.

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_additive_session.cmd"
```

## Historical checkpoint - December6 live target-generation rejection; copy recovered

Run20261207-015524-579683-in-game failed with saved UE rejection "Output target
generation did not advance".34definitions/10resources admitted with0asset rejects.
3893consecutive inserted frames29..3921; sole timeout28 is pre-first insertion,
followed by69disconnected records after UE exits. No invalid/partial/terminal
native recovery. First insertion0.495s after first recorded Present. UE worker
max435ms off-thread, game-thread admission max16.416ms. Do not equate UE exit0
with success or summary longest_fallback69 with69loading timeouts.
[Evidence, code branch and limits](runs/2026-12-06-codex-ue-background-preparation.md).

Main failure remains unfixed. Producer SameTarget includes viewport/extent/device/
epoch; Reconfigure demands advancing native target/resource epoch. BeforeCapture
uses native generation for both but camera supplies viewport. Viewport-only change
without native recreation can trigger it; exact live changed field is not saved.
Successful resource epochs3/4 show some reconfiguration worked. Await sponsor
menu/HUD/camera/window action context; reproduce viewport-only versus physical
resize using existing standalone fixture, record exact old/new tuple before
changing resource lifecycle. No speculative guard removal or repeat discovery.

Deferred graphics rollback exposed missing recovery registration for exact known
UE-COHORT-ADDITIVE-001 probe. Fixed only that allowlist entry, preserving qualification/
hash/protected-setting checks. RED/GREEN two registration tests,34UE Python checks
and actual source worker qualification pass. After verified game exit, existing
recovery successfully restored proxy/config; recovery.json added, original result
unchanged. Read-only cohort preflight passes. No normal game exit code available;
no claim of controlled DLL unload. No SFC started by agent, no commit/push/merge;
all newer work remains unstaged/uncommitted on codex/ue-native-insertion above
c9e85ca. Public alpha unchanged. Task3.4implemented;4.1..4.3 still open (9/12).

## Historical checkpoint - December6 background preparation ready for live comparison

Sponsor approved decoupling preparation after73-instance run showed10timeouts,
including six consecutive. Implemented parent raw-transfer preparation in4bounded
background jobs, shared-image single-flight and1ordered definition writer off the
poller. Parent alone revalidates live source identity, installs bindings/ACKs and
publishes completed definitions into catalogue. Source camera/poses remain on
existing shared memory. Python threads overlap I/O, not a GIL-free CPU promise.

UE uses public Async ThreadPool/TFuture for LoadSFCScene,4distinct-content jobs,
persisted descriptors, all-ready collection and same-content reuse. Completion
rechecks source/session/owner/revision/content/model before unchanged game-thread
Admit and draw/PSO/GPU readiness. Workers own values, never UObjects/IPC. Retirement
and teardown cancel/drain jobs; no frame wait added. Original asset/appearance/
ExtraFrame/offset/output budgets and public Remix alpha unchanged.
[Implementation, memory caveats, exact tests and evidence](runs/2026-12-06-codex-ue-background-preparation.md).

Both packages built.7parent and3actual UE NullRHI worker/file tests pass;32UE
Python and native-gate10 checks, current launch preflights and strict OpenSpec/diff
checks verified at completion. Shipping player,6mixed,late2,player replacement,
five-phase lifecycle and Development6 each60commits, invalid0/partial0. Late2
introduces its second asset after20commits and has0post-first misses. Shipping6
still has2single-frame misses and lifecycle5single-frame misses; do not claim
zero-stall live behavior or controlled performance improvement. Six-member UE
worker max408ms is off game thread; maximum game-thread admission15.5ms remains.
Parent prep max3.99s in that fixture; not a subsecond whole-fleet claim.

NEXT SPONSOR CHECK (usual elevated terminal):

~~~cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_additive_session.cmd"
~~~

Repeat the same larger shared-model battle and launch a late shuttle/fighter.
Check existing copies during new arrivals; exit normally. Same bounded diagnostic
settings as prior run for comparison. New summary separates parent preparation,
definition writing, UE loading and game-thread admission.4.1/4.2/4.3 still open;
approved preparation follow-up3.4 adds one task (9/12 after qualification).
No SFC started by agent.30byte-identical historical intermediate readbacks were
removed (248.832MB), preserving equivalents/unique/boundary images/results to
restore20GB next-run reservation. All work unstaged/uncommitted above c9e85ca
on codex/ue-native-insertion; no commit/push/merge authorized.

## Historical checkpoint - December6 shared-model and late-arrival timing reviewed

Run20261207-002942-624353-in-game (December6 local evening) completed normally.
73admitted definitions reuse15geometry/material sets; this is a total lifetime
count, not proof of73simultaneous ships. Shared LDD/FCV/KCA and fighter owners
plus late FFT captures at89.275s/90.588s are present. Source5711frames. First
insertion0.800s after first recorded native Present, not launcher-click latency.
5943committed frame records/5953requested attempts;10timeouts, invalid0, partial0,
no terminal recovery. These are additive commits; originals stay visible.

Active cadence51.95FPS, median interval19.067ms; source-to-Present median15.571ms,
p9518.429ms. Gate median11.024ms, pool-ready5.106ms, continuation3.885ms;
measurements overlap, not additive. Six-frame timeout burst about283ms at3.16s,
one at3.50s, three isolated17.63..18.18s coincide with new captures. Correlation
only; no specific asset/UE bottleneck established. Later arrivals cause no logged
gap. Final10.012s Present spacing is shutdown, excluded from active cadence;
reference60Hz drift is not queued-image latency. [Full timing table and scope](runs/2026-12-06-codex-ue-live-gate-admission.md).

Game exit0/UE exit0, proxy restored and protected files/settings unchanged.
Controller8 means game exit before controlled unload; no leak indicated by saved
result, no controlled-unload pass claimed. Await sponsor appearance/continuity
feedback for this larger shared/newcomer run before completing4.1 or moving to
zero-offset cohort replacement4.2; clean timing4.3 remains.8/11 unchanged.
No renderer change, repeat gameplay/build or staging/commit/push/merge this review.
Public alpha and player-only baseline unchanged.

## Historical checkpoint - December6 live two-ship insertion confirmed

Sponsor run20261206-195038-908891-in-game confirms UE ships visible inside SFC
with camera scrolling/rotation looking good. Early exit while multitasking is
expected; this55.079s workflow is a focused regression check, not endurance.
1722 consecutive committed frames198..1919 across two owner epochs; no gap between
first and last commit, requested misses0, invalid0, partial0, no terminal recovery.
Startup peer refusals end197;178 native-only records precede first commit and
one native-only record follows the last at exit. Producer-slot fix is live-proven
for this case. [Detailed record](runs/2026-12-06-codex-ue-live-gate-admission.md).

Median diagnostic gate wait4.571ms, source-to-Present15.411ms; max slot occupancy2.
No clean performance claim: probes enabled,10.033s final shutdown Present gap is
retained, not attributed to camera movement. Game exit0 and UE exit0; controller8
means game exited before controlled unload, not an in-process unload pass. Proxy
restored, originals/protected launcher settings unchanged, no owned process left.

Task4.1 remains partially validated: two mixed assets and camera observation pass;
shared-model and late-newcomer additive coverage remain. Same launcher is now
prepared with scenario instructions/manifest focus; two launcher tests and current
read-only preflight pass. Use two same-model ships (two friendly F-CA are suitable)
plus an opponent, wait until UE copies appear in SFC, then launch one shuttle or
fighter. Move/turn and switch between the identical ships; watch newcomer admission
without existing copies disappearing. Tactical window90s, workflow ceiling285s,
normal early exit allowed. No renderer/timing/offset changes or duplicate launcher.

~~~cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_additive_session.cmd"
~~~

After additive coverage, prepare zero-offset cohort replacement (4.2), then clean
timing/continuity comparison (4.3).8/11 remains checklist count. Removed only six
byte-identical historical intermediate raw readbacks (49.77MB), retaining boundary
frames/unique images/results, to restore next-run storage reservation; exact hash
inventory retained. No live evidence removed, no allowance change. No staging,
commit/push/merge; public alpha unchanged.

## Historical checkpoint - December6 live producer owner-slot fix ready

Latest sponsor run still had UE preview only. Run20261206-191049-886266-in-game
shows3289 qualified receiver dispatches, all peer-missing with an uninitialized
game pool. Root cause is now reproduced: live functional cohort rows all carried
owner-table slot0; only a later by-value diagnostic copy stamped the correct slot.
The receiver correctly rejected nonzero-slot members before binding its output.
Previously working player-only slot0 and synthetic prefilled-slot tests masked it.

Fixed intact, initial/fallback and debris publication to stamp the actual owner
slot before direct anchor/cohort sealing. Existing lookup moved earlier; no new
per-frame lookup, relaxed guard, ABI, timing or graphics change. Actual producer
regression RED before/GREEN after on x86/x64 covers nonzero anchors, compaction,
retirement and recycled slots. Fragment checks cover the same association.
[Evidence and validation](runs/2026-12-06-codex-ue-live-gate-admission.md).

Native component/adapter rebuilt; core1220 and cohort193 checks per architecture,
actual hook129, debris transport7+replay4, Python10+25 pass. Clean packaged
player/additive, six mixed cohort and replacement each60commits, zero invalid,
partial or post-first misses. Actual capture-worker receipt and both launcher
preflights current. OpenSpec/diff checks pass. Removed only23.17MB of regenerable
compiler intermediates to restore the20GB evidence reservation; inventory retained.
No game launched by agent; no owned processes remain. All work remains unstaged
and uncommitted on codex/ue-native-insertion above c9e85ca; public alpha unchanged.

NEXT USER RUN (usual elevated terminal):

~~~cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_additive_session.cmd"
~~~

Same two-ship mixed skirmish: copies should now appear beside originals in SFC.
Rotate/swap camera, then exit normally. This development checkout retains bounded
admission diagnostics to confirm actual live commits; it is not a timing benchmark.
Task4.1 is not yet accepted;8/11 remains standalone progress. After successful
live insertion, turn probes off for clean timing/next replacement checkout.

## Historical checkpoint - December6 live gate diagnostic awaited sponsor

First cohort gameplay showed two ships in UE, none in SFC. Old requests0 counts
only actual wait admission, not all exported Acquire dispatches. The361source
submission rejections stop at181 while source continues to885; receiver early
prefilters can explain silent later refusal. Exact failed condition remains
unknown. Task4.1 NOT accepted;8/11 is standalone progress only.
[Current diagnostic record](runs/2026-12-06-codex-ue-live-gate-admission.md).

- Added opt-in native hook/dispatch/receiver counters and qualification/refusal
  masks in existing56reserved header bytes; no ABI/version/size or admission
  decision change. Nonblocking memory only in callbacks, default off in normal
  play. Best-effort counters are not completion/suppression proofs.
- Development cohort launcher enables these plus bounded UE readiness history
  (128metadata transitions; about9KiB, no images). Shipping probe survives UE_LOG
  compilation being disabled. Normal app/service arguments unchanged.
- Real receiver test demonstrates calls2, disabled1, peer-missing1, wait requests0.
  x86/x64 native1220checks each, actual M1 component129checks and Python10+25pass;
  actual component/adapter and both UE packages rebuilt. No game launched by agent.
- Existing clean player/cohort standalone receipts refreshed with current native
  hashes; original drawings, exact identity/timing and resource/cleanup policies
  remain. All changes unstaged/uncommitted on codex/ue-native-insertion above
  c9e85ca. Public alpha unchanged. No live behavioral fix claimed.

NEXT USER RUN (same command, usual elevated terminal):

~~~cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_additive_session.cmd"
~~~

Same two ships; once UE shows both, wait briefly then exit SFC normally. Early
exit is fine. Need no stress, shuttle or manual timestamps. Read admission counters
in result.native_gate.header and ue-source/output-readiness.txt, then fix the
specific failed predicate while preserving matching. After the fix, disable these
probes for ordinary timing/gameplay qualification. Do not infer no dispatch
from requests0 or reopen geometry discovery. No commit/push/merge authorized.

## Current checkpoint - December6 UE8/11; cohort additive gameplay ready

codex/ue-native-insertion at C:/Project/SFC-Modernize Engine above pushed c9e85ca.
All work unstaged/uncommitted; no commit/push/merge/public alpha change.
[Evidence](runs/2026-12-06-codex-ue-first-output-readiness.md).

- Fixed proven proxy bootstrap using public SendAllEndOfFrameUpdates before
  readiness; exact source/proxy/PSO/lease validation remains. Cohort skips only
  redundant primary3D view, retains manual captures/Slate and scoped restoration.
  Player viewport default unchanged; diagnostic baseline retained.
- Separate catalog0 stall localized by installed cdb non-invasive local stack:
  game/render threads wait while RHI is inside NVIDIA driver, eighteen PSO workers
  contending before asset admission. Valid descriptors were already published.
  Existing Epic-documented r.pso.PrecompileThreadPoolSizeMax=4 now in config.
  No driver/cache/security change, no custom warmup or compiler. Eight override
  trials +ten final config-only cases pass; not a universal vendor-driver repair.
- Both pinned packages rebuilt. Current native tests: player add/replacement,
  6mixed add/replacement,100shared,128mixed, omitted member, disconnect, actual
  resize, five-stage lifetime/source oracle.60full each, zero invalid/partial.
  128mixed output age14.54ms median,p9524.87,p9935.93,max37.98, zero post-first
  misses.100shared zero post-first misses, one geometry/material asset. Cold
  full-set128/10013.73/15.05s remains separate from frame-age/ready subsets.
- Actual M1StartW permits gate+additive+cohort, still refuses gate-off/conflicting
  replacement.128component checks pass; actual component rebuilt. Paired GPU
  lease fixture6051checks passes; stale old helper pair corrected earlier.
- Passive cancellation/parent death/relaunch, conflicting modes, slow receiver,
  24Python checks, strict OpenSpec and diff checks pass. Current cohort additive
  and player replacement read-only preflights pass. No live game run this session.
- Diagnostic-only reason/admission128record bounds, catalog-failure metadata and
  local stack tooling recorded in DIAGNOSTICS; not normal gameplay overhead.

NEXT USER CHECKOUT: usual elevated terminal:

~~~cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_additive_session.cmd"
~~~

Mixed/shared ships; move/turn/swap cameras, late shuttle/fighter if possible,
normal exit at90s tactical cue. Existing285s ceiling/recovery/budgets, no image
recording prerequisite. All originals visible; UE copies offset in world-X.
Review run result before task4.1 acceptance. Then prepare zero-offset cohort
replacement4.2 and final live comparisons4.3. Keep player/public alpha available.
No commit, merge or all-game/UE-effect coverage claimed. Stop at user-needed
checkpoint; ordinary fuel5h5% rule remains, no credit exception.

## Current checkpoint - December4 UE6/11; preview cost isolated

Same codex/ue-native-insertion above pushed c9e85ca; all work unstaged and
uncommitted. No commit/push/merge or public alpha change. Stop at sponsor's
five-hour5%; no extra-credit exception. [Evidence](runs/2026-12-04-codex-ue-cohort-resize.md).

- Actual native receiver recreation1280x720->1600x900 now passes both packages,
  exact session/forward target generations and GPU lease retirement preserved.
  Generic device rejection/physical GPU-loss policy remain. No native ABI change.
- Task2.3 now closed: five exact two-owner phases, six bindings/two geometry+
  material assets, same-owner revision/content change, recycled slots/retirement,
  unchanged output generation. Source oracle changed-content98.99%colour,
  owner/depth100%; stale images fail. Prior registry world/late-completion evidence
  remains separate; live cohort mission transitions stay4.2. OpenSpec6/11.
- GameOutput now checks sole-producer export capacity before costly capture;
  Submit still reserves/validates. Real wasted work removed, but not the128fix.
- Current6mixed/100shared cases pass.128mixed baseline outputs contain all128
  members but arrive~105ms after source; thread-lag controls reduce~60ms, still
  fail. Those overrides are standalone-only, not new defaults/native timing.
- Public viewport API diagnostic SFCNoMainView skips hidden main world rendering
  behind Slate, preserving manual captures.128additive then passes60full frames/
  zero post-first misses, median13.6ms,p9524.6. Initial full-set readiness17.5s
  includes synthetic128transfer/admission; subsets arrive earlier.
- DO NOT PROMOTE NoMainView: two zero-offset lifecycle replacement runs stall
  after two admissions/no first output. Earlier intermittent catalog0starts also
  remain. Readiness bootstrap/PSO/proxy/output init needs diagnosis; no Defender
  attribution. Diagnostic CPU trace with delayed publication hit64MiB ceiling,
  not acceptance. Default input desktop/screensaver off observed read-only.
- No live cohort launcher yet.3.2/3.3/4.1-4.3 remain open. Earlier successful
  player additive/replacement/lifetimes,24Python tests, x86/x64 cohort contracts
  pass. Default-off preview code does not alter normal launch settings.

NEXT: preserve default-off preview probe, instrument the exact first-output
readiness return while retaining source, PSO and generation checks. Compare
stationary replacement with/without hidden viewport and use independent pixel
oracle before promoting. Use existing Epic tools; GPU trace25MB and physical
GPU0-Graphics0 steady slice retained. Aggregate legacy+modern GPU tracks overlap,
so do not sum as physical workload. Prepared qualifier flags and all failures
are described in December4 record.

Stopped at requested five-hour5% boundary. Both final Shipping/Development
builds succeed; normal player read-only preflight,24Python regressions, x86/x64
cohort contracts, OpenSpec strict validation and diff check pass. Final attempted
GPU lease executable lacked its required x86-consumer argument; it did NOT run
that qualification (earlier evidence retained). No owned UE/receiver/fixture/
Insights processes found. Obsidian tracker and two-paragraph restart note updated
and read back. No commit/push/merge. No helper
running; one temporary6.1Sol/high read-only reviewer completed, found/corrected
a fixture phase-count bug; no edits/tests/resources by helper.

## Current checkpoint - December3 cohort pixel provenance qualified

Paused at sponsor-requested five-hour 5% after normal fixture cleanup.
codex/ue-native-insertion above pushed c9e85ca; all work unstaged/uncommitted.
UE multi-ship is now5/11: task3.1closed with independent current-source pixels.
[Latest run/assignment record](runs/2026-12-03-codex-ue-cohort-lifecycle-provenance.md).

Mixed FCA/KFF Shipping native fixture:60commits/120suppressions,0misses after
first,0invalid/partial, normal exit. Independent CPU source rasterizer compares
two widely changed exact native source frames against completed native-pool
colour/depth/owner images:99.53/99.38%colour,100%owner/depth interiors. Deliberately
using the older image under newer source yields7.76%colour,42.92%owner and
0.91%depth agreement and correctly fails. Existing native near/far/text pixel
checks pass. New --oracle is standalone fixture-only, two triplets/about22.3MB,
not normal service recording or a CPU game-return path.

One interface helper6.1Sol/Medium audited lifecycle read-only while lead built
the oracle. About4minutes; usage unavailable/no inline control, so no quantified
efficiency claim. No helper edits/resources/children. Two findings:
- Actual native receiver recreation advances device AND target generation;
  UE producer currently rejects changed device. Prior fixture changed only
  target, so resumed output on actual resize is unqualified, not proven safe
  suppression failure. FIRST NEXT ACTION: add actual-notice resize regression
  before adjusting generation/retirement semantics and rebuilding paired UE.
- Latest mutable observation may advance revision/model/source while the old
  frame is frozen. Keep that original transaction valid, confined to its exact
  ticket. Newx86/x64 tests verify changed revision/model/source/frame cannot
  consume the old proof; retirement/recycled epochs still reject. No extra
  latest-revision hot-path rejection added.

Then qualify anchor retirement/rejoin, same-owner revisions/content changes,
occupied/stale completion and resource allocation stability. Task2.3/3.2/3.3
stay open. No live cohort checkout yet; additive sponsor gameplay follows those
gates, then replacement.24Python tests and player preflight pass; no fixture/
receiver processes remain. UE/application sources and build hashes unchanged;
only development fixtures/tests/docs changed this resume. No commit/push/merge.

## Previous checkpoint - November27 agent structure established

Sponsor-approved setup is complete: one lead with temporary interface, UE and
independent-verification roles. [Procedure](AGENT_WORKFLOW.md) includes dispatch/
result templates, exclusive writers, shared-resource reservations, frozen
build inputs, final independent review and stop/drain rules. AGENTS and
OpenSpec navigation make it discoverable in future sessions.
[Setup/review record](runs/2026-11-27-codex-agent-workflow-setup.md).

Actual bounded fresh-context review WF-REVIEW-01 found no substantive/blocking
issues; minor spacing corrected. No helper processes/resources remain.
These are project dispatch briefs, not a background service or OS lock system.
OpenSpec stays authoritative; this replaces blanket inline-only preference
only for independent bounded work. No renderer/runtime change or rebuild.

November28 efficiency policy supersedes high-by-role defaults: lead Sol
Medium; helpers explicitly6.1Sol Medium, normally at most one for a complete
independent outcome. High only for concrete difficult/risky work or substantive
final review; xhigh needs separate sponsor approval. No Astra/6.2. Record real
elapsed/available usage/rework before claiming efficiency; no new benchmark
team. This instruction edit does not resume renderer work.

Setup-only extra-credit authorization is CLOSED when this task ends.
Other project work retains the five-hour rule (latest ordinary 5% margin).
UE multi-ship remains 4/11; its next action is integrated cohort lifecycle/
provenance/performance qualification per the checkpoint below. Do not resume
rendering under the setup exception. No commit/push/merge authorized.
All existing uncommitted UE and unrelated user changes remain intact.

## Previous checkpoint - November27 mixed/128-owner UE qualification

Paused at the requested five-hour5%point on November27; prior weekly3%
stop was superseded. Work remains uncommitted on codex/ue-native-insertion above
pushed c9e85ca. No commit/push/merge authorized.4/11OpenSpec tasks verified.
[Latest run record](runs/2026-11-27-codex-ue-cohort-qualification.md).

Shipping passes100shared-model and6mixed FCA/KFF owners. Development passes
128mixed owners, with128distinct owner pixel regions and only2geometry/
material builds. All complete60fully populated frames with0misses afterward,
invalid/partial0. Additive only; partial cohorts rendered before all ready.
Late mixed test inserts the ready FCA20times before releasing KFF; both then
pass. Fourteen retained registry lifecycle/CPU pixel stages pass (minimum
99.4938%interior pixel agreement); player preflight and24Python tests pass.

Only development qualifier changed this resume: --secondary-scene and
--late-member. UE package/application sources unchanged; no rebuild/new game
copy. Keep public Remix alpha/player launcher and unrelated user files intact.
No live cohort launcher yet.

Next: integrated cohort revision/retirement/target changes and resource reuse;
independent current-source pixels through final cohort output; slow/occupied/
failure and clean timing/occupancy evidence. Then additive sponsor checkout,
replacement gameplay after acceptance. Existing registry lifecycle and native
triplet checks do not jointly prove all these remaining boundaries.
See run record for exact fixtures and interpretation of large-scene partial
startup; do not claim clean render timing from diagnostic readback samples.

## Previous checkpoint - November24 UE cohort six-owner standalone pass

Sponsor approved ue-multi-ship-insertion.3/11tasks complete; all changes remain
unstaged/uncommitted on codex/ue-native-insertion above pushed c9e85ca.
[Run record and exact restart](runs/2026-11-24-codex-ue-multi-ship-insertion.md).
Paused at requested weekly3%;5h14% observed. No live cohort launcher yet.

Private UE export v2/320bytes adds exact source-row membership and a third
GPU ownership plane. Neutral/native wires and two slots unchanged. Built-in
stencil must be emitted after tonemapping: AfterDOF let subsequent image
processing corrupt numeric IDs, proven by raw histogram; final pass now
produces exact independent owner pixels and0native colour/depth/text mismatches.

Both packages pass two shared-model owner fixtures. Shipping replacement,
omitted-first unready owner and dead receiver pass. Six synthetic shared-FCA
owners pass60fully populated frames with one geometry/material set and four
reused transfer slots. Initial six-owner stall was fixture generation/ack
handling, fixed/verified. Current player additive/replacement/preflight,
24Python tests, four invalid modes and five passive lifetime cases pass.
No standalone UE/fixture/receiver processes left after cleanup.

Next: mixed captured models; newcomer/retirement/target changes;100+ owners;
independent source-to-pixel provenance/performance/budget checks. Opt-in100+
fixture is implemented but not run. Do not mark full2.2/3.1behavior complete
from shared-model metadata alone. Then additive sponsor checkout; replacement
gameplay follows additive acceptance. Preserve public Remix alpha/player
defaults and unrelated user files. No commit/push/merge authorized.

## Previous checkpoint — November 24 three live UE missions passed

FINAL REVIEW / NEXT: one fresh-context read-only review found no actionable
Critical/Important/Minor defects in the uncommitted checkpoint. Both UE build
receipts match source and changed local documentation links resolve.
[Review and planning record](runs/2026-11-24-codex-ue-final-review.md).

The proposed next change is openspec/changes/ue-multi-ship-insertion (4/4 planning
artifacts, strict validation passes, 0 implementation tasks complete). It
reuses existing native cohort insertion with an exact UE rendered-subset
contract, first additive then replacement. Needs sponsor approval/new apply
request before implementation: approved one-player scope excludes this wider
behavior. No runtime changes were made during review/planning. Keep current
player launcher and Remix alpha unchanged; no commit/merge authorized.


Actual checkout C:/Project/SFC-Modernize Engine, codex/ue-native-insertion;
pushed backup c9e85ca. New replacement/reactivation/capture-cutoff work remains
unstaged/uncommitted. Do not merge, archive or publish. Preserve unrelated
attachments/audit/test markers. [Latest record](runs/2026-11-24-codex-ue-session-reactivation.md#three-live-missions-passed--november-24).

Sponsor reports three successful missions in one SFC process with variable
waits; repeats appeared much faster. Run20261124-212521-650876-in-game has
6,315 exact commits/primary suppressions, zero requested misses/invalid/partial,
unmatched suppression or record loss. Epochs/revisions2/2,5/5,6/6 all replace;
zero interior no-request frames within each epoch's committed interval.
First capture -> first commit: 3.233s, then137.725ms and153.885ms. FCA repeat
definitions reference the original content; six bindings use three assets.
This supports retained in-process reuse, not a controlled Remix benchmark or
cross-launch disk cache. Base-textured one-player UE only, not feature parity.

Native source-age median15.333ms/p9916.927ms/max33.213ms. Per-mission medians
stay about15.3–15.4ms without growing age; pool<=2 and gate<=1, one stale discard.
Menu/transition gaps remain separate. Both game/UE exit normally; controller8
is target-exit-first, no surviving helper, proxy/critical files/settings restore.
Actual hook cleanup is process exit, not controlled unload.

Integrated6.1/6.2 pass alongside existing actual process early-exit/relaunch and
deterministic world-recreation qualification. Separate immediate live relaunch
was not reported; do not invent that result. Contracts/status/Obsidian readbacks close 6.3: OpenSpec is 29/30, with only
preferred Texture Share 2.1 unsupported; qualified
fallback2.2 is the delivered GPU path. Do not retry that discovery or call it
a successful preferred-path test.

Next is sponsor review of this one-player insertion checkpoint, then separately
scoped broader UE scene/appearance coverage. No further gameplay is needed to
re-prove this three-mission result. Cold first-use readiness still exceeds the
historical two-second objective; historical cold-catalogue failure is retained.
Review current uncommitted diff before any requested commit/push. Keep the
public Remix alpha, source assets and existing appearance unchanged.

## Earlier checkpoint — November 24 retained UE reactivation ready for checkout

LATEST FOLLOW-UP: real two-mission run 20261124-211422-293328-in-game failed
only the second mission. A separate native capture early-return after90seconds
was still active in the bounded checkout, silently ignoring fresh ships while
cached poses continued. Removed that functional cutoff; native late-capture
regression failed before/passes after, component rebuilt, queue/worker checks
and both native mode receipts/preflight pass. Controller285second and recording
caps are unchanged. Repeat the same two-mission launcher check; actual mission
coverage remains unqualified. See the final follow-up in the linked record.

Actual repo C:/Project/SFC-Modernize Engine, codex/ue-native-insertion. Pushed
backup remains c9e85ca; new replacement/reactivation work is unstaged and
uncommitted, no merge authorized. Preserve unrelated attachment/audit/test
markers. OpenSpec 26/30; integrated 6.1–6.3 remain pending live qualification.
[New record, timing comparison and command](runs/2026-11-24-codex-ue-session-reactivation.md).

Corrected three first-binding assumptions and retirement/frame dependency.
Parent observes source retirement/recycled epochs before selecting an anchor.
Same-owner revisions or positively retired new player epochs can reactivate;
visibility never retires. UE and receiver derive an exact private activation
tag. Raw-export and native GPU leases drain independently; matching target
allocations/imports remain alive. No source wire/timing/appearance/alpha change.

Both packages rebuild. Shipping/Development lifecycle tests commit 60 each
across three bindings/two epochs using one geometry asset. Two isolated native
transition frames, no requested misses. Normal replacement/additive again
commit all 60 without post-start gap. Actual cross-process 6,051-pixel tests,
odd-size UE pixel provenance, disconnect, passive/relaunch, mode rejection,
14-stage registry/world replay, focused regressions and read-only preflight
pass. Test preparation failures are explained in the linked record.

Historical live timing comparison is descriptive, not identical gameplay or
post-change proof. Replacement: 15.360ms median source-to-native-Present,
first commit 3.753s after first native record. No observed growing active age/
queue. Legacy input slots=4 is not UE backlog; terminal ten-second callback
gaps are not active periods. Startup goal/cold historical readiness remain open.

NEXT requires sponsor gameplay: same start_replacement_session.cmd and unique
F-CA; return to menu/start a second short skirmish without quitting if possible,
then exit normally/immediately relaunch once/exit early. Current 90-second cue
and 285-second ceiling remain. Verify real retirement/reactivation, continuity,
exact suppression, timing and restoration. A process exit between missions
does not prove same-process coverage. Do not begin all-owner UE/feature parity.

## Earlier checkpoint — November 24 ONE-PLAYER UE REPLACEMENT verified

Authoritative checkout: C:/Project/SFC-Modernize Engine, codex/ue-native-insertion,
last pushed backup c9e85ca. New replacement work is unstaged/uncommitted; index
is empty. Do not merge. Sponsor requests handoff after successful gameplay and
permits finishing below Fuel Guard 5%. OpenSpec is 26/30: tasks 5.4/5.5 complete.
[Current evidence and restart](runs/2026-11-24-codex-ue-player-replacement.md).

Run 20261124-051041-437719-in-game ends error=null. Sponsor reports success;
preceding additive checkout established native rendering depth. Actual gate:
2,202 commits, 2,202 primary suppressions, zero observed secondary submissions,
zero requested timeouts/invalid/partial results and no unmatched suppression.
Secondary-list behavior is verified by the separate actual recorder test.
No interior no-request gaps after first insertion; 225 startup records and one
terminal record remain native. First commit is 3.753s after first native record,
not process launch; startup still exceeds the earlier sub-two-second objective.
Source-to-Present median 15.360ms/p99 16.874ms/max 27.169ms; not scanout latency.

SFC exits normally, UE exit 0, controller exit 8 means target exited first;
no controller survives. Proxy, critical files and launcher settings restore.
Source receipt: 2,225 snapshots, two assets, 94 original images, selected unique
F-CA owner 2/revision 2, zero world offset. Other ships/effects stay native.
This proves one-player replacement, not full-scene UE, feature parity or alpha.

Implementation reuses capture-first native Acquire/Commit then zero-count
suppression, unchanged exact source/asset/camera/target identity and GPU leases.
Explicit replacement flags must agree with environment; additive/all-owner/replay
conflicts/nonzero offset reject. Existing additive launcher remains available.
Both UE packages/receiver and qualification receipts are current. Actual hook,
phased GPU/camera, receiver-loss, lifecycle, mode rejection and preflight checks
pass. Public Remix alpha/original game assets/appearance remain unchanged.

Next is integrated qualification 6.1, then timing comparison 6.2 and final
continuity 6.3. Review the packaged normal entry and repeated session/world/mission
activation first; player service/receiver currently bind a specific owner/asset
lifetime. If a new mission needs fresh activation, preserve strict epoch matching
and explicitly reset/drain the transaction instead of reusing the old owner.
No new gameplay run is required until this read-only review identifies a question.
Do not begin all-ship UE replacement or lighting/damage/destruction parity.

The 433 no-request additive records were bounded, but exact old causes remain
unknown. One cold phased fixture had no catalogue/output and its original harness
masked an exception; retained as unresolved readiness evidence. Subsequent
normal/fault/final packages and successful live run pass; do not retroactively
call that cold failure resolved. Keep evidence/rollback/current packages.

Preserve unrelated .codex-attachments/, windows-memory-audit.md and the pre-existing
tests/ship_replacement_tests.cpp marker. Current replacement gameplay command is
in the run record; normal Administrator CMD, existing test copy, 90-second cue,
285-second preparation bound. All new work remains uncommitted for next review.

## Earlier checkpoint — November 23 read-only UE live checkout passed

Primary checkout `C:/Project/SFC-Modernize Engine`, branch
`codex/ue-native-insertion`, pushed tip `1834379`. Work remains unstaged and
uncommitted. OpenSpec `ue-native-insertion` is **16/30**; task 3.5 is complete.
No commit, push or merge is authorized by the checkout.

Sponsor confirms aligned textures and centered ships in UTC-named run
`20261124-011346-171859-in-game` (November 23 local). Result: error=null,
3042 source snapshots, two assets/94 images, normal game/UE exits, restored
proxy, protected client/launcher settings unchanged and no remaining controller.
Hook cleanup is process-exit reclamation, not controlled live unload.
No native mesh is suppressed and no UE image is inserted into SFC yet.

The [retained-source contract](contracts/UE_SOURCE.md) and
[scene record](runs/2026-11-23-codex-ue-retained-scene.md) cover sharing,
independent transforms, revisions, retirement and world recreation. Fourteen
pixel-backed stages and representative counts through 128 shared instances pass.
Shipping/128 median CPU scene updates are 0.334 ms and observed GPU completion
median/p99/max is 4.324/6.895/44.479 ms, excluding SFC/native return/presentation.
Startup tails and sponsor-observed 3–4 second appearance delay remain separate.

Live corrections are recorded for [worker status](runs/2026-11-23-codex-ue-worker-status.md),
[opaque aspect-fit inspection](runs/2026-11-23-codex-ue-inspection-display.md)
and [once-only texture origin plus final checkout](runs/2026-11-23-codex-ue-texture-origin.md).
The common status word is not PID; actual scene PID/session checks remain strict.
Slate presentation leaves export semantics unchanged. UE reverses upload rows
once, preserving source UVs/images; x86/x64 tests and both package pixel checks
pass at 99.71%. No conversion rediscovery or second flip is needed.

**Next: task 4.1**, completed UE colour/depth/owner output through the existing
x64 receiver into the native D3D11 game pool/readiness path. Reuse identities,
GPU completion, leases and standard deadlines. Suppression remains disabled for
the additive proof. Qualify that boundary before requesting another gameplay
run. Source-viewer acceptance does not establish native insertion or UE feature
parity. The existing read-only launcher remains available for troubleshooting.

Both packages are current. Original game assets, public Remix alpha and current
appearance are unchanged. Verified duplicate intermediate images were pruned
with hashes/retained aliases in local `evidence-deduplication.json` and
`inspection-evidence-aliases.json`; current inputs and final evidence remain.
Some copies were hardlinks: logical reduction is not equal physical savings.
Preserve unrelated attachments and `windows-memory-audit.md`.

## Current checkpoint — November 22 persistent UE output and direct source input

Work resumed on `codex/ue-native-insertion` in the primary checkout from pushed
`1834379`. New work is unstaged/uncommitted. Fuel Guard reports a refreshed
five-hour allowance; sponsor requested stopping at 5%. Do not commit or merge
without a new request. Public alpha and normal Remix behavior remain unchanged.

The [persistent-output record](runs/2026-11-22-codex-ue-persistent-output.md)
and [raw export contract](contracts/UE_EXPORT.md) cover one persistent x64
receiver, two paired shared DX12 exports, public RHI copy/signal ordering and
native normalization into caller-owned targets. Twelve alternating real UE
poses pass independent pixel/depth/owner checks and exact packet provenance.
Development and Shipping pass 600-output reuse, including exact first/last pixel
checks. Shipping no-readback capture-to-normalized output measures 4.594 ms
median, 6.305 ms p99 and 15.547 ms maximum, with no sample over 33.333 ms.
This excludes SFC contention, source receipt, game-pool copy and presentation.

Slow consumption preserves exact pixels and bounded two-slot occupancy. Passive
exit, crash-after-acquire, wrong acknowledgement, wrong receipt and partial
allocation failure reject. Cancellation before first output and during a held
read drain both slots; no owned UE/receiver processes remain. Failed reads retire
the UE process; in-process recovery after a lost acknowledgement is unqualified.

Target retirement is qualified: 100 outputs/49 changes, exact resized pixels,
old-generation rejection and release-before-recreation. Injected device loss,
stale device and second-generation allocation failures reject; actual driver
reset is unqualified. Tasks 2.2/2.5/2.6 are complete, with the public-RHI alternative
qualified rather than pretending the reviewed Texture Share route was executed.
The latter's public external GPU read-lease guarantee remains unestablished.

`source_scene_view.h` and `source_scene_channel.h` read the unchanged native scene
mapping without write access. Native tests check the original writer's exact ABI,
read-only process attachment, passive lifetime, duplicate reads, producer death
and header/slot publication ordering. `SFCLiveSource` applies source matrices to
the retained world without rebuilding geometry. A Development package admits a
late original-image definition, then renders twelve changing IPC poses with one
asset build; independent pixels match 99.73% within three levels. This remains an
explicit recorded-data replay, not a live SFC checkout. The first source adapter
currently accepts one parent-selected owner/revision/model/source; multi-owner
admission and the normal parent/backend selector remain open. No guessed player.

`scene_definition.py` now publishes the existing local UE input schema directly
from neutral admitted assets, original image IDs and one coherent frame. It
writes base images once and atomically publishes one immutable definition; no
saved template or per-frame asset comparison. Source bindings include actual
PID and opaque model/source labels. Wrong session/owner/revision/binding and
source stop before first asset reject/close in Shipping. A fresh definition
passes Shipping changing-camera/model pixels at 99.69% within three levels,
with one mesh build; source preparation is 0.163 seconds in that replay.
Task 3.2 is verified, plan 13/30. Normal parent/backend selection is task 3.5;
current command arguments are internal development APIs, not a sponsor launcher.

Next implement task 3.3's UE retained multi-owner/revision/retirement behavior,
using the existing four-asset reader and source/world lifetimes; then measure
representative owner counts and connect the existing parent for read-only gameplay. No native
suppression or gameplay checkout is authorized by these standalone results.
Current Development package is built; receiver source/build is separate at
`src/rendering/ue/ue_output_receiver.cpp`. It is exercised by
`tools/ue_wrapper/qualify_stream.py`. Explicit replay/fault/readback modes stay
development-only. Source geometry, image identities and the old comparator stay
unchanged. Check the local ledger before repeating completed experiments.

Final checks: both packaged configurations are current; four publisher tests,
seven desktop break-transport tests, three UE-proof tests, x86/x64 native scene
view/channel fixtures, strict OpenSpec and Git whitespace pass. The optional
receipt benchmark measures roughly 0.079–0.092 ms median at 1/6/100/256 rows;
that is not UE rendering or a completed task 3.4. No owned UE/receiver helpers
remain. The publisher's last change rejects reuse across sessions without
rewriting immutable definitions. Its valid-session path is unchanged.

Resume in `C:/Project/SFC-Modernize Engine`, not the chat's old worktree.
Start with task 3.3: a failing packaged fixture with two independent owners
sharing one asset, then retained revision/retirement/session cases. Current
`USFCSessionSubsystem` retains one mesh and the world supports only the explicit
two-owner diagnostic; extend their real caches instead of synthesizing another
capture or template. Do not request gameplay until task 3.5's read-only parent
entry point is ready. Newly added source files change development inventory
fingerprints; rebuild the relevant development qualification before claiming its
normal Remix preflight passes. The published alpha ZIP is untouched.

## Prior checkpoint — November 22 actual UE GPU output and neutral receipt

Continue in the primary checkout, `C:/Project/SFC-Modernize Engine`, branch
`codex/expand-rendering-interface`, implementation parent `27f4638`. The sponsor
requested this checkpoint committed and pushed on the branch, without merging.
Use the branch log for the exact saved commits; the alpha remains unchanged.
The sponsor requested a pause after the five-hour work window. The final prepared
GPU fixture passed; no owned UE/GPU helpers remain. Resume from the next step below.
The approved insertion plan is 8/30: foundation, output contract and neutral
reader boundary are verified. Do not equate this with live UE insertion.

[Actual UE output evidence](runs/2026-11-22-codex-ue-actual-gpu-output.md) now
covers real scene-capture colour/depth exported through public DX12 RHI into an
independent D3D11 child. Shared GPU fences govern readiness and acknowledgement.
Current Development and Shipping packages pass the source reader's F-CA input,
exact received colour, physical depth and single-owner coverage. Exit-before-import,
wrong acknowledgement and a stalled diagnostic child reject within explicit bounds.

The neutral reader receives original packets over existing Windows IPC. Ninety-one
historical frames, four assets, shared geometry/image reuse, retirement and
cross-session rejection pass. It emits its own fresh F-CA scene from that data,
which passes both packaged configurations. The historical layout adaptation is
explicit; this is not new live SFC evidence. Source arrays and original image
identities are preserved, with no Remix conversion or saved scene template.

The [candidate output contract](contracts/UE_OUTPUT.md) is now 280 bytes and
distinguishes tactical export extent/offset from the full native target.
Twenty-seven child-process descriptor cases pass under x86 and x64; lease
tests reject stale identity and unsafe reuse. A real Windows two-slot fixture
passes twelve changing frames with a delayed receiver. The native-format GPU
normalizer writes all three outputs into caller-owned targets; its odd-extent,
historical 1280×360, full-1080p viewport placement, margin, black coverage and exact
owner-bit checks pass (17,974,164 pixel values). None of these helpers
authorizes native suppression yet.

Next integrate persistent, coherent colour/depth publication from UE with the
normalizer and existing game pool. Keep GPU input leases until completed reads;
qualify actual resize/device generations, cancellation and bounded failure before
live wiring. The UE diagnostic still starts one child per texture and blocks.
The neutral reader is not yet bound continuously to UE. Tasks 2.1/2.2 remain
open: Texture Share was reviewed, not executed; its public GPU lease guarantee
was not established. The alternative public-RHI experiment passes but its
production lifetime integration remains open. No sponsor run is needed yet.

Do not repeat discovery traces or change alpha settings. Current exact inputs,
receipts and repeatable tools are recorded in the linked run record and local
`artifacts/ue-foundation/progress.md`.

## Prior checkpoint — November 22 Windows GPU exchange proven in isolation

The [standalone probe](runs/2026-11-22-codex-ue-gpu-exchange-probe.md) moved
five sets of four changing colour/depth/owner frames through same-GPU
DX12-to-D3D11 shared textures between two Windows processes. Shared fences
govern producer readiness and consumer acknowledgement. Early receiver exit
left the slot unacknowledged. This is the Windows fallback experiment.
The reviewed Epic public interface provides frame barriers and resource
exchange, with no explicit GPU-completion or consumer-read fence contract
established in the review. No Epic exchange was executed.

OpenSpec remains 6/30. Next, use the pinned engine's public
ID3D12DynamicRHI resource wrapping and RHI queue APIs to export an actual UE
scene-capture target. Establish the RHI copy/transition and GPU signal order
before a standalone D3D11 consumer can accept it. Keep the existing Windows
probe as the independent comparison. No live source or game insertion is wired.

## November 20 — Development workflow update

Apply the [OpenSpec and Superpowers workflow](OPENSPEC.md#using-it) to the next
UE task. OpenSpec owns scope and task status. Use Superpowers for implementation
and verification, then link results before checking off tasks. Nine changes
were archived and the offline UE consumer spec was promoted. Strict validation
passed for the three remaining changes and the standing spec.

Use C:/Project/SFC-Modernize Engine for this work. GitHub PR #4 is merged and its
local tip is contained in origin/master. The old chat worktree still holds local
attachments and ignored alpha artifacts. The app rejected attaching the primary
checkout as a linked worktree. Retain the old worktree until the chat context can
be moved and its needed files preserved.

## Current checkpoint — November 18 UE foundation qualified; wrapped for credits

The sponsor authorized execution of `ue-native-insertion`. Work is in place on
`codex/expand-rendering-interface`, parent `27f4638`, with implementation left
unstaged/uncommitted. Preserve the preceding parked SFC2-decomp status entry,
attachments and unrelated memory note. Release PR #5 is verified merged on
remote master at `e01cd90`; its obsolete local release branch was removed.
The public alpha ZIP/tag and prior `src/ue5_proof` are unchanged.

New `src/ue_wrapper` separates runtime/editor modules, session-owned retained
assets, world-owned actors and the independent source camera. Source arrays,
UVs and image identities remain original; adapter math applies only UE basis
and row-matrix conventions. Native x86/x64 conversion fixtures pass 1,016 checks
each. Development package geometry, pixels, shared owners, all four break
pieces, malformed inputs and normal close/relaunch pass. Real ray-traced shadow
qualification required persistent capture view state and then measured 5,797
shadow pixels. Forty-two focused existing Python regressions pass in the
desktop environment. Shipping and Development source manifests match. Shipping
also passed relocation, missing input, normal close/Escape and relaunch. Both
configurations recreated their world while retaining one asset build and correct
pixels. Five repeated shared-owner runs passed after capture was kept progressing
through readiness. One earlier shared-run timeout remains recorded without an
established engine-side cause. The sponsor requested wrap-up for credits.
[Implementation and evidence](runs/2026-11-18-codex-ue-worldspace-foundation.md).

Next execute task 2.1: qualify standalone GPU sharing before live source updates or SFC
insertion. The installed Texture Share SDK and D3D11/D3D12 samples are at
`Engine/Extras/VirtualProduction/TextureShare`; use these and the public Blueprint
container APIs before custom sharing code. Verify actual GPU completion rather
than assuming its frame synchronization is a fence. Live reader, GPU exchange,
native insertion and suppression are not wired. No sponsor game run is needed yet.
Resume using the ledger `artifacts/ue-foundation/progress.md`, current build
logs/receipts and the OpenSpec task checkboxes rather than repeating old work.

## November 18 commits and public alpha

UE proof/review/insertion planning is committed locally at `43df260` on
`codex/expand-rendering-interface`. The working checkout has returned to this
branch. First UE implementation stage remains pending.

Published [v0.1.0-alpha.1](https://github.com/tuhs1985/sfc-rendering-modernization/releases/tag/v0.1.0-alpha.1)
as a GitHub prerelease from the separate release source `e747bd3`, based on
merged `370accf`. Release preparation/publication records are pushed on
`codex/publish-alpha-1`, with evidence commit `948ba8a`. The release tag stays
at its package-source commit. It does not include experimental UE binaries.
The ZIP is 510,884,422 bytes and its GitHub SHA-256 matches
`e93e7d55e75e174cfa75f6ba648c32b7495d36fe4b39e519af4e4d3a38009d52`.
All runtime bytes are preserved from the qualified candidate; only README and
manifest metadata changed. Exact packaged preflight passed without modifying
protected game files. Public notes explicitly list driver 616.92+ and successful
testing on the author's machine only. [Publication record](runs/2026-11-18-codex-public-alpha-release.md).

No merge into master or alpha renderer change was performed. Preserve the
unrelated attachments and memory note. Resume UE stage 1 only on request.

## November 18 UE-to-SFC insertion plan

The sponsor requested a plan from the UE proof to in-game insertion. The
new [ue-native-insertion change](../openspec/changes/ue-native-insertion/proposal.md)
contains the [design and six gates](../openspec/changes/ue-native-insertion/design.md),
two capability specs and pending implementation tasks. Planning validation
passed. No implementation was performed and no task is marked implemented.

Order: packaged world-space foundation, standalone UE GPU-to-D3D11 return,
live read-only source receipt, additive native insertion, one-player
zero-offset replacement, integrated qualification. Epic Texture Share is the
first GPU-sharing candidate to qualify, not a proven transfer path. Its plugin
is installed but Beta; documented sample projects are not present locally.
Existing x86/native output roles and handle-width restrictions require an
explicit UE receiver adapter. Keep native ExtraFrame timing, output ownership,
capture-first suppression and ReShade/dgVoodoo integration. Do not redo the
Strict/ExtraFrame comparison or use CPU image transfer.

Next execute stage 1 only when implementation is requested. Preserve all
uncommitted work, the existing UE comparator and accepted alpha. GPU transfer
is deliberately qualified before wiring live source state, so its feasibility
is established without another game discovery run. Update each stage's actual
interface/evidence before claiming native insertion or replacement.

## November 18 UE integration review

The sponsor requested a documented UE review before live updates. The
[review](reconnaissance/2026-11-18-ue-integration-review.md) is complete against
the actual proof, existing interface and pinned UE 5.8.4 source, with official
Epic references. No runtime/source configuration or package was changed.
The proof has a Shipping hazard from required texture I/O inside `check`,
bakes model/camera transforms into vertices, and duplicates complete vertex
arrays per material section. These are prototype findings, not failures of
the successful Development checks.

Next scope a packaged world-space replay foundation before live transport.
Separate session/world ownership, immutable assets and owner/camera transforms,
keep diagnostics optional, and qualify the shared runtime StaticMesh candidate
against the procedural baseline. Do not assume all mesh paths provide Lumen,
Nanite or equivalent sharing. GPU return remains a separate gate. The sponsor
launched the proof and found the close action undiscoverable. Add visible Exit
and Escape support in the next implementation. Changes remain uncommitted on
`codex/expand-rendering-interface` at `e07a025`, preserving prior work.

## November 18 packaged UE captured-scene proof

The first Win64 UE 5.8.4 package has built and rendered the checked SFC ship,
original primary textures and SFC camera, independently of D3D9 and Remix.
Four final packaged runs exited normally: K-FF, F-FF and two captured F-CA
fragment poses. Constructed mesh arrays and source identities passed. F-FF
matched 98.33% of 8,762 sampled interior pixels within three colour levels
against an independent source-space rasterizer. The fragment poses produced
different verified pixels. This is an offline unlit proof, with live UE input
and GPU return still separate work. Sponsor visual checkout is ready.

Working source remains uncommitted on `codex/expand-rendering-interface` at
`e07a025`. Do not lose the preceding SFC-07 and documentation edits or unrelated
untracked files. No commits or changes to the accepted alpha were made. The
local package, launcher, evidence, build recipe and exact next steps are in
the [UE proof run record](runs/2026-11-18-codex-ue5-packaged-proof.md).

## November 17 SFC-07 interface verification

The sponsor confirmed the two project deliverables as the reusable DLL
interface with its necessary supporting components for other developers,
and the UE5 wrapper that consumes it. Record independent acceptance and
packaging for each. [Delivery direction](decisions/2026-11-17-project-deliverables.md).

Working on the existing SFC-07 branch at `e07a025`. The independent consumer
rechecked five assets and 26 pose samples. The later live drone sample passed
both architectures of the optional-companion fixture with its own Present
ordinal. The focused Python suite passed 58 checks. The corrected private
alpha ZIP was reverified. The November 17 standalone D3D9 replay could not
create its device, so retain the prior successful isolated replay as GPU
evidence. Live transient delivery to a renderer and native pixel matching
remain open. The latter needs an exact association between the DirectDraw
target and its D3D11 texture/subresource. No new game run is prepared.
[Run record](runs/2026-11-13-codex-sfc07-scene-consumer.md#november-17-interface-verification-and-ue5-reference).

UE5 investigation began with a CPU projection reference from the real
Bird-of-Prey and a topology audit on four break fragments. UE 5.8.4 is installed
at `C:\Project\Dependencies\UE_5.8`, changelist 58902052. The editor and build
tools are present. Build-tool startup passed using bundled .NET 10. Project
compilation remains unverified. Next write the scoped implementation plan for
the packaged ship-and-camera consumer using the verified scene view. Prove
native GPU return separately.
[UE5 investigation](reconnaissance/2026-11-17-ue5-consumer-investigation.md).

Documentation completion checks now live in AGENTS.md and OpenSpec task rules.
The existing SFC-07 task list retains its two implementation gaps and adds
final documentation reconciliation. The alpha fixes are merged on GitHub
`master` at `370accf`; the current SFC-07 checkout remains based on `e450c30`
with checkpoint `e07a025` and later uncommitted changes. The alpha worktree
cleanup remains parked because Codex treats it as this chat's primary checkout.

## November 13 rendering interface expansion

Branch `codex/expand-rendering-interface` starts from merged alpha `e450c30`.
The [renderer interface control document](D3D9_INTERFACE_CONTROL.md) is the
contributor entry point for upstream scene input, D3D9 and native GPU return.
The [change design](../openspec/changes/expand-rendering-interface/design.md)
maps current exposure and remaining gaps for Remix and a future UE5 consumer.
The renderer-independent reader passed on the Bird-of-Prey and four F-CA
fragments. Run169 lacks the corner payload and downstream draw-state join.
The bounded quad observer passed its standalone fixture. The second copied-game
run, confirmed by the sponsor to contain drones, retained 16 complete preclip
`fx0.bmp` quad samples across three `tFx_Drone` owner epochs. The game exited
with code 0 and protected files matched. The observer did not finalize its
trace, so loss and observer teardown remain unverified. Use the preserved
samples as the source reference. Five match the main quad and eleven match
the segmented trail strip. The pinned path clips them and writes to a shared
batch. Next qualify the index span for one main quad through actual indexed
drawing, including effective state and source-frame order. The default-off
`-Batch` observer is ready for one copied-game run. Its injected fixture
joined the span across a preceding flush and checked hook restoration.
Launch with the `-Batch` command in the linked run record, fire drones and
exit normally after the two beeps. The observer stops after a matched native
presentation attempt or the standard capture deadline.
The first two batch runs hit a startup-hook conflict at `0x006AB410`.
The batch observer now attaches only after the tactical gate restores its
bytes and unloads. The live retry verified that order and captured one main
drone quad with its exact native indexed batch and successful engine Present
attempt. The observer stopped after the match, 40.39 seconds after arming.
The offline reader verified all four vertices, six indices, native state
and the exact in-run texture binding. The x86/x64 interface fixture paired
the saved draw with a synthetic retained frame read through the same
`multi_scene::read` used by the D3D9 adapter. The opt-in companion has no
live producer or adapter wiring. Native atlas orientation and pixel replay
are deferred. The diagnostic observer now stamps a native scene ordinal at
the M1 scene-begin boundary and requires that same scene at flush and Present.
The retained-frame source publishes earlier, at the first qualified wrapper.
The copied-game run verified scene 2269 at both flush and Present 2270,
with zero drops and clean teardown. The same-run retained-frame join
verifier passed x86/x64 fixture checks. The first live `-Join` checkout
failed before capture and the sponsor reported a hard freeze. The launcher
called a missing 64-bit atomic export during anchor selection. The revised
diagnostic producer selects the anchor after a validated asset
acknowledgement. The observer stays passive until the first retained frame
is readable. The producer-only copied-game check passed, with verified
frames 19 and 139 and controlled teardown. The original freeze remains
unattributed. The revised combined `-Join` run verified the exact live
retained frame and both shutdowns. Its selected draw has a surface identity
but no filename record, so complete same-run draw qualification remains open.
The worker now resolves accepted resource records during its final drain,
and the runner verifies retained-frame receipts independently of resource
completeness. The final copied-game `-Join` checkout captured one complete
main drone draw bound to `assets/textures/fx0.bmp` on retained frame 800,
sequence 789. The offline reader verified the payload and encoded it for
an independent consumer. Both diagnostic components shut down cleanly.
No repeat of the draw metadata capture is needed. The offline candidates use
the captured vertices and the two vertical atlas orientations. They differ
strongly in color. A sponsor-reported medium-speed run selected a different
atlas row. `1−V` selects blue for medium and purple for the earlier fast run;
raw V selects silhouettes and orange. The standalone D3D9 fixture now
verifies these two quads against the CPU sampling reference and checks
screen footprint, additive blending and depth behavior. Next qualify a
matched native draw pixel sample. The standalone wrapper fixture verified
ordered before/after copies and completion-aware D3D11 staging on its known
8×MSAA texture. The live path still needs an exact association between the
selected DirectDraw target and its D3D11 texture/subresource. The wrapper can
defer the draw and change the bound RTV, so qualify that association before
wiring a one-shot copied-game capture. Remix is an optional standalone pipeline
validation consumer when it answers a remaining interface question. Live
Remix effect integration is deferred.
[Native pixel route checkout](runs/2026-11-13-codex-sfc07-scene-consumer.md#completion-aware-readback-and-remaining-target-join).
[Standalone replay](runs/2026-11-13-codex-sfc07-scene-consumer.md#standalone-d3d9-drone-replay).
[Atlas candidates](runs/2026-11-13-codex-sfc07-scene-consumer.md#offline-atlas-orientation-candidates).
[Final live checkout](runs/2026-11-13-codex-sfc07-scene-consumer.md#final-live-drone-checkout).
[Combined checkout](runs/2026-11-13-codex-sfc07-scene-consumer.md#live-join-checkout--frame-verified-texture-name-missing).
[Producer-only evidence](runs/2026-11-13-codex-sfc07-scene-consumer.md#producer-only-checkout).
[Verification and limitations](runs/2026-11-13-codex-sfc07-scene-consumer.md).
Skybox follow-up is parked under SFC-07. Earlier loader evidence records
`space00.mod`, `space22.mod`, and `space29.mod`. When background work begins,
trace the selected `space##.mod` through its draw and texture bindings.
External feedback on the current tester ZIP remains pending.

### November 15 storage cleanup

Removed 14.10 GB of logical file content across the project and two sibling
folders. This included 107 obsolete ZIPs, historical generated texture copies,
the old `SFC-Alpha-Checkout`, the redundant portability fixture game tree and
the independent `SFC-Modernize-Publish` clone. The clone was clean and its
only branch tip is in current history. The full per-path ledger and verified
copies of saves, settings and other unique files are under
`artifacts/workspace-cleanup-20261115/`. The current merged tester ZIP,
packaged game checkout, active `SFC-Remix-Return-Test` development copy and
offline recovery backups were retained.

The launcher evidence counter fell from 19.61 GB to 15.82 GB against the
20 GB limit. The full artifact tree measured 26.43 GB, including the packaged
game, release ZIP, dependencies and other files outside that counter. The
SFC-07 read-only preflight and installed alpha preflight passed. No game or
renderer was started during cleanup.

## Current checkpoint — merged alpha ZIP passed local gameplay

PR #2 merged at `e450c30`. The updated `v0.1.0-alpha.1` ZIP from that revision
passed extraction, installed preflight, graphics setup and restoration in the
existing test copy. The sponsor reported that the normal-launch gameplay smoke
test looked good. Post-run preflight passed, no owned renderer processes or
pending run recovery remained, and the normal no-recording mode retained no
frame trace. Use this ZIP for selected private testers. The November 15
cleanup removed the superseded packages. [Package and checksum](releases/DEPENDENCY_CLOSURE.md#merged-alpha-tester-candidate).

## Current checkpoint — November 12 rapid camera pans

The standalone Bird-of-Prey replay reproduced a one-frame spatial lag in returned
Remix colour relative to current hull depth and owner coverage. The mismatch is
already present in the host outputs before SFC insertion. Six full-frame colour
markers verified that `FINAL_COLOR` reads the previous image after the default
swap-chain rotation. Removing the explicit front image in a standalone test
returned every current marker. The sponsor reproduced the gray patches in the
copied alpha installation during fast slews and zooms in and out. The short
report confirms normal tactical exit and proxy restoration. In the subsequent
1080p development checkout, Remix loaded the session-local override and the
sponsor reported that it seemed to work. Both owners received replacement with
3,662 matching insertions and suppressions and one recorded gate miss. The
pinned Remix adapter now enables the correction by default. The standalone
600-frame test passed through resize and device recreation, and a separate
marker test verified the first copy and the first copy after `ResetEx`.
[Replay and evidence](runs/2026-11-12-codex-rapid-pan-colour-lag.md).

The pre-merge [frame provenance audit](runs/2026-11-12-codex-frame-provenance-audit.md)
found the same post-Present assumption in diagnostic paths. It found no second
instance in the active frame handoff. The merged ZIP checkout is recorded above.

## Current checkpoint — committed alpha tester ZIP

Built the allowlisted `SFCRemix-v0.1.0-alpha.1.zip` from `4d41a31` with
13 freshly built native binaries, the complete qualified x64 Remix payload
and reviewed vendor notice sources. Fresh package extraction, installed
GPU setup and restoration passed on this workstation. The existing
`artifacts/alpha/candidate/game` checkout now runs the exact committed ZIP.
The next step is a tester's gameplay and restoration checkout on another
PC. No tag, upload or publication was made.
[Build and qualification record](releases/DEPENDENCY_CLOSURE.md#committed-alpha-tester-zip).

## Current checkpoint — November 11 tester-owned graphics settings

The alpha launcher accepts customized SFC and dgVoodoo settings and checks
supported dimensions, hardware D3D11, 8x multisampling and the observed GPU
match. Setup manages only qualified graphics DLLs. It suggests an adapter
setting when needed and leaves the tester's configuration files in place.
New session recovery preserves tester configuration changes. Legacy journals
remain recoverable. The sponsor confirmed gameplay from the revised private
checkout. Next finalize vendor review and build the release ZIP from the
reviewed commit. Clean-machine and hybrid-GPU qualification remain open.
[Configuration policy](releases/DEPENDENCY_CLOSURE.md#tester-owned-game-and-wrapper-settings).

## Current checkpoint — November 11 tester ReShade configuration preserved

The sponsor confirmed the original private ZIP worked in a separate SFC
folder. The next package treats the tester's `ReShade.ini` as input to a
session-local copy. Preflight accepts customized settings, and current
first-run setup, normal play, and new-session recovery leave the original
INI alone. Legacy rollback remains available for older transactions.
[Configuration and verification](releases/DEPENDENCY_CLOSURE.md#tester-reshade-configuration).

## Current checkpoint — November 11 extracted game asset repair

The first extracted gameplay checkout was invalid because its local game
copy script recursively skipped BMP files. The retained session stopped on
`Original image missing/bound` and deferred graphics rollback while SFC
was still running. Restored the missing assets in the same copy and fixed
the local copy script to exclude only root screenshot outputs. The ZIP and
its checksum remain the same. Repeat the gameplay checkout using the same
CMD path. [Failure and repair](releases/DEPENDENCY_CLOSURE.md#extracted-game-asset-repair).

## Current checkpoint — November 11 private ZIP checkout

The exact allowlisted private ZIP and checksum are in
`artifacts/alpha/candidate`. Fresh extraction, GPU setup, native preflight
and byte-for-byte restore passed. The extracted checkout is back in its
original graphics state and ready for the sponsor's CMD gameplay run.
The public candidate still needs the version-specific vendor review and
committed build provenance. [ZIP evidence](releases/DEPENDENCY_CLOSURE.md#exact-zip-extraction-checkout).

## Current checkpoint — November 11 alpha release inputs

Rehashed the private checkout's 3,860 immutable inputs and inventoried 141
PE binaries. Pinned the three application-local x64 VC runtime DLLs required
by Remix, verified the preserved dgVoodoo source, and gathered supplemental
notices from NVIDIA's integration. The standalone Remix adapter probe
passed with the staged CRT. The alpha ZIP needs finalized per-component
notices and a reviewed commit with matching binaries before assembly.
Nothing was tagged or published.
[Dependency closure review](releases/DEPENDENCY_CLOSURE.md#november-11-release-input-review).

## Current checkpoint — November 11 reversible first-run graphics setup

The private ZIP launcher can qualify the GPU match, preview first-run changes,
and apply the bundled profile to a supported game copy after confirmation.
The preparation journal is separate from per-session recovery. `--restore`
restores verified originals and removes files the setup added. The installer
leaves the game's resolution, preferences, shaders and preset in place.

The installed preparation and restoration checks passed on this workstation.
The sponsor reported normal gameplay through the private CMD launcher on the
already-qualified profile. Native preflight passed after exit. Clean-machine
gameplay and recovery, hybrid GPU behavior, and public release assembly
remain open. [Verification record](runs/2026-11-11-codex-reversible-graphics-setup.md).

The sponsor also reproduced the prior gray-wing effect during rapid camera
panning. A mismatch between the ship image and its coverage mask is a
candidate explanation. Use rapid pans as the reproduction and compare the
camera and frame identities of colour, depth and coverage at native insertion
if investigating. [Original observation](runs/2026-11-04-codex-three-mission-play-review.md).

## Current checkpoint — November 11 reversible setup ZIP inputs

GPU matching and verified ReShade sourcing are committed locally as
`513ceea`. The next working-tree increment adds the standard and full-add-on
ReShade DLLs and license as separately verified ZIP build inputs.
`tools/release/prepare_reshade_payloads.py` emits repeatable recipe entries.
The ZIP builder checks both role paths, DLL pins, provenance and the exact
notice. A fresh functional fixture staged both real DLLs and passed
3,852-file preflight before and after moving. All 770 regressions passed.

Next wire the verified setup inputs and GPU matching into the launcher,
with a setup journal distinct from the per-run ReShade swap. Preparation,
rollback and clean-machine gameplay remain unverified.
[Build-input verification](runs/2026-11-11-codex-reshade-zip-inputs.md).

## Current checkpoint — November 11 automatic GPU matching

The setup-time development probe now opens the pinned Remix device and finds
a dgVoodoo setting by observed adapter LUID. It keeps the existing setting on
the first exact match and stages only the matched config. The real device
probes agreed with `Adapters=1` on this workstation. The resulting config
matched the input hash. All 769 regressions passed, including reordered lists,
duplicate names and no-match rejection. The existing game-side GPU check
carries forward.

Wire the matching step into reversible first-run preparation for the alpha ZIP.
Hybrid gameplay remains a compatibility check. No game files were changed
and no game was launched.
[Verification and command](runs/2026-11-11-codex-graphics-adapter-matching.md).

## Current checkpoint — November 11 portable graphics candidate

The cache-only ReShade candidate passed the installed configuration comparison,
128 appearance file hash checks, packaged preflight and standalone production
GPU transfer. Both dgVoodoo settings selected the same device as Remix on the
single-physical-GPU workstation. The standalone sharing fixture matched pixels
and timed out in SDK teardown. The production-host check exited normally.

The sponsor reports the private cache-only gameplay checkout complete. The
official standard ReShade 6.7.1 installer is now verified to contain the exact
6.7.1.2133 x86 baseline. See the [download and hash procedure](releases/GRAPHICS_BASELINE_AUDIT.md#verified-source-for-the-standard-reshade-x86-dll).
That procedure is a release-maintainer check. The supplied project OP copy
matches the standard ReShade and dgVoodoo pins. The tester workflow is to
extract the alpha ZIP into a separate game copy and double-click its launcher.
First-run preparation will check local graphics files and use the verified
bundled standard and full-add-on ReShade DLLs where each belongs. The packaged
notice matches the ReShade 6.7.1 license.
Reversible setup and clean-machine checkout remain open. GPU matching can be
implemented and checked here. A physical hybrid checkout remains unverified.
The normal graphics profile and adapter policy carry forward.
[Evidence and checkout command](runs/2026-11-11-codex-portable-graphics-profile.md).

## Current checkpoint — November 11 tester graphics preflight

The reorganization merged into GitHub master as `e324e5c`. The first tester
setup increment is on `codex/tester-graphics-setup`.
Installed `--preflight` reports all detected graphics mismatches for an
intact package and supported executable. It identifies missing or wrong
files, protected settings differences, incompatible dimensions and conflicting
proxies. Normal launch still requires the existing qualified profile.

765 Python regressions passed. The real packaged launcher rejected five
simultaneous mismatches on a disposable copy, left every file byte-for-byte
unchanged and accepted the restored fixture. Portable-path checks also passed.
The default package fixture now repeats that failure and recovery check and
writes the receipt to `result.json`.
No SFC gameplay was launched. Reversible setup and clean-machine qualification
remain open. The next step is qualifying clean graphics configuration and
exact local vendor inputs before adding a write-capable preparation command.

See the [tester preflight record and command](runs/2026-11-11-codex-tester-graphics-preflight.md).

## Current checkpoint — November 10 scene transport and renderer checkout complete

Parent `48b3766` is the accepted asset-preparation commit. The main source
reorganization is complete. `src/transport` owns scene
receipt, shared data, catalog acknowledgements, payload leases and shutdown.
`src/assets` owns content identity. `src/rendering` owns renderer startup, backend
verification and process orchestration. Development calibration, renderer
reports and runtime acquisition stay in tools. Legacy developer imports still
work. The private package ships 62 project Python modules.

The shared-memory checkout rejected the wrong owner, acknowledged a valid
scene and held exact geometry and texture data until catalog acknowledgement.
Shutdown joined the worker and closed both mappings. 764 regressions and
600-frame Strict and ExtraFrame standalone GPU fixtures passed, including
three owners with zero pixel mismatches. The runtime pin, native binaries,
appearance settings and timing policies carry forward.
Installed GPU output matched on all three planes. Cancellation before first
output and ordinary fixture teardown both left zero owned processes.

The sponsor reports the private gameplay checkout complete and requests the
commit. No detailed scenario results or timings were reported. The accepted
game copies are preserved. The visible startup-stage investigation and
external tester graphics preparation remain parked.

See the [implementation, evidence and checkout command](runs/2026-11-10-codex-transport-renderer-separation.md).

## Current checkpoint — November 10 asset preparation separated; ownership reviewed

Parent `7ae2c35` is the accepted runtime-support commit. New
`separate-asset-preparation` work has completed sponsor checkout and is authorized for commit. Nine
preparation helpers move to `src/assets`; neutral mesh decoding is extracted
there as a tenth module. Capture review, old preview classes, break observation
analysis, streaming experiments and test-only source/upload comparisons move to
`tools/asset_diagnostics`. Legacy developer imports remain supported. Normal
installed play never imports review tools; production is 61 Python modules.
No native source, appearance, task scheduling, cache rules or timing policy changes.

764 regressions plus four existing review tests pass. 45 function/class ASTs are
unchanged; three adaptations delegate review or import the relocated decoder.
Native workers, 600-frame Strict/ExtraFrame GPU fixtures, original/moved/final
package preflight, installed import guard/receiver lifecycle, actual CPU captured
F-CA base/enhanced preparation and profiling-off GPU output/cancellation pass.
Zero owned processes remain; fixed renderer hash and settings unchanged.
Standalone 3.422s readiness is not gameplay or startup-optimization evidence.

**Sponsor checkout complete:** sponsor reports completion in the separate
`artifacts/alpha/asset-preparation-game` copy and requests the commit. Specific
gameplay scenarios and measured timings were not reported. Previous accepted
copies remain untouched.
Startup-stage investigation and tester preparation remain parked.

Renderer/transfer ownership review is complete: normal Relay orchestration is
still mixed with historical timing/fixture helpers, and required IPC receiver and
input-payload lifetime must not be discarded as diagnostics. Smallest next move:
functional scene receipt/input transport out of calibration/review tools, then
normal renderer/backend orchestration, with paired contracts/teardown preserved.
No renderer/transfer relocation or redesign in this increment. No SFC launch,
push or release by Codex. One optional source CLI preflight was rejected
as a possible game launch; no execution or bypass, package checks completed.

See [implementation and command](runs/2026-11-10-codex-asset-preparation-separation.md)
and [ownership audit](reconnaissance/2026-11-10-renderer-transfer-ownership.md).

## Current checkpoint — November 10 shared runtime support separated

Parent `09bbeea` records sponsor-accepted diagnostic separation. The next change,
`separate-runtime-support`, is gameplay-accepted and authorized for commit. Six helpers
now live in `src/runtime`: context, manifest, process inventory, runtime files,
protected preferences and session recovery. Five bodies are unchanged; recovery
uses the existing application atomic-copy helper instead of the excluded
broad-capture module. Bootstrap/coordinator and installed paths updated; legacy
developer imports/CLI remain compatible. Production stays at 60 Python modules.
No rendering, material, timing, appearance or native source changes.

761 regressions, actual file rollback/recovery, early-exit/immediate-relaunch
fixture, isolated import identity/exclusion, native light workers, 600-frame
Strict/ExtraFrame GPU fixtures, normal/diagnostic preflights and new package
original/moved/final-path checks pass. Installed actual native restore after a
simulated interruption restores protected files/removes working data; two
immediate preflights pass. Installed CPU materials and profiling-off GPU
output/cancellation pass with zero owned processes remaining. Standalone 3.141s
readiness is not gameplay latency. Fixed renderer hash and settings unchanged.

**Sponsor gameplay checkout accepted November 10:** reports it looks good in
`artifacts/alpha/runtime-support-game`. Notes a visible startup sequence: original
ship, base replacement, then enhanced materials; all appear within roughly three
seconds by observation. Treat this as approximate visual timing, not instrumented
latency or a regression attribution. No new loader change authorized by this
observation. Sponsor explicitly requests a parked follow-up to determine why the
stages remain visibly separated: correlate existing asset readiness, first
replacement presentation and enhancement publication/consumption before changing
the pipeline. This is separate from the historical first-launch Defender stall.
Specific early-exit/relaunch gameplay coverage was not reported;
existing automated fixture/preflight results remain separate evidence.

Sponsor requests committing this accepted increment. No push requested.
Previous accepted checkouts and game copies remain untouched. Tester preparation
stays parked; historical diagnostic receipts retain their qualification status.

See [ownership, evidence and exact command](runs/2026-11-10-codex-runtime-support-separation.md).

## Current checkpoint — November 9 diagnostic modes separated

Committed the prior accepted checkpoint as `4a0ce1e` on sponsor request, then
implemented `separate-session-diagnostics`. Sponsor now reports this checkout
passes and requests its commit. No push or merge authorized. Normal native play now uses a narrow `src/session/coordinator`
path. Optional capture/test/tuning mode selection, timed cues and analysis live
in `tools/session_diagnostics/modes.py`; existing developer commands dispatch
there. Verified startup, fallback, proxy restoration and map/process cleanup
remain shared application methods. Extracted functional graphics transaction and
component qualification helpers; installed list is 60 modules, excludes broad
capture and diagnostic orchestration.

758 regressions pass, including actual temporary-file rollback on normal exit
and failure, mode configuration, probe entry points and forbidden-import checks.
Actual native-light worker and 600-frame Strict/ExtraFrame multi-owner GPU
fixtures pass; source qualification renewed through existing procedures. Normal
and completion/light diagnostic read-only preflights pass. New private package
passes original/moved/final-path preflight, guarded installed imports and actual
receiver creation/closure, CPU captured F-CA asset/material/light preparation,
profiling-off GPU colour/depth/owner transfer and pre-output cancellation, with
no owned processes remaining. Standalone startup readiness 3.219s is not
first-ship gameplay timing. Renderer binary matches the accepted fixed alpha.

Separate playable checkout: `artifacts/alpha/diagnostic-split-game`, root
`SFCRemix-Launch.cmd`, recording off, current appearance retained. Accepted game,
original alpha, developer game and prior sponsor-qualified organized checkout
remain unchanged. **Sponsor accepts this new checkout as passing.** This is
gameplay acceptance, not a new instrumented timing or cleanup measurement.
Commit this increment, then continue scoped repository organization when directed.
Tester graphics preparation remains parked; other historical diagnostic receipts
are not blanket renewed.

See [implementation, ownership and exact launch command](runs/2026-11-09-codex-session-diagnostic-separation.md).

## Current direction — finish organization; tester preparation parked

**Gameplay qualification accepted November 9:** sponsor ran the organized
checkout for approximately six minutes, reports stable play with correct damage,
ship destruction and lighting, and accepts the qualification. The first two
source separations now have both offline/package checks and sponsor gameplay
regression acceptance. See the [updated run record](runs/2026-11-09-codex-organized-playable-checkout.md).
No new instrumented performance/cleanup claim or repeat run is required.

Sponsor explicitly deferred the tester graphics-baseline/preparation fix until
repository organization is finished. Recorded in the existing Obsidian Parking
Lot under "Portable tester graphics preparation", with evidence, reopening
condition and first action. Keep the audit below as evidence; do not start the
preparation implementation or change runtime checks as part of organization.

## Parked finding — tester graphics baseline, November 9

Tester reports matching executable but rejected custom working graphics stack.
Read-only audit confirms exact dgVoodoo x86 2.86.5 DDraw/D3DImm and baseline
ReShade32 6.7.1.2133 pins. The supplied runtime uses a different full-add-on
ReShade 6.7.1.2131 file during its transaction. Config checks are broader than
essential compatibility: ReShade.ini is exact bytes and contains a developer
cache path/overlay layout; changing only cache or FPS display is rejected.
SFC/dgVoodoo allow PlayerName and paired supported dimensions only; other bytes
including unrelated preferences/comments remain protected. Eight disposable
real-validator checks confirm behavior; originals unchanged, no game launched.

See [graphics baseline audit](releases/GRAPHICS_BASELINE_AUDIT.md) for exact DLL
hashes, actual exceptions, meaningful D3D11/8xMSAA/D32 constraints and missing
setup/dependency closure. No tester-facing profile-preparation command exists;
the development copy script is not portable. Referenced ReShade preset/shaders
also are not checked by this gate. The tester's actual files were not inspected.
No runtime checks modified or profile compatibility newly claimed. This is a
packaging/preparation gap to resolve before general external setup; don't advise
hash bypasses or sending unsanitized developer configs.

## Current playable checkpoint — November 9 organized checkout ready

Sponsor requested commit and continuation. Session separation committed as
`0df894b` on `codex/organize-repository-foundation`; no push or merge. Restored
normal developer qualification through actual existing tests, not hash bypass:
rebuilt candidate host matches accepted fixed alpha SHA `1bf0045d...16b` exactly;
600-frame Strict and ExtraFrame native cohort fixtures with lights/damage and
light-worker tests pass. Renewed receipts validate 662/35 inputs without mismatch.
Normal read-only developer preflight now passes. Other diagnostic receipts retain
their own stale/current status; no blanket renewal.

Prepared an actual private playable game/package at
`artifacts/alpha/organized-game`, with root `SFCRemix-Launch.cmd`. It uses committed
new source layout, matching launcher, 59 Python modules/3,848 immutable files and
unchanged current appearance. Existing alpha and accepted game are untouched.
Original/moved/final-path package and coordinator preflights, installed CPU asset
preparation, profiling-off actual GPU output/cancellation and 21 release tests
pass. Standalone initialization readiness was 3.046s, not first-ship timing.
No game launched by Codex during preparation. Sponsor has since accepted the
six-minute gameplay checkout as recorded above.

See [record and launch command](runs/2026-11-09-codex-organized-playable-checkout.md).
Next: continue the bounded repository-organization work from this accepted
source/package baseline; the sponsor gameplay checkout is complete.
Recording is off by default. New stager/records/OpenSpec work remains unstaged;
no new push/commit/archive/publication. Public vendor/clean-machine gates remain.

## Previous checkpoint — November 9 session coordinator separation

Sponsor requested commit and continuation. Launcher/release separation committed
as `8e69c93` on `codex/organize-repository-foundation`; no push or merge. The next
increment is implemented but unstaged: session coordinator, exit handling and
report state now live in `src/session`. The installed bootstrap imports those
modules directly; old development command/import paths retain thin aliases to the
same canonical modules. Production remains 59 Python files; aliases are excluded.
Diagnostic branches are preserved inside the coordinator, not yet extracted.

All 752 regressions pass. Direct/legacy isolated CLI, shared state, unchanged
function/class ASTs and fresh installed preflight (original/moved Unicode path
plus coordinator) pass. No SFC/GPU launch or gameplay validation. Current private
alpha, settings, native binaries and external folders untouched. See the
[run record](runs/2026-11-09-codex-session-coordinator-separation.md) and
[task list](../openspec/changes/archive/2026-11-20-separate-session-coordinator/tasks.md).

Important existing limitation: before this move the developer normal preflight
already rejected `live_light_binding.py` against an old native-cohort source
receipt. New wrapper/source paths also change qualification inputs. No receipt
was renewed or verification weakened. The unchanged installed alpha is separate;
source-package preflight passes under its new manifest. No playable package was
assembled and no hands-on game command is ready for this new source layout.

Next: review this bounded source increment, resolve development source receipts
through established qualification, then assemble a matching playable package for
sponsor validation. Keep diagnostic extraction and remaining shared-runtime
source moves separately scoped. New work remains uncommitted; attachments and
memory audit excluded. Nothing pushed/merged/archived/published.

## Previous checkpoint — November 9 launcher/release separation

On `codex/organize-repository-foundation`, parent `f12b6fd`, sponsor authorized
planning and carrying out the first physical separation. Five portable-launcher
inputs now live in `src/launcher`; `tools/release` retains development-only
build/packaging/qualification inputs. New installed layout is
`code/src/launcher`, paired with the rebuilt native launcher. Build, bootstrap
imports, production inventory, manifest role, staging and ZIP consumers agree.
See the [run record](runs/2026-11-09-codex-release-tooling-separation.md) and
[tracked change](../openspec/changes/archive/2026-11-20-separate-release-tooling/tasks.md).

Strict launcher build, all 749 regressions and actual installed preflight pass.
The fresh reduced package passes at a space/Unicode path, after moving, and
through prepared coordinator read-only preflight. No SFC/GPU run was started or
new gameplay claim made. Renderer behavior is unchanged. Existing private alpha,
appearance and external folders remain untouched; don't install the new launcher
alone into its old layout. The exact Python payload remains 59 modules, none in
`code/tools/release`. Changes remain unstaged/uncommitted; unrelated attachments
and memory audit preserved. No merge/push/archive/publication.

Next: review this bounded migration, then select the next production component
separately. Future package builds must pair the new launcher and layout, generate
a new manifest and retain existing release qualification gates.

## Previous checkpoint — November 9 repository foundation

Work branch: `codex/organize-repository-foundation`, created with sponsor
authorization at pushed checkpoint `fe17b8d`. A live remote check confirmed
GitHub `master` at the same commit before branching. Runtime/package fixes are
recorded in `35fda1b`; OpenSpec setup and the foundation plan are in `fe17b8d`.
Unrelated local attachments and the memory audit remain untracked and untouched.

Sponsor clarified that organization includes the SFC-related workspace outside
Git. The map now inventories both test game copies, the old independent publishing
clone, backups with pre-sanitization history, historical RemixJobs and standalone
Toolkit downloads/rollback records. Those directories are not branches or linked
worktrees. Future consolidation must preserve settings, recovery and provenance;
none were changed or deleted. See the
[workspace inventory](REPOSITORY_MAP.md#project-workspace-outside-this-repository).

The documentation-only foundation now provides [contributor conventions](../CONTRIBUTING.md),
[current file classification](REPOSITORY_MAP.md) and a
[staged migration roadmap](REPOSITORY_MIGRATION.md), with entry links from README,
AGENTS and the OpenSpec guide. Source locations, build inputs, package manifests,
game files and settings are unchanged. No commits, pushes, merges or
release actions were part of implementation. The sponsor subsequently reviewed
the foundation and requested a local checkpoint only; no merge or push.
Verification/completion is
tracked in the [change tasks](../openspec/changes/archive/2026-11-20-organize-repository-foundation/tasks.md).

Focused verification passes: 76 new/document-entry Markdown links, all 12 tracked
root classifications, 784 source/build/test inputs unchanged, and 10 checked private
package/settings/critical game inputs unchanged. Strict OpenSpec validation and
`git diff --check` pass; HEAD/index content remains at the branch baseline.
Local check receipt: `artifacts/repository-foundation/verification.json`.
No game/renderer process was started and no runtime regression campaign was
repeated. All 14 tasks are complete; the foundation was reviewed and checkpointing
requested. Source relocation remains a separate change; archival is not performed.

Current runtime baseline: sponsor confirmed enhancements work after the
profiling-independent startup correction. Its 749-regression and standalone GPU
results are prior evidence, not new tests of this documentation change. Public
release readiness still needs vendor/VC++ dependency closure, clean/second-machine
checkout and exact candidate approval. No public alpha ZIP/tag was published.

Next separately scoped implementation: review the foundation, then prepare
`separate-release-tooling` around the portable entry point's build/runtime split.
Use the roadmap's consumer/build/manifest checks before proposing source moves;
do not move the entire `tools/` tree or restart a rendering investigation merely
to reorganize files. The older sections below retain dated findings and may use
words such as "latest" or "pending" relative to their historical run.

## Historical checkpoints — superseded by the current section above

**SFC-23 resolved locally and parked, November 6, 2026.** The post-reboot trace
attributed 19.11 seconds of startup waits to Defender, including a corroborated
file-filter wait during mission-script access. After the sponsor excluded only
the controlled copy's `Assets\scripts` folder, its first launch following a fresh
restart had no 20-second pause. Why those scans took so long remains unknown.
See the [startup log](reconnaissance/sfc23-startup-capture.md).

On resumption, check `git status --short` and continue from the engineering
checkpoint below. Reopen SFC-23 only if the stall returns or release work needs
it. The Obsidian tracker and parking note were updated and verified through the
desktop-session CLI.

**Break-model investigation, November 6, 2026.** Run259 confirms destruction
hook activity but retained no owner-specific death or break-piece draw records.
Offline inspection mapped the handoff from `ship+0x8C` through indexed child
construction, independent updates and the indexed visual draw. The isolated
break observer is built and passed copied-client preflight. Next run one visible
destruction with the [break observer](../tools/break_probe/README.md) to check
handoff identity and draw-time transforms. [Break-model record](runs/2026-10-27-codex-break-model-inspection.md).

**Live break observation reviewed.** The November 6 run captured FCA_BRK handoff,
four indexed children and eight distinct supplied poses per child without flags.
The game exited normally but observer finalization failed; sponsor interrupted
the probe and no SFC/return_host process remained on recheck. Preserve the raw
capture and separate recovered review. Next resolve observer completion and
qualify the backing-model piece geometry path using this captured identity.
Another destruction run is not required to repeat the confirmed handoff/poses.

**Piece extraction implementation started.** The updated default-off break
observer captures the actual indexed polygon ranges and texture associations
for four pieces, then requests early restoration once geometry and eight
poses per piece are collected. Native range/packet checks (15), strict x86
build and copied-client preflight pass. Live snapshot/early completion remains
unverified. The previous log has no break geometry payload, so one focused
FCA breakup capture is required before routing piece geometry through Remix.
Normal replacement and appearance remain the current baseline.

**Fresh break geometry verified, November 6.** Run
`break-20261107-044811-246216` captured all four FCA pieces covering 6370
triangles, shared 3497 positions and verified texture associations (84 unique
existing image files). Finalized trace, zero decode issues, fourteen hooks
restored and no active callbacks. Parent failed its separate 30-second
normal-exit confirmation; client/settings checks passed and no owned helpers
remained at review. Next implement dedicated break-origin conversion and
independent piece lifetime/submission. The initial geometry blocker is resolved.

## Historical checkpoint — November 9 private-alpha cleanup

**Latest / OpenSpec installed:** official checksum-verified standalone CLI1.16.1,
core Codex profile with six repository-local skills under `.agents/skills/`.
`openspec/config.yaml` carries concise SFC context/rules; AGENTS.md unchanged.
Anonymous telemetry disabled. Doctor reports a healthy project root; templates
resolve and update dry-run is empty. The scoped
[repository-foundation proposal](../openspec/changes/archive/2026-11-20-organize-repository-foundation/proposal.md)
has a design and14pending implementation tasks; strict change validation passes.
Behavior specs are explicitly skipped for this documentation/process-only change.
No foundation implementation, historical migration or production payload change.
[Usage and responsibilities](OPENSPEC.md). No push.

**Commit checkpoint:** `35fda1b` records the reviewed production separation and
gameplay-confirmed profiling-off startup correction. OpenSpec setup and this
foundation plan are recorded separately. The14foundation implementation tasks
remain pending; no branch/file relocation is authorized by these commits.

**Latest / cleanup startup regression corrected:** sponsor's checkout rendered
only native ships. Run `20261109-194448-097868-in-game` prepared the FCA but
produced no replacement frames; passive receiver never activated. Cleanup turned
startup profiling off while the bundled host's `render_prewarm::run` still
required `profile.enabled`. Removed that diagnostic prerequisite; warm-up and
its readiness handshake remain enabled. Rebuilt only the x64 renderer and
transactionally updated the private alpha/manifest, preserving settings/profile.
Actual GPU control: old host/profile off never ready, old host/profile on ready;
fixed host/profile off ready, three matching bootstrap output planes delivered,
normal host/receiver exit. Cancellation before first output also passes. All749
regressions and installed EXE read-only preflight pass. No SFC launched by Codex.
Bootstrap check alone is not appearance/gameplay acceptance. Sponsor subsequently
confirmed enhancements work again; immediate relaunch/cleanup was not separately
reported. Rollback `artifacts/alpha/prewarm-fix-rollback/20261109-195609`.
[Correction and exact evidence](runs/2026-11-09-codex-production-module-separation.md#gameplay-regression-and-correction).

**Reopened and implemented / production-file boundary:** sponsor requested commit
then start the48-file work. Checkpoint `49373fd` committed; no push. New work is
uncommitted. All48 audited files are absent from the private alpha after helper/
import separation, with one new runtime helper: own payload118→71,59production
Python modules,3,848immutable inputs. Developer tools remain in the repository.
Explicit production allowlist replaces all-branch staging. Removed displaced
preparation queue, diagnostic profile prerequisites and old hash EXE dependency;
installed startup profiling/task spans/cohort dumps disabled. Current wire,
identity, controls, geometry/material behavior and recovery checks preserved.
748tests, moved Unicode reduced-package preflight and actual captured-geometry/
base+enhanced material/light CPU production pass. Private copy updated with
transactional rollback; settings/game profile unchanged. **No game/renderer
launched; native activation/gameplay and exit/relaunch still need sponsor check
using the same EXE/CMD.** Internal legacy methods remain in shared modules;
no full-source-minimality claim. [Record](runs/2026-11-09-codex-production-module-separation.md).

**Latest / our-files audit continued:** sponsor narrowed priority to our118 files;
no further vendor pruning or refactor authorized. Static review now flags48 files
for exclusion/separation, with70 provisionally retained (not a proven minimum).
Four newly identified modules: displaced `asset_preparation`, Python diagnostic
`synchronized_buffer`, offline `loading_policy`, development `evidence_budget`.
Do not delete before fixing constructor/import seams. Found startup profiling
still forced on by `configure_child`, always-collected task spans, and full
cohort dumps serialized at untimed exit before off-mode deletion. Separate these
diagnostics from actual timestamps/identity/lifetime checks. Eleven current
native components have distinct roles; texture_hash.exe remains the one legacy
native candidate. Exact findings: [our payload audit](releases/PROJECT_PAYLOAD_AUDIT.md).
Per-file CSV/JSON: ignored `artifacts/alpha/project-payload-audit.*`. No product,
settings or runtime-source changes; no game/renderer launched. Refactor parked.

**Latest / whole-package relevance audit (read-only):** sponsor resumed only the
scrub/list work; runtime refactor remains parked. Categorized all3,901 current
files and added2,555 non-tool candidate files/about29.02MiB: pip/environment
builders, Tk/editor support, library tests/debugging and NumPy build interfaces.
No product/runtime changes. Exact per-file CSV/JSON remain under ignored
`artifacts/alpha/package-file-relevance-audit.*`; versioned summary:
[whole-package audit](releases/PACKAGE_FILE_RELEVANCE_AUDIT.md). Normal PE imports
prove NRC/XeSS/Aftermath dependencies must stay with this pinned binary even when
features are off. Four DLSS DLLs/crash helpers remain unqualified removal
candidates, not claimed savings. Also found no standard-name MSVCP140.dll in the
package despite the pinned Remix import/search contract: resolve app-local VC
dependency closure before clean-machine/public-release approval. No downloads,
installations, game/renderer execution, or deletions for this audit.

**Session parked for the night, November9.** No SFC or owned integration helper
was running on the final process check. Existing source/build/package changes
remain unstaged/uncommitted; no tag, push or public prerelease. Resume with Git
status and this checkpoint, then installed `launcher.exe --preflight`. Next
sponsor checkout is normal default-off launch, ordinary play, exit and immediate
relaunch to verify the new cleanup policy after payload pruning. Do not begin
the parked tools/runtime refactor. The existing Obsidian Project Parking Note
contains the current two-paragraph restart brief and session summary.

**Sponsor parked the runtime/development refactor on November9.** Exact scope,
reason, reopening trigger and first action are recorded in the existing Obsidian
Parking Lot under “Separate production runtime from development tools.” Keep the
packaged tools audit as the restart input; do not implement its separation/removal
recommendations until reopened. This does not itself block the current alpha
checkout or authorize a renderer rewrite.

**Read-only packaged tools audit completed:** 105 files (103Python+2TOML), about
785KiB. Identified 34 development/offline/retired-mode module candidates, seven
mixed helper/launcher modules needing dependency separation, and two diagnostic
profiles currently required unnecessarily by normal preflight. Provisional
remainder62files is not a proven minimum. No product/source runtime deleted or
changed. Concrete eager qualification imports and fixture-supplied runtime
constants explain the excess; disconnect imports/extract retained helpers before
allowlisting production modules. No whole shipped tools subfolder is disposable.
[Exact file list and evidence](releases/PACKAGED_TOOLS_AUDIT.md). Audit is static;
optional execution audit was blocked and not retried. No SFC/renderer launched.

**Alpha folder cleanup complete:** removed three unused empty development data
folders, four old restored runs, Python root headers/link libraries/build tools
and the unselected Remix hybrid DLL. About543MiB removed from product; useful
compact evidence and one FCA qualification input retained outside it. Bootstrap,
stager and ZIP rules prevent recreating/shipping the excess. 3,895 immutable
files; settings/game profile preserved. 746 tests, installed preflight and actual
asset/light initialization pass. Trimmed real runtime loads/renders/transfers;
untrimmed control has identical depth/owner and the same partial coverage-oracle
result (0.965399), documented without renderer changes. No SFC launched by Codex.
Normal launcher unchanged; gameplay cleanup/pruning checkout still pending.
[Record](runs/2026-11-09-codex-alpha-layout-cleanup.md). No commit/push.

**Current private package / recording options:** sponsor confirms rendering works;
reviewed latest pre-change run exits cleanly with restored proxy. Player messages
now simple; default normal CMD/EXE launch saves no run history after verified
restoration. Optional `SFCRemix/Troubleshoot.cmd` keeps only five summaries,
64KiB each/320KiB total; rotation never stops play. Working files are removed
after shutdown/restoration; interrupted recovery inputs, settings, reusable caches
and old unmarked evidence are preserved. Removed installed untimed-play evidence
quota termination from coordinator, asset reservations and actual x86 job guard.
742 full regressions, final eight retention tests, real guard overflow control,
fresh moved Unicode staging, installed preflight and asset/light smoke pass.
No gameplay after retention change yet; retry normal launcher and check exit/
relaunch. Private package updated with rollback. No commit/push.
[Record](runs/2026-11-08-codex-alpha-recording-options.md).

**Latest private retry / light context corrected:** run `20261108-191427-451898-in-game`
prepared FCA assets but failed during light binding on a remaining development
config path. Game exited normally and proxy rollback passed. Binding now uses
shared runtime settings; private package updated with rollback. Expanded installed
smoke through actual captured-asset `prepare_initial_context` and real light
binding/shared policy publication: PASS. 735 desktop Python tests and exact CMD
preflight PASS. No new SFC/renderer launched by Codex; same CMD gameplay retry
needed. The earlier passive-only check did not cover this phase.
[Record](runs/2026-11-08-codex-alpha-light-context-fix.md).

**Sponsor process direction:** ground ongoing work in repeatable development-to-
release practices. Capture dependency/data closure, explicit runtime context,
opt-in diagnostics, installed startup/recovery checks and reproducible candidate
identity as part of normal development. Formalize the shared candidate workflow
after the current private-alpha startup checkout; do not derail that fix.
[Process note](releases/DEVELOPMENT_TO_RELEASE.md); follow-up also recorded in the
existing Obsidian Parking Lot. No new automation is claimed.

**Private alpha scene startup fixed:** CMD launched SFC but scene setup failed
because the import-only package closure omitted `multi_ship.toml`. Both existing
scene profiles are now explicit hashed inputs, parsed before launch. A deeper
installed preparation check also found the generated environment cache under
immutable runtime; it now lives in `data/cache/environment`. Interrupted graphics
transaction recovered after confirming game exit; package updated with rollback,
preserving settings/assets. Exact CMD preflight and installed scene preparation
up to the process-launch boundary pass; 734 desktop Python tests pass. No game
or renderer launched by Codex. Retry the same CMD; gameplay acceptance remains
open. [Record](runs/2026-11-08-codex-alpha-scene-startup-fix.md).

**Current entry point changed at sponsor request:** double-click
`C:\Project\SFC-Alpha-Checkout\SFCRemix-Launch.cmd`. It now starts native
`SFCRemix/launcher.exe`→bundled Python directly, with no PowerShell in that chain.
Old release/private `launch.ps1` removed; manifest/stager/guide updated. Existing
elevation/recovery/untimed behavior preserved; no non-admin-default change.
731Python tests, installed exact-CMD preflight and moved Unicode/spaced native
entry/coordinator fixtures pass. No game launched by Codex. Sponsor retries this
entry rather than the historical PowerShell command. Changes uncommitted;
[entry-point record](runs/2026-11-08-codex-native-alpha-entrypoint.md).

**Administrator requirement assessed:** normal elevation is currently enforced
by wrapper/coordinator policy inherited from the early observer workflow. The
actual controller's exact process-access/remote-load/unload helpers pass against
an owned x86 child with both tokens unelevated; private-copy file write/replace
rights also pass. No RUNASADMIN compatibility entries on either test copy.
[Assessment/evidence](releases/PRIVILEGE_ASSESSMENT.md) recommends a distinct
standard-user SFC checkout before removing the normal-play requirement. User
requested assessment, so launch defaults/private package remain unchanged. No
game launch, security-policy change or administrative service was introduced.

**Latest sponsor run / launcher fix:** private run172602 failed before game
creation because the native launcher retained its exact development-folder
restriction. No target PID; critical files restored/unchanged. The extracted
package is now bound to its own canonical launcher/game/add-on locations and
pinned hashes, retaining the developer restriction outside release mode. New
native `--check-game` runs during installed preflight without creating SFC.
Unicode add-on preload uses a contained ASCII relative import; actual Detours/
600-frame Unicode GPU test passes.14native path/policy checks and730Python tests
pass. Untimed play now also bypasses the native launcher's inherited wait cap;
timed fixture limits stay intact. Updated private bootstrap/launcher and manifest
with rollback copies; installed preflight passes. Sponsor should retry the same
command. [Failure/fix record](runs/2026-11-08-codex-alpha-launcher-portability-fix.md).
All work stays unstaged/uncommitted; no alpha gameplay acceptance yet.

**Final verified update for this checkpoint:** all six600-frame size tests pass,
including1440/1600 after fixing canonical-before-alias admission. Resize and full
game-device recreation pass in the same600-frame run: output generations1→2→3,
two geometry loads/one shared instance retained, correct pixels/depth/text,
shutdown0 and no remaining owned helpers. ReShade's portable base override passes
actual GPU rendering, including the generation campaign.729Python tests pass;
current-source Strict/ExtraFrame development fixtures and normal untimed BRK
read-only preflight pass. [Exact evidence](reconnaissance/evidence/20261108-alpha-native-resolution-qualification.json).

The private functional checkout is ready at `C:\Project\SFC-Alpha-Checkout`.
Its installed WinPS5.1 launcher preflight passes after moving, with4143 checked
immutable files; app-local CPython/NumPy/Pillow and complete pinned Remix1.6.1
runtime are included. The actual packaged normal coordinator preflight passes
without the old1.5.2 runtime or developer receipts. Source/control host remain
the established architecture. A missing metadata dependency on m1_gate is now
explicitly packaged; a recognized optional D3D8 wrapper is byte-matched to its
preserved upstream archive rather than accepting unknown proxies. Native INI
configuration is UTF-16 with BOM, tested through GetPrivateProfileStringW for
Unicode paths. Private checkout has independent copied game assets outside
SFCRemix; never distribute the whole directory. Sponsor test command is in the
[portable record](releases/PORTABLE_ALPHA.md). User was asked asynchronously to
play this copy; no packaged gameplay result yet. Do not modify it during a run.

Eight upstream notice files are collected with provenance; final distribution
terms/file allowlist/profile coverage review is open. No public ZIP/tag/release
or commit/push. [Dependency closure](releases/DEPENDENCY_CLOSURE.md) and intended
package user guide `tools/release/ALPHA-README.md` document the boundaries.
The in-progress paragraphs below preserve the work's earlier state, superseded
by this verified update.

Continue the approved portable alpha implementation; no releasable ZIP/tag exists.
**Sponsor resolution correction supersedes the earlier4K requirement:** only
1024×768,1280×720,1366×768,1440×900,1600×900,1920×1080 are alpha candidates.
1280×360 is a retained negative diagnostic, not an alpha blocker. Native1440p/4K
are deferred; supersampling remains separate.

Native target notice is now connected through passive receiver/host startup,
dynamic output allocation, transfer and native insertion. Output wire2/pool3 keep
their original sizes and two slots. Target changes drain old leases, acknowledge
the new generation and use same-thread D3D9Ex ResetEx while retaining scene assets.
No source geometry, UV, images, appearance settings or original game files change.
Standalone600-frame multi-ship tests pass1024,1280,1366 and1920 sizes; resize
1920×1080→1024×768 passes pixel/depth/text checks before/after with retained owners
and clean shutdown. Remaining sizes and portable ReShade override are in testing.

Resize fixes: honor source stop/deadline before waiting for a valid target; reuse
the existing receipt ledger only after validating/draining the prior native gate,
preserving counters. An intermittent alias-first publication exposed CPU alias
storage already released; `progressive_scene_relay` now waits nonblockingly for
canonical renderer admission before publishing that alias. This is not a global
asset barrier. A regression covers the lower-index alias/canonical ordering.

Portable profile validation permits only the six dimension changes, retaining
hash protection of all other bytes. Release-only ReShade path relocation uses the
pinned upstream base override, preserving game-copy shader/preset inputs and
moving generated config/log/cache/screenshots into package data.727Python tests
passed before the latest alias regression; final rerun and GPU receipts pending.
All changes remain unstaged/uncommitted. Preserve unrelated untracked attachments
and windows-memory-audit.md. See [portable implementation](releases/PORTABLE_ALPHA.md).

**Next action:** review the sponsor's private-package gameplay/cleanup result,
resolve any missing normal-play dependencies, and finish the vendor/profile
allowlist before a reviewed-commit ZIP; do not repeat1280×360 discovery or publish
without exact-candidate approval.

## Historical checkpoint — November8 portable alpha foundation

User approved the self-contained `v0.1.0-alpha.1` ZIP plan, including native game
dimensions through4K. See [portable alpha implementation](releases/PORTABLE_ALPHA.md)
for the accepted scope, completed scaffolding, dependency findings and exact
remaining gates. HEAD remains b08ad8e; changes are unstaged/uncommitted. Preserve
unrelated `.codex-attachments/` and `windows-memory-audit.md`.

Implemented shared runtime path context, release manifest/profile validation,
settings seeding, portable WinPS5.1 wrapper/bootstrap, context migration through
normal coordinator/preparation/recovery modules, MIT project license, and strict
allowlist ZIP builder. Exact upstream app-local CPython3.12.14/NumPy2.3.5/Pillow12.3.0
works at `artifacts/alpha/python-3.12.14/python.exe`; no Codex runtime copied.
718 Python tests passed under that interpreter in the normal desktop session,
before the new extent/target tests were added. Native x64 extent/target notice
checks passed15/12; wrapper parses. Later final suite results must supersede this
count. These are not portable gameplay or 4K acceptance.

The target-notice contract occupies4352..4479 in the existing scene mapping,
distinct from startup-ticket4096..4351 and environment8192+. It carries dimensions,
session/PID/device/target generation independently of assets. Checked output
accounting retains2slots and16four-byte planes:132710400B1080p,235929600B1440p,
530841600B4K. **These new contracts are isolated, not wired into live output yet.**
Do not advertise resolution support or run a packaged checkout yet.

dgVoodoo ProductVersion2.8.6.5 verified. A preserved original archive at
`artifacts/alpha/dependencies/dgVoodoo2_86_5-preserved.zip`, SHA256
76b6893a0be81e3905a03f30f25202d6dc6128c3b8f7a21f2c33bcfabfa75ddf,
has x86 DDraw/D3DImm bytes matching the qualified install. It came from the
masterotaku preservation repository, not an official currently available release
asset. Archive Readme links to official online terms. Record provenance and
complete vendor/VC-runtime notices before redistribution; no DLL installed.

Standalone1280×360 exploratory candidate1.6.1 run
`artifacts/alpha/extent-investigation/20261108-065124-1280x360` transferred matching
planes but all were zero on the single startup output. Job timed out after SDK
Shutdown0 was printed; receiver exit0, owned remaining0. This is **partial**, not
a layout or cleanup PASS. Default startup is1Present; a repeat uses the existing
diagnostic24-Present toggle via `tools/release/run_extent_probe.py`, not a normal
startup change. Review its evidence before drawing a runtime limitation claim.

Next: finish dependency/normal-path closure and portable recovery tests, then
connect dimension/generation notices, allocations, producer/receiver/pool leases
and insertion consistently. Fixed1080p checks still exist. Qualify actual GPU
path/intact/debris/resize/odd layouts, build from a reviewed commit and test clean
directory/second machine. Only then present the exact candidate for sponsor
approval before tag/publication. No ZIP or GitHub release was published. Source
qualification fingerprints are changed by this work; refresh them before offering
an existing development gameplay launcher. Accepted game/assets/settings untouched.

### Follow-up verified results for the current alpha checkpoint

- Final Python regressions:723PASS using app-local upstream Python. Target and
  extent contracts15/12checks pass on both x86/x64. WinPS wrapper parses.
- Actual portable read-only preflight passed3939immutablefiles with spaces/é and
  after a folder move. Source game-copy hashes unchanged; no Toolkit or installed
  Python dependency. Private fixture, not a distributable or gameplay checkout.
- Candidate native host rebuilt to **identical SHA256**. Native-light worker
  qualification passed, existing successful600-frame Strict/ExtraFrame evidence
  was revalidated, and normal development BRK/ExtraFrame/untimed preflight PASS.
  The old source-fingerprint warning above is resolved for that entry point.
- GPU quadrant probes show source/native0mismatches at960×540,2560×1440,
  3840×2160 and1031×517;1280×360 source0/native271360mismatches. Correct D3D9
  readback and wrong native D3D11 readback identify the sharing boundary, not
  camera/material/cross-process transport. Full ray-traced1280×360 synthetic
  output also scrambles;byte-identical cross-process copies do not fix it.
- Final-source control/failure probes preserve code/binary/runtime hashes.
  Small standalone sharing probes need watchdog teardown after Shutdown0,
  including passing sizes. No full lifecycle/4K rendering PASS. All owned helper
  processes end. Normal game path was not launched or changed at native level.
- Pinned public source uses opaque Win32 KMT while Vulkan distinguishes D3D11
  texture KMT. This is a standards-backed candidate explanation, not a verified
  runtime binary cause or tested patch. No vendor patch/new architecture/CPU
  transfer or unsupported extent silently enabled. Native-resolution gate and
  full dependency/packaged gameplay acceptance remain open. No actual alpha ZIP,
  tag, commit or push. [Curated preparation evidence](reconnaissance/evidence/20261108-alpha-portability-and-output-layout.json).

## Previous checkpoint — November 8 FCA live BRK success

Publication validation: full Python discovery suite705tests PASS before the
sponsor-requested commit/push. Project source/tests, scoped probes, reviewed
research and alpha delivery notes are included. Raw attachment staging and the
unrelated Windows memory audit remain local; game assets, runtime binaries and
generated captures remain excluded. Live BRK remains opt-in; no default change.

[Successful live checkout](runs/2026-11-08-codex-live-break-success.md): run
`20261108-054758-017705-in-game` confirms two FCA destructions, four independently
identified fragments each, all eight inserted/suppressed in native rendering.
Second breakup reuses prepared content. Sponsor confirms correct movement and
normal controls/HUD/effects with no issues. Live first-set GPU admissions are
about292–335msafter each capture source-frame start, not a pixel-display metric.

No service error, deadline misses or invalid/partial gate commits. Normal game,
renderer/receiver exit and restored copied proxy; original client unchanged,
no helpers left. Historical report PARTIAL is controlled-unload unconfirmed:
sponsor destroyed the remaining ship second, ending the session before that
step. Treat this as expected test exit, not a BRK rendering failure. Preserve
the original result; controlled live unload is a separate unproven action here.

**Next:** alpha delivery work from [readiness assessment](releases/ALPHA_READINESS.md):
inventory normal runtime dependencies and centralize installation roots, then
stage a portable package and qualify clean-machine deployment. FCA destruction
is demonstrated, broader break files/LOD remain unqualified, BRK still opt-in.
No default/code changes, commits or pushes during this review.

## Previous checkpoint — November 8 BRK receiver and worker connected

[Second checkout and receiver correction](runs/2026-11-08-codex-break-receiver-fix.md):
latest run `20261108-053954-509269-in-game` repeats the origin error. The service
drains `present_calibration.Receiver` before polling the worker; that receiver
was still intact-only. Previous worker defect/fix is real but did not establish
the first live rejection. Both failed runs captured valid fragments; neither
demonstrates debris renderer admission.

Receiver now accepts explicit default-off BRK mode from the runner, preserves
strict validation and ACK ordering. Actual native/shared-memory tests and mixed
receiver-to-worker-to-material preparation pass;66targeted tests total. Latest
run's seven actual captures now traverse both stages, completing all four
pieces/6,370triangles plus intact/shared assets. Pinned build/source qualification
refreshed and read-only BRK preflight PASS. No SFC/renderer launched for the fix.
Latest run exited normally, proxy restored, no controller left; original client
unchanged. No manual rollback needed.

**Next:** same `tools/native_insertion/start_native_break_session.ps1` retry.
Review fragment renderer admission, indexed suppression, motion and cleanup.
Input fixes do not claim downstream live acceptance. Preserve both failed runs;
no more discovery capture required. Changes remain unstaged/uncommitted.

## Previous checkpoint — November 8 BRK worker fixed

[Worker correction and verification](runs/2026-11-08-codex-break-worker-fix.md):
the actual parallel preparer now calls strict opt-in debris-aware admission.
All51targeted Python tests pass, including actual worker decode, mixed
submit-to-material preparation and current-user native transport. Replaying
the failed run's seven saved captures completes all four FCA pieces/6,370
triangles, intact models and shared reuse. No originals/settings changed.

Pinned candidate build/source receipt refreshed; existing successful600-frame
Strict/ExtraFrame evidence revalidated, not rerun. Read-only BRK preflight PASS.
The copied setup was already recovered after the failed run. No SFC launched.
**Next:** sponsor reruns `tools/native_insertion/start_native_break_session.ps1`.
Review live fragment admission, native suppression, motion and cleanup before
accepting destruction or resuming alpha packaging. No new discovery run needed.
Changes remain unstaged/uncommitted.

## Previous checkpoint — November 8 live BRK failure reviewed

[Latest BRK review](runs/2026-11-08-codex-live-break-failure-review.md) identifies
the active parallel-preparation decoder as the confirmed blocker. Run
`20261108-051449-466309-in-game` captures all four valid FCA pieces/6,370 triangles,
but `parallel_assets.Pipeline.decode` still calls intact-only `decode_mesh`.
The prior `multi_scene_relay.identify_asset` change is bypassed by the progressive
preparer. Direct replay of all seven saved packets: three intact PASS; four
pieces FAIL in the actual worker but PASS in the dedicated break decoder.

No debris reached renderer admission. Do not call this a Remix incompatibility
or repeat geometry/pose discovery. Original installation unchanged. After
confirming all game/helpers exited, the documented exact-run recovery restored
the copied proxy/config and wrote `recovery.json`; historical result retained.
No production code changed during review.

**Next:** use strict opt-in debris dispatch in the actual `Pipeline.decode` and
test that worker boundary, not only an already-decoded mesh. Refresh appropriate
qualification before another same-launcher BRK checkout. Live destruction is
still unaccepted; alpha portability work remains documented below. Leave all
changes unstaged/uncommitted.

## Prior checkpoint — November 7 alpha delivery assessment

Sponsor requested alpha-release preparation while deferring the BRK gameplay
checkout. [Readiness and packaging assessment](releases/ALPHA_READINESS.md)
reconciles approved feature scope, gameplay evidence, pending checks, actual
runtime/build/deployment dependencies, package exclusions and release sequence.
No runtime changed, game launched, dependency downloaded or release published.

Replacement/lights/damage have scoped gameplay evidence; live debris remains
pending. Main delivery gaps are machine-specific paths/Codex runtimes, local
development receipts, legacy bootstrap dependencies, fixed1920x1080 assumptions,
dependency/distribution review and clean-machine installation/recovery. Preserve
ExtraFrame as standard and untimed normal play. Do not require Toolkit, build
tools, full diagnostics or a settings GUI to use the proposed package.

**Next engineering increment:** inventory the normal runtime dependency closure
and introduce one installation configuration for game/copy/package/cache/settings
roots, preserving exact-build checks and recovery. Keep the renderer and existing
appearance unchanged. Release-manifest checks must replace development-source
requirements only after staged-package regression. Sponsor will run BRK later;
do not claim alpha-ready or publish until the concrete artifact is reviewed.
Changes remain unstaged/uncommitted.

## Prepared checkpoint — November 7 live debris

**Research corpus supplement:** [nxreliant weapon/light notes reviewed](reconnaissance/nxreliant-weapon-light-research.md).
Unmodified supplied document retained with attribution/hash. A narrow local
98-instruction PE check corroborates entity-to-light descriptor and colour
storage paths; version mismatch and two non-boundary addresses are documented.
Unverified owner/gatherer/particle leads remain separate from confirmed corpus
entries. Review is finalized with all fourteen source sections accounted for.
Sponsor confirms nxreliant is updating his executable one revision ahead; the
address differences are cross-build mapping concerns, not established errors.
No runtime or engineering priority changed. Sponsor will run the pending live
debris checkout later; no additional research capture is needed for ingestion.

Default-off `-BreakModels` now connects independently retained debris to fresh
scene transport, simulation poses, ordinary D3D9/Remix and synchronized native
insertion. Four qualified lifecycle hooks preserve capture before owner-specific
indexed suppression; original simulation/assets are untouched. Child epochs are
independent of camera visibility and parent render retirement. Current normal
appearance, damage and weapon lights remain intact. No gameplay run was launched.

Focused native/shared-memory tests, 90 targeted Python tests, component
coordinator 99 checks, physical hull/depth 801 checks and both 600-frame native
insertion regressions PASS. Candidate build and read-only copied-game preflight
PASS. Standalone regressions are not live debris acceptance. See the
[implementation and checkout record](runs/2026-11-07-codex-live-break-prepared.md)
for exact scope, protocol, diagnostic-only controls, evidence and limitations.

**Next:** sponsor runs `tools/native_insertion/start_native_break_session.ps1`
with F-CA and a surviving wingman, destroys the enhanced ship in view, observes
fragments and switches cameras. Review output/cleanup and sponsor observations.
Live destruction remains unverified; do not repeat discovery or expand universal
break-model claims. Leave all changes unstaged/uncommitted.

## Historical checkpoint — November 7 debris D3D9 replay

All four fresh FCA pieces produce textured colour and physical hull depth through ordinary D3D9/Remix in independent standalone fixtures. Array read-back and32 camera compositions pass (worst0.000286pixel). Native tests29 and returned-pixel tests4 pass. No SFC launch or gameplay runtime/settings change. See [replay record](runs/2026-11-07-codex-break-d3d9-replay.md) for local evidence, asynchronous shader control and unresolved one-Present standalone teardown limitation. Successful fixtures used diagnostic24-Present startup; this is not a normal-path performance qualification.

Next connect the independent debris registry/assets to normal scene transport/cohort, then qualify indexed suppression. Live debris remains unimplemented; normal replacement is unchanged. Do not repeat pose/lifetime discovery or infer simultaneous replacement from independent replays. Leave changes unstaged/uncommitted.

## Historical checkpoint — November 7 independent debris state

- Latest checkout `break-20261107-050659-161275` resolves the live
  simulation-pose/retirement qualification blocker for FCA. All32 paired
  predicted/native transforms are exactly equal across16floats. Four pieces
  each have512different simulation states over8.515seconds and a destructor
  receipt approximately30.015seconds after handoff. Fresh geometry again covers
  6370triangles. [Review](runs/2026-11-07-codex-break-simulation-review.md).
- Finalized trace, no issues, all16hooks restored, active0, normal game/host
  exits, unchanged protected files/settings and no owned helpers at review.
  Next connect piece registry/assets to scene transport and ordinary D3D9
  submission. Indexed suppression and live Remix debris still need qualification.

- Implemented independent piece epochs, immutable asset association, ordered
  pose updates and explicit retirement in `tools/scene_bridge/break_registry.h`.
  Parent-ship retirement does not remove children. Pointer reuse and stale
  retirement cannot affect a new instance.
- Implemented simulation-based pose reconstruction from the child initial
  transform, position, pivot, native angular fields and native trigonometric
  tables in `break_pose.h`. It reproduces the statically identified draw
  arithmetic, including bias-plus-bitmask angle conversion. Live numerical
  equivalence remains unverified.
- Twenty-nine native tests pass. Strict x86 sixteen-hook observer build and
  copied-client read-only preflight pass. New hooks observe update and destructor.
  Raw simulation state, paired draw/camera state and predicted-pose comparisons
  are bounded and default-off. Native debris remains enabled.
- Earlier blocker before production submission was missing paired child-state
  and native transform/retirement evidence. The current accepted FCA capture
  contains final poses and geometry, but not those source fields. Use the
  updated break launcher for one FCA self-destruct with a wingman; briefly
  switch away and return while debris lives, exit at the normal cue. This
  observation is now completed above; do not repeat it for the same relationship.
- Retained registry is not yet connected to normal live submission or native
  debris suppression. No ship-path or appearance change, commit or push.

## PREVIOUS CHECKPOINT — Run296 player-name preference allowed

- Sponsor correctly rejects campaign-saved PlayerName as a blocker. Startup,exit and interrupted-run recovery now allow changes only to `[Network] PlayerName` in copied sfc.ini. Preserve all other INI bytes and exact checks on client/proxies/graphics config;accepted installation remains fully unchanged-checked. No user INI value overwritten.
- Frozen reference `artifacts/remix-runtime/test-install/sfc-baseline.ini` created once from the independently prepared source after full hash verification against source-copy-files.json;reference hash pinned by cohort qualification. Never derive the protected baseline from the mutable test INI. Local file/private values not versioned.
- Per-run protected INI signature is recorded before launch. Exit and recovery compare it while allowing the game-owned preference. Older recovery may use the verified frozen reference when original expected full hash matches;no blind legacy bypass. Ambiguous duplicate Network/name entries rejected. [Run296](runs/2026-11-04-codex-player-preference-baseline.md).
-694Python tests PASS,including8new preference cases and2actual recovery integration cases. Source/light/cohort qualifications refreshed;unchanged native/GPU binaries and prior600-frame rendering evidence reused. Untimed and timed preflights with sponsor's current saved name PASS. No game/config/material changes,staging,commit or push.
- Run295 cleanup complete;Run294 gray-wing finding/dropout remain separate. Next normal launcher is ready for continued campaign play or optional damage-off comparison.

## PREVIOUS CHECKPOINT — Run295 artifact cleanup;campaign INI freeze blocked next launch

- Sponsor requested cleanup.8,926obsolete generated GPU inputs/per-run executable copies deleted from runtime runs before20261104:3,271,724,236logical bytes;disk free increased3,241,152,512bytes. No archives/raw captures/traces/current-day evidence or dependencies removed. [Run295 selection/ledger/verification](runs/2026-11-04-codex-artifact-cleanup.md).
-1,499non-artifact source/user fingerprints unchanged during cleanup;684Python tests PASS on recheck after known transient ReplaceFileW1175. No rendering/appearance/source implementation changes,staging,commit or push.
- Read-only preflight catches the PRE-EXISTING copied sfc.ini/PlayerName change from Run294. Cleanup did not touch the test installation or preferences. Next launch will reject it until campaign-safe preference handling or deliberate baseline restoration is addressed. Preserve user setting;do not silently overwrite it or drop general client verification. Original installation remains untouched.
- Rendering findings remain Run294. Gray KFF wings vary with camera but sponsor reports they do not align with lighting;reflection is unproven. A damage-off comparison is the suggested small discriminator,not yet run. No settings were changed.

## PREVIOUS CHECKPOINT — Run294 first three-mission untimed checkout

- Sponsor reports stable play across3missions,one observed ship rendering dropout,and intermittent grayish overlay-like appearance on KFF flat wings. Run `20261104-060904-042345-in-game`,1265seconds(~21minutes). This is live evidence across multiple missions,not universal campaign support or a zero-dropout claim.
-8fresh revisions admitted,0asset rejections/partial assets;renderer loaded4assetcontents/shared4,63027frames/123704ship draws. Damage20220draws/0unqualified. Native113481insertions,12misses,1355stale-output rejections,0invalid/terminal errors. These are counters,not duration or source attribution of the sponsor's one dropout;do not equate stale rejection with visible missing ship.
- Renderer/receiver exit0;owned processes0;original critical files/launcher settings unchanged;copied proxy restored. Overall result PARTIAL solely because test-copy `sfc.ini` PlayerName changed. Current accepted versus test diff is that one preference key. Preserve user preference;do not silently restore it or label it renderer failure. No native cleanup/resource failure found.
- Gray KFF wings unresolved:no images/per-frame damage records in minimal play mode. Candidates are damage-decal material blending/placement versus view-dependent reflection/roughness on flat wings. Damage source qualification0failures does not prove correct final pixels. No appearance/code/config changes;optional sponsor recollection requested before choosing smallest comparison.
- [Run294 counters,storage and next action](runs/2026-11-04-codex-three-mission-play-review.md). Runtime retained124319681bytes(~118.6MiB),mostly functional asset inputs;GPU scratch peak116743966bytes/console234691bytes. Continuous frame/light trace disabled as intended. All current work remains uncommitted.

## PREVIOUS CHECKPOINT — Run293 untimed controller startup fix

- First sponsor play run `20261104-060301-556261-in-game` stopped before tactical capture:controller exit2/Usage. Root cause:the Python launcher passed `--max-seconds 0` but omitted `env=env` from the controller Popen. Controller inherited the supervisor's ordinary environment,so correctly rejected duration0without `SFC_PLAY_SESSION=1`. Renderer prewarm was not the failure.
- Pass the same explicit session environment to the controller as to SFC. Added a regression executing the actual production Popen expression with the built controller and a guaranteed invalid PID:play+0passes argument admission,ordinary+0is rejected,ordinary+120passes. No injection/game launched.
-684Python tests PASS;light/source/both-policy receipts refreshed using unchanged native/GPU binaries and Run292's two600-frame GPU proofs. Untimed/timed preflights checked. Failed run's copied proxy/config recovered only after game absence/hash verification;original installation unchanged. No live success claim yet;retry normal launcher. All work remains unstaged/uncommitted.
- [Run293 details](runs/2026-11-04-codex-untimed-controller-startup-fix.md).

## PREVIOUS CHECKPOINT — Run292 untimed minimal-recording play

- Normal native multi-ship launcher now passes `--play-session` unless `-TimedTest`, completion diagnostics or light diagnostics is requested. ExtraFrame, current appearance, weapon lights and baseline damage remain unchanged. Exit SFC normally; no tactical/session/menu timer or timed exit cue. Timed diagnostic workflow remains separate.
- Explicit environment `SFC_PLAY_SESSION=1` selects untimed lifetime in the control host, owned GPU job, renderer input, passive startup, output receiver, capture and native lights. Controller `MaxSeconds=0` is permitted only in this mode. Preserve exact session/asset startup tickets, parent handles, per-operation deadlines, native fallback and resource ownership.
- No detailed native-gate ring writes/drain thread or source/audit timing arrays in play; functional Present/completion consumption stays active. Console capped at2MiB and discards excess without stopping rendering; last120five-second status samples plus compact exit counters. Functional new-asset caches remain bounded and necessary. Do not call this zero-disk or unlimited-asset mode.
- [Run292 implementation, checks and remaining checkout](runs/2026-11-04-codex-untimed-play-session.md). Campaign entry/exit, identity retirement and later battles need sponsor live checkout; do not claim campaign compatibility from offline tests. No process reattachment if SFC exits/restarts.
- Validation:683Python tests,7owned-job checks, native32/64-bit lifetime/transport/light cases, actual passive-helper cleanup, actual worker at simulated one-day elapsed time PASS. ExtraFrame055652and Strict055812both600frames/3owners,0pixel/state errors,exit0. Native-light and both-policy source receipts refreshed;untimed ON/timed damage-OFF preflights and launcher parse PASS. Appearance TOMLs unchanged. No SFC run performed.
- Changes unstaged/uncommitted, including Run291. Preserve unrelated `windows-memory-audit.md`. Next sponsor action: normal native multi-ship launcher, no diagnostic flags, play campaign and exit SFC normally. Use subsequent narrowly targeted diagnostics only for observed problems.

## PREVIOUS CHECKPOINT — Run291 damage baseline enabled

- Sponsor requests accepted damage become baseline after89fc402was committed/pushed. Normal native multi-ship launcher now enables damage automatically;`-NoDamageTextures`/Python`--no-damage-textures` provide comparison;old explicit enable flag remains supported. Conflicting flags rejected;PS5→7forwarding preserved.
- Direct production Python defaults damage ON only for native-all-ships;other workflows/standalone fixtures keep separate behavior. No native capture/render/material/image changes. All snapshots and completion/light diagnostics remainOFF unless explicitly using their existing diagnostic workflows. [Run291 details](runs/2026-11-04-codex-damage-baseline.md).
-678Python tests PASS,including5actual-parser default/override/compatibility tests. Current renderer binary unchanged;build receipt and offline native-light/both-policy qualification refreshed. Default read-only preflight PASS/ON;disabled preflight PASS/OFF;PowerShell launcher parse and git diff --check PASS. Prior accepted live/GPU rendering evidence reused;no redundant gameplay run.
- README/status/diagnostic reference updated. This increment uncommitted;preserve unrelated windows-memory-audit.md. Next normal launcher needs noDamageTexturesflag. Next alpha implementation remains break models after direction;other damage families/live repair not newly qualified. Cold-launch and exit-summary reporting limitations remain separately recorded.

## PREVIOUS CHECKPOINT — Run290 live damage confirmation

- Sponsor ran051513 and051734,confirms transparency fixed and damage-stage blending/progression looks better. Both KDD/FCA;733and1699damage draws,0unqualified states,0asset rejections,all normal requested-window exits. Native gate misses/stale/invalid/dropped0;GPU jobs exit0/no stop/no remaining owned processes;original client/launcher settings and copied critical baselines unchanged/proxy restored. [Run290 evidence/scope](runs/2026-11-04-codex-damage-live-confirmation.md).
- Damage source agreement and visual application now demonstrated on this tested standard-family path. No new temporal crossfade:we select SFC's discrete current stage,blend its decal over hull. Live repairs/other families/universal coverage not newly proven. Do not claim every old occasional glitch individually resolved beyond sponsor's confirmation.
- Overall supervisor PARTIAL remains from process-exit reclamation/missing PERSISTENT-SCENE-001.json/controller8;NOT an asset/damage rendering failure. No clean in-process hook-unload claim;owned processes gone and files restored. Keep this reporting limitation separate,do not weaken checks or add diagnostics under this review.
- This review changed no code/settings. Sponsor subsequently authorized commit/push on November4;publication includes reviewed damage implementation/tests/interface/diagnostic/run documentation,excluding ignored artifacts and unrelated windows-memory-audit.md. Final673Python tests PASS on recheck after transient Win1175;damage launcher preflight PASS. Damage remains opt-in. Diagnostic register retained. Next alpha item is break-model/destruction integration after sponsor direction;do not start appearance tuning or declare alpha complete. Parked cold-launch issue unchanged.

## PREVIOUS CHECKPOINT — Run289 damage decal blend corrected

- Sponsor reports3runs,focus050155:several seconds transparent on first damage,then occasional glitches. Reviewed043317,050027,050155;last2167renderer frames/4129hull draws/742damage draws/0unqualified states,2assets,0rejections. No gate timeouts/stale/invalid requests. Thus prior getter correction works;do not blame missing mesh loading.050027had0actual damage draws.
- Concrete pinned NVIDIA interface defect:our legacy-alpha damage draw disabled blending. InstanceManager::calculateAlphaState819–824 only marks decals when blending enabled. Tags alone were insufficient;duplicate hull stayed alpha-tested/coplanar. Enabled SRCALPHA/INVSRCALPHA ADD blend,restored opaque state afterward. No geometry/source/appearance settings changed. [Run289 review/source citations](runs/2026-11-04-codex-damage-decal-blending.md).
- Actual corrected output shows discrete damage marks over solid hull and repair removal. ExtraFrame050622 and Strict050736 passed600frames/3owners/native pixel-state checks/exits0. Improved mid-scene first-use fixture051206 also passed:already-visible hull,first damage output47/source200268/stage_age1 visibly SOLID. Earlier050929startup-black sample is NOT acceptance evidence. Synthetic progression/snapshots remain offline-only,not new game timing policy.
-673Python tests passed before final offline-only snapshot scheduling refinement;native builds/current actual600frame fixture pass afterward. Current both-policy qualification refreshed;damage-enabled read-only launcher preflight and git diff --check PASS. Live transparency/later-glitch resolution still pending sponsor retry. No commit/push.
- Sponsor explicitly asks diagnostic checks be noted for removal. New `DIAGNOSTICS.md` damage register lists every new snapshot/synthetic check/counter and exact disable route,including absent separate toggles. Native scalar comparison currently controls source qualification,cannot be called diagnostic-only;flagged for later opt-in validation after live acceptance. Normal gameplay snapshots forcedOFF.
- Prior cleanup remains in effect;old removed archive paths intentional. Preserve new runs and unrelated windows-memory-audit.md. Current next action:same `-DamageTextures` checkout,then correlate first application/repair/camera observation. Cold first-launch issue still parked.

## PREVIOUS CHECKPOINT — Run288 obsolete artifact cleanup

- Sponsor explicitly authorized substantial deletion. Removed23,722obsolete files/7.56GBlogical;measured disk free increased7.24GB. [Selection and verification](runs/2026-11-03-codex-artifact-cleanup.md). Complete local ledger:`artifacts/workspace-cleanup-20261103/deleted.json`.
- Removed old generated-output archives, decoded/derived texture copies, preview meshes/masks and obsolete GPU inputs. Loose dated runs beforeOct31only;current qualification inputs protected. Old archive receipts may now reference INTENTIONALLY DELETED output;do not treat absence as a new fault or claim recoverability. Small archive-only result/manifest/summary metadata retained.
- Kept original gate captures,surveys/raw traces,recent evidence,all active dependencies/builds,settings,game installs/source/history/uncommitted work and unrelated windows-memory-audit.md. Tracked/user fingerprint comparison unchanged;damage launcher read-only preflight PASS;673Python tests PASS on recheck after one transient Win1175 replacement failure. No source/rendering changes,no commit/push.
- Current implementation remains Run287 below. New sponsor folder043317 was noticed and preserved,not analyzed under cleanup request. Next:review that run when sponsor is ready. Cold first-launch issue still parked.

## PREVIOUS CHECKPOINT — Run287 damage admission regression corrected

- Sponsor damage-enabled runs042003/042118 loaded assets but drew0enhanced hulls; damage-off042205/042332 drew4037/6263. All damage state failed qualification. Root cause: default simulation+88 getter00448B6E has diagnostic registration before unconditional this+8AC return; original simple-getter reader rejected it. Pinned read-only default accessor now supported;29checks per32/64bit, including repair and altered-tail rejection. No native getter executed.
- Optional damage-state failure now omits ONLY the decal and increments partial counters; it does not block a qualified enhanced hull. No owner/frame/asset/depth matching relaxed. [Run287 evidence/fix](runs/2026-11-03-codex-damage-source-regression.md).
- New actual600frame ExtraFrame GPU fixture042929 passes3owners and native depth/text/state checks. Deliberately unavailable first-owner damage for100frames: that owner still drew601times;100partial damage observations,1189decal draws. This directly tests the regression absent from the previous synthetic fixture.
- Native source/component and candidate host rebuilt. Strict damage-off fixture043107 passed600frames/3owners/no native pixel-state errors/clean process exits.673Python tests and29damage-state checks per architecture PASS. Both-policy qualification refreshed;damage launcher read-only preflight and git diff --check PASS. Live SFC qualification/appearance still pending. Damage remains opt-in. No commit/push requested.
- All four sponsor runs normal-exited with unchanged original hashes, but used process-exit reclamation/controller8 rather than in-process clean hook unload; same in normal controls. Do not call hook restoration verified for those runs. Keep parked cold launch issue parked; preserve unrelated windows-memory-audit.md.

## PREVIOUS CHECKPOINT — Run286 reversible damage layer prepared

- Sponsor authorizes implementation; damage can reverse. Current-state tiers, repairs/removal, independent owner state and shared cached geometry/materials implemented. Damage display remains DEFAULT OFF (`-DamageTextures`). No gameplay checkout yet; no alpha completion claim.
- [Run286 implementation/test record](runs/2026-11-03-codex-live-damage-layer.md) describes neutral state, source accessor restriction, version3 coherent transport, original versus derived UVs, original image provenance, black cutout and documented Remix decal submission.19,110actual F-CA UV pairs match exactly; rendered undamaged/heavy/repaired snapshots visually verified.
- Native/CPU builds pass and673Python tests pass. Actual600frame ExtraFrame damage and Strict/ExtraFrame damage-off GPU insertion fixtures pass with3owners/two assets, no native pixel/state errors and clean exits. Earlier failed attempts retained, not promoted. Renderer/library preparation is outside SFC callbacks.
- IMPORTANT: all transport consumers must be rebuilt together; the output receiver's old version2 snapshot reader initially rejected all version3 outputs. It is now rebuilt and the complete insertion fixture passes. No matching rules relaxed. Initial extra-UV shared-memory reservation corrected.
- Live source uses a bounded read-only equivalent of simple simulation+0x88 accessor code and requires agreement with native model arguments. Complex getters unsupported; validate real gameplay before calling this qualified. SI lighting retains existing PROVISIONAL primary×SI policy, not a proved native equation. Original geometry/UV/images and appearance settings unchanged.
- Bounded evidence compaction recoverable/hash verified; see Run286 archive receipts. Leave all code/docs unstaged/uncommitted; preserve unrelated windows-memory-audit.md. Parked cold-launch issue remains parked. Read-only damage launcher preflight PASS; no game/renderer started. Next: sponsor damage checkout, then analyze source agreement/repair/camera behavior.

## PREVIOUS CHECKPOINT — Run285 renderer-interface exposure reviewed

- Sponsor asks how much work improves reusable D3D9 interface versus Remix compatibility and wants enough exposed/documented for other developers. Source review only at91627e5; [current interface guide](reconnaissance/2026-11-03-renderer-interface-exposure-audit.md) maps source symbols, qualified capabilities, backend coupling, gaps and smallest follow-up. README links it. No runtime/protocol/settings/build/gameplay changes.
- Reusable: semantic geometry/images, owner epochs, simulation tracking/camera, decoded scene/D3D9 submission, synchronization and native replacement. Renderer-specific: derived Remix texture conventions, USD/material notification, light conversion/SDK, runtime config/startup. Shared benefit but coupled implementation: parallel asset preparation/prewarming/early receiver. No evidence-based percentage of effort; do not invent one from line/file counts.
- Important exposure gap: D3D9 draws carry primary geometry/textures with fixed-function lighting off and secondary stage disabled; richer material/light state goes separately to Remix. Raw native light bank is SDK-free but needs SFC interpretation. Damage observer data is NOT in production live protocol yet. Existing live rows/launch/session APIs are not a stable public plugin SDK. Another backend needs more than DLL substitution.
- Current native replacement uses per-owner physical hull depth/coverage, not old union-only mask. SFC-07/renderer boundary gate staysOPEN; next packaging should wrap existing decoded scene/backend operations and explicit output meanings, not add redundant formats or a new engine. Source/window-specific APIs remain in their adapters; D3D12 needs independent transfer qualification.
- Sponsor notes damage-state changes as future enhancement triggers: preserve raw/current selector, family, severity, source/owner/revision and previous/current transitions when implemented. No per-hit position/weapon attribution proven; do not fabricate hit events on initialization/reentry or assume monotonicity. Current task remains narrow companion/blend/first-use work before damage display. SFC-23 cold first-launch issue PARKED. Documentation changes unstaged/uncommitted.

## PREVIOUS CHECKPOINT — Run284 real damage observation qualified

- Sponsor ran `damage-20261104-031410-704610` (Nov3local). Decoder DAMAGE_LAYER_OBSERVED/no issues;206records/0drops/0faults-busy-capacity,10hook bytes restored/0active callbacks, normal exit/host0/client+launcher unchanged.105600B trace+755484B mapping; whole folder1,144,291B. Gameplay visual behaviour not separately confirmed.
- F-CA light25.076s/scalar0.14166665/IDs8+11; medium42.871s/scalar0.375/9+12; heavy53.788s/scalar0.70833337/10+13. All uniquely joined to standard original damage/SI pairs by same-process resource table.19secondary state changes, family0, material0x23/white/0.3/1/0. KFF scalar only0.02564, no damage pass expected. Do not assume monotonic damage: one small selector decrease captured.
- One fresh damage mapping3493positions/6370triangles/19110corners. Positions, face normals and corner index/normals identical to prior fresh FCA capture; ALL19110UVpairs differ; group0.33opaque polygonword5differences unqualified, not geometry differences. Mapping checksum/finite/index pass. Secondary list retained across all severity changes; cache mapping, update state per owner.
- Token3009 directly proves first-use ordering: primary25.073375s before first secondary25.0764057s; model-entry secondarynull and returnpopulated. Current primary insertion cannot use a snapshot not yet constructed. Next offline work: qualify original companion/blend arithmetic and prepare faithful damage mapping before insertion or explicitly handle first unprepared invocation; do not silently use stale state or rebuild hull perhit. No repeat discovery needed for standardFCA relationships.
- [Run284](runs/2026-11-03-codex-damage-observation-review.md); localrun284/damage-review.json+geometry-comparison.json. Damage Remix display not implemented. No source/settings/game changes, staging/commit/push. SFC-23 post-restart20second first-launch issue remains PARKED by sponsor.

## PREVIOUS CHECKPOINT — Run283 focused damage observation prepared

- Later investigation parked as SFC-23: sponsor reports roughly20second first-launch SFC hang after almost every PC restart. Do not investigate now or assume prior Defender/renderer cause. When reopened, prepare timing before restart and compare first/second launches with identical settings, separating game/integration/renderer startup. Damage observation remains current.

- Sponsor authorizes observation preparation. Separate `tools/damage_probe/start_damage_session.ps1` uses copied SFC and native drawing only, no Remix replacement. Familiar F-CA skirmish, let hull damage develop, brief camera rotation, exit at two beeps after90tactical seconds. Same120second tactical-entry/285second workflow limits; no broad survey or new renderer.
- Reuses existing nine-hook early observer/lifecycle registry and supervisor; compile-time `SFC_DAMAGE_PROBE` adds the already-characterized polygon wrapper. Model scalar/family/list changes, live temporary material words and18resource-table IDs copied during callbacks; four immutable secondary-mapping snapshots include original positions and separate damage corner UVs/normals. Worker-only file output, try-locks/fixed storage; originals called unchanged.16MiB metadata/four2MiB mappings; capacity loss is partial evidence, not a functional hull cap.
- Native36checks/injected27checks,14damage decoder tests and22early Python regressions pass. Ten-hook restoration, copied stack material, exact UVs, native return/LastError/SSE, pointer reuse and unrelated wrapper forwarding checked. Normal nine-hook native/injected profile regression PASS. Damage fixture `damage-20261103-201321-468321`: error null/normal exit/client+launcher unchanged/host0. Local hash-pinned qualification/preflight is authoritative; no SFC gameplay or damage-display acceptance yet. Normal runtime/settings remain unchanged.
- Pure-black damage transparency is established from sponsor authoring experience; no further proof of that intended behaviour is needed. Ordinary hull black remains opaque. Raw manager words are NOT a complete downstream blend-state receipt. Resource associations/first lazy mapping ordering are this run's focus; exact native companion/blend arithmetic remains qualified separately.
- [Run283](runs/2026-11-03-codex-damage-observer-preparation.md), [probe](reconnaissance/probes/DAMAGE-LAYER-001.md), [workflow](../tools/damage_probe/README.md). Next: sponsor observation, analyze fresh damage state/mapping/material joins, then implement damage display with first-use ordering addressed. Changes unstaged/uncommitted; unrelated windows-memory-audit.md preserved.

## PREVIOUS CHECKPOINT — Run282 damage layer identified; observation gap narrowed

- Read-only investigation authorized. Eighteen original damage BMPs (three severities, standard/starbase/organic families, companion pairs) acquired by tModel0 initializer. Model render0x0042E4B2 uses third argument to choose severity and fourth for image family; second list model+0x18 receives separately generated planar corner UVs. Known secondary wrapper return0x0042E626. Temporary damage material pointer stored manager+0x558 may be stack-backed: copy values during callback only.
- Current fresh geometry capture explicitly admits only primary caller0x0042E55D. Secondary suppression recognition is not secondary geometry/material capture. Damage state must be per-owner while mapping/assets may be shared. Existing primary insertion occurs before the first lazy damage-list construction: first-use readiness/source-frame ordering must be qualified, not assumed.
- Sponsor says overlay with pure black transparent. Images are24-bit/no stored alpha; exact native colour-key/alpha-test/blend and companion contribution remain unqualified. Do not apply a global black-key to the intact hull or invent opacity semantics.
- Reviewed100available historical CSVs:50contain26365model samples, recorded damage-selector argument always0, no secondary-wrapper rows. Sampling does not establish absence of damage. Run172 summaries do not join the damage producer or recover excluded payloads. Verified1729bounded instructions against pinned PE plus18resource acquisitions/file hashes/headers.
- [Run282](runs/2026-11-03-codex-damage-texture-investigation.md), [path/next observation](reconnaissance/damage-texture-path.md), [metadata](reconnaissance/evidence/20261103-damage-texture-path.json). No game, hooks, runtime code or configuration changed. Normal radius2/ExtraFrame baseline retained; no commit/staging.
- Next: prepare narrowly bounded existing-hook model-arguments/selected-material/secondary-UV observation; qualify native blend path and initial mapping readiness, then one damaged-hull checkout. No broad rediscovery or break-model rollout.

## PREVIOUS CHECKPOINT — Run281 visible weapon lights; radius2 baseline

- Sponsor: no visible light at radius0.05, visible at1.0, fairly close to SFC at2.0. Slowing to game speed1 made photon-associated lights visible. Keep effects.enabled=true/radius2.0; intensity/color and scene/fill unchanged. Exact weapon-to-slot association and physical unit conversion remain unqualified.
- Latest052208run:5376observed renderer frames,850active slot observations,802state-change records/645053bytes; zero gaps/omissions/invalid/unstable reads. Orange-red tracks covered14–17native units in roughly0.11–0.13seconds. All active type5, slots2..6. Color alone is not weapon identity. [Run281](runs/2026-11-03-codex-effect-radius-and-moving-lights.md).
- Run280 Toolkit synthetic inspection opened visually; actual hardpoint burial/equal runtime scale not established. Temporary junctions removed after they slowed recursive evidence scans; target files retained. Reopening needs a nonrecursive project arrangement. [Run280](runs/2026-11-02-codex-toolkit-sphere-radius-inspection.md).
- ExtraFrame default; LightDiagnostics optional, CompletionDiagnostics off normally. Run278 records37native checks per architecture,104focused Python checks and both600frame GPU fixtures. Sponsor authorizes publication; README Video2 added. Exclude unrelated windows-memory-audit.md and generated/private evidence.
- Next: retain visible-light baseline; qualify specific weapon/light ownership only where needed for per-weapon enhancements. Historical Run279 invisible-light result is superseded.

## PREVIOUS CHECKPOINT — Run279 effect submissions confirmed; visible illumination unresolved

- Sponsor041835two-ship(KFF/FCA)reportsno visible lights. ActualSDKrecorder5353frames/1046active/0gaps-invalid-unavailable-omissions;effectteardownremaining0,normalexit/controlledunload/clientunchanged. Allactive type5 slots2/3/4,fourRGBcolours.26continuousslotperiods median0.766s,max1.684s,minoneframe;notindividualweaponlifetimes andnotalloneframeshort. Capture/submissionworks;visiblelightNOTqualified.
- Recheckedaccepteddisassembly:EDI=bank+0x28;type5comparesfieldwithabsvertex-lightXYZdistancebeforezeroingresponse. Spatialrange,notseconds;animatedrange5→4.6665→4.3347withconstantRGBobserved. Range0.007–20,median3;adapterrecordsbutdoesNOTreproduceSFCspatialresponse. Nativeper-surfacearithmeticnotrayvisibility;internal-sourceocclusionplausible,notproved. Physicalradianceconversionstilluncalibrated.
- Currentperformancecapturelacksfullcontemporaneousshipposesforlightperiods;don'tinferinside/hardpointsfrominitialposes or final8framecache. SDKsuccessnotpixelproof. [Run279](runs/2026-11-02-codex-first-effect-light-gameplay-review.md),localrun279/analysis.json/episodes.json/type5-response.txt. Read-onlyanalysis;no source/config/gameplay/commit.
- **Next:** bounded actualvisible-contribution/occlusion/brightness check withretainedgeometry andmatchedposes orknownexteriorsourcefixture;joinrenderedpixels andactualSDKcalls. No guessedtimers/extensions/hardpointoffsets,nonewfullsurvey. EffectintegrationPARTIALuntilvisiblecheckoutpasses.

## PREVIOUS CHECKPOINT — Run278 native effect lights enabled; first gameplay checkout ready

- Sponsor authorizesintegration. Existing full-rate nativebank→ordinaryD3D9host→supportedRemixspherepath enabled via effects.enabled=true;ONLYlightingvaluechange vsacceptedconfig. Scene0/1/projectfill/materials/images/insertion/ExtraFramedefaultunchanged. Nativepos/RGB/gate/prefix/types1/5 supported;rangeNOTpower/radius. No newSFC hook/translator/rendererorperweaponinventedlight. Shape/brightnessprovisional.
- Optional -LightDiagnostics records actualsuccessfulSDKdraw-submissionparameters withoriginalbank/frame/QPC/configgen viafixed111680B/16cellstore at16187392insideexisting16MiB IPC. Preallocatedrendererscratch,nofile/allocation/wait;separateworker emitsmeaningfulchanges,max4MiB,gaps/omissionsreported. Offnormally,no worker/files/payloadcopies. Stopdrainsrenderer/service thenrecorderbeforemappingrelease. Notfinalpixel/presentationACK;joinnativegateforactualinsertion.
-37nativechecks/arch inclnewtrace-layout/actualarguments/on-off/motion/prefix/stale/malformed/teardown;104PythonPASS. Strict024041diagOFF/ExtraFrame024157diagON both600frames/threeowners/twoassets+shared passcolour/depth/text/state/exit/ownedremaining0. Effectcounts585/292active/302changes and601/300/310;invalid0/unavailable0/remaining0. Trace601records311563B,0errors/omissions;300actualeventsposition/radiance/range/radiuschecked(error0),20fixturepositions. Notgameplaybrightness/spectrumproof.
- HostDCCE358A...6025FD. Cohortqualificationrefreshed. Nativeobserverqualificationreranactualworkerchecksafteronlyrun_return_game.py argumentchange;nativeobserverbinaryunchanged. Read-onlynormaland-LightDiagnosticspreflightsPASS. [Run278](runs/2026-11-02-codex-effect-light-integration-checkout.md),localrun278/summary.json+trace-comparison.json. No SFC/securitychange/stage/commit;unrelatedmemoryauditpreserved.
- **Next:** existing start_native_multiship_session.ps1 -LightDiagnostics (ExtraFramedefault). Familiarweapons/impacts/cameratest90s,normalexit;lookforcolouredflashesonreplacementhullsandtimelyoff,normalHUD/shields/controls. Brightness/radius/per-slotsettingsinlights.toml;normalsettingsfrozen. Weaponfamilynames/shapes/fullbankcoverage/alphaacceptancependingactualevidence. No routineCompletionDiagnosticsneeded.

## PREVIOUS CHECKPOINT — Run277 ExtraFrame is default; evidence room restored

- Sponsor authorized cleanup/permanenttimingpolicy. Normal native multi-ship launcher now defaultsExtraFrame;Strict explicitoverride retained;CompletionDiagnostics staysopt-in. No renderer/appearance/testduration/framecapchange. README updated. ParserAST confirmsdefault;hostbyte-identicalEC6CB79A...CD37A4. Sourcequalificationrefreshedusingexistingunchangedrenderingevidence;actual read-only performancepreflight(noCompletionDiagnostics)PASS. No gameplaystarted.
-29olderclosed successful/partialtests generatedGPU DDS losslesslyarchived/allcontentshashverifiedbeforeremovalloosecopies. Qualification/buildpathsexcluded/recentstressandcurrentfixturespreserved. Originalcaptures/geometry/state/logs/config/rollback/traces/dependencies/gameinstallsuntouched. Before19,517,619,192B;after18,287,270,206B;reclaimed1,230,358,116B;headroom1,712,729,794B withinunchanged20GB. Normal544MiBreservationnowfits.
- [Run277](runs/2026-11-02-codex-cleanup-and-extraframe-default.md),localrun277/summary.json and perrun run277-dds-archive.json recoverymanifests. Compactorplans/verifiedarchivesretained. No blanketdelete/securitychange/stage/commit;unrelatedmemoryauditpreserved. **Next:** ordinary start_native_multiship_session.ps1 command needsneither timingflag norCompletionDiagnostics;existing90secondtestworkflowremains.

## PREVIOUS CHECKPOINT — Run276 ExtraFrame stress stable; zero deadline misses

- Sponsor accepts this configuration as stable enough to proceed and requests commit/push. Preserve explicit ExtraFrame as the accepted operating choice; no silent launcher-default change. Remaining findings below stay recorded without reopening the successful checkout.
- Commit-time check: ExtraFrame source/dependency qualification PASS,stageddiffclean. Full read-only preflight stops on evidence reservation,not source regression:19,517,613,449B counted of20,000,000,000B allowance plus570,425,344B next-run reserve exceeds by88,038,793B(about84MiB). Before another gameplay run,archive/reclaim completed generated evidence with provenance;no deletion or budget increase performed during commit. Local unrelated windows-memory-audit.md excluded from publication.
- Sponsor015803UTC(Nov2local)ExtraFramestressvisuallystable.63ownerrevisions/15models,all63insertedsometime,48sharedbindings.0deadline/stale/invalid/terminalfailures. After43startuprecords:4040insert/2acquired-but-notinsertedrecords(owner27/newassetinterval51.74s),notuniversalzerofallback. PriorStrict96timeouts/72owners17models;workloadsnotidentical.
-54poststartupreadytimestampswouldbelaterthanStrict16.667ms;ExtraFrame33.333msallowsactualreadinesswithoutfixedfullframewait. Medianage18.847ms vsStrict19.026ms,p9923.649vs25.535ms;queue1,rollingage~18–20ms,nobacklog. Supportsheadroomexplanation,notinput-to-photonbenchmark.
- Wholegamepresentationhitchesremain:max82.066msincl62.395ms BEFOREnextrecordedsource start;others81.181/64.149mswithsuccessfulinsertions. Exactbetweenframecauseunobserved. No materialretries/pending/rejects/partial/hullomissions;onepreparedDomeadoption. Normalgameexit/controlledunload/controller0/renderer0/ownedremaining0/clientunchanged.
- [Run276](runs/2026-11-02-codex-extraframe-stress-comparison.md),artifactrun276/comparison.json. **Recommended:**keepusingexplicit -TimingPolicy ExtraFrame forcheckouts;launcherdefaultNOTchanged. Residualnewassetmembershipandbetweenframehitchesseparatefuturework. Read-onlyreview/no source/config/newtrace/stage/commit.

## PREVIOUS REVIEW — Run275 stress runs with72 owners; deadline stability still partial

- Sponsor235349stress completed90.228s:72ownerrevisions/17uniqueassets/55shared,all72insertedsometime,0assetreject/partial/hullomissions. Materialretries/warnings/pending0;Windowsreplacementactive,noactualdenialthisrun. Oneprepareddomeadoption,norecreation. Normalexit/controlledunload/controller0/renderer0/ownedremaining0/clienthashunchanged. Not72simultaneouslyvisible/allmissioncoverageclaim.
- Firstgatecommit0.955s fromfirstrecord/0.922s fromfirstprep;initialuniqueadmissionscontinue4.607s,late43.039–50.695s. Don'tmisread63.11s selectedpreparation includingmenu asconversioncost.
- After52startupnativeframes,3856insert/96timeoutframes(2.43%).46episodes,max10consecutive/286ms near52s;73misses45–55s,11also30–40s.94/96readyAFTERStrict16.667msdeadline(medianlate0.494ms);2readyontimebuttimeoutnotfurtherisolated. Typicalinterval22.298ms(~44.8FPS),p9929.404ms. Queue1/noinvalidstaleidentity/terminalfault. Timingheadroom/outputdeliverybottleneck,notprovedmaterialdenialorall-validationrejection.
- Separate104.821/65.843ms presentationhitches at32.584/35.618s include68.267/41.191ms BEFOREnextsource-frame start. Can'tattributetheseentirelyinsertionwait;exactcauseunobserved. Source-timingdiagnosticringpartial,gaterecords0drops. [Run275](runs/2026-11-02-codex-seventy-two-owner-stress-review.md),artifactrun275/analysis.json.
- **Recommended next:** same stresswithexisting -TimingPolicy ExtraFrame tocomparedeadlineheadroom/stability/latency,nocodechangeauthorizedorperformedhere. NotFPSfixpromise. Ifneededisolate existingrender-workerGPUadmission/finalization andbetweenframehitches;noautomaticnewtrace. Leaveassets/settings/sourceuntouched,nostage/commit.

## PREVIOUS IMPLEMENTATION — Run274 five-second material shutdown removed; stress checkout ready

- Sponsor authorized removal. PermissionError publication remains pending indefinitely during active session,retains last accepted materials,coalesces existing stage-set/libraryflag,doesn't block other assets or base/transform/outputdelivery. No sleep,newworker,refreshcap,rendercallbackIO. Five seconds is one warning percontinuous episode only. Counters and single capped last-error record distinguish operation/asset/error;finalstatuspending/duration recorded,notGPUconsumptionACK. Other serious failures still propagate;normalstop/cancelunchanged.
-80focusedregressionsPASS inclsimulated24hourdenial/latestgeneration/release/recovery/independentasset/nonpermissionfailure. Actual Strict225158fixture injects256denials over6.984s,recovers7.078safterfirstdenial,onewarning;600frames/threeowners/pixels-depth-text/state/exitPASS,pending0/partial[]/ownedremaining0. OrdinaryExtraFrame225256also600framePASS,retries0/warnings0. No normalinjectionsettings.
- Cohortqualificationrefreshed;read-onlynormalgameplaypreflightPASS. [Run274](runs/2026-11-02-codex-nonfatal-material-retries.md),artifactrun274/summary.json. WindowsReplaceFileWfixretained;appearance/clientunchanged,noSFC/securitychange/stage/commit. **Next:** same start_native_multiship_session.ps1 -CompletionDiagnostics,sponsorstresscheckout. Genuine filesystem failures remain reportable;no universal immunity claim.

## PREVIOUS IMPLEMENTATION — Run273 Windows material replacement implemented; stress checkout ready

- Sponsor authorized standard Windows replacement fix. `material_library.replace_material_file` uses ReplaceFileW flags0 for existing libraries;first creation ordinary rename. Both master publication and progressive per-asset USD stages use it. Complete writes/content/paths/logical master timestamps/appearance unchanged. Method recorded in revision receipts. Lazy cached API/supervisor only;no rendering callback IO or new waits/workers.
- Read-only/link rejection,long-path/UNC support,exact WinError propagation.1176/1177 missing destination restored from completed pending file then original error reported;unknown old files untouched.8new Windows cases include actual bundled USD reader,shared mapped reader,real non-delete-sharing denial/retry,partial-error injection,read-only,long paths.77targeted regressions pass.
- Strict delayed224357 and ExtraFrame immediate224533 each600frames PASS,threeowners/twoassets/sharedmesh,0pixel/state errors,0publication retries,two/one ReplaceFileW master exchanges respectively,normalexit/ownedremaining0. Host byte-identicalEC6CB79A...CD37A4. Cohort qualification refreshed;actual read-only normal gameplay preflightPASS. [Run273](runs/2026-11-02-codex-windows-material-replacement.md),artifactrun273/summary.json.
- Existing five-second terminal retry policy UNCHANGED,as this request selected replacement method only. Nonfatal/coalesced enhancements still proposed separately. True no-delete-sharing lock still rejected,not security bypass. No Defender changes/SFC launch/stage/commit;prior dirty work preserved. **Next:** same start_native_multiship_session.ps1 -CompletionDiagnostics,sponsor fleet/fighter stress test. No claim this eliminates every possible file denial.

## PREVIOUS REVIEW — Run272 gameplay fast; second run repeats unchanged material publisher failure

- First223035run: sponsor fast/one tinyblip,notfullstress.26ownerrevisions/ninemodels,all26inserted,hullomitted0/materialretries0/oneprepareddomeadoption. Firstgatecommit0.965s fromfirstgaterecord(0.593s fromfirstprepspan).4746/4805framesinserted;54startuporiginalframes thenfiveisolatedoneframetimeouts,longest36.692ms. No growingoutputqueue(max1). Don't equate headerperownercommits withframecommits or diagnosticringlimits withfunctionalcapacity.
- Normalfirstexit/controllerunload/ownedremaining0/clienthashespass. Source-timingdiagnosticcoveragepartial/saturated;gate0dropped. [Run272](runs/2026-11-02-codex-prepared-dome-gameplay-review.md),artifactrun272/review.json.
- Second223621run: sponsor confirmsenhancedmaterialsappearedquickly;laterfailedknownfive-secondmaterialpublicationpolicy. PositiveinitialdeliveryseparatefromoverallFAIL. Renderer0/ownedremaining0/normalgameexit/clientunchanged;controller8targetexitedbeforecontrolledunload,notfullyqualifiedcleanup. No normalReplaceFileWfixwasactive. Don't claimproposedfixfailed.
- Read-onlyreview/noimplementation/config/commit/stage. Next:Run271proposedpublisherfix/nonfatalpendingupdatehandling afterauthorization;fullstresscheckoutpending. Do not repeatstartupdiscoveryorchangeappearance.

## CURRENT INVESTIGATION — Run271 material publication investigated; solutions proposed, normal source unchanged

- User away: investigation/proposals only. Exact bundled ArchOpenFile reader reproduces Path.replace Windows5 four times, release permits exchange. DELETE-access/share-all opens succeed during reader lifetime: do not repeat missing-FILE_SHARE_DELETE claim. Strong reader/replacement compatibility mechanism, not identification of historical live holder or Defender attribution.
- Supported ReplaceFileW flags0 succeeds4/4 held-reader controls, preserving new bytes/logical timestamp and old-reader bytes. Artifact-only normal-host delayed Strict fixture131305 runs600frames/threeowners with0publication errors(two exchanges10.451/12.291ms),0pixel/state errors,normalexit/ownedremaining0. Generic pixels do not establish every enhancement reload; documented partial failure states need qualification.
- Recommend standard replacement for existing generated stages plus nonfatal/coalesced bounded pending enhancements instead of five-second workflow termination. Correct catch-all label/comment. Preserve original material bytes, revision timestamp, current assets and security. Do not use in-place writes or silently promote experimental POSIX rename(an anomalous readback occurred).
- [Run271 details, sources and next implementation scope](runs/2026-11-02-codex-material-publication-investigation.md). No production source/config/build/qualification changes, no SFC/newtrace/securitychange/stage/commit. Run270 normal gameplay checkout remains ready and all prior dirty work preserved.

## CURRENT IMPLEMENTED BASELINE — Run270 requested dome and hull fixes implemented; gameplay checkout ready

- Normal startup publishes immutable1920B environment store at scene-map8192 before host launch. Session/game/producer/config digest/shape/checksum checks; bounded exactDDS cache in counted d3d9-proof/environment-cache. Create actual configured project dome via supported API before private warmup/readiness;drain existing query with cancellation/liveness. Pending handle adopted only on validated exact live row/shape;missing observations cannot draw it;changed config retires it. No asset-SHA/bootstrap dependency/gamecallbackIO. [Contract](reconnaissance/prepared-environment-contract.md),[Run270](runs/2026-11-02-codex-prepared-dome-and-hull-capacity.md).
- PhysicalHullDepth uses scene_capacity::Owners(current256),not32. Nonfatal coverage admission BEFORE D3D9 colour/member authorization. Overflow/resourcegap omits affected owner only;others continue,nextframe recovers.797actualGPUchecks include256unique ownerpixels/transforms/sharedmesh,overflow/recovery. Not256complexshipFPSclaim.
-121Pythonpass incl13realIPC/cache cases;14nativepacketcases/perarch;39loadedlightchecks/perarch;existingdirect/composition/submissionpass. HostEC6CB79A...CD37A4. Strict delayed122500/ExtraFrame immediate123114 both600frames PASS pixels/depth/text/state/cleanup,threeowners/twoassets/sharedinstance. Prep72.969/16.235ms BEFOREready;firstlivequery7.509/8.120ms,not totalappearance. Oneadoption/no projectrecreation/hullomitted0. Acceptedsettings/clienthashunchanged/effectsoff/noownedprocessleft.
- Cohortqualificationrefreshed/requiresprep-adoption/fullcapacityGPUevidence;actualread-only gameplaypreflightPASS. **Next:** existing start_native_multiship_session.ps1 -CompletionDiagnostics,carrier/fighter checkout;loading/camera/shields/text/laterarrival/normalexit. No SFC started here.
- SeparatematerialpublicationWinError5/five-secondfatalpolicy REMAINS OPEN/unchanged. Otherfileopensnotguaranteedfast. Currentprojectdome qualified,not unknownnativeDome/customHDR/device-lossuniversalcoverage. No Defender change/appearance tuning/proxydeployment/staging/commit.

## HISTORICAL CHECKPOINT — Run269 supported dome reuse prototype; publication denial remains separate

- Isolated pre-effect host variant reuses exact160B white dome at stable content path; optional actual configured project-fill CreateLight before private startup/fence,then transfers SAME handle/row/shape into DirectLights cache. No recreation/livefileopen for unchanged dome. Existing public API,not new loader/runtime patch. Current source/normalhost4FB1...unchanged/effectsoff. [Run269](runs/2026-11-02-codex-dome-resource-preparation-prototype.md).
- Six standard3owner/twoasset/sharedinstance fixtures: stable-delayed062238 PASS; prepared-immediate062721 PASS; prepared-delayed063837 PASS afteronepublicationdenial. Three prepared-delayed062525/062924/063328 fail LATER materialpublication. All prepared firstlivequeries6.075–7.869ms/prep14.541–70.511ms beforeactivation. Actualearly/live808Bshapesequal/noliveprojectrecreation. Allacceptedappearance/rtx.confbytesidentical. Fullresults inrun269/summary.json. Not totalappearance timing or universal reliability claim.
- Precise publisher issue: WinError5 accessdenied at pending.replace(active mod.usda),not established32sharingviolation. Existingcatch-allPermissionError calls it sharing-busy/fatalafter5s.32retained/93retries inonecase,39another,one recoveredfinalpass. CPU-only100exactpublishercalls0errors/63.318ms. Neither Defender norUSDmappedfilecauseproved forthisrename. OwnedGPUmappingquery0matches;RestartManagerowners[] inlasttrial,notproofnolocks. No morediscoverytrace requested.
- **Next:** promote supported actualenvironmentprepare/handletransfer with explicitconfig/sessionidentity/lifetime andfocusedcancel/mismatch/devicechecks;don'tuseunsafeprototypepacketdirectlyasproductioncontract. Currentprototypeonlyconfiguredwhiteprojectdome,notallHDR/nativeDome/tuning. Keep source qualification/pins coherent. Separatelymake temporarymaterialpublicationpendingnonfatal/explicit boundedretry,withoutchangingmaterialcontentorhidingfailure. Investigaterename before changingUSDpublicationmechanism. Hull32stillmustfixbeforefleet. No launcher newlyqualified, no normalruntimeedit/usergameplay/securitychange. Noownedprocessleft. Unstaged/uncommitted.

## HISTORICAL CHECKPOINT — Run268 Defender file-open reply wait directly attributed

- Sponsor v2 trace-20261102-053522 saved70,994,861B/7.643s/noeventsorbufferslost. Host21312/runtimeworker10256 blocks3060.2391ms in CreateFileW/NtCreateFile → FLTMGR post-create → WdFilter → FltSendMessage. Reply MsMpEng17464/TID21960 → MpRtp/fltLib → FltpFilterReply → KeSetEvent. DIRECT kernel attribution, not filename inference. [Run268](runs/2026-11-02-codex-dome-defender-wait-attribution.md).
- Independent rawswitch6496683603688..6496714206172/offCPU3060.2484ms matches blocked+9.3µsready. Overlap2834.436ms of2843.615ms firstlivecompletion(99.68%). Rawglobalcoverage785983switches/268813inside. No GPU-work/asset-service/CPU-starvation explanation for this wait.
- Historical pre-effect renderer unchanged. EarlierRun256 alreadyshowsdomewait. Profile lacksFileIOfilenames: exactpathnameNOTindependentlycapturedhere;prioruser-modesamplesidentifydome on corresponding path. ExactDefenderrule/cache/scanreasonunknown,notmalwareclassification/policychange/NTFSproof. Othermaterialsharingerrornotattributed.
- Native fixture053525600frames/8owners/pixels0/stateerrors0/GPUjob0/remaining0. Finalknown3ownervs8assetdiagnosticcheckreportsmismatch;notproductionqualification. Source200033. No newgameplay/traces/symbolsdownload/securitychange/productionedit. Cachedlocalsymbolsonly.
- **Next:** supported immutable/content-identified environment reuse plus actual Remix resource preparation/retention BEFORE live-frame admission;explicitcompletion/cancellation/configidentity. Don't merelymoveunverifiedopenearlier/CPUread/trianglewarmup/extendguards/disableGI/Defender. Immediate+delayedstandalonequalificationbeforefleet. Hull32stillopen/effectsoff. Evidence/analyzer/rawstacks run268;unstaged/uncommitted.

## HISTORICAL CHECKPOINT — Run267 diagnostic trigger fixed; actual Windows wait trace still pending

- Sponsor trace-20261102-052802 has NO ETL: trace_saved=false,missed pre-activation window. Ready clock was later than fixture idle start; accepted at ready age57.561s, before58s trigger. This is our diagnostic defect, not a Windows root-cause finding. [Run267](runs/2026-11-02-codex-dome-trace-trigger-correction.md).
- Sponsor standalone052806 GPU first-live query2609.104ms;600frames/eightowners/zero nativepixel mismatches. Supervisor final3owner expectation remains incompatible with diagnostic8asset layout. Completion wait reproduced, exact file/component NOT observed in this attempt.
- Same start_dome_wait_trace.ps1 now invokes trace_dome_wait_v2.py. Wrap original warm_start.activate in DIAGNOSTIC supervisor: synchronous successful WPR start BEFORE original activation, identical arguments/return,7s postactivation capture/initial12s watchdog,stop worker drained/owned only. No estimated readiness clock, source hook or new IPC.7focusedtests+PSparser pass. Prior script/receipts preserved.
- **Next:** sponsor repeats SAME command in existing Administrator PowerShell. Current Codex token lacks required admin access;actual ETL pending. No SFC actions/security changes/symbol downloads. Inspect exact wait/reply stacks and coverage;don't assert Defender/filelock or implement guessed warmup. No normal rendering/config changes or owned processes left. Effects off/hull32 open. Unstaged/uncommitted.

## HISTORICAL CHECKPOINT — Run266 exact pre-light renderer comparison; Windows wait attribution needs admin trace

- The isolated no-effects renderer is byte-identical to recorded Run260/Run256 normal host B0A157DE...A0E16D3C. Same dome wait was directly recorded in Run256 before effects. It is not a newly introduced effect-light regression. Whole historical harness not rolled back. [Run266](runs/2026-11-02-codex-pre-light-dome-comparison.md).
- Historical renderer/loading-inputs/runtime/header hashes, image/quality/material/rtx.conf match Run260. Existing parsed light configuration also matches after removing disabled effects sections. No normal source/appearance/runtime/security changes.
- Three unsampled delayed eight-capture trials: fresh+early read first live query8.522ms; fresh without early read fails4.985s; hard-linked identical old image+early read9.535ms. First/third later fail real material atomic publication sharing-busy5s. All partial, not qualification passes. Single trials/cache differences do not establish cause or cure. No production hardlink/warmup fix.
- Pinned NVIDIA public source owns/copies dome filename before asynchronous command-worker resolve/preload. Temporary string dangling-pointer explanation unsupported. Exact Windows filter/file-lock cause remains unknown, not proved Defender.
- **Next:** existing Administrator PowerShell must run artifacts/player-replacement/run266/start_dome_wait_trace.ps1. Current tool token not Administrator. Narrow existing WPR wait profile, starts ready+58s before activation60s, stops accepted+7s/hard12s;256MiB circular/128MiB final;150s observer. Passive receiver log deliberately NOT stop trigger. No SFC launch or security change/download. Syntax/profile/trigger/parser checked. Inspect exact blocked-thread wait/reply stacks before choosing fix. No owned processes remain. Hull32 defect still open/effects off. Unstaged/uncommitted.

## HISTORICAL CHECKPOINT — Run265 recent-edit comparison; dome-file blockage reproduced without effect adapter

- Started with recent edits per sponsor. Isolated current-minus-effect-adapter source/build only,not full historical rollback. Normal source/host4FB1C907...D7550C/appearanceunchanged;effectsfalse. Replay8actual captured model families from failed044108withsyntheticidentity/camera. Current045318/noeffects045458completed600frames/8owners/2zero-mismatchpixeldepthtextchecks/GPUjob0,firstlivequeries8.001/8.643ms. Fouracceptedappearancefilesidenticaltofailedgame. [Run265](runs/codex-run265-recent-edit-startup-comparison.md).
- **Reproduced:**60sdelayed current045940andnoeffects050309bothhitfirstlive5squeryguard. Existingboundedworker sampler findsdxvk-cs repeatedlyNtCreateFile/CreateFileW/UCRTopen same160bytewhiteDomeDDSf5d105...1e062:24samples/4.879s,current;23/4.443s,noeffects. Effectadapter NOT necessaryforfailure. No newbroadtrace/securitychange/SFCrun. ExactWindowsfiltercauseunproved;sampledspansarenotuninterruptedsyscalltiming. OriginalfileArchive/notCompressed.
- Immediate8ownerdiagnosticsupervisorfinalcheckexpects3owners/sharedassetandreportscardinalityerror;nativefixture/GPUjobsactually0andpixelscomplete. Do NOTrenewqualificationfromtheseextendeddiagnosticruns. DelayedcasesrealGPUjob1,notthatcheck. Samplingperturbsperformance;oldunsampledgame/Run256corroborateissue.
- **Readinessgap:**triangleprewarmrunsbeforeactivation;acceptedDomecreated/drawnonlyfirstliveinput. Needprepareactualconfiguredenvironmentbeforeliveadmission/retainresource/qualifyreadiness,notsimplymove5stimeoutearlier/disableGI/increaseguard/fixedframewarmup. SourcecurrentlyNOproductionfix. Noownedprocessleft.
- **Next:** scopedconfiguredDome/environmentreadinessincrementusingexistingpubliclightpath,delayed8assetcheckout;separatehull32/fataloverflowstillmustfixbeforelargebattleretest. Effectintegration/emissionrecorderparked/off. Sourceunstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-11-01 Run264 first-live-frame completion timeout

- Latest044108UTC sponsor18carrier+fighters:no shipreplacement. Explicit `DIRECT64_FAILED offline GPU completion5s limit`,source48/slowid3,total4.996s/query3.494ms/service91.166ms/pause4.900s. Bootstrapreceived1;livecohort8instancesnevercompleted;gatecommits0. [Run264](runs/2026-11-01-codex-carrier-first-frame-timeout.md).
-28capturedassociations/8modelnames;8uniqueGPUassets+20sharedrefs,CPUprep0.786–22.779ms,retained50.75MB. NOT hull32exceptionthisrun;unfixedcapstillseparate. Nativepartial0/terminalreason0. Do notclaimhardwarelimit/noassetscaptured/5sactualGPUexecution.
- Accepted effects.enabled=false. Existing scene0/1+projectdome appliedfirstliveframe;uniformwhite160byteDDSsameknownRun256command-threadfile-openlead. Currentrecorderdoesnotattributeworkerblock;do notassertsamecause/Defender/VRAM. No appearance changes.
- Normalgameexit/controller8(processreclamation),proxyrestored/allcopiedcriticalhashesmatch/acceptedunchanged/noownedprocessleft. Renderer1realwaitfailure,notcleanupfailure. Sourceunstaged/uncommitted.
- **Next:** narrowfirst-live-frame runtime worker/completion investigation buildingonRun256lead+newtimings,notrepeatbroadgamecapture. No5sguardrelaxation/lightdisable. Fixseparatehull32beforelargefleetretest. Effectintegration/emissionrecorderparked/off;storagecleanupRun263retained.

## HISTORICAL CHECKPOINT — 2026-11-01 Run263 storage cleanup; hull fix still next

- Launcher recovery succeeded;subsequent failure was separate20GB/544MiB reservation. Consolidated1652oldclosed-generatedsupportcopies(360uniquecontents,3.135GBraw)into44.8MBverifiedcontent-addressedZIP with exactpath/hash manifest. Protectedqualification/buildreferences,currentdeps,rollback/configbackups,captures/logs/gameassetsandrecentstressrunsremain. Removed252.4MiBrebuildablesymcaches;originaltraces/symbols/analysis preserved. [Run263](runs/2026-11-01-codex-evidence-storage-cleanup.md).
- Aggregate19.540GB→16.032GB,about3.508GBreclaimed/3.968GBheadroom;20GBlimitunchanged. Archives plus restore helper/receipts inartifacts/player-replacement/run263. NoactivefileNTFScompression/securitychange/rendereredit. Before/after support-script delta includes concurrent symbolcache deletion;do notdoublecount.
- Actual native multi-ship read-onlypreflightPASS,allcurrentqualificationpinsretained. Effects.enabled remainsfalse. NoSFCstarted. Sourceunstaged/uncommitted.
- **Next:** correctphysical_hull_depth.h isolated32entry/fataloverflow;sharedsceneadmission256wasalreadyexpanded,buthelpermissed. Do notsendunchangedlargecarriertestmerelybecauselauncherpasses. Run262failure/recoveryauthoritative. Effect-lightintegration+emissionrecorderstillparked/off.

## HISTORICAL CHECKPOINT — 2026-11-01 Run262 carrier depth-cap failure; effects disabled pending integration

- Sponsor large carrier032754UTC run failed `DIRECT64_FAILED physical hull bounded submission`. Separate physical_hull_depth.h array32/throw was missed when scene capacity expanded256.33assetrefs/11unique/32drawnowners corroborate limit. NOT evidence of GPU capacity/light failure. Nativepartial0/terminalreason0;recoverable submission_changed24889separate. [Run262](runs/2026-11-01-codex-carrier-depth-cap-failure.md).
- **Scope correction:** sponsor authorized light preparation,not enablement. Accepted failed-run config had effects.enabled=true andhost4FB1...;do notcallitlight-freebaseline. Currenteffects.enabled=false,scene/GIunchanged. Preparatory wiring remains;explicit lightintegration+plannedemissionrecorderstillpending. PriorRun261enabledbydefaultwasamistake,supersededhere.
- Renderer1/receiver0/guardremaining0. Failedrunnerdeferredproxyrestorewhilegamealive;now noownedprocesses. Verifiedbackup/proxyhash,restoredtestdxgi,allcopiedcriticalfilesmatchpre-runmanifest. Recoveryreceipt run262;originalfailedreportunchanged. No controlledunloadclaimforprocessreclamation.
- **Next:** correctdepth/coveragehelpercapacitytoadmittedscene,nonfataloverflowpolicy,test33+largefleet/shared/newarrivals. Notyetimplemented. Do notenableeffects,changeappearance,claimhardwarelimit,orsendunchangedcarrierretest. Sourceunstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-11-01 Run261 transient SFC lights connected; gameplay pending

- **Sponsor follow-up:** integration checkout must also collect targeted light-emission data. Prepare opt-in bounded worker recorder before requesting the run;current launcher has aggregate counts only. Join original native records/gate/enables/position/RGB/range through activation/fade/off with source frame/QPC,actual Remix submission/config and available weapon/effect events. State-change/shortfullratebursts,existingcaps,no broad diagnostics/default overhead/manual timestamps. Do not claim this recorder is already implemented. See contract checkout section.

- Source type1/type5 slots2..63 captured once per native scene frame at existing first qualified wrapper before cohort wake-up. Position/RGB/gate/enable prefix follow SFC;no5Hz/two-owner restriction for effects. Existing scene0/1/projectfill persistence unchanged. Four raw source cells plus checked policy in18560spare bytes of existing16MiB mapping;nonewHook/callbackIO/SDK/wait. [Run261](runs/2026-11-01-codex-game-driven-effect-lights.md),[contract](reconnaissance/effect-light-bridge.md).
- Remix sphere proxy explicit,NOT recovered native physical shape. RGB×conversion/master×effect controls gives provisional radiance. +0x28range retained/validated,not treated as power/radius;native type5 special attenuation/shading not reproduced. Source position corroborated in9originalsamples,error4.166e-7. Exactframe/session/PID;missing/off/invalid input removes effects without stopping geometry or keeping stale weapon lights.
- Added[effects]/optional[[effect_lights]]slot overrides in same lights.toml. Existing3scene-light dictionaries/globalvalues match sponsorbaseline;materials untouched. Newdefault effects.enabled=true,intensity1,radius1. Oldconfigs without effects stayoff. Normalfreeze/explicit tuning behavior unchanged.
- Nativeeffect30checksperarch;91Python;existinghook82/core1216/membership193/flush12300/corner/lightobserver checks pass. Authoritative actualGPU Strict222413/ExtraFrame222607600frames/3owners passpixels/depth/text/state/cleanup,partial0. Effectactive292/300 over584/601updates,changes302/310,invalid0/unavailable0/remaining0. Synthetic light bank explicitlyfixture-only;notgameplayacceptance.
- Host4FB1C907...D7550C,currentlightingA85F4217...C59939. CurrentcohortqualificationrequireslightAPI/lifecycleevidence;receipts/preflightpass,noownedprocessesleft,noSFCstarted. Verifiedconvertedcopyarchivesretain20GBbudget;originals preserved. Sourceunstaged/uncommitted.
- **Next:** same native multi-ship launcher,fire weapons/take impacts and rotate cameras;normal early exit allowed. Tune effect strength/radius only after observation. Do not claim exactweaponfamilycoverage/nativefalloff oralpha lightingcomplete. Damage/breakmodels separate;Run260recoveryretained;dome preparation/pre-tacticalSuspendThreaddenialremainparked.

## HISTORICAL CHECKPOINT — 2026-11-01 Run260 recoverable replacement gaps retry next frame

- Implemented sponsor policy in actual coordinator: overlap passes through; changed owner/submission blocks only that owner/frame,other owners continue,next frame retries with resident assets. No session stop for these conditions. Already inserted pixels cannot be undone;later mismatched lists remain native for the affected frame. [Run260](runs/2026-11-01-codex-replacement-frame-recovery.md),[contract](reconnaissance/native-replacement-recovery.md).
- Terminal protections retained only for unwritable suppression argument,unexpected dispatch exception,failed GPU resource handling. Fixed96byte reserved-header schema1 records retry counts/lastidentity/firstterminalreason;unchanged wire sizes. Existing shutdown/disable stops remain. No new callback/IO/wait/refreshcap/material change.
- Present stops repeating stopped/current records;offline totals independently deduplicate source stamps and expose raw/repeated counts. Final runner report flags terminal stop as partial. Historical carrier reanalysis4395distinct/4338commits/714duplicates;exactoldbranchunknown.
- Actual component82checks incl retirement,otherownercontinuity,nextframerecovery,changedcaller,read-onlysuppressionfault. Core1216+membership193perarch/flush12300/corner tests;48Pythonpass. NewStrict215341/ExtraFrame215501600frame3ownerGPUchecks passpixels/depth/text/state,partial0,duplicates0,normalexit/noownedprocessremaining. Deliberatefallbackexercised,not100%admissionclaim.
- Rendererhost remainsB0A157DE...A0E16D3C;adapter/componentrebuilt. UserlightsF6CC60D4...68D4DD/rendering78177E1D...202C5unchanged. Cohort/lightreceipts/currentlauncherpreflightPASS. Verifiedconverted-copyarchivesretain20GBheadroom;originals preserved. NoSFCstarted. Changesunstaged/uncommitted.
- **Next:** same native multi-ship launcher,carrier checkout;normal early exit allowed. Verify retries instead of permanent stop,then move forward from Remix wiring. Alpha weaponlights/damage/breakmodels remain separate. No repeat broadtrace/loading redesign. ColdDome and pre-tactical SuspendThread denial remain parked distinct issues.

## HISTORICAL CHECKPOINT — 2026-11-01 Run259 carrier stress analysis

- Sponsor carrier213029: first insertion850.7366ms;29registry identities/12unique sharedassets,29catalogACKs,noassetrejects/invalidupdates.27ownerinsertionreceipts;last2FFTaccepted/drawnwithoutnativeinsertionreceipt. AssetCPU0.687–24.547ms/GPU0.006–4.144ms. [Run259](runs/2026-11-01-codex-carrier-stress-review.md).
- **Partial:** gate ends partial1/stop1. Last freshsource4395at78.284s;714laterlogrecordsrepeatcurrent/source/sequence/hashthrough90.190s. Codebegin-after-stopdoesnotresetcurrent,Presentcontinuesappend. Raw5052commit/11.9sagesmisleading;4395distinctsourceframes/4338commits. Ninepostfirstmisses(4initialsettling+5later).Terminalstopbranchnotrecorded;GPUresourceerrors0. Do not claimfullrunreplacement or12squeuebacklog. Sponsorreportsno long pause/no problems;nativefallbackmayconcealstop.
- One187.404mspresentationgapbeforeframe2187starts;coordinatorwaitmax17.008ms,not187msblockedgate. Causeunresolved. Advancingsourcep95frame18.879ms. Registry29admitted/7destroyed/162131offscreenupdates. Currentcoverageisnot29simultaneouslyvisiblephysicalhulls.
- Carrier normalexit/controller0/renderer0/hooksunloaded/proxyrestored/clienthashesunchanged/noownedprocessremaining. Timedcompletedrun,NOTearlyexitcheckout. Prior212923startupfailedSuspendThread/accessdenied5/thread30992,noresume failures;separatefromcarrierload. No runtime edits/newgameplay;Run258cleanup retained.
- **Next:** boundedterminalreason/frame/ownerreceipt+stop-awaretiminganalysis,thenfocusedcheckoutifneeded. No assetpipeline redesign,guardrelaxation,broadtrace orDefenderchanges. ColdDome remains pending. Sourceunstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-11-01 Run258 normal early exit cleanup

- Normal copied-game exit now interrupts startup/selection/preparation/tactical/removal waits and immediately enters cleanup, regardless of remaining observation duration. Exit monitor precedes relay polling; launcher receipt/process handle distinguish normal exit from failure. [Run258](runs/2026-11-01-codex-normal-early-exit-cleanup.md).
- Stop relay/service/workers before analysis and mapping release; retire controller only after confirmed game exit. Preserve proxy/config restoration, client hashes, GPU stop/cancel guards, crash/error reporting. Shortened evidence is partial duration, not a failed run. Pre-output exit does not demand nonexistent output; actual worker/GPU failures remain errors. Process-exit reclamation is not controlled hook unload.
- Ten focused exit tests plus5controller/13startup/5warm tests pass. Byte-identical host B0A157DE...A0E16D3C; same-renderer GPU evidence reused. No SFC started. Closed-run converted DDS archives retain exact hashes/recovery manifests to restore preflight reservation. Current user lighting changes preserved; no appearance changes.
- **Next:** same native multi-ship launcher; sponsor may exit normally whenever finished. Verify early exit and immediate relaunch in gameplay. Cold dome-image preparation remains pending. Leave changes unstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-11-01 Run257 subsecond gameplay; editable visual-profile relaunch fix

- Sponsor195450firstnativeinsertion882.0924msfromfirstnativeframe/864.3751msfromdiscovery. KFF+FCAacknowledged;CPUprep1.933/28.825ms. Afterfirstinsertionall5340recordedframescommitted,no subsequentfallback.9341ownerreceipts,zeroinvalid/unavailable/partial,allmapsreleased. Sponsorreportedunder2s;HUD/controlnotseparatelyreconfirmed. [Run257](runs/2026-11-01-codex-subsecond-gameplay-and-relaunch.md).
- Sponsorclarifieduncleanmeantnextlaunchblocked. Savedruncomplete:errornull,game/renderer/controller0,hooks/proxyrestored,clienthashesunchanged,noownedprocessleft. Existinginternaldisposalwarningsremain,notequaltohangingprocess.
- Read-onlypreflightreproduced`Native cohort inputs changed:tools/remix_runtime/config/lights.toml`. FixedPythonqualificationguard:onlylights.toml/rendering.tomlareeditable,validatedbyexistingruntimevalidatorswithcaps/schema/bounds;currenthashesrecordedactive_visual_inputs. Code/binary/evidence/placementpinsretainstrictchecks. Normalfrozen-session/live-tuningpolicyunchanged;user948B1415...EBE77EE2lightsettingspreserved.
- 6cohort+4profiletests pass,rebuildbyte-identicalB0A157DE...A0E16D3C,receiptsrefreshedfromretainedsame-rendererfixtures,actualcurrent-profilepreflightPASS. NoadditionalGPU/SFCrun. Sourcechangesunstaged/uncommitted.
- **Next:** samelauncherworksagain;noresetneeded. ColdDomeenvironmentpreparationfixfromRun256stillpending;onefastgameplayrunisnotuniversalstartupqualification.

## HISTORICAL CHECKPOINT — 2026-11-01 Run256 geometry memory implemented; dome environment open identified

- Protocol2assetmappingnowcarriesfinalizedneutralgeometry+textures,initialandlater. Sameparserchecks/bytes/provenance;noactive`scene.bin`ortexturepacket rereads. Existing16MiBbridge/startupticket/M1diskLiveChannel/GPUownershipunchanged. Pendingmapbudgetunchanged256MiB+headers,includesgeometry. [Run256](runs/2026-11-01-codex-memory-geometry-delivery.md),[contract](reconnaissance/texture-memory-contract.md).
- Added default-off bounded completion recorder:`-CompletionDiagnostics`launcher/`--completion-diagnostics`Python. Only>=100msorfailedwaits,64records+drops,query/service/pause+QPC/sourceframe;existing5sguardunchanged. Noautomaticworkersampler/newgamecallbacks/per-pollQPCwhenoff. Source changesunstaged/uncommitted.
- 68Python/21realnativeIPC/10recorderchecks pass. Current1.6.1hostB0A157DE...A0E16D3C. LegacySDKcompile-onlypasses;parkedAPIunchanged. Strict181058/ExtraFrame181356two600frameGPUfixtures passpixels/depth/text/state/3owners/2unique+shared/normalexit. Third181757sampleddiagnosisalso passes. Cohort/lightreceipts+read-onlypreflightrefreshed,visualhashesidentical,Defenderalltrue,noSFCstarted.
- F-CApreparation35.208/30.488/26.296ms,noslowgeometryfileopen. **Overallstartupstillpartial:** delayedfirstinsertion3.210sbecausecompletionwait2.625s. Recordercaughtquery2.858ms/service47.383ms/pause2.574s. Observedrepeat3.354swaitwith13`dxvk-cs`NtCreateFile/CreateFileWsamplesacross2.923s exactrootgpu/textures/f5d105...1e062.dds. Provenanceidentifies160-byteuniformwhite4x2DOMEENVIRONMENT,notshipmaps. Windowsfiltercauseunproven;old5sRun254eventsnotretroexactattributed.
- **Next:** qualify supportedRemixpreparation/pinningofconfiguredDomeenvironmentduringexistingrendererprep BEFOREfirstliveframe. Preservepixels/lightsettings,handlelateconfig/lifetime;noDome-disable/timeoutrelaxation/securityexceptions/newloaderbydefault. Notimplemented. Existingnative_multishiplauncherready,optionalCompletionDiagnosticscapturesonlyslowwaits. GeneratedDDS evidencearchivedlosslesslywithreceipts;keep20GB/reservation.

## HISTORICAL CHECKPOINT — 2026-11-01 Run255 geometry-file open caught; completion timeout still unattributed

- Diagnosis only;production source/host unchanged48EEA81B...CACDD726. CPU-only replay of exact accepted F-CA geometry+memory textures:12cases29.94–33.94ms;geometry689144bytes/textures20583296bytes. [Run255](runs/2026-11-01-codex-remaining-startup-waits.md).
- Three bounded delayed standalone observations completed600frames/pixels/depth/text/normalexit. Second154208reproduced4.075s assetprep;6worker50612samples span3.3747921s in NtCreateFile/CreateFileW exactgpu/assets/2/scene.bin. Compressionoff. This attributes new analogous prepdelay to generatedgeometryfile opening;not originalRun2546.721eventexactly,norDefenderkernelcause.
- Third154700assetprep6.370s,butGPU-focusedobserverexcludedunnamedprepworker,so that outlierisunsplit. Sourcecontrolshowsnormalwork~30ms. RuntimeUSDworkerDDSopensalsosampledonlyonceperfilename;no provedlongDDSblock.
- First-cohortquerywaits~6.8–7.9ms;5scompletionfailure NOT reproduced. PinnedNVIDIAquerysourcecanreturnS_FALSEbeforeCSexecutesqueryaswellasGPUeventpending. Do not equate oldexceptionwith5sGPUexecutionorclaimrootcause/shader/Defender. OldRun254failuresremainauthoritative,notinvalidatedby3passes. Observationsperturbtiming;notnewperformancequalification.
- **Next:** carry finalizedneutral scene.bin bytes through existingassetmemoryhandoff(initial+later),parseoriginalbytesandremovebothactivegeometryrereads;notimplementedinRun255. ForGPUtimeout,triggerboundedGetData/service/workerrecordonactualpendingquery ifitrecurs. No broadtrace/sponsorrunneedednow;no timeoutrelaxation/securitychange/appearancework. UpdateObsidianmirror;leavechangesunstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-11-01 Run254 memory texture handoff implemented; later runtime wait remains

- Current progressive producer hands the exact final BGRA packets to session-owned current-user mappings, initial and later assets. Initial host and asynchronous asset preparation use existing Renderer prepared vectors; active memory mode never opens generated texture files. Existing catalog/identity/pixel checks, output ownership, limits and fallback retained. [Contract](reconnaissance/texture-memory-contract.md), [Run254](runs/2026-11-01-codex-memory-texture-delivery.md).
- Initial setup now2.28–4.59ms across5trials, versus Run2533.010/6.053s. 67Python tests/19actual native consumer cases pass; Strict144613/ExtraFrame145144completed600frames, pixels/depth/text/state,3owners/2unique+shared, normal exits. Same visual settings hashes. Normalhost48EEA81B...CACDD726reproduced exactly after temporary diagnostic source removal. Cohort/light receipts and read-only launcher preflight refreshed. Defender alltrue;no SFC launched.
- **Performance remains partial:** delayed trials144741and145907failed at unchanged5sGPUcompletion after bootstrap output/ACK. Profiled145907assets fast(memory25.9/1.9ms),not malformed transport. Successful145144first insertion579ms from discovery,but another asset CPUpreparation6.721sunsplit. Immediatecoldfixtures first insertion3.67–3.82sinclude renderer prep. Do not declare all stalls removed/sub2s universal or attribute newwaitstoDefender/geometryfiles without evidence.
- Useful evidence/failed runs and temporary diagnostic host/source archived inrun254; normalpath has no extra per-operation profiling. Generated textures losslessly archived to maintain20GB/reservation;originals/captures/logs/geometry preserved. Source changes remainunstaged/uncommitted;parkedAPIissue unchanged.
- **Next:** narrow first-cohort GPU completion after passive startup using retained logs/limited external observation;split runtimefile/worker/upload/shader/GPUwait. No repeat oldreceiverCreateProcess or texture-0.bintrace. Do not extenddeadlines/securityexceptions/switcharchitecture. Hold another sponsor loading test until remainingwait understood. Memoryfix complete;overallstartup unresolved.

## HISTORICAL CHECKPOINT — 2026-11-01 Run253 startup regression narrowed to generated texture-file open

- Sponsor140030firstnative insertion4.005s;3.010s in firstRenderer setup,receiverprepared35.4s beforeactivation/activation0.332ms. Same visual/settings hashes as fastRun246. CPUbase prep<0.3s;not enhancement wait or reenabled validation. [Run253](runs/2026-11-01-codex-texture-open-regression.md).
- Own standalone141007withboundedoperation timings+30local thread samples:Renderer6.052s,firsttexture read6.0198s;29samples NtCreateFile exact gpu/texture-0.bin. File only262160bytes/256x256. Texture read includesopen/seek/read/close;do not claim all6s independently timed insideCreateFile. GPUoperation/hull/light/cohortsetupfast. Kernel driver attribution for THIS file unproven;no new systemtrace/security changes.
- InitialRenderer still gets nullptr prepareddata and rereads generatedtexture files;later native preparation also readsfiles. File transport predateslatestchange,but remains an unaddressed critical dependency. Do not claim overall startup fixed or just move the read to another thread/wait.
- Temporarydiagnostic sources/build archived inrun253,then3productionfiles restored EXACTLY toRun252hashes;rebuilt host5885D748...13D5EAF9identical. Existingearlyreceiver retained;no additionalnormalpath profiling. Testsourcedfixturepixels/depth/text/state/cleanup pass. Four-second performance NOT fixed;unstaged/uncommitted.
- **Next:** bounded session-owned in-memory texture payload delivery from existing converted supervisor bytes to Renderer(preparedTextures),initial+laterassets. Preserveidentity/conversions/caps/GPUownership;files optional evidence only. Not implemented;no additional sponsor discovery/loadingtest needed now. Restore normalpreflight storage reservation with verifiedarchives.

## HISTORICAL CHECKPOINT — 2026-11-01 Run252 early passive receiver implemented/qualified

- OutputPeer now creates receiver before warm ticket wait/readiness. Existing192-byte output IPC has versioned bootstrap in pre-output128-byte packet area;original events/ACL/GPU layouts unchanged. Receiver passive:no GPU pool/device/resources;late accepted startup ticket explicitly binds exact asset SHA/offset/session,ignoring stale inherited values. Parent snapshot/receipt and receiver independent validation. [Contract](reconnaissance/early-output-receiver-contract.md),[Run252](runs/2026-11-01-codex-early-passive-receiver.md).
- Passive285s receiver bound plus existing180s host activation/outer workflow;active deadline starts once on activation. Controlled pre-output cancellation logs zero frames/normal0;parent/receiver failure and invalid activation reject. Warm-wait pump checks receiver death. M1 disk LiveChannel bootstrap unchanged;no callbacks/materials/appearance/security edits.
-29real-receiver IPC cases incl61s passive,22existing ticket consumers,18startup wire checks perarch,existing31/18/649wire checks and32focused Python tests pass. Final600-frame Strict immediate133152/ExtraFrame60s132739three-ownerGPU fixtures pass pixels/depth/text/state/cleanup. Pool asset/session exact matches. Byte-identical finalhost5885D748...13D5EAF9;qualification/light receipts/preflight refreshed. No SFC launched.
- Creation3.764/4.975ms occurs BEFORE activation;activation receipt0.128/0.410ms. Immediate activation->validoutput0.713s;delayed3.358s,with separate2.752s existing initial renderer setup interval. Discovery->native insertion3.580/3.544s. No consistent sub2s/Defender-eliminated claim. Long security wait did not reproduce in these runs;structural removal of late CreateProcess is proved.
- **Next:** existing start_native_multiship_session.ps1 sponsorcheckout. No offset/timestamp actions. Source/runtime changes unstaged/uncommitted. Defender enabled. Historical generated packets/DDS losslessly archived with hashes to retain20GB reservation.
- Legacy1.5.2 D3D9 host rebuilt. Parked API compatibility build fails on pre-existing ApiRenderer missing initialDataUploads/stagedUploads/initialDataUnsupported diagnostics;no API source edits/qualification refreshed. Old API binary cannot pair with new bootstrap;keep parked pending separate rebuild/fix. Do not expand this increment to API architecture.

## HISTORICAL CHECKPOINT — 2026-10-31 Run251 Defender receiver-creation wait confirmed

- Sponsor trace035523/fixture035527retains full wait:raw globalCSwitch covers5572689878589..5572804355607,364253events insidecall. Host36092/main6084CreateProcessW3277.5012ms;3275.9951msblocked in PspCallProcessNotifyRoutines -> WdFilter -> FltSendMessage. MsMpEng17464/thread21776reply viaMpRtp/fltLib/FltpFilterReplyreadieshost;5.4us ready latency.99.954%attributed. [Run251](runs/2026-10-31-codex-defender-receiver-cause.md).
- Exact internal Defender rule/cloud/reputation cause unknown,no matching threat/ASR/CFA events. No malwareflag claim. Prior5scases samecall but onlythis3.276swait has retained kernel attribution. Activation-file fix remains valid;this is another security-sensitive operation,not assets/GPU/diagnosticcost.
-600-frame actualfixture pixels/depth/text/state/normal exits pass;remaining ownedprocesses0,WPRstopped,Defenderprotectionalltrue.65.6MBtrace+localrawdecoder/CSV/waitreply stacks preserved. No production edits/newruntime campaign/staging/commit.
- **Next:** implement early passive receiver/channel preparation alongside renderer,remove late synchronous process launch from first-ship path,retain identity/lifetime/cancel and begin active timeout at activation. Proposed only,not implemented. No more discovery traces or sponsor diagnosis actions needed;do not disable/exclude Defender or assume signing fixes it.

## HISTORICAL CHECKPOINT — 2026-10-31 Run250 circular trace retained only tail;recorder corrected

- Sponsor trace034605saved7.7MB,triggered before activation;fixture034609passes and reproduces5.001711s process launch. However raw globalCSwitch range5567221865171..5567232858343starts2.064s AFTER measured wait ended5567201222189. Only1.099s retained despite17s header/zero reportedloss. No cause attribution;initial "recording worked" commentary withdrawn as coverage claim. [Run250](runs/2026-10-31-codex-receiver-trace-retention.md).
- Corrected run248profile to256MiB circular buffers;onlyprocess/thread/loader/CSwitch/ReadyThread,removing sampledCPU/file/filter. Stop0.25s after existing receiver.log child startup,or priorboundedfallback. No new native marker/file.672MiB evidence reservation includes rawfinalization;restored by verified lossless historicalDDS archives(530.9MiB reclaimed). No originaldata/log/geometry removed.
- **Next:** same run248/trace_receiver_startup.ps1 from Administrator PowerShell,no SFC. Profile/parser checks pass;live retention NOT yet qualified. Current token lacksprofilingprivilege,WPRnotrecording. Inspect raw interval coverage BEFORE stack attribution;zero-loss does not prove circular retention. No production edits/security changes/new agentGPUrun;unstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-10-31 Run249 observer bootstrap corrected;repeat elevated capture

- Sponsor Run248fixture20261101-034016-536946passes actual600-frame rendering/cleanup and reproduces5.001855s CreateProcessW. No ETL:controller discovered session through late gate metadata,then began50s countdown too late. Diagnostic defect,not game failure. [Run249](runs/2026-10-31-codex-receiver-observer-trigger-fix.md).
- Corrected controller uses early fixture manifest's semantic_calibration.scene_session (written61s before gate metadata)and native-ready QPC age. Adds bounded observer milestones and missed-window rejection. Actual manifest/session and synthetic clock checks pass;no new runtime run or production changes. Original failed receipts preserved.
- **Next:** sponsor repeats existing artifacts/player-replacement/run248/trace_receiver_startup.ps1 once from Administrator PowerShell. No gameplay. Current session still lacks profiling privilege. Inspect actual trace/observer receipt before more tests.416MiB evidence reservation restored via verified closed-texture archive;cap unchanged. Changes unstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-10-31 Run248 receiver-cause audit;kernel trace needs elevated parent

-297retained startup intervals reviewed;only4over1s,all latest startup-ticket-era sessions. Temporal association,not proven cleanup causality;do not claim simply hidden. Fast/slow gameplay recorded binaries/configs match exactly. Receiver launchflags/position already present inOct21commit0fc1300 andHEAD;current deltas there onlymarkers. [Run248](runs/2026-10-31-codex-receiver-cause-investigation.md).
- Defender events show cloud/health/UXactivity,no matching threat/ASR/CFA block;not causal attribution. NtCreateUserProcess exact kernel waiter remains unknown. No production edit/new runtime test/security change.
- **Blocker:** current token not full Administrator/no profiling privilege. Prepared artifacts/player-replacement/run248/trace_receiver_startup.ps1 for existing elevated PowerShell. Uses small existing standalone-player fixture,no SFC;read-only memory-ticket trigger,32MiB circular kernel buffers,up to20s trace/150s observer,128MiB final ETL reservation/check,288MiB fixture reservation. Profile and parsers pass;live trace not executed/qualified. Refuses running game/existing trace/insufficient budget;owned-trace cleanup. No obsolete disk signal or old oversized sequential recorder.
- **Next:** sponsor runs prepared trace,then review kernel wait/filter attribution before moving startup earlier. Do not rerun user-mode discovery or broaden renderer/material work. Existing functional gameplay acceptance remains valid;changes unstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-10-31 Run247 multi-model gameplay reproduces receiver delay

- Sponsor run20261101-032801-609261:6.060s first native insertion,of which5.0011s is measured CreateProcessW(receiver). Scene read/hash/diagnostic costs sub-ms;memory ticket10.168ms;renderer warmed56.5s before discovery. Same renderer hash as Run246's3.891ms receiver launch. Intermittent same-build process-creation stall,not explained by model conversion. Exact kernel cause/cleanup causality remain unknown. [Run247](runs/2026-10-31-codex-multimodel-receiver-delay.md).
-22identities delivered/inserted,5unique GPU assets+17reuses,no partials/rejections/unfinished jobs. After first insertion4721requests/4717commits/4fallbacks.32047owner insertions,74621native submission suppressions;fighter multiplicity still deferred,no one-to-one assumption.102328pose updates/95462offscreen,zero failed updates.
- Sponsor confirms normal after loading. Normal exit/unload/renderer0/proxy restoration/unchanged client pass. Review only,no source edits,new test,staging or commit.
- **Next:** receiver launch ordering is now confirmed real-game startup critical path. Compare fast/slow context before changing order;early passive receiver remains proposed mitigation,not implemented. No Defender attribution or need for repeat broad discovery trace.

## HISTORICAL CHECKPOINT — 2026-10-31 Run246 normal gameplay checkout passes

- Sponsor run20261101-031833-357227:normal ships/lighting/shields/pause text/controls/camera switches confirmed. First KFF insertion695.092ms from first recorded native frame;FCA independently proven inserted by1645.211ms (upper bound,not exact first pixel). Both models reuse fresh captured assets;normal exit/unload/proxy restoration/unchanged client pass. [Run246](runs/2026-10-31-codex-startup-functional-checkout.md).
- Receiver launch3.891ms this gameplay run,versus5.002s in two standalone Run245reproductions. Shared ticket publish-to-accept6.075ms. No launch-order change. Intermittent kernel wait remains unexplained;do not claim universal stall,cleanup causality or permanent sub-two-second loading.
- After first insertion4370requests,4327commits,43requested fallbacks;962no-request frames are not fallback failures. Sponsor saw no issues.5335owner insertion/suppression operations,zero unavailable;12387pose updates/6192offscreen,zero failed. Timing median16.693ms,p9921.016ms,max26.918ms. No zero-miss claim.
- **Next:** preserve this working checkout and compare slow/fast receiver startup ordering before further scheduling edits. Moving receiver earlier remains recommended mitigation only;source unchanged in this review. No repeat gameplay needed now. Changes unstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-10-31 Run245 receiver launch isolated

- Narrow standalone timings isolate5001.997/5002.367ms inside OutputPeer.start's CreateProcessW. Scene read/hash/channel setup fast;profiler memory-query cost max0.588ms,not the cause.29/30local samples show NtCreateUserProcess. Four same-executable plain-parent input-rejection controls launch1.656–3.198ms. [Run245](runs/2026-10-31-codex-receiver-launch-stall.md).
- Exact internal kernel cause unknown;do not attribute this to Defender from Run243's different file-open result. No new trace/security change. Shared-memory ticket remains fixed;this is a second late serial operation.
- Opt-in startup/self-cost markers only.10analysis tests,strict host build,600-frame Strict(sampled)/ExtraFrame(unsampled)GPU fixtures pass pixels/depth/text/state/cleanup. Qualification refreshed;normal launcher dry preflight passes. Four closed texture sets losslessly archived with verification,restoring544MiB evidence reservation. No game launched;changes unstaged/uncommitted.
- **Next:** start receiver/channel alongside prewarmed renderer;passive menu lifetime separate from active-work timeout,preserve cancellation/process-death cleanup. OutputPeer.start needs no assets/surfaces. Recommendation only,not implemented. Exact kernel attribution needs narrow process-creation tracing,not old file-filter observer.

## HISTORICAL CHECKPOINT — 2026-10-31 Run244 shared startup ticket implemented;post-activation delay remains

- Replaced activation/readiness/cancel files with256-byte one-shot ticket in existing current-user protocol4 mapping at4096. M1StartW still reads LiveChannel from disk config before attachment;no bootstrap cycle. Renderer mapping name still comes from existing environment,initialized by supervisor before launch. [Contract](reconnaissance/startup-ticket-contract.md),[Run244](runs/2026-10-31-codex-shared-startup-ticket.md).
- Preserved original104-byte identity/checksum/finite validations;native CAS publication claim/readiness,one host,supervisor/game liveness,immutable one-shot payload,cancellation/worker-drain cleanup. Existing10ms initialization-only cadence,180s absolute limit;no SFC callback waits/new refresh cap. Enhancement readiness reads shared state;no material/appearance/presentation changes.
-22actual x86/x64 consumer lifetime/identity cases,18focused Python tests+3cohort tests pass. Actual host/worker strict builds pass.600-frame Strict and ExtraFrame three-owner GPU fixtures pass pixels/depth/text/state/cleanup;preflight and existing qualifications refreshed. No game launched automatically,no discovery trace,no security changes. Changes unstaged/uncommitted.
- **Timing:** archived untraced file baseline activation5.514s versus IPC11.03/13.22ms. Strict discovery-to-first-output0.478s. ExtraFrame still6.088s overall despite fast ticket:5.002s occurs later between materials_enabled and receiver_started (scene reread/hash and OutputPeer.start/child creation). Exact blocked call/cause unproven;do not claim consistent sub-two-second startup or silently change materials. Final IPC published-to-accepted6.657ms.
- **Next:** normal gameplay checkout via existing native multi-ship launcher;further startup work should narrowly isolate the post-activation receiver-start interval. No repeat broad Defender trace justified. Retired file-watching diagnostic scripts are incompatible with the new readiness channel and must not be reused. Storage restored by verified lossless archives of converted historical textures;20GB cap unchanged.

## HISTORICAL CHECKPOINT — 2026-10-31 Run243 Defender activation-file delay confirmed

- Focused sponsor trace directly attributes6.009536s to `WdFilter.sys` CREATE/open of the exact104-byte activation file,versus host open6.0096834s (~147us difference). This establishes the delay in Defender's filter;not just an unrelated driver stack. Two texture opens delayed~102/107ms. [Run243](runs/2026-10-31-codex-defender-activation-cause.md).
- Successful Defender event query finds no matching threat/ASR/CFA block events in checked window. Specific internal scan/reputation/cloud rule remains unknown;do not assert the mod was malware-flagged or unsigned code specifically caused it. Compression OFF. No security or appearance changes;no exclusions proposed.
- **Next implementation:** use existing bounded current-user shared memory for the immutable startup ticket/notification,preserving passive warm-up and all identity checks;remove activation-file open from critical handoff. No additional discovery run needed. Actual fix/performance improvement not yet implemented or qualified. Refresh gameplay qualification receipts afterward.
- Standalone600frames/3owners,pixels/depth/text/state pass;job0/owned processes0,WPR stopped. No SFC launched. Trace observer cap failed(raw4.5GB);retired launcher after preserving exact executed definition. Lossless verified trace archive521MB and five closed fixture-image archives restore20GB allowance. All raw evidence remains recoverable;no assets/packets/geometry discarded. Root-cause/cleanup receipts in `artifacts/player-replacement/run243`. No commits/pushes;all changes unstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-10-31 Run242 trace reviewed;compression off;focused file/filter capture prepared

- Sponsor standalone trace `run241/admin-trace-20261101-003102/activation.etl` reproduced6.2538s activation-file open. Fixture600frames/3owners passes,job0/owned processes0,WPR stopped. Compression explicitly OFF for current root/output/exact104-byte activation file;do not blame compression. [Run242](runs/2026-10-31-codex-activation-trace-review.md).
- **Correction:** resolved NTFS resource-lock stack occurs before the activation wait,not during it. Native raw event read confirms0main-thread switch/ready/stack records inside the measured wait despite overall23s trace and0reported lost events. GeneralProfile has no minifilter delay data. Neither Defender nor a specific NTFS lock is proven responsible. Do not repeat provisional commentary as a finding.
- Sponsor approved public Microsoft symbol lookup after auto-review initially rejected metadata disclosure. Downloads completed;trace stayed local. Removed unrelated~686MBEdge symbol cache after it temporarily exceeded20GB;preserved relevant symbols/trace. Two closed Run240generated-image sets archived losslessly with hash checks;logs/geometry/original assets intact. Avoid broad symbol downloads.
- **Next sponsor action:** `artifacts/player-replacement/run242/trace_activation_filters.ps1` from existing Administrator PowerShell. No SFC;uses Microsoft's actual Minifilter profile with file/create/complete/filter timings,in bounded file mode instead of the insufficient GeneralProfile capture. Parser/profile parsing pass;not executed here. Do not change renderer/appearance/security settings or claim a fix. All implementation remains unstaged/uncommitted.

## HISTORICAL CHECKPOINT — 2026-10-31 Run241 activation stall is a Windows file-open wait;kernel trace needs sponsor elevated parent

- Standalone reproductions isolate actual `CreateFileW` -> `ntdll!NtCreateFile` wait for the session's exact104-byte `gpu/renderer-activate.bin`. Stream construction2–4us;blocked open5.76s/7.38s in sampled runs. Thirty bounded owned-host thread samples each;last includes filename/caller stack. No SFC launched. Eight plain-process Win32/C++ controls all open<0.51ms,but do not prove vendor causality. [Run241](runs/2026-10-31-codex-windows-file-open-research.md).
- All three600-frame rendering fixtures passed three-owner pixels/native depth/text/state and normal cleanup;owned processes0. Timings with a sampler are diagnostic,not unperturbed benchmarks. Only optional constructor/open timing split added;no appearance,scene,capture,capacity or security changes. Host builds strict warnings;git diff check passed;unstaged/uncommitted.
- **Actual blocker:** WPR kernel tracing fails0xc5585011;current token lacks SeSystemProfilePrivilege,even outside filesystem restrictions. Read-only user-mode samples cannot identify the kernel filter/lock holding the open. Do not blame Defender,NVIDIA,NTFS,oplocks or the C++ library without the kernel trace. No security exclusions/policy changes.
- **Next action:** sponsor runs `artifacts/player-replacement/run241/trace_activation.ps1` from the existing Administrator PowerShell window. This is standalone only,no SFC/manual gameplay;usually~80s. Script checks elevation/existing trace,uses reduced112MiB memory buffers,creates unique local evidence,stops its trace and preserves errors. Then inspect kernel wait stacks for the exact activation interval. No additional unprivileged GPU runs justified. Refresh gameplay qualification fingerprints before offering a gameplay checkout.

## HISTORICAL CHECKPOINT — 2026-10-31 Run240 activation stall isolated to opening control file

- Sponsor resumed the startup investigation. Archived four/five-owner sessions already show the same~5.6s delay; six/eight-owner sessions have~11–12ms activation handoffs. Latest capacity change did not introduce this pattern;not proportional to ship count.
- Two standalone actual-runtime Strict fixtures reproduced the issue with three owners,without launching SFC: `20261031-215707-695670-return-fixture` and `20261031-215931-280933-return-fixture`. First isolated5.95s inside activation-file read;second narrowed5.4993785s to the stream constructor/open for104-byte `renderer-activate.bin`. Subsequent size/seek/read/close~0.0472ms;checks/environment updates immediate. Exact underlying OS/runtime wait remains unproven. [Run240](runs/2026-10-31-codex-activation-delay-isolation.md).
- Both600-frame rendering fixtures passed pixels/native depth/text/state and normal exit;job receipts remaining-owned-processes0. Vendor common-device-object teardown warning retained. No gameplay,appearance,capacity or material policy edits. Added only bounded startup-profile markers/equivalent explicit control-file read;normal source capture untouched. Candidate host rebuilt with strict warnings;changes remain unstaged/uncommitted.
- **Next:** compare direct Win32 control read or replace disk activation with the existing bounded session-memory ticket/notification while preserving matching and passive startup. No extra asset-validation removal or asset-preparation rewrite justified. This diagnosis does not yet claim a fix or faster gameplay startup.

## HISTORICAL CHECKPOINT — 2026-10-31 Run239 fighter stress reviewed;startup activation gap identified

- Read-only detailed review of `20261031-212549-867833-in-game`:26owners all eventually inserted,7unique assets+19reuses;sampled frame2369shows25tracked concurrently (lower bound,not exact visible peak). After first insertion5006/5006requests inserted,no no-request gaps or invalid commit ordering,zero deadline/stale/invalid/partial/gate drops. Median frame16.691ms,p9918.717ms,max30.895ms;no claim of perfectly flat presentation. [Run239](runs/2026-10-31-codex-fighter-stress-review.md).
-342renderer omissions mean no resident asset yet,not projection rejection.25game-side membership omissions:FFTowner8=19,KCLowner26=6,while other owners insert. Suppression counts native list submissions,not one-to-one owner insertion operations;fighter excess is evidence to retain for deferredSFC-22,not a mechanism claim. Source diagnostics capped at32768records/frame2055,24diagnostic-invalid observations;not functional gate failures or whole-run detailed camera coverage.
- **Remaining startup issue:** first insertion6.7605s after first recorded native frame. Warm-up already complete~71.9s before discovery;initial unique base preparation157–721ms,enhanced571–907ms. Coordinator activation intent+0.2179s versus host activated+5.8654s gives5.6475s unisolated signal/publication/observation interval. Later KCA/KCLdiscovery-to-GPUadmission~105/~75ms. No source/profile proof yet assigning that gap to a particular operation;do not blame device startup or GPU draw time.
- Normal cleanup/unchanged client and launcher pass;zero functional pose/light failures. **Next:** sponsor visual feedback and narrowly isolate activation-file publication versus host observation,starting with existing evidence. No new run automatically,no buffering/appearance changes or SFC-22 investigation. No code/config changes in this review;implementation remains unstaged/uncommitted,last commit7320eae.

## HISTORICAL / PRELIMINARY CHECKPOINT — 2026-10-31 Run238 fighter stress preliminary review; wrapped at sponsor request

- Sponsor requested wrap-up at4%,then reported a fighter-heavy stress run. Completed report `20261031-212549-867833-in-game`:error null,normal exit,controlled unload,controller/renderer0,proxy restored,accepted client/launcher unchanged. [Run238 preliminary review](runs/2026-10-31-codex-fighter-stress-checkpoint.md).
-26tracked owner identities/captures across session,7unique rendered assets+19content reuses;no partial assets/unfinished jobs.5025gate requests,37579owner insertions,zero deadline misses/stale/invalid/partial/dropped gate records. Median frame16.691ms,p9517.833ms,p9918.717ms,max30.895ms. These are not peak simultaneous/visible-model counts or100-object proof.
-118137functional pose publications,110941offscreen,zero failed updates;15owner destructions,zero rejected. Three diagnostic calibration misses and18nonwaiting mailbox drops did not become gate failures. Renderer omitted342individual owner draws;detailed readiness/visibility correlation still needed before interpreting visible effects. Suppression submission-event receipts92124 are not one-to-one insertion-operation counts.
- **Resume here:** detailed review of this stress run and sponsor observations;do not launch another game or repeat discovery by default. SFC-22fighter1–4-model display mechanism remains late-alpha follow-up only. Implementation/notes saved,unstaged/uncommitted;last commit7320eae. `git diff --check` passed at wrap-up;no game/renderer processes found. No commit/push authorized in this wrap-up.

## HISTORICAL / IMPLEMENTATION CHECKPOINT — 2026-10-31 Run237 large-fleet transport prepared

- **Sponsor note,pinned late-alpha follow-up (SFC-22):** fighters are often displayed as1–4models;mechanism unknown. Do not assume one visible model per simulation entity or claim current support for every arrangement. Investigate only after most alpha work is complete;no fix/investigation now and no current priority change.

- Fixed Run236's revision9 rejection and aligned active capture/registry/discovery/preparation/rendering/suppression paths to shared byte budgets:256 concurrent owner slots and1,024 asset revisions within the existing16MiB mapping. Channel4,tracked scene2,membership2;all participating endpoints rebuilt. No arbitrary64-anchor-switch stop. Four transfer slots/workers remain concurrency limits;content sharing preserved. [Run237](runs/2026-10-31-codex-fleet-capacity-correction.md).
- This is finite preallocated transport,not a dynamically growing/unlimited registry. Resource/capture exhaustion leaves affected objects native without terminating supported rendering;existing geometry/image/residency/output bounds remain. Multi-ship sidecar no longer retains a second decoded asset cache;diagnostic snapshot remains32owners without functional rejection. State high-water scanning avoids multiplying empty polls.
- Actual ninth transfer/ACK and owner160 shared-memory access pass;160-owner coherent scene and membership/suppression tests pass,x86/x64.102targeted Python tests pass;native wire96/cohort193 each plus core/capture/observer/persistent checks pass. Final600-frame Strict `20261031-211618-741588-return-fixture` and ExtraFrame `20261031-211730-464903-return-fixture`:three real GPU owners,shared geometry,exact pixels/depth/native effects/text,normal exits. Not a100-ship GPU benchmark. Current receipts and no-launch preflight pass.
- Three intermediate standalone failures preserved:old literal protocol check,one NVIDIA startup allocation failure,and old transfer-worker binary. Corrected/rebuilt endpoints;subsequent tests pass without appearance changes. Verified lossless converted-image archives preserve all bytes and restore~1.8GiB evidence headroom under20GBcap. Client/settings hashes unchanged. No SFC launched by agent;changes unstaged/uncommitted.
- **Next:** sponsor stress test through existing `tools/native_insertion/start_native_multiship_session.ps1`. Review capacities,sharing,loading,deadlines and cleanup.100+ instances are an explicit requirement;unlimited growth and performance at that scale are not yet proved. Current finite capacities must be reported honestly if reached. Preserve settings-app SFC-20 and per-light persistence follow-up;weapon lighting/damage/break assets remain alpha work.

## HISTORICAL / FAILURE REVIEW — 2026-10-31 Run236 ninth asset exposed legacy receiver bound

- Sponsor run `20261031-204119-303090-in-game` stopped on `Recovery service: Calibration eight-revision cap`,not a Remix crash. `present_calibration.Receiver.drain` still rejects revision>8 even though multi-ship supports64. Ninth captured asset was owner9 GDD,frame1154;first eight owners had2631matching insertion/suppression receipts. Twenty deadline misses also recorded,not the terminating cause. [Run236](runs/2026-10-31-codex-nine-asset-stop-review.md).
- Game was open at teardown;historical result correctly retains unconfirmed controlled unload/deferred rollback. Game/controller subsequently absent;exact-run verified recovery restored the copied proxy/config and critical hashes,recorded in `recovery.json`. Accepted client/launcher unchanged. No code changes or additional game launch in review.
- **Next:** correct the shared receiver's legacy eight-revision restriction for the established64-revision multi-ship workflow,including proper decoding/ACK and targeted boundary tests. Check other reachable old eight-revision consumers. Do not ignore the error or claim a completed90second tactical test. No repeat sponsor run until fixed. Run235 cleanup remains implemented/uncommitted.

## HISTORICAL / IMPLEMENTATION CHECKPOINT — 2026-10-31 Run235 normal-path callback and repeated-check cleanup

- **Sponsor note,pinned for later:** simple settings app to adjust existing configuration without manual TOML editing. Track as SFC-20 in STATUS;no implementation requested now. Existing configuration/baselines remain authoritative;framework and final feature scope undecided.

- Implemented audit C07 and receiver/compositor C09/C10: no unused legacy draw/indexed/clear observers for native insertion without foreground replay; later owners reuse the already validated private scene snapshot/output lease; unchanged target/input view descriptors are cached with bounded strong COM references. Cheap exact ticket/owner/frame matching,viewport bounds,alias checks,GPU completion/leases and state restoration remain. No appearance/synchronization policy change. [Run235](runs/2026-10-31-codex-normal-path-cleanup.md).
- Focused compositor109checks eachx86/x64;cohort31each;gatecore1216each;flush12300;capture59;corner and Python native32pass. Actual600-frame Strict `20261031-203444-018466-return-fixture` and ExtraFrame `20261031-203520-779874-return-fixture`:three owners,shared geometry,exact pixels/depth/native effects/text,zero mismatches/state errors,normal exits. Current multi-ship and rebuilt light-observer receipts refreshed;non-executing Strict preflight passes. No SFC launched by agent.
- Storage reservation initially stopped preflight/fixture before launch;verified lossless generated-image archives restored headroom under the same20GBcap. Raw evidence/client/source assets remain. Copied/accepted client and lighting/rendering hashes unchanged. No measured FPS improvement claim;Run234 remains last sponsor gameplay. **Next:** unchanged native multi-ship launcher checkout;C05/C06 detailed diagnostic toolsets remain separate,not implicitly completed. Weapon lighting remains next planned alpha feature.
- Changes unstaged/uncommitted. Preserve pinned per-light persistence/lifetime configuration follow-up and earlier RDE cloak limitation. Scene0/1+configuredGI persistence remains unchanged. Latest committed checkpoint is `7320eae`;this cleanup is subsequent work.

## HISTORICAL / GAMEPLAY CHECKPOINT — 2026-10-31 Run234 camera-stability gameplay checkout

- Sponsor aggressively switched cameras and saw no visible native/enhanced swaps. Existing run `20261031-201605-812803-in-game` confirms all six KDD/FDD/FFF/FCA/RCL/LFF assets replaced, six one-time loads, 13,809 owner insertions with matching suppression receipts. Strict, performance mode, one startup Present; legacy24 disabled. [Run234 review](runs/2026-10-31-codex-native-camera-stability-checkout.md).
- After first insertion:5,321 requests,5,314 inserted frames,two isolated timeouts at1.283/2.350seconds,and five acquired-but-no-owner-insertion frames during initial RCL admission around25.8seconds. No further deadline misses after2.4seconds;no no-request rows after first insertion. Four earlier startup timeouts remain. This supersedes the previous tracker claim that camera improvements await gameplay checkout;not a universal zero-fallback guarantee.
- Input/identity/decode rejects0;performance projection audit off;light read failures/unavailable0. Two diagnostic calibration misses did not block39,673 functional pose publications,including32,523offscreen. Median frame16.719ms,p9517.932ms,p9919.412ms,max25.540ms;median source-to-display15.524ms. Pool readiness still~12.413ms:better admission continuity,not proven GPU acceleration.
- Normal exit/unload/proxy restoration and unchanged accepted client/launcher hashes;gate drops/invalid/partial0,no invalid commit order,maximum output occupancy1/no growing source queue. Detailed callback snapshots hit their configured32,768cap;25,180later diagnostics dropped,not functional gate records. Raw evidence~207MiB;review/hash manifest local in `artifacts/player-replacement/run234/`. No code/config changes or additional gameplay in this review;changes remain unstaged/uncommitted.
- **Pinned:** expose per-light persistence/lifetime in `lights.toml` later;current scene0/1+configuredGI stays session-persistent,explicitOFF honoured. RCL success does not qualify prior RDE cloak behavior. Weapon lights,damage textures and break transitions remain alpha work. **Next:** sponsor chooses next increment;no new synchronization changes required by this result.

## HISTORICAL / IMPLEMENTATION CHECKPOINT — 2026-10-31 Run233 scene0/1 and configured GI persist for session

- **Sponsor follow-up,pinned for later:** move light persistence/lifetime policy into per-light `lights.toml` settings. Current scene0/1+GI behavior becomes the default,not a permanent hard-coded distinction. Temporary/effect policy remains separate;names/schema/timeout controls are not yet decided. No implementation requested for this follow-up.

- Sponsor explicitly designated native0/1 and projectGI as always-on scene lights. Implemented session-persistent accepted values on the current fixed scene-light channel;no30frame/500ms expiry or retirement on camera gaps/scheduling-owner changes. Explicit config OFF/strength/type remains honoured. New-session/checksum/finiteness/source association checks remain;no invented defaults or re-stamped observations. Timed owner validation remains default for other callers;weapon lights not added. [Run233](runs/2026-10-31-codex-persistent-scene-lights.md).
- Python relay skips native global/consumed visibility-gate qualification only for the established scene0/1 mode,keeps valid directions/types/provenance,and does not block anchor changes waiting on a fresh scene bank. Accepted project-fill companion shapes preserve GI. Source configurations/client files unchanged;startup remains1Present with explicit legacy24toggle.
- Light CPU31checks eachx86/x64,submission12each,Python light47/native32pass. Actual600-frame Strict `20261031-201156-149903-return-fixture` and ExtraFrame `20261031-201330-237164-return-fixture`:three independent owners,exact colour/depth/native effects/text checks pass,normal exit0. Safe verified lossless compaction restored evidence headroom after an initial preflight-only budget stop;20GBcap unchanged. Current receipt/preflight pass,no SFC launched.
- **Next:** same prepared native multi-ship launcher/heavier Lyran camera checkout. Run233 supersedes only scene-light TTL in Run232;other increment1 fixes and startup toggle remain. No all-hiccups-resolved claim. Changes remain unstaged/uncommitted.

## HISTORICAL / IMPLEMENTATION CHECKPOINT — 2026-10-31 Run232 increment1 implemented;one-Present startup default,toggle qualified

- Sponsor authorized first audit increment and explicitly requested the24-render startup toggle/removal. Implemented nonblocking projection evidence for anchor+owners;performance skips vertex comparisons,test mode counts without rejecting. Light update absence no longer skips geometry:reuse last accepted packet only within existing identity/30frame/500msbounds,otherwise remove lights and continue. Calibration mirror failure is diagnostic only;functional owner/pose/transport failures remain. [Run232](runs/2026-10-31-codex-nonblocking-submission.md).
- Startup defaults onePresent/no old10ms-loop sleeps. `start_native_multiship_session.ps1 -LegacyStartupWarmup` restores24;Python `--legacy-startup-warmup`,child env `SFC_D3D9_LEGACY_STARTUP_WARMUP=0/1`. Both prewarm and activation paths propagate it explicitly. Host/result record policy. Actual GPU completion,identity/sourceframe matching,structural checks and appearance remain unchanged. This supersedes historical “keep24” guidance by explicit sponsor direction.
- Focused x86/x64 policy12/light22 each pass;actual persistent worker120current/offscreen publications with deliberately busy diagnostic mirror produces1diagnostic miss/0functional failures. Gate/core/membership/flush/corner/capture59 and native-light observer checks pass;Python native32/light45pass. Workspace temp used for successful light-suite rerun after sandbox-temp permission errors.
- Genuine GPU fixtures600measured each:Strict1Present `20261031-181635-554753-return-fixture`,ExtraFrame1Present `20261031-181703-113012-return-fixture`,Strict24toggle `20261031-181730-262347-return-fixture`. Three independent owners,two exact colour/depth/native effects/text checks,zero mismatches/state errors,normal exits. Deliberate fixture delays remain;not a gameplay speed claim. Initial `181454-718378` passed GPU but failed old completion-log parsing;format corrected and final runs repeated. Raw partial retained.
- Current multi-ship receipt refreshed;non-executing preflight default/toggle pass. Source/client/appearance checks unchanged and no SFC launch by agent. Changes unstaged/uncommitted. Other historical workflow receipts not refreshed. **Next:** sponsor heavy mission/Lyran camera swaps using ordinary native multi-ship launcher(default24off),observe initial appearance/materials and fallback,exitcue. Review evidence before increment2. Cloak and remaining actual late GPU output remain open;no promise of all hiccups resolved.

## HISTORICAL / AUDIT CHECKPOINT — 2026-10-31 Run231 validation/timing audit; light update also vetoes whole scene

- Sponsor requested a list of checks better kept diagnostic-only,especially timing-sensitive work. Completed read-only [current-source audit C01–C15](reconnaissance/2026-10-31-runtime-checks-audit.md). No runtime/config changes,builds or new gameplay. Implementation remains unstaged/uncommitted;qualified source endpoints unchanged.
- New concrete evidence:host logs `LIGHT_INPUT_UNAVAILABLE` atframes2083,4033,4272,4414,4646,each exactly the first frame of one reviewed fallback burst. `DirectLights::update` false returns cause whole-input `continue`,not merely a rejected light update. Precise failed light check is unrecorded;do not attribute all subsequent burst frames to one event. Evidence/source hashes `artifacts/player-replacement/run231/audit-evidence.json`.
- Highest priority:C01/C02 reproduced false offscreen projection gates;C03 decouple light-update availability from valid geometry;C04 remove diagnostic calibration mirror failure as functional scene rejection. Keep light validity/coherent transport,not arbitrary stale lights. Then C05/C06 optional detailed timing journals and C07 avoid unused draw/depth/shield callbacks in native gate mode.
- C08–C10:cache supported matrix compatibility,immutable per-frame scene validation and imported-resource/device descriptors at correct boundaries,instead of removing identity/resource checks. C11–C14:prepared-byte hashes/duplicate reads,one-time numerical oracle,old player-ledger publication dependency,and full developer source/evidence launch fingerprints deserve diagnostic/build-only separation or cleanup. C15 fixed24startupPresents/10ms sleeps is a transitional readiness heuristic,not an ordinary camera-switch cost or NVIDIA requirement;do not silently remove without replacing readiness.
- CPU savings for individual checks are unmeasured. Actual false rejection mechanisms are established;source arrival remains<=0.1798ms on90steady misses. Keep exact frame/owner matching,bounds/finiteness,lifetime,hook-boundary checks,GPU completion/leases,state restoration and cleanup. Existing GPU readback/CSV/continuous journals already off must not be advertised as new savings.

## HISTORICAL / RESEARCH CHECKPOINT — 2026-10-31 Run230 offscreen projection rejection reproduced; anchor blocks whole-scene input

- Sponsor identified Lyran as visually obvious camera-switch fallback. Research finds an actual view-dependent qualification defect: quarter-pixel screen comparison in `live_owner::projection_matches` can reject valid geometry behind/near camera plane. Per-owner draw skips it;worse,`LiveOwnerInput::next` applies the same test to KFF scheduling-anchor geometry before drawing the whole scene. Thus offscreen KFF can block visible Lyran/other ships. [Research,primary documentation and limits](runs/2026-10-31-codex-camera-transition-root-cause.md).
- Actual checker/producer math,real captured LFF/KFF geometry+pose,3,600 synthetic camera yaw cases each:all decode valid,baseline0fail;LFF14rejected cases/126failed points,KFF10/74;all failed points offscreen. Local standalone CPU experiment only,no SFC/GPU launch or live code/config edits. Evidence+hashes `artifacts/player-replacement/run230/`.
- All90 steady gate timeouts had state offered<=0.1798ms and gate entry<=0.2887ms after frame start. Late SFC state does not explain them.29had returned-pool readiness recorded at17.311ms median,after16.667msdeadline;61notready by recorded Present. No repeated asset prep. The first-qualified-wrapper trigger dependency exists but is not late on these misses.
-29anchor-input rejections and6owner projection rejections support the reproduced mechanism;do not assert a literal match to all29-frame burst/sixLFFmembership events:anchor counters aggregate reasons and full historical matrices are not retained. Exact remaining GPU/CPU-stage delay unqualified. Cloaked Romulan stays a separate upstream compatibility gap.
- **Next implementation priority:** correct offscreen/near-plane projection qualification and remove view-dependent anchor geometry as a whole-scene admission condition,while preserving exact identity/frame matching and finite matrix checks. Add focused captured-geometry regressions and retest Strict before new buffering/ExtraFrame changes. Research only requested:fix not yet implemented;source settings/qualified binaries unchanged,implementation remains unstaged/uncommitted.

## HISTORICAL / GAMEPLAY REVIEW — 2026-10-31 Run229 multi-ship sponsor checkout; camera timing and cloak gaps remain

- Sponsor reports two-ship and six-ship mission replacement works,with visible fallbacks on camera changes;subsequently identifies the missing ship as cloaked Romulan. Both Strict runs exit/restore/unload normally,controller/renderer0,critical files unchanged,no native gate ring drops/errors/partial. [Review](runs/2026-10-31-codex-native-multiship-gameplay-review.md);reproducible local analysis `artifacts/player-replacement/run229/{analyze.py,review.json}`.
- Two initial ships `20261031-170501-648831-in-game`:four owners replaced including two later KFT instances;5006/5006 recorded requests after first insertion,zero steady deadline misses. Ten startup misses are not steady failures. Eight individual projection rejections remain a different qualification issue;do not infer zero per-owner fallback from zero gate timeouts.
- Six initial ships `20261031-170825-272571-in-game`:five owners actually submitted/replaced;4343/4433 post-first requests succeed,90timeouts(2.03%),longest29-frame burst spans612ms. No-request537 records are not automatically misses or harmless;their visibility cause is unqualified. Median admission wait12.56ms vs16.67ms Strict deadline;no repeated preparation in late bursts,one pending request/output slot,no resource saturation evidence. Six projection rejections and six limited LFF membership misses are separate from timeout count.
- RDE owner11/revision6 packet first captured atframe6377,after active recording ends5382. It is absent from preparation/catalog/Remix/suppression. Therefore **not a demonstrated Remix transparency failure** and not all-six coverage. Cloak is sponsor observation and plausible upstream alternate-path cause,not a proved exact engine branch. Preserve native cloak behavior pending qualification.
- Larger callback diagnostic capped32768 records,14108 omitted afterframe3603;native gate ring and mesh transport did not drop. Only20 steady timeoutframes retain camera hashes,19changed;hash changes are not explicit camera-switch labels. Do not claim exact causal CPU/GPU stage from those samples.
- **Next recommendation:** compare existing ExtraFrame policy on heavier scene before new buffering code;separately inspect projection/member qualification and cloak admission/transparency. User requested review only;no renderer/config changes or new gameplay executed. Alpha lighting/damage/break/LOD work remains separate. Changes remain unstaged/uncommitted on parent `ac0e7746`.

## HISTORICAL / PREPARATION CHECKPOINT — 2026-10-31 Run228 supported multi-ship native replacement prepared

- Sponsor requested extension beyond the player. Implemented default-off `--native-all-ships`, independent owner/frame suppression decisions, actual rendered membership, nearest-hull per-pixel owner/depth and a whole-native-frame shared output lease. One admission wait per scene frame; later owners reuse that image. No appearance/config changes, Toolkit dependency, shield replay or new output surfaces. [Contract](decisions/2026-10-31-native-cohort-contract.md), [implementation and evidence](runs/2026-10-31-codex-native-multiship-replacement.md).
- Genuine standalone Strict `20261031-153309-707095-return-fixture` and ExtraFrame `20261031-153354-222050-return-fixture`:600 measured frames each;two distinct meshes plus a third owner sharing content;all three independently inserted;two geometry loads/one shared binding;two exact-pixel checks each,zero mismatches/state errors. Native effects/text draw after insertion. Deliberate12/32ms delays produce fallback frames;this is not a seamless-gameplay claim. Existing player diagnostic separately requalified on three final standalone runs.
- x86/x64 membership17 each/core1216 each,pinned flush12300,actual capture/coordinator59,corner/observer/receiver regressions and Python32 pass. Prepared launcher's non-executing preflight passes. Existing settings/client hashes unchanged;bounded evidence safely compacted with recovery receipts,not deleted wholesale. No SFC gameplay launched by agent. Changes remain unstaged/uncommitted,building on committed `ac0e7746`.
- **Next:** sponsor runs `tools/native_insertion/start_native_multiship_session.ps1` from established elevated parent,prefer mixed models/repeated instances. Normal positions,no offset clones;camera/movement/shields/pause,exit at90-second cue. Strict default;ExtraFrame optional. Review per-owner receipts plus gate timings,normal unload/rollback and sponsor observations before claiming multi-ship replacement demonstrated. Unsupported paths remain native and partial. Do not confuse limited membership-unavailable counters with timing misses.
- Alpha weapon lighting,damage textures,fast destruction/break models and optional LOD remain open. Broader scene/object coverage and GPU scheduling optimizations remain separate. No new game runs,commits or pushes are implied by this preparation.

## HISTORICAL / SPONSOR-VALIDATED CHECKPOINT — 2026-10-31 Run227 both native insertion policies pass sponsor checkout

- Sponsor:both worked,no noticeable impact;explicitly confirms shields and Paused text appear correctly in front of the replacement. **One-player native insertion demonstrated**,not full-scene/alpha completion. [Run227 analysis and limits](runs/2026-10-31-codex-native-insertion-gameplay-comparison.md).
- Actual Strict `20261031-060633-871969-in-game`:5265/5265 recorded requests after first insertion committed,zero steady request failures;ExtraFrame `20261031-061010-590335-in-game`:5180/5180,zero steady failures. Normal exit/controller0/renderer0/hooks restored/component unloaded/proxy restored/accepted critical files unchanged for both. Zero ring drops/invalid/partial,monotonic source sequences,matching ordered completion before insertion,max one pending gate,stable rolling source age.
- Recommend **Strict** for continuing tests:tighter admission deadline delivered stable replacement. Keep ExtraFrame explicit. This is a recommendation;no source/config/default was changed. Manual runs differ;7.264vs12.546ms median waits do not establish a fixed policy overhead. Both ordinary Present intervals remain near60Hz.
- Do not count startup/no-request records as failed replacement. ExtraFrame119 no-request records midrun are not timeouts. Strict source-frame jump881→928 across568ms leaves46 source IDs without individual Present records;raw ring did not drop. Exact cause unqualified. Do not convert native-frame nominal drift into a precise display-latency claim. Actual F-CA records primary1/secondary0;both-list handling remains covered offline. Analysis/provenance:artifacts/player-replacement/run227/{analyze.py,review.json};original runtime results/raw records unchanged.
- Next contained scope:extend committed-output authorization/suppression to other supported retained ships after selecting that increment. Alpha weapon lighting,damage textures and fast_brk loading remain open. No automatic new game run or appearance changes. Sponsor subsequently authorized commit and push of the reviewed Run225–227 checkpoint,parent0c82e01;Git history records publication. GPU shared-fence scheduling stays parked pending a demonstrated need under heavier scenes.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-31 Run226 native insertion comparison prepared; sponsor Strict then ExtraFrame

- Implemented the approved post-capture coordinator, exact completed-output lease, pinned preceding native-batch flush, RGBA8-linear/8MSAA/D32 insertion and capture-first, owner/frame-consistent count-zero primary/secondary suppression. Old late composition/authorization and shield replay are bypassed only in the new mode. Original assets/settings and copied-install checks remain. [Contract](decisions/2026-10-31-native-gate-contract.md), [run record](runs/2026-10-31-codex-synchronized-native-insertion.md).
- Genuine final baseline **20261031-055729-873094-return-fixture**, Strict **20261031-055757-241436-return-fixture**, ExtraFrame **20261031-055824-498328-return-fixture**: identical return endpoints,600 measured frames each,changing rigid poses,actual Remix/GPU transport,normal later near/far effects and depth-disabled text. Both insertion policies passed two exact pixel checks,graphics-state checks,wrong-ticket rejection and normal process shutdown;no ring drops/partial flag. This is OFFLINE preparation,not SFC shield/continuity/performance acceptance.
- Deliberate worker12/32ms delays: Strict538/600 inserted,62 fallback,longest3;ExtraFrame584/600 inserted,16 fallback,longest1. Frame-period medians16.967/16.935ms;p95 17.891/21.043;p99 18.458/35.098;max19.025/35.501ms. Baseline median16.903,p95 17.306ms. No unbounded request queue;waiting DOES cost elapsed time:600-frame reference-schedule drift baseline177.474ms,Strict337.282ms,ExtraFrame658.292ms. These stress fallbacks must not be excused during ordinary live camera movement. No policy recommendation before sponsor runs.
- Qualification: `artifacts/player-replacement/native-gate-tests/qualification.json`;launcher requires current source/binary/config/evidence hashes. Gate core1216checks eachx86/x64,pinned flush12300,actual recorder/coordinator36,compositor85eachx86/x64,corner/hook tests,native light/shared worker qualification,29native Python tests and existing launcher/player/recovery tests. Read-only preflight for both policies required before delivery. Actual client hashes and rendering/lights profiles remain unchanged. Changes unstaged/uncommitted,parent0c82e01.
- Space pressure postponed asset preparation behind a misleading25s message. Recoverable generated-input/DDS archives verified by decompressed SHA;raw observations/Run224/provenance retained. New one-player reservation288MiB matches256MiB converter+32MiB evidence;20GB aggregate cap unchanged. Final fixture archives preserve logs/raw gate records and comparison receipts loose. No game/reference assets removed.
- **Exact next action:** sponsor runs `tools/native_insertion/start_native_insertion_session.ps1 -TimingPolicy Strict`,then `-TimingPolicy ExtraFrame`,from established elevated parent. Unique F-CA fixture,different enemy,start still,rotate/move/turn,switch cameras,expose shields,brief pause/unpause,exit at two low beeps.90s tactical/285sworkflow. Compare native effects/text occlusion and ordinary-camera fallback. GPU shared-fence scheduling remains the next candidate if either waiting policy is unacceptable;no silent identity relaxation,late-compositor substitution or shield-replay restart.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-31 Run225 synchronization pathway assessed; isolated qualification next

- Sponsor asks best pathway. [Run225](runs/2026-10-31-codex-insertion-pathway-assessment.md), [decision, Microsoft references and implementation sequence](decisions/2026-10-31-native-insertion-synchronization.md). Read-only source/docs review;no hooks/settings/binaries/receipts/gameplay changes,parent0c82e01,unstaged/uncommitted. Ten source checks and copy→GPU fence→pool publish order verified; artifacts/player-replacement/run225.
- Recommended FIRST qualification: bounded,event-driven coordinator after capture releases locks and BEFORE first selected-list suppression. Acquire matching completed output lease,qualify previous native batch closure,insert native colour/physical depth with state restoration,then consistently suppress selected primary/secondary and let native effects/text continue. No wait inside RecordHook/graphics callback/held engine-driver lock;new coordinator requires separate registration/reentrancy/drain safety. This is an explicit optional render-thread wait policy needing performance qualification,not a hidden nonblocking guarantee.
- Worker consumes current published frame independent of SFC Present;output publish requires native frame receipt but not Suppressed/Active. No source-code circular prerequisite;driver/device progress still to test. Notify completed game-pool READY after copy/fence,not upstream packet timestamp. Never suppress then discover output is unavailable. Ordinary repeated fallback fails acceptance;no stale matching relaxation.
- GPU Wait/Signal/shared fences are supported,not dismissed. Current slots assigned after renderer completion;advance reservation and renderer-loss recovery are missing. Wait signature has no timeout. Keep as later optimization candidate. Deferred command lists do not automatically divert existing immediate SFC work;full-effect replay/alpha recovery not selected.
- **Exact next action: isolated default-off gate/native-depth-insertion qualification with genuine transport and observed RGBA8/8MSAA/D32 targets;qualify native shared batch closure ABI before live connection.** Measure actual pool readiness,frame budget,disconnect/timeout/unload and primary/secondary consistency. Reuse current geometry/material/appearance/physical hull;no new broad discovery,shader replay or GPU queue wait without its own loss contract. No new live launcher yet. Existing observation path remains qualified baseline.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-31 Run224 observation clean; earlier output timing blocker measured

- [Run224](runs/2026-10-31-codex-native-insertion-timing-review.md). Actual042154run error=null,normal game/controller0/renderer0,hook bytes restored,component unloaded,proxy/config restored,accepted files unchanged. Sponsor full rotations,pause,shield damage;normal HUD/targeting/controls. Suppressed/committed0. Startup/recovery fixes passed real checkout.
- 93,464 metadata events,ring drops0/wrongthread0;5,301 output observations. Detailed cap8MiB preserved65,536 records/80.622s;27,928 omitted but summaries continued. Raw ordinal/QPC validation and identity2/revision2 stable. Native source continues after return observation stops;exclude tail stale-lag counters from gameplay conclusions. artifacts/player-replacement/run224 analysis/review preserves source hashes/raw.
- Actual native1920×1080 RGBA8TYPELESS27/linearUNORM28/8MSAA/D32view40 confirmed;depth-writing model and later depth-ON/write-OFF draw samples. No exclusive shield/pause producer claim. Raw joins4,701 model exits:earliest upstream publication always LATER,median9.300ms,min8.082,p95 10.553.4,380first later read-only-depth joins also all late,median9.272ms.4,814/4,836 publications byPresent,median5.244ms BEFORE Present. Zero same-frame READY across7,046 sampled native read-only-depth draws;213same-frame at depth-disabled later work.
- Timing is conservative LOWER BOUND:Packet.published_qpc stamped upstream,not game-pool GPU-copy/fence completion. Current-frame output is not available at proposed early boundary under current schedule.14.613ms model-exit→Present gap is observed,not proven free/idle budget. No new discovery needed to reconfirm this. No rendering/settings/code/receipts changed this review,only analysis/docs;no stage/commit/push.
- **Exact next action: qualify same-source-frame scheduling/synchronization at earlier native scene boundary, then existing depth compositor's actual RGBA8/view/device support.** Must retain native ordering and full output identity;explicitly qualify any bounded wait or retained-command mechanism rather than silently blocking capture callbacks. Existing complete-picture delay alone cannot restore later native effects. Shared batch closure still unqualified;do not blindly movePresent,expand shield replay or overlay stale poses. This is a measured integration blocker,not infeasibility or replacementPASS.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-31 Run223 observation startup/recovery repaired; rerun ready

- [Run223](runs/2026-10-31-codex-native-observation-startup-recovery.md). Actual041312run failed M1StartW3/controller7 before tactical gate. Observation header initialized but zero records; replacement ledger uninitialized. Run222 disabled presenter AND omitted its required passive ledger setup. Added shared tested passive initialization in actual receiver, without constructing presenter/granting Active/suppression permission.
- Recovery had deferred while game remained alive, then omitted new probe tags. Allowlist now includes verified full-support NATIVE-INSERTION-001 and PLAYER-REPLACEMENT-001, still rejecting unknown/unqualified transactions and live-game restoration. Exact failed run restored from hash-verified backups after process-absence check;recovery.json retained,historical PARTIAL unchanged. No pending transactions or owned SFC/render processes remain. No claim of controlled unload/normal exit for failed run.
- Native observer295 each32/64,Python observer6,startup/recovery13 PASS;actual addon/candidate rebuilt,current light gate valid,metadata-only receipt and nonexecuting observation preflight PASS. No SFC launched during repair,no appearance/settings change,no stage/commit/push. Existing game/client hashes restored and accepted installation unchanged.
- **Exact next action: sponsor reruns the same native insertion observation launcher.** Original picture only,uniqueF-CA/different enemy,camera/shields/weapons/brief pause;wait for two low exit beeps AFTER restoration. No useful rendering/timing records from failed run;earlier native insertion remains OPEN. Shield replay stays PARKED.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-29 Run222 metadata-only native insertion checkout prepared

- [Run222](runs/2026-10-29-codex-native-insertion-observation.md), [probe/contract/checkout](reconnaissance/probes/NATIVE-INSERTION-001.md). Sponsor said begin. Implemented default-off native phase/draw/target/output-readiness observer, reusing existing engine hooks and ReShade draw events. No new engine hooks, shader replay, native suppression or returned-image drawing. Shield replay remains PARKED.
- New preallocated 32,896-byte sidecar in existing session/user mapping; bounded single-thread ring, drop on saturation, external worker evidence <=8MiB. Native suppression independently vetoed in observation even if a permit is Active; receiver skips replacement/presentation. Private renderer uses current fresh capture and accepted appearance. Visual exit marker is NOT a completed/owner-exclusive batch proof; metadata availability is NOT full pose/camera/hash/GPU readiness authorization.
- Native observer286 checks each32/64; actual recorder13 including veto; transaction32 each32/64; new Python6 and existing replacement4 pass. Light scene/worker qualification passes. Addon/actual light component/candidate host rebuilt. Distinct metadata-only qualification and non-executing launcher preflight pass. Older shield/replacement source locks are historical/stale, not silently recertified. No game launched. Client/config hashes unchanged;20GB reservation passes;unstaged/uncommitted,parent e4d1e33.
- Separate launcher: `tools/d3d9_proof/start_d3d9_native_insertion_observation.ps1`. Unique F-CA versus different enemy, original game picture only. Camera/weapon/shield activity and brief pause/unpause. Wait for two low exit beeps after component restoration. No visible copy/preparation wait;90s from tactical gate within existing120s semantic watchdog. Prior controller8 does not prove a harness defect;controlled unload still must be observed.
- **Exact next action: sponsor checkout, then join native model/visual boundaries, sampled flush origins/RTV/DSV states and private output publication QPC/frame.** Qualify the actual native insertion boundary and exact-frame availability before connecting depth compositor. Absence from one sampled READY slot is not proof of permanent unavailability; initial resource import can temporarily acquire it. Do not paste stale output or expand shield replay. No assertion that returned native insertion is already fixed.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-29 Run221 live foreground failure; native scene insertion next

- Sponsor reports ship above shields AND pause text,confirms native scene insertion direction,rejects more shield replay complexity. [Run221](runs/2026-10-29-codex-native-insertion-reassessment.md),[evidence](reconnaissance/evidence/20261029-native-insertion-reassessment.json). Source20261029-055718-417633-in-game:5014suppressed/4997committed but shield captured0/replayed0/bytes0. Eligible empty-frame counts are not preservation proof. Run220 synthetic PASS did not qualify real producer join;game-readiness withdrawn.
- Normal game exit,renderer0,foreground restoration ACK1,accepted files/proxy rollback pass;controlled semantic unload NOT confirmed (controller8,Target exited before controlled component removal). No project/game processes remain at review. Do not conflate exit reclamation with controlled unload.
- Active beforePresent transaction works on already finished native colour/depth,though before ReShade effects. Native shield testON/writeOFF/additive means final depth cannot restore its blended colour. Pause text actual producer/state unjoined;don't invent UI Z values. Exact replay-guard failure unproved.
- PARK shield-replay branch/launcher as preserved experiment;no further expansion or same launcher as new fix. Reuse fresh capture/assets/simulation/camera and D3D9/Remix colour+physical depth output. Target native colour/depth insertion at selected mesh boundary,then normal effects/UI continue. No new sponsor launcher ready.
- Existing unused DepthCompositor/tests already prove synthetic native8MSAA depth insertion with subsequent near/far/UI draws. Not an SFC boundary proof. BGRA-only/rawdevice checks need actual view/device qualification;newer native evidence RGBA8/typeless. Model return+C4 flush conditional;shared006AB380 not owner-exclusive;sceneEnd not preUIproof.004103E2 already known generic trait dispatcher.
- Earlier exact-frame output readiness remains OPEN. Don't put N-1 picture onto N native scene or add an unmeasured wait. Source-to-Present lead is not before-shield readiness. No timing result or rendering changes this review.
- Documentation/status only,no source/settings/binaries/receipts changed,no SFC/GPU fixture launched,no stage/commit/push,parent e4d1e33. Small run221 metadata/native-order excerpts;existing20GB bounds. Prior tests/source preserved historically.
- **Exact next action:qualify selected mesh -> completed native batch -> real colour/depth target boundary and matching output readiness;reuse native depth compositor.** If runtime evidence is missing,prepare narrow metadata-only boundary/readiness probe excluding mesh/images. Fix controlled-unload defect before sponsor test. Do not redo broad discovery,late colour-paste or all-effects replay.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-28 Run220 native shields offline qualified; READY for sponsor

- Sponsor resumed. [Run220](runs/2026-10-28-codex-native-shield-connected.md), [evidence](reconnaissance/evidence/20261028-native-shield-connected.json), artifacts/player-replacement/run220/final.json. No SFC launched; Run216 remains latest accepted gameplay. New shield launcher READY after actual pixel/steady/fault/cleanup tests and read-only preflight. No alpha/formal milestone claim.
- Run219 native original-shader retention/owner hooks/same-source-frame assembly now connected. Qualify native shader at creation via supported reflection, special coverage disassembly/private metadata; reject unknown/sample-frequency/coverage/depth-output/partial-mask work. Foreign context cannot silently become empty; thread checks precede plain recording state. Single-sample replay does not prove native8MSAA edge identity.
- Full fixture exposed wrapped-versus-native GetDevice comparison; setup-only unique D3D11 private device tag now establishes same device without internal wrapper API. Fixed controller publication after source unmap; stop idempotent, controller destroyed before mapping close. New device clears old teardown ACK and preserves session counters. Fixture-owned synthetic FX recreated with device; failed runs retained, not mislabeled passes.
-286focused GPU/17ABI/583Python PASS. Final genuine Remix steady 599/600, three same-frame animated native shield pixel proofs; native outside/HUD exact, state errors0, resize/device recreation and owned exits0. Fault output/source-gap automatic resume and explicit-stop latch PASS, rearmed2,maxhold2. Hook restoration ACK1, setup rejects0. Current player/native-foreground gates issued through actual functions; dedicated light build/worker qualification refreshed and final fixture pair includes current component hash. No forged source-lock updates.
- Existing settings/physical hull depth/zero replacement offset unchanged. D24S8 reuses existing history;16planes/126.5625MiB output and32MiB native snapshot cap unchanged. Capture no allocation/wait/readback/IO. Native code pinned to process lifetime; hooks/resources restore/release. Only selected player shield context,not all effects/ships. Existing tuning/additive launchers preserved but their separate broad gates not renewed by this checkout.
- Source/config/client hashes and limits in final.json. Hash-verified archives for old closed support/generated GPU evidence keep aggregate 19,057,028,335<20GB; original gate packets/logs/results retained, restore archive before raw analysis. No active owned test/game/renderer, index empty, unstaged/uncommitted, parent e4d1e33. Documentation/Obsidian mirror updated; no commit/push.
- **Exact next action: sponsor runs start_d3d9_shield_replacement_session.ps1 with F-CA versus a different model. Let enemy hit shields,rotate/move,switch away/back,exit normally on request.** Review foreground order,solid registry,normal HUD/controls,counters/recovery,controlled unload/byte restoration and client hashes. Do not run broad discovery,reset appearance,start weapon/damage/BRK features or claim gameplay success before this checkout.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-28 Run219 PAUSED by sponsor; native shield connection not qualified for gameplay

- Sponsor explicitly says save and pause for the night. [Run219](runs/2026-10-28-codex-native-shield-connection.md), artifacts/player-replacement/run219/pause.json. STOP new work until sponsor resumes. No SFC/new full Remix foreground fixture run. Latest accepted gameplay remains Run216: solid registry, normal controls, foreground shields still unresolved in that installed result.
- Implemented native original-shader/binding/resource-version capture, x86 owner-qualified shield/C4 scope hooks, three frame/eight draw slots/32MiB GPU snapshot cap and worker setup. New4160B native-parent sidecar within existing64KiB replacement reservation; version2 ledger/output transport unchanged. Captured ship+1BC entry value is diagnostic, not proof of no effects; complete-frame invoked/rejected records and installation-frame exclusion determine empty foreground. Resource ID0 is not invented as invalid. Ordinary missing FX snapshots use existing bounded whole-picture grace/recovery, not instant permanent disable.
- Replacement/native foreground assembly uses source-frame-paired original shaders after hull composition. Optional history R32->packedD24S8 reuse adds no full-size plane (16plane/126.5625MiB output envelope unchanged); invalid source depth bit2/replaced hull bit0. Actual GPU min8 and invalid sample tests pass. Returned Run215 physical hull float depth/reflections/assets/settings unchanged. Native hooks restore byte gates/drain; code is explicitly pinned to process lifetime for epilogue safety. Do not claim in-process code-module unload.
- As-built271focused GPU/17x86 ABI/583Python tests PASS; M1 and normal/live return builds PASS. Source-freeze and native transitive-dependency build hashes match current source at pause; compiled binaries newer than latest edits. Builds are not full integration qualification. Full new Runtime/Remix foreground fixture NOT RUN; no native-foreground qualification receipt issued; older launch gates can be stale after substantive source changes. New shield launcher exists but NOT READY. Do not hand it to sponsor yet or manually amend receipts.
- Pending compatibility review: native target8MSAA versus single-sample replay. Historical masks full, but unsupported sample-mask/sample-frequency handling still needs qualification/guarding. Native shader reflection via supported IsSampleFrequencyShader/ReShade creation callback is a candidate, NOT implemented/settled. Do not silently assume arbitrary PS AA equivalence, invent a shader loader, or treat this as proof of a current blocker requiring sponsor input.
- Streamed existing metadata:304context draws, full raw hashes verified, native shield one-mip256x256 RGBA8 typeless, native RT linearRGBA8/8samples, stable VB/IB references (unbound entry outlier excluded), no negative base values. Evidence under run219; no fresh general survey. Native peer-owned foreground/effects beyond this player shield path remain outside this first checkout.
- Both client EXEs and current rendering/lights hashes unchanged. No game/renderer/fixture/compiler job remains; all known build sessions completed. Pre-build52file verified binary/receipt ZIP is not a full source rollback. Prior dirty work preserved, index empty, no commit/push. Source checkpoint archive/manifest is recorded in pause.json when written. Existing Fuel Guard daemon advisory only, no task daemon/server to restart. Obsidian tracker mirrors STATUS.
- **Exact next action on resume: review/guard native MSAA sample masks and sample-frequency shaders for single-sample replay, then run the genuine standalone --native-foreground steady/fault fixture; rebuild only if that review changes source.** After actual pixel/teardown evidence, qualify and refresh affected launcher gates before any sponsor SFC checkout. Do not rerun old blanket final_checks.py blindly, overwrite current settings, repeat camera/mesh/light discovery or claim a shield/milestone PASS.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run218 isolated foreground retention qualified; assembly still open

- Sponsor says proceed. [Run218](runs/2026-10-27-codex-native-foreground-retention.md), [evidence](reconnaissance/evidence/20261027-native-foreground-retention.json), [implementation contract](../tools/native_foreground/README.md). New isolated `tools/native_foreground` directory only; no production hooks/settings/launcher change and no SFC launched.
- Implemented preallocated exact GPU copies for mutable vertex/index/constant buffers and supported images, fixed18buffer/3image slots/4MiB packet cap, complete-only publication, session/frame/owner/revision matching, immediate-context/device checks and GPU-event-gated reuse. No capture-side allocation/wait/readback/IO. Source not mapped is an integration precondition; unsupported mip/layouts reject. Whole resource versions, not COM identity alone, are retained.
- Producer state machine excludes flush before depth writes are disabled, includes flush during restore, rejects nested ambiguity and wrong resource/state. This is NOT a live native-ID-to-translated-view join or arbitrary shader replay. Historical surveys show256x256format27 shield candidate and1x1format28 helpers; mip counts/all bindings still unqualified.
- Strict x64 build and53focused hardware D3D11 checks PASS. Actual additive pixels survive overwriting original VB/IB/CB/texture. Identity/partial/busy/retirement/cap/layout/deferred-context cases pass. Historical-size synthetic packet1,015,808B. Test readback/Flush/wait are fixture-only. Evidence/executable under artifacts/player-replacement/run218. Prior29check build superseded. No broad regression renewal because shared production source is unchanged.
- Full native shader/layout/sampler/SRV/CB binding retention, producer/view join and masked foreground assembly/occlusion remain OPEN. Existing126.5625MiB output budget unchanged; no extra fullHD plane authorized or allocated. Not ready for sponsor test, no shield-fix/live/milestone claim. Existing Run215 solid hull and Run216 gameplay remain current production authority. All work unstaged/uncommitted, prior dirty changes preserved; no persistent process required.
- **Exact next action: extend the isolated fixture with original draw-binding retention and same-frame foreground assembly only on replaced hull pixels, qualifying front/back occlusion and output-resource reuse, then connect the native shield producer to the existing transaction.** Do not restart discovery, recreate arbitrary SFC shaders from metadata, alter materials/physical hull or enable unqualified replay.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run217 shield boundary characterized; native foreground preservation next

- Sponsor authorizes boundary trace. [Run217](runs/2026-10-27-codex-shield-boundary-characterization.md), [evidence](reconnaissance/evidence/20261027-shield-native-boundary.json), [bounded next interface increment](reconnaissance/native-foreground-preservation.md). No implementation/settings/hooks/build/GPU/gameplay changes. Run215 remains qualified;Run216 actual registry-solid/clean-unload result remains latestgameplay.
- CONFIRMED pinned mainline:owner+88visual call0041655A,helper004103E2(roleunassigned),owner+1BCshield state->004165AAcall00426563,return004165AF,callee ret4 at00426883. Per-ship span,not a globaltransparent pass.5byteanchors verified. Initial callee-only stack search foundnone;caller-return search supersedes that negative result.
- Existing Run172traces provide304context-matched sampled draws:303with depthtestON,depthwriteOFF,additiveONE/ONE;1unbound/unblended flushoutlier retained. Federation97qualified,Romulan206.15/71qualified contexts followed by opaque depth-writing draws in SAMEcontext beforePresent,max41/18. Exactresource filename->translatedlabel/owner exclusivity not inferred;sampledflushcontext is not an exclusive geometry producer. Historical shield-context/state join nowconfirmed;latestrun pixel joins notnewlycaptured.
- Streamed archived559.5MBmetadata in1MiBblocks,verifiedbothfullhashes,no extraction/ship/imagepayload. Existing303state joins crosschecked against acceptedreviews. Nativeopaque/transparent work interleaves,so no globalearlierhook shortcut. CurrentfinalRGB/depth cannot generically recover clipped additivecontribution;counterexample passes. Don't use colour subtraction,depthbias,forcedshieldZwrites or move validhull.
- Next interface must retain selected nativeforeground work and restore it after corresponding replacement on SAMEsourceframe. Need immutable/snapshotted dynamicbuffer versions or genuinely isolatedlayer;COMpointer alone is not dataretention. Avoid doubling effects outside hull;qualify foreground/front-back/occludingobjects. Existing output is closed-frame asynchronous;movingPresentcode earlier alone does not preserve pairing. Current output126.5625MiB leaves insufficientroom for anotherfullHDtexture;qualify resource reuse/reduction,not silentcapincrease. Do not invent renderer/shader/UV replay frommetadata.
- Current task is read-only characterization COMPLETE,shield implementation stillOPEN. No new runtime discovery needed merely toidentify this boundary;qualify boundedresource/state/layerretention offline first. Only if a producer/resource join remainsmissing duringimplementation,prepare shield-scoped counters rather than broadsurvey. Originalcaptures/reviews unchanged;small scripts/derivedJSON under artifacts/player-replacement/run217. Run/evidence/interface/familymap/STATUS/HANDOFF updated,unstaged/uncommitted,parent e4d1e33. Fast byte/hash/order/arithmetic/JSON/path/diff checks only. Focus tests to changedcontracts;do not renewGPUcampaigns for formatting-only identicalbinaries.
- **Exact next action: implement and offline-qualify bounded same-source-frame native shield draw/layer retention using the Run217interface sequence,then connect foreground assembly without altering current physical hull depth or appearance.** No newgeometrydiscoveryrun,globalinsertionassumption,all-effectsrollout or milestone claim.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run216 registry fixed in game; shield ordering next

- Sponsor finished Run215 checkout: lettering SOLID,no other gameplay/HUD/control issues;grid intersection correct,but replacement covers foreground shields. [Run216](runs/2026-10-27-codex-registry-live-shield-review.md), [evidence](reconnaissance/evidence/20261027-registry-live-shield-review.json). UTC025849run error=null,normal exit,controlled unload/controller0,renderer0,hashes/settings unchanged.4911suppressions,4893commits,rejected0,13repeats/peak2,3reactivations,4recoveries including shutdown. Not zero-gap/seamless/full replacement or formal milestone PASS.
- Read-only review confirms late Present composition overwrites covered pixels after native effects are in saved colour. Depth cannot preserve a blended foreground contribution absent from it. Pinned static shield path:00426116acquires shields.bmp into008F522C;00426563candidate selects it at004265DF;0042660Crequests+C4(0),00426839restores1. Known manager007B8D4C+C4->0069EC60->device state14(depth-write enable).9byte anchors,vtable,string verified. Latest live shield translated draw/state/order join NOT captured;cause remains STRONG HYPOTHESIS,not proof every blended draw is shield.
- Keep physical hull depth/reflections/current settings;do not undo registry fix or shift ship height/bias to hide ordering. Need opaque replacement before foreground effects with exact source-frame pairing. Merely moving asynchronous Present code earlier is NOT sufficient;do not invent unqualified effect replay or force shield depth writes.
- No implementation/config/build/new GPU/general regression work for review. Existing Run215 source/binary qualifications remain valid;fast JSON/static/path/diff checks only. Original run packets/logs/results retained,no new game launched. Run/evidence/STATUS/HANDOFF updated,prior dirty work preserved,unstaged/uncommitted,parent e4d1e33. Obsidian snapshot refreshed separately;no extra sponsor run yet. Adopt focused testing;avoid broad renewals for unrelated or formatting-only changes.
- **Exact next action: qualify the identified shield path's native drawing boundary relative to opaque ships using existing survey call-origin/state evidence first, preserving synchronized background/replacement/effects.** Only if that join is missing,prepare a narrow shield-resource/state/order observation;no broad geometry recapture or new architecture.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run215 physical hull-depth fix READY for sponsor

- Sponsor authorizes registry-hole repair. [Run215](runs/2026-10-27-codex-physical-hull-depth-fix.md), [evidence](reconnaissance/evidence/20261027-physical-hull-depth-fix.json). Pinned API has no separate physical first-hit depth output; new adapter-owned D3D11 geometry-only depth pass uses identical cached triangles/current matrices,while ordinary D3D9/Remix still renders colour/reflections. PSRR/PSTR and sponsor settings unchanged. No vendor patch,RGB keying,roughness change or hole filling.
- PhysicalHullDepth caches one immutable auxiliary geometry pair per resident content;shared owners reuse it. Up to32pose submissions match the exact submitted returned scene. Existing256MiB resident cap includes auxiliary buffers;extra private D32=8,294,400bytes. Full conservative16plane output132,710,400bytes stays below128MiB. No extra shared surface/lease/refresh cap/SFC hook IO or wait. Existing post fence covers physical-depth and grade/coverage. Old vendor primary depth must NOT regain hull-mask authority.
- Full returned-image viewport,then receiver tactical mapping once. Initial offline attempt double-applied native viewport and failed;corrected adapter mapping restores all65holes with exact15,267pixel reference coverage,zero extra/missing,max depth difference1.61e-6. No canonical transform/UV/normal/image edits. Opaque rigid triangles only;no new translucent/skinned support. Union coverage remains not per-object picking.
-60nativeGPU hull checks,existing65combined-post/native checks,579Python PASS;strict normal/candidate builds PASS. Actual replacement first600/600,final599/600with identical host binary;deliberate output/source-gap recovery and explicit stop PASS. Final normal591,initial596,late596,tuning596 of600pass their existing gates and381file frozen content comparison. Both replacement/tuning launch preflights PASS. Source/binary receipts issued through actual tests,not manually updated. GPU-only captured-FCA fullHD benchmark4.414us median9x32passes;not end-to-end or stress timing. Vendor device-object warning retained;owned exits0.
- No new SFC launched. Prior actual UTC020234replacement normal exit/controlled unload/hashes remains Run214 authority. Late and final-repeat initial fixtures refused prelaunch1GiB reservation;verified archive/temporary comparison restore allowed bounded retry. Archives/logs/scripts/settings backups/fixtures under artifacts/player-replacement/run215;closed game GPU derivatives archived with run215receipt,original gate/results/logs intact. Older closed fixture support copies also recoverably archived;aggregate18.889GB<20GB. Restore archived inputs before reuse. Current rendering/lights byte-identical after tests. Implementation+docs and prior dirty work unstaged/uncommitted,parent e4d1e33;no push. No owned game/renderer remains.
- **Exact next action: sponsor runs start_d3d9_player_replacement_session.ps1 with F-CA versus another model,checks lettering against bright shield/effects and exercises camera/movement switches,then exits normally on cue after restoration.** No setting changes or discovery repeat. Offline fix ready,not new gameplay PASS,alpha readiness or formal milestone completion.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run214 registry-depth cause reproduced; fix pending

- Sponsor reports revised replacement works apart from see-through registry. [Run214](runs/2026-10-27-codex-registry-depth-investigation.md), [evidence](reconnaissance/evidence/20261027-registry-depth-holes.json). Latest UTC020234game: error=null,normal exit,controlled unload/controller0,renderer0,accepted hashes/settings unchanged;5301suppressions,5291commits,2reactivations,peakhold2. No seamless/alpha/formal gate claim.
- CONFIRMED offline actual-capture replay:65registry/small-surface pixels have background sentinel depth. Reflection PSR off alone restores all65with zero lost coverage; transmission toggle changes nothing.56texture uploads fully opaque;many near-black pixels remain solid. Compositor uses depth,not black RGB. Pinned NVIDIA0a6cd5b source confirms exported primary depth can be virtual/reflected depth and misses. Physical-hull coverage cannot rely on it unchanged. This is not proved AA/black-background transparency.
- Low roughness generated from dark markings contributing to mirror eligibility is STRONG HYPOTHESIS; aligned original hull masking older holes is HYPOTHESIS,not historical paired-image proof. No production code/settings/assets/dependency change. Child-only PSRR=False is a compatibility control with mirror-quality tradeoff,not deployed. Do not silently change sponsor materials or disable all reflections.
- Three bounded standalone children exit0,no remaining owned processes;vendor device-object warning retained. Initial fixture setup failures preserved separately. Evidence/scripts/comparison PNGs and SHA-verified recoverable bulk under artifacts/player-replacement/run214;restore archived inputs before reuse. Native lights not replayed,not exact live-colour comparison. No new SFC launched. Run213 implementation and prior notes remain unstaged/uncommitted,parent e4d1e33. Documentation JSON/path/diff and settings checks only;no rebuild needed. Obsidian tracker refreshed separately when accessible.
- **Exact next action: qualify physical first-hull depth/coverage for the Remix adapter while retaining reflection rendering and exact frame pairing; inspect supported pinned outputs before defining a geometric-depth adapter extension.** No RGB keying,guessed hole filling,new gameplay discovery,alpha rollout or fixed-claim from PSRR-off control.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run213 automatic replacement recovery READY for sponsor checkout

- Sponsor reports initial replacement worked, then permanently shut off during camera testing; directs temporary original rendering followed by enhanced return as soon as fresh output is ready. This supersedes Run208/209 ordinary-failure latch. [Run213](runs/2026-10-27-codex-player-replacement-auto-recovery.md), [evidence](reconnaissance/evidence/20261027-player-replacement-auto-recovery.json), [current v2 contract](reconnaissance/player-replacement-transaction.md). No new appearance/alpha feature or renderer architecture.
- Actual UTC-named20261028-012300game run:2432suppressed,2427matching Remix commits,rejected0,repeated4/max2,recovered1; supports initial replacement then old latch. No version1 reason trace: exact camera cause/single-frame loss unproved. Normal game exit/renderer0/accepted hashes and launcher settings unchanged; controller8/target exited before removal, so controlled unload NOT proved. Treat partial cleanup separately from sponsor-observed working replacement; don't invalidate useful evidence or claim full PASS.
- Version2 Store still4416bytes; NativeFallback4 restores original after acknowledged intact native frame, then automatically re-enters Priming at a new generation when source/renderer capabilities are healthy. Fresh exactly paired canary/output required before suppression resumes. No cooldown,renderer restart,geometry reconstruction or texture reload. Brief whole-picture hold remains max2extra presentations;50ms pending-input/first-list expiry,session/owner/revision/frame/checksum/epoch and GPU ownership checks unchanged. Explicit stop/disable stays off; existing unsupported-device/recreation restrictions remain.
- Added rearmed/native-fallback-state/cause counters in former padding and bounded five-second supervisor snapshots. Historical v1 decoder supported; native peers/new qualifications require v2. Last non-shutdown cause retained separately from current terminal stop. No render-hook IO/allocation/wait,new surface pool or refresh cap. Capture-first primary/secondary suppression and source identity remain intact.
-579Python PASS;32checks per32/64GPU transaction +12actual x86 recorder; full native component/proxy/gate and light observer/worker regressions PASS; pinned normal/candidate/receiver/return builds PASS. Actual Remix steady600/600; fault test with one/four missed outputs returns to native then reactivates generation4; one invalid source frame reactivates generation6; explicit stop stays off. Two reactivations,peakhold2,native HUD/background exact,state0,resize/recreation,owned exits0,renderer **loads=1**. Fault's shutdown refusal is expected. These use synthetic native receipts, not a new SFC camera test or exact latency measurement.
- Existing normal/initial/late/live-tuning qualifications and both current launcher preflights PASS. Artifact paths/logs/fixtures/settings copies under artifacts/player-replacement/run213; versionable evidence records exact counts. Native unit proofs moved to artifacts/player-replacement/native-tests instead of overwriting Run208 history. Current lights/rendering match pre-test bytes; temporary R3 comparisons finally restored. Original client files unchanged, no SFC launched by Codex.
- One late fixture attempt refused before launch for1024MiB reservation within20GB. Reviewed closed game-run GPU derivatives SHA-verified archived (89,782,046bytes saved), original gate packets/logs/result intact; standalone bulk similarly archived. Per-run receipts retained; restore before raw/image inspection. Aggregate below20GB,90s tactical/285s workflow/128MiB controlled output and image/log bounds unchanged. No active owned tests/server needed. Parent e4d1e33; current implementation/evidence and prior alpha/BRK notes unstaged/uncommitted; no push.
- Alpha scope remains replacement+weapon lights+damage textures+fast break model,LOD optional. BRK preload discovery retained; do not start alpha additions or interface audit refactors while validating replacement recovery. Renderer-independence gate OPEN. Frequent fallback is still a playability/performance issue, not automatic success merely because resumption exists.
- **Exact next action: sponsor reruns the same start_d3d9_player_replacement_session.ps1 with F-CA versus a different model, exercises camera movement/switches freely, then exits normally on cue after restoration.** A sustained gap may show original briefly; enhanced ship should return automatically. Review new reason/reactivation counters,visible recovery,continuous identity,controlled unload,normal exit and hashes before declaring fixed or expanding replacement. No timestamps,manual RE,on/off cycle or discovery repeat required.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run212 _BRK preload inspected

- Sponsor identifies destruction asset as `_brk.mod` and requests inspection. [Run212](runs/2026-10-27-codex-break-model-inspection.md) confirms installed FCA_BRK/KFF_BRK files, same MDLS/STRS/MATS/MOD0 container family, and existing setup load evidence. Bounded chunk inventory does not decode piece boundaries/animation. No asset exported, gameplay launched, source/hook/renderer/settings changed or new model supplied from disk.
- Existing early-model path requests suffixed visual at0041579D→0042F39A, then004157A8→0053F2D6. Pinned client bytes confirm setter writes **ship+8C**, distinct from primary+88. Run177 already measured successful break loads before first tactical gate: FCA_BRK36.1396msload/30.1368mslead, KFF_BRK7.1914msload/6.6709mslead; correct owner associations, distinct asset epochs, no missing referenced IDs. Native load readiness is not Remix readiness. Do not request another discovery run for these facts.
- STRONG HYPOTHESIS: qualify fresh early capture/retention and backend preparation while ship alive, then activate retained break resources at destruction. Do not cold-load by assumption at explosion or bypass the fresh-capture pipeline with disk MOD conversion. Loader lacks existing render collector manager context; safe snapshot/lifetime and piece transforms/ownership/retirement/activation remain unqualified. No generic one-rigid-instance breakup assumption.
- Alpha requirements remain replacement + weapon lighting + damage textures + fast break model; LOD optional. These new records remain unstaged/uncommitted after published checkpoint e4d1e33. Runtime qualification/launcher remains Run209, renderer-boundary gate OPEN. Original client pinned SHA confirmed; bounded file/header and static-code reads only. No new test/build needed for documentation; paths/diff/mirror checked.
- **Exact next action: sponsor performs the prepared player-replacement checkout unchanged; review it before implementing early BRK capture and destruction piece-state handling.** Prior destruction captures may supply further evidence; inspect before asking for a new run. Do not infer alpha readiness from native preload or change the prepared test.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run211 alpha scope recorded; replacement checkout remains next

- Sponsor explicitly defines alpha mod release needs in [SFC-ALPHA-SCOPE-20261027](decisions/2026-10-27-alpha-release-scope.md): replacement **plus required weapon lighting, damage textures and fast-loading destruction/break model**. LOD models are **optional**, not an alpha blocker. SFC-19 tracks this in STATUS. No numeric destruction-load threshold, loading design or expanded renderer/effects scope inferred.
- Sponsor notes damage textures are not currently read by the path. Weapon-light observations do not establish applied replacement lighting; break-model transition/loading remains unqualified. This was documentation only: no implementation, build, capture, gameplay or changes to current appearance/launcher. Existing CDD snapshot and formal gates unchanged; no alpha readiness claim.
- Run210 checkpoint e4d1e3320bfcee2b875b6a8c0957db7e2dba7695 was committed/pushed and verified on origin/master; that publication is complete. This new scope note is separate unstaged documentation unless separately committed. Current runtime qualification remains Run209. Preserve previous audit findings and prepared test; do not begin the listed alpha features from a note-for-record instruction alone.
- **Exact next action: sponsor performs the prepared F-CA player-replacement checkout and exits normally on cue; review actual replacement, effects/UI behavior, receipts, cleanup/unload and hashes before planning the required alpha additions.** No additional sponsor action or game launch needed to record this scope.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run210 audit documented; reviewed implementation checkpoint authorized for commit/push

- Sponsor requested read-only renderer-interface audit, then explicitly authorized documenting/committing/pushing the accumulated state. [Run210](runs/2026-10-27-codex-renderer-audit-commit.md), [audit findings](reconnaissance/2026-10-27-renderer-boundary-audit.md). No interface refactor or new rendering implementation. Preserve existing sanitized history; publish to existing origin/master with a normal fast-forward push. The commit containing this entry is the checkpoint; use git log/status for its final hash and remote state.
- Run209 remains the runtime qualification authority: first player-replacement checkout READY, gameplay still pending. Audit confirms shared source/identity/transaction foundations but live preparation/startup/materials remain Remix-specific; return sharing is D3D11-specific. ReShade event entry and compositor are separate. Third surface is union coverage carrying an anchor label, not per-ship picking. Renderer-independent gate/SFC-07 remains OPEN; future adapter/completed-picture contract extraction recommended only after checkout.
- This checkpoint includes accumulated approved async-material/mapping/configuration/tuning/light-angle/player-transaction source,tests,small evidence/probes and records since parent93e8dba. Current appearance and historical R3 snapshot retained; source/game images untouched. No game launched for audit/publication. Native/GPU evidence from Run208/209 remains applicable; fast Python/preflight/diff/publication checks run before commit. No staged game/third-party binaries,private screenshots,archives,generated captures or secrets. Keep ignored raw evidence/ZIP receipts locally; a fresh clone still needs dependencies and qualification.
- README now distinguishes multi-ship additive proof from offline-qualified player replacement and explains current launch choices. The replacement launcher remains separate/default-off and unchanged. Publish/remote verification outcome is reported after Git creates the commit; do not infer a gameplay PASS from a successful push. Previous uncommitted-only instructions are superseded by sponsor's explicit commit/push authorization for this checkpoint.
- **Exact next action: sponsor runs start_d3d9_player_replacement_session.ps1 from the usual elevated parent, using F-CA versus a different model; perform camera/movement/switch/weapons-shields checkout and exit normally on cue.** Then review actual suppression/paired-frame receipts, visible behavior,cleanup/unload,normal exit and hashes. Do not implement audit recommendations,rerun discovery,reset tuning,or expand all-ship replacement before that review.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run209 READY for sponsor player-replacement checkout

- Sponsor resumed overnight pause. [Run209](runs/2026-10-27-codex-player-replacement-qualified.md), [versionable evidence](reconnaissance/evidence/20261027-player-replacement-prepared.json), [transaction contract](reconnaissance/player-replacement-transaction.md). Run208 implementation unchanged; no new rendering work. This is offline readiness, **not SFC replacement or formal milestone PASS**.
- Reviewed final Run208 steady054131600/600 and faults054158 results; actual source/binary/placement/dependency qualification issued at artifacts/player-replacement/qualification.json. Steady601total commits/603synthetic suppressions, rejected0/recovery0; fault one missing output resumes, two revoke/latch native, maxhold2/recovered1. Exact source HUD/background, state0, resize/recreation and owned exits pass. Genuine Remix/transport/receiver; source receipts are synthetic.30checks per32/64GPU +12actual x86 recorder +578Python/native regressions remain valid against unchanged source.
- Refreshed existing normal1.5.2 and candidate1.6.1 initial/late/tuning gates through actual fixtures. Measured600frame windows:normal592,initial599,late retry599,tuning595. Accepted material-content comparison remains exact, scalar tuning generated_bytes0. Initial late control failed four consecutive omissions at200241–200244 near first match (settled596/600); retained as partial, one identical repeat passed unchanged gate. Startup variability unresolved; do not claim zero omissions or SFC game-frame loss. No gate relaxed, source patch or hidden retry loop.
- Current rendering/lights byte-identical to saved sponsor settings; hashes in evidence. Temporary R3 only used for frozen offline comparison, finally restored. Both **current tuning and player-replacement read-only preflights PASS**. Tuning launcher/offset remain available and distinct. No SFC launched; no active owned game/renderer required. Version1 ledger4416B/two pending pairs+complete pre-effects image remain;50ms pending admission and two extra whole-picture presentations are distinct. Native stop acknowledgement/unload still requires actual gameplay verification.
- Player selection is unique configured F-CA model, **not proved engine player flag**; use F-CA versus a different model. Never first-observed owner. Other ships/effects stay native; zero offset in replacement mode only. First keep native rendering until paired canary/output authorization; capture before counts0 at006AC5A0 primary0042E55D/secondary0042E626. Sustained failure restores intact native frame then latches until restart. Do not turn fallback into repeated steady-state blinking.
- Artifacts: Run209 fixtures.json, logs, settings backups,final.json and per-run run208-archive.json. Reviewed bulk ZIP-compressed with decompressed SHA verification, original logs/results retained; restore before raw/image reinspection. Aggregate includes player-replacement archives and is below20GB (exact count in evidence). Existing90s tactical/285s workflow,128MiB controlled output and capture/log/image bounds retained. No persistent server; Fuel Guard advisory daemon unchanged. HEAD93e8dba, prior accumulated work retained, index empty/no stage/commit/push.
- **Exact next action: sponsor runs tools/d3d9_proof/start_d3d9_player_replacement_session.ps1 from the established elevated PowerShell parent, enters F-CA versus a different model, then tests still/camera/movement/switch-away-return/weapons-shields and exits normally on the two-beep request.** Expect one aligned player ship, no offset duplicate; other ships/HUD/controls normal. Keep game open through restoration. Review suppression/paired-frame/recovery receipts, depth, cleanup/unload,normal exit and hashes before claiming replacement demonstrated. Do not rerun discovery, reset tuning, edit qualification hashes, revive historical additive suppression authority or start all-ship rollout yet.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run208 paused; player transaction implementation

- Sponsor explicitly requested overnight pause. **Do not resume tests/gameplay until sponsor resumes.** [Run208](runs/2026-10-27-codex-player-replacement-transaction.md) and [version1 transaction contract](reconnaissance/player-replacement-transaction.md) are the current implementation record. Run207's additive missing-output blocker is historical; its zero-count analysis remains required evidence. Depth/alignment sponsor baseline accepted; no repeat discovery.
- Implemented default-off capture-first native suppression at006AC5A0 primary0042E55D/secondary0042E626; original arguments observed before count0, wrapper still executes. Unknown/nested/non-mainline/list mismatch invalidates whole transaction. First-list decision retained across same-frame primary/secondary; revocation still invalidates. No stored geometry/images or shared downstream flush changes. Selection is the unique configured F-CA fixture, **not a verified engine player flag**; reject duplicate matching owners. Other ships/effects remain native; zero offset only in new mode.
- New4416byte version1 session/PID ledger at12MiB-64KiB: source-frame/generation/owner/revision/model/source/thread/epoch receipts, next-frame permit/first-list50ms lease and two output bindings. Two pending color/depth pairs + one last-complete pre-ReShade image. Commit offscreen, present whole completed scene/HUD/ship. Pending input50ms/two-prior-frame guard retained; already complete picture may repeat for two extra presentations, then revoke and latch native until restart. No cap/prediction/new stale overlay. Cache before effects prevents repeated grading.
- Native stop worker sets native_stop and waits at most2s for a newer intact-source acknowledgement before callback drain/byte restoration/unload; status12 retains hooks/storage when no acknowledgement. Never wait in render hook. Abrupt device loss cannot recover a destroyed image; recreate latches native. No controlled SFC unload/runtime suppression claim yet.
- Final native checks PASS30per32/64GPU transaction +12actual x86 recorder checks;578Python PASS, native full component/proxy/gate/contracts and dedicated light observer/worker tests PASS; return/receiver/normal/candidate builds and buffer regressions PASS. Final-source standalone steady **600/600** frames, exact source HUD/background/state0, resize/recreation/normal exits. Already-running fault fixture also finished: one withheld presentation resumes, two latch native; repeat_max2/recovered1, exact native recovery markers/state0/normal exits. These are genuine pinned Remix/receiver tests with historical captured assets and **synthetic source receipts**, not SFC gameplay.
- Final raw runs: artifacts/remix-runtime/runs/20261027-054131-181602-return-fixture and20261027-054158-705753-return-fixture. Logs/builds/settings backups/ZIP archive receipts and **pause.json** under artifacts/player-replacement/run208. Final_checks supervisor was stopped to prevent further tests; current fixture was allowed normal cleanup. All owned fixture/renderer/game processes checked absent. No SFC launched. No persistent server needed; Fuel Guard existing daemon advisory only.
- Final replacement qualifier NOT run/receipt NOT issued. Legacy normal/initial/late/current-tuning gates may be stale after source edits; refresh through actual tests, never edit hashes. New launcher exists but **not ready for sponsor** until gates/preflights pass. Current rendering and lights byte-identical to pre-work backups, hashes in pause.json/Run208. FrozenR3 comparison sequence had not started. Keep current sponsor edits; R3 only temporary offline reference with finally restoration.
- Prior Run194–207 dirty work retained on93e8dba, index empty, no stage/commit/push. Reviewed completed bulk compressed with decompressed SHA verification; per-run run208-archive.json receipts retain provenance. Current aggregate includes new player-replacement folder and remains below20GB; exact count in pause.json. Failed intermediate checks preserved: readback-induced lease expiry, initial incomplete-padding parser test, restricted temp-access errors, and wrongly coupled whole-picture age guard. Corrected without relaxing pending-input freshness. Older C++20 fixture stack problem resolved using production C++17/MT, no production stack increase.
- **Exact next action on resume: read pause.json and the two final fixture results/logs, then run tools/remix_runtime/player_replacement.py --steady <054131 run> --faults <054158 run> if checks agree.** Then refresh normal/initial/late/tuning gates with preserved current settings and pass replacement/current-tuning read-only preflights. Do not blindly rerun final_checks.py (starts/archives a whole sequence), launch SFC while paused, repeat seam/camera/depth/texture discovery, loosen receipt matching, or overwrite tuning. Sponsor checkout once ready: usual F-CA versus different model, one aligned player ship, still→camera/move/turn/switch→weapons/shields→normal exit on cue. No milestone or live replacement PASS claimed.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-27 Run207 player suppression boundary tested; presentation recovery BLOCKED

- Authority: sponsor-approved player-replacement plan, including explicit stop if current buffering cannot prevent a suppressed source presenting without replacement. Accept sponsor-confirmed depth/previous alignment; no repeat discovery. [Run207](runs/2026-10-27-codex-player-replacement-boundary.md), [probe](reconnaissance/probes/PLAYER-REPLACEMENT-001.md), [evidence](reconnaissance/evidence/20261027-player-suppression-boundary.json).
- Read-only pinned-client verifier confirms13anchors, manager vtable007B8D4C+180h→006ABFC0, zero-count guard branches006AC006→006AC561 before list dereference. Actual439/1494byte excerpts tested only in standalone x86 process:225checks,32branch cases, unreadable list, stack/registers/manager bytes pass. State virtual methods STUBBED; not actual driver/hook/gameplay proof. Local proprietary excerpts ignored in artifacts/player-replacement/run207; do not publish them.
- CONFIRMED blocker: existing receiver129restores original source before slot140/composition158; missing output reaches164 with restored source. It is safe for additive because original remains. Actual History32/64GPU counterexample10checks each: suppressed source + missing replacement → ship hole, even with correct matching HUD/depth/frame. No unsuppressed alternate source/transaction exists. Next-frame revocation cannot reconstruct missing saved pixels; don't mask with asset-ready flags, waits, new age limits or continual original fallback.
- Runtime suppression/capture/transport/renderer/compositor untouched. No game/Toolkit/Remix host launched or active game observed. Current tuner preflight and575Python regressions PASS; strict native probe builds PASS. No new runtime launcher. Appearance TOMLs and client files unchanged; depth/alignment not invalidated. Prior dirty work/HEAD93e8dba/index empty retained; no stage/commit/push. No project quota-based stop; this is the plan's explicit safety stop.
- **Exact next action: qualify replacement-specific presentation commit/rollback that supplies an intact frame on missing output before enabling capture-first zero-count player suppression.** Test first frame, single/consecutive misses, reset/disconnect. Do not blindly skip whole model function/shared batch flush or repeat texture/depth/camera discovery. Old Run206 tuning remains available; read its axis correction before editing lights.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-26 Run206 corrected light world axes

- [Run206](runs/2026-10-26-codex-light-axis-correction.md): sponsor reports Run205 azimuth moved vertically with reversed sign. Actual captured supplied matrix maps mesh-local Y to WORLD Z. Run205 world-Y-up assumption is SUPERSEDED; do not reuse it as execution authority. Original native direction remains unchanged; correction only affects user angle conversion.
- Source azimuth atan2(y,x), elevation atan2(z,hypot(x,y)); positive elevation raises source toward +Z, opposite submitted ray. Positive azimuth rotates +X toward +Y in tactical plane. Vertical-pole bearing zero deterministic; zero offsets preserve original exactly. Position/focus unchanged. 575 Python tests PASS; actual build/GPU/preflight outcomes in [evidence](reconnaissance/evidence/20261026-light-axis-correction.json).
- Saved light0 -10/0 and light1 +10/0 migrated to azimuth0/elevation+10, old/new vectors match <1e-12 against qualified historical native bank. Latest performance capture intentionally saved no raw bank, so identical CURRENT scenario appearance still requires confirmation. Exact old TOML backed up artifacts/light-angles/run206/lights-before.toml. Other light/rendering values preserved. No dome automatically removed; no controlled cross-ship shadow proof.
- Most recent030239 sponsor run normal exit/renderer0/unchanged critical hashes. No Codex gameplay launch. HEAD93e8dba/prior unstaged work retained; no stage/commit/push. Superseded Run205 offline bulk archived recoverably with SHA checks; logs/receipts retained. No active game/renderer observed before rebuild.
- **Exact next action: restart start_light_tuning_session.ps1, confirm saved look, then increase elevation_degrees to raise the light.** Do not swap model axes or globally negate native directions. Saved R3 is historical rollback; preserve newer sponsor edits.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-26 Run205 directional light angles

- [Run205](runs/2026-10-26-codex-light-angles.md): directional `angle_mode=offset|absolute`, `azimuth_degrees`, `elevation_degrees` now exposed in lights.toml. Defaults zero, all existing settings preserved; world Y up SOURCE angles, inverse ray direction; focus/position unchanged. Nonzero other shapes rejected. No wire/native hook/asset changes.
- 572 Python tests PASS; actual build/GPU/launcher outcomes in [evidence](reconnaissance/evidence/20261026-light-angles.json). No game launched by Codex. Run204 stable/fun by sponsor. Latest012701 actual run normal exit/unchanged hashes/proxy restoration, but controller8/process-exit reclamation and missing persistent summary remain PARTIAL evidence, not clean-unload proof.
- Current sponsor rendering edits preserved; R3 remains protected rollback snapshot/ZIP, not current-file overwrite authority. Prior dirty work/HEAD93e8dba retained, no stage/commit/push. Completed Run204 offline bulk archived recoverably with decompressed SHA verification under artifacts/light-angles/run205; do not blindly reread absent raw files without restoring archives.
- No global illumination automatically disabled. Three-directional setup is optional manual project_fill type change; removing dome does not remove indirect light. Only Remix instances receive Remix cross-object shadows; controlled shadow test pending. Positional orbit/ship-relative directions not implemented. Reader requires one process restart; no active game/renderer observed before rebuilding.
- **Exact next action: restart start_light_tuning_session.ps1, set an existing directional light elevation_degrees=25.0, save and visually confirm.** Later edits apply live. Do not re-plan settled pipeline or restore older settings over sponsor edits.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-26 Run204 current D3D9 live tuning READY; sponsor baseline R3 protected

- Sponsor authorized moving tuning to the CURRENT fast D3D9 baseline and preserving their NEW settings. [Run204](runs/2026-10-26-codex-current-d3d9-live-tuning.md), [probe](reconnaissance/probes/D3D9-LIVE-TUNING-001.md), [evidence](reconnaissance/evidence/20261026-current-d3d9-live-tuning.json). M1 integration/performance continues; no new gameplay or milestone PASS. SFC-17 implementation ready; actual extended tuning checkout pending.
- Authoritative saved appearance is [revision3](reconnaissance/evidence/baselines/20261026-sponsor-appearance-r3/README.md), NOT older Run203/pre-consolidation/R2 or factory defaults. Exact rendering/lights/placement snapshots and hashes preserved; active files byte-identical after work. Key values: emission1.2, brightness70, exposure-0.5, contrast1.3, gamma0.7, saturation0.9, bloom10/0.95/2. Complete files control restoration. Verified independent backup outside Git: `C:\Project\SFC-Modernize Engine Backups\20261026-appearance-r3.zip`. Do not delete that backup as test output or automatically overwrite newer sponsor edits.
- Existing `tools/remix_runtime/start_light_tuning_session.ps1` now forwards to ordinary-D3D9 multi-ship `-Tuning`, explicitly using pinned1.6.1 async-material checkout/current header/host. Older generic PowerShell -LightTuning entry also routes here. No builds on each launch, Toolkit or SDK mesh renderer. Normal1.5.2 short diagnostic remains separate; no global runtime promotion. Old SDK tuning/source receipts are historical/stale; do not revive that route by editing receipt hashes.
- Image/bloom/quality valid packets are cached by a backend reader and applied at renderer frame boundaries with rollback. Native light config reload uses fresh shared observations and matching packet/shape revisions. Material worker reuses prepared images for scalar edits; derived-map changes use existing functions outside callbacks. Supported USD flat library and distinct-second notification retained. Native geometry/UV/original images/emission math and source hook architecture unchanged. Scene catalog/living-owner tracking unchanged.
- Tuning source/controller1800s, workflow/guard/live-input/receiver/control-host1980s; no90/120/285s mid-session cutoff. Existing preparation/activation watchdogs,256-edit controls and image/log/20GB bounds remain. Five-second supervisor samples, bounded counters/latest native lights; no screenshots/full-rate geometry. No timed motion/on-off instructions. Exit normally when finished; not an unlimited run. Warm activation remains the existing180s watchdog; enter the skirmish after launch.
- 568Python PASS; strict native normal/candidate host, x86 receiver/wire including >10minute selector, guard/return/native-light tests PASS. Final-source normal/initial/late frozen gates PASS;381selected files exact with explicit R3 native material constants and prior mapping/frame exceptions only. Dedicated live-control GPU fixture native visual update/material publication PASS, accepted1/rejected0, **generated image bytes0** for emission-only change. Scene/HUD exact,state restoration,resize/recreate and owned exits pass. Read-only current tuning preflight PASS. No actual ten-minute SFC soak or new gameplay launched by Codex. ReShade active-preset impact still unmeasured; current return uses established pre-effects composition.
- New tuning qualifier retains code/binary/dependency/placement locks while allowing rendering.toml and lights.toml edits; frozen gates unchanged. No true per-material pixel-installed/retirement ACK claim. Retain immutable material images until exit within budget. Late frozen assets pass; prolonged live tuning/new-asset interaction still needs sponsor observation. API route parked; no original suppression, new illumination artistic controls or appearance tuning by Codex.
- Exact files and validation in Run204. Artifacts/logs under `artifacts/d3d9-tuning/run204`; final fixtures in fixtures.json (UTC names may begin20261027 although client date isOct26). Older completed three survey traces/Run203 images and preliminary Run204 buffers are SHA-verified recoverably archived; per-run run204 receipts and inventory paths retained. Restore archived payloads before further analysis. New final fixture payloads remain loose. No useful evidence discarded.
- Parent93e8dba/prior accumulated dirty work preserved; all changes unstaged/uncommitted, no push. No persistent tool server needed. Do not stop the sponsor's existing game or replace its loaded files; close the old tuning session normally before starting the new launcher. Fuel Guard remains advisory; SFC-16 idle CPU concern remains independent.
- **Exact next action: sponsor closes the old tuning game normally, runs the familiar start_light_tuning_session.ps1 command, enters the skirmish and tunes for5–10minutes, then exits normally; review behavior, cleanup and client hashes before claiming extended success or changing R3.**

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-26 Run203 one rendering profile, offline launchers qualified

- Sponsor superseded Run202's split-file request: one readable material/image/quality/bloom profile is now authorized. Canonical `tools/remix_runtime/config/rendering.toml`; factory `rendering.example.toml`; independent `lights.toml`. Old editable profiles removed after exact backups in `artifacts/config-consolidation/run203`. Historical snapshots remain evidence, not alternate editable authorities. [Run203](runs/2026-10-26-codex-rendering-profile-consolidation.md); [evidence](reconnaissance/evidence/20261026-rendering-profile-consolidation.json).
- Current tuned material56/image64/quality48 packets are byte-identical across consolidation. Shared bounded parser/scoped sections update all startup, prep, live reload and qualification paths. Formatting or image/bloom edits do not rebuild material maps. No image-processing math, geometry/UV, native client or runtime dependency changes. No per-layer artistic processing added. Native USD emissive_intensity preserves value5; legacy alias supported, both reject.
- Exact native bloom names exposed in [remix]; whole-image scope, independent of image.enabled. No illumination-only bloom or native per-layer brightness/contrast/saturation claim. Global rtx.emissiveIntensity omitted: accepted by API but meaningful primary textured-emission effect unproved. Do not reinstate it as a proven slider. Existing per-material strength remains supported. Run202 old proposed post_processing.toml is superseded.
- 564Python, native x86/x64 image40checks each/material/quality/light/return checks and strict normal/candidate builds PASS. Final14SDKfixtures plus image/quality pixel probes PASS; native bloom pixel probe PASS. Normal and candidate initial/late D3D9 qualification PASS;381selected content comparisons retained. Actual read-only normal/candidate/tuning preflights PASS. First GPU5s timeout and fixture seed-deadline failures remain partial evidence (textured wait30s,old error label10s);bounded retries passed,not proof that legacy preparation timing variability is fixed. Fixed private fixture material-profile ordering, not production timing or limits. Receipts renewed through actual tests. Do not edit receipt hashes.
- No new SFC launched by Codex; Run201 remains latest accepted actual gameplay. M1 integration/performance continues; no milestone completion, API unpark, illumination staging or appearance tuning in this task. Existing20GB/90s/285s bounds remain. Completed generated SDK textures,older normal105940/Run201 generated images,and40reviewed old BMPs are SHA-verified archived;per-run receipts and three inventories under Run203 artifacts. Current normal222812/candidate222951+223020 remain loose;user FCA review folder preserved. Restore before image-file reinspection. Normal/candidate fixture paths in evidence.
- Parent93e8dba and accumulated prior dirty work preserved. All implementation/evidence unstaged/uncommitted; no push. No active owned renderer/game/server required after offline tests. Fuel Guard global daemon is advisory and unchanged. SFC-16 menu CPU/reservation concern remains separate.
- **Exact next action: sponsor uses the existing light-tuning launcher and edits rendering.toml, one setting at a time; review the result before resuming the separately parked illumination-staging question.** No new discovery run, texture-map math change, native-option invention or appearance adjustment on sponsor's behalf.

Sponsor follow-up: current long tuning launcher is in use; no new run analysis or gameplay PASS recorded yet. Parked **SFC-17** in the status tracker: migrate live tuning to the established fast ordinary-D3D9 path after this session. Read-only code confirms `return_addon.cpp::overlay` draws the SDK visible ship through ImGui (`SFC_LIVE_RETURN`), whereas direct-game composition runs in `beforePresent`, documented before effect processing. The sponsor proposes that the older returned ship misses ReShade image adjustment/sharpening. This is consistent with the distinct insertion paths; exact active-preset contribution and whether it explains a particular appearance mismatch remain unmeasured. No rendering/settings changes authorized by this pin/question; do not alter the running session or silently compensate in materials.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-26 Run202 controls edits parked pending scope decision

- Sponsor wants separate diffuse/material and illumination files,with controls scoped to each layer;explicitly says tell them before proceeding if not possible. Native bloom is whole-image post-processing,NOT illumination-only. Native per-layer brightness/contrast/saturation are not exposed in the pinned material path;adapter-derived image processing would be new project controls,not exact native settings. STOP dependent implementation until sponsor chooses whether to permit those custom controls and a separate global post-processing file. Do not imply file placement changes rendering scope.
- Run201 actual material-update result remains accepted. Run202 is UNFINISHED/NOT READY FOR GAMEPLAY. Current code/config edits invalidate launcher qualifications;do not run SFC or renew receipts by editing hashes. No commit/push. HEAD93e8dba/prior dirty work preserved. No diffuse brightness/albedo conversion or texture-processing math changed by Run202. Current material strength5 was renamed to native USD emissive_intensity with legacy illumination_strength alias support;both together reject. Image contrast/gamma/saturation values kept. No original client/assets changed.
- Partial runtime edits:image_controls.py supports independent post_processing.toml native bloom input and64byte v2 packet(v1 remains48);remix_image_controls.h decodes both and applies four exact bloom names independently of image.enabled;ship_live_host.cpp applies native settings when image grade disabled/rolls back on native rejection. post_processing.toml/example contain stock native bloom values. image.toml now points to that separate file. material_controls.py/config materials.toml add native emission name;live_owner_timing.py/multi_scene_relay.py currently import encode_current for startup;additive_qualification.py includes post_processing config hash. STARTUP SNAPSHOT/FREEZE PROVENANCE FOR THE NEW FILE IS NOT FINISHED. Tests/test_image_controls.py,remix_image_controls_tests.cpp,test_material_controls.py modified;final-source tests/builds not run yet.
- Test-only image_controls_probe.cpp/run_image_probe.py add isolated native bloom/emission measurements and candidate header mode. Earlier558Python/native32+64image checks passed BEFORE the later separation/64byte/alias edits;not current-source PASS. Actual old-runtime bloom controls changed halo pixels. Global rtx.emissiveIntensity was API-accepted but did not meaningfully change primary textured-emission pixels in stricter214346probe;removed from user controls,do not call that an effective dimmer. The earlier tiny ordered RGB difference was insufficient;strict control correctly PARTIAL. Candidate214055failed5sGPUquery then75souter bound;do not extend limits blindly. Later native probes specify process-local NRC-off explicitly,but final-source candidate pixel run remains pending. Existing per-material intensity remains the proven control.
- Build_live_return does NOT build image_controls_probe.exe;use build_image_probe.ps1 separately. First213843usedoldprobeexecutable and hit5squery timeout;not evidence against new settings.214004weak probe passed but emission inference superseded by214346strict test. Candidate/direct/native-light/SDK qualification matrices all require actual final-source revalidation after the scope decision. Candidate header-matched native probe binary was compiled separately under artifacts/remix-runtime/candidate-1.6.1-bin. Logs artifacts/candidate-hot-reload/run202-*.txt;probe results artifacts/remix-runtime/runs/*image-controls. No SFC launched by Codex. Existing20GB/90s/285s limits remain;FCA user review folder is70.1MB in artifacts/material-image-review/FCA-all-textures-run201 and ignored by Git.
- **Exact next action: explain native material versus whole-image scope and obtain sponsor direction before further implementation.** Feasible split:diffuse material controls;illumination emission controls;separate whole-image exposure/bloom. Per-map artistic controls require explicit agreement to adapter image processing;emission-only bloom requires a different rendering step and is outside this native-option addition. Do not proceed with a misleading two-file layout,restore rejected global-emission slider,change accepted material math or offer a launcher until implementation/validation complete.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-26 Run201 live material update demonstrated; illumination staging identified

- [Run201 review and next preparation question](runs/2026-10-26-codex-live-material-revision-result.md); [evidence](reconnaissance/evidence/20261026-live-material-revision-result.json). Actual205704 captured KFF/FCA only, both acknowledged. Sponsor:enhanced materials appear quickly enough that their absence is difficult to notice unless deliberately watching;illumination remains noticeable. No third asset required. This supports successful live enhancement updates; actual revisions naturally crossed seconds, so the causal collision proof remains Run200's controlled tests. No universal coverage/formal milestone claim;API parked.
- FCA CPU base0.405s/enhanced files0.786s/library0.850s from discovery;KFF0.245/0.606/0.669s. Not installed-pixel timing. Normal game exit/controller0/renderer0/gate unload/owned exit/proxy restoration/client hashes/settings PASS. Two owners,invalid0/rejected0/no partial.199.328s/93.49MB.5397paired returns,7post-first-match omitted returns(max3);not proven SFC frame drops. Sponsor did not supply a new broad all-controls/no-flicker attestation;do not invent one.
- Illumination source exists, but parallel_assets.material_piece currently combines primary RGB×secondary RGB/255,encodes a corrected Remix DDS and applies separate shader strength. Emission shares whole-asset publication with generated roughness. This is a confirmed scheduling relationship,not proof emission conversion itself is expensive. Do not swap in raw secondary images,change map math/strength or reintroduce partial-group reloads blindly. Earlier colour+original-glow publication is a next candidate;weigh extra reload cost. No new implementation in this review.
- Prior Run200557tests/current source/graphics/launcher qualification retained,not rerun. No new SFC/GPU launch by Codex. Raw run retained;existing20GB/90s/285s bounds unchanged. Run200 generated archives require restoration before content reinspection;current normal105940 and golden222711 retained. HEAD93e8dba;all prior work unstaged/uncommitted,no push. No persistent tool/server session required;normal1.5.2 remains independent. Run199 idle CPU/memory still separate SFC-16.
- **Exact next action: retain the demonstrated notification fix;scope the next texture-preparation increment around measured conversion/publication costs and earlier existing-glow availability, keeping first-ship display independent.** No repeat run needed to prove this successful update;no automatic appearance tuning/cache/format/architecture changes authorized by this review.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-26 Run200 material revision collision fixed offline; gameplay confirmation next

- [Run200 causal controls, implementation and operating limits](runs/2026-10-26-codex-material-revision-clock.md); [curated evidence](reconnaissance/evidence/20261026-material-revision-clock.json). M1 integration/performance continues; no formal milestone claim. Sponsor confirms Run199 priming did not fix roughness waiting for a shuttle. Latest052012 used the intended priming; earlier readiness was not an installed-material ACK. Run198 correct mapping/~1s base display remains accepted. API remains parked.
- CONFIRMED exact packaged OpenUSD25.11 timestamp function truncates Windows file times to whole seconds. Two fast USD revisions can appear unchanged during Reload. Seven standalone saved-KFF/FCA roughness-view controls reproduced flat FCA, restored maps with a file-only change/no geometry, rejected constant timestamps, and passed distinct timestamps. Integrated fix also passes deliberate same-second write collision. No SFC launched. Other universal watcher/lifecycle behavior is not proved; no per-material installed ACK.
- Changed runtime: material_library.py adds pre-exchange distinct-second revision metadata; only async_material_checkout.Relay uses it. qualify_async_material.py rejects missing/colliding/discontinuous receipts; tests/test_material_revision.py covers64rapid revisions, no waits, busy retry/last-good, bounds and adapter scope. No render-callback work, new GPU resources, grace delay, periodic touch or vendor patch. Canonical geometry/UV/images/material values unchanged; normal1.5.2 and future adapters independent. File timestamps may logically lead wallclock by rapid-publication count; QPC evidence clocks unchanged. Keep initial mapped base display independent.
- 557Python PASS; candidate x64/O2/WX/dependency/native-light checks PASS. Actual normal105940 source/graphics qualification PASS. Candidate initial110250 + late110353:4owners/3assets,381selected files exact with established mapping exceptions, no invalid/rejected/partial, native HUD/scene exact/state0, resize/recreate, normal exits. Both596/600settled, one isolated post-start omitted return each(max1); not SFC game-frame loss. Both actual read-only launcher preflights PASS. Root cause/fix supported offline; no new gameplay PASS, first-frame-enhancement/subsecond-full-material claim.
- Evidence: versioned 20261026_material_refresh_isolation.py and 20261026_material_refresh_analysis.py under reconnaissance/probes. Exact timestamp DLL test is --timestamp-contract; public exported function, no private address. Seven BMP comparisons and actual logs/raw packets/results retained. Generated images SHA-verified recoverably archived; inventory artifacts/candidate-hot-reload/run200-image-archives.json. Includes qualified initial/late outputs: restore images before content reinspection. Current normal105940 and golden222711 kept loose. Existing20GB/90s/285s reservations and bounds unchanged. Run199 idle CPU/memory findings remain separate SFC-16; not fixed or concealed here.
- HEAD93e8dba; all accumulated Run194–200 work unstaged/uncommitted, no push. No active owned renderer/receiver/game or persistent server required after tests. Initial restricted graphics access failure retried normally; capacity refusal was before launch; one historical archive target with nonzero host remained intact. Do not label those failed attempts PASS or overwrite old evidence. Qualification receipts renewed through real tests, not edited hashes.
- **Exact next action: sponsor runs start_d3d9_multiship_session.ps1 -AsyncMaterialCheckout from the usual elevated parent. Inspect ship roughness/illumination before launching any shuttle, play normally and exit on runner cue. Review actual result/cleanup/client hashes before claiming live resolution.** Expect same correctly mapped textured camera-left copies/current settings. No manual timestamps, discovery run, appearance tuning, original suppression, repeat warm-up invention or API unpark.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-26 Run199 startup material priming ready for one live test

- [Run199 implementation, idle/cancel findings, exact instructions](runs/2026-10-26-codex-material-startup-priming.md); [evidence](reconnaissance/evidence/20261026-material-startup-priming.json). Sponsor selected startup priming alone. Only explicit `-AsyncMaterialCheckout` changes: existing native private triangle startup pass once, replacement loading enabled early, then normal idle. No manual reload, revision/timestamp retry, fixed material wait window or vendor patch. Normal1.5.2independently retained. Actual live enhancement-fix acceptance is pending; Run198's correct mapping/~1sbase remains accepted.
- Changed runtime files:`async_material_checkout.py`,`qualify_async_material.py`,checkout tests. Base catalogs/movement remain independent. Only enhanced publication cannot precede private startup completion. The existing16byte readiness record is checked; it is not a per-material installed ACK. No new C++rendering, callback work or captured-data/UV/image/TOML change. Three startup regression contracts tested:base progress,publication ordering,partial/invalid readiness. Native source/binary remains the same adapter; matching candidate build receipt refreshed normally.
-552Python PASS; matching x64/O2/WX/native-light checks/normal045947qualification PASS. Primed initial050347fourowners/threeassets/381filesexact,596/600,one isolated post-start omission; late050531599/600,one isolated omission. HUD/scene exact,state0,resize/recreate,normal owned exits,no invalid/rejected/partial. Both actual read-only preflights PASS. First logged FCA enhanced-image processing~3.192s precedes later asset discovery5.943s in late replay. Cold fixture first output~3.86–3.88s because it offers assets during startup; private prep~3.3s. Do not claim sub2s cold startup or live fix. In game,prep runs during launch/menus. No Codex SFC launch.
- Idle evidence must not be mislabeled:strict quiet-CPU test FAILED in primed and unprimed controls. Matched15sCPU193.291%vs193.287%ofonecore;~2busycorespre-existing,no extra observed CPU cost frompriming.60sprivate-allocation/handle growth0,but resident set increased~154MiB. Priming reserves~1.9GBmore process memory earlier; no indefinite-idle/leak-free proof. Native primed60s/15s/early-cancel job0/remaining0; early cancellation total19.734s. Unprimed control lacks normal job receipt:shutdownnotproved. Track idleCPU separately; do not disable unrelated runtime features or patch/suspend threads during this increment. Current180sactivation/285sworkflow bounds unchanged.
- Completed survey141338rawbroad.bin is now byte-exact SHA-verified archived at`artifacts/remix-runtime/archives/run199-20261025-141338-349874-broad.zip`,receipt`artifacts/candidate-hot-reload/run199-broad-archive.json`. Restore original path before raw survey reanalysis. No evidence loss;20GBcap/reservations unchanged. Qualified candidate generated duplicates may be archived after analysis; raw captures/logs/BMPs/results remain. Newest normal045947kept loose,previous normal040602archived after replacement. All accumulated work unstaged/uncommitted on93e8dba,no push. Source edits invalidate gates:renew properly. No persistent server required; owned test processes must be closed before gameplay.
- **Exact next action:sponsor runs the same `start_d3d9_multiship_session.ps1 -AsyncMaterialCheckout` from the usual elevated parent, using the familiar two ships. Inspect sheen/illumination before launching any shuttle;then add one if desired,exit on runner cue.** This tests startup priming alone. No manual timestamps,UAC supervision or RE. Review first enhanced-image consumption relative to later arrival,appearance,returned-image omissions,cleanup/client hashes. Do not redo semantic/camera discovery,unpark API,add grace delays or claim formal milestone completion.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-26 Run198 live initial mapping PASS; enhancement handoff still OPEN

- [Run198 actual result/timing/limitations](runs/2026-10-26-codex-live-initial-mapping-result.md); [evidence](reconnaissance/evidence/20261026-live-initial-mapping-result.json). Sponsor041742confirms correct texture mapping from first appearance/about1s and no visible frame loss; suspected enhancement shift at shuttle arrival is uncertain observation. First matching output0.9821716s,FCA native admission1.2505378s. This confirms Run197's first-submission Remix mapping in gameplay, not fully enhanced readiness or a formal gate/milestone completion.
- KFF/FCA/FMS,three owners/three ACKs,no invalid/rejected/partial assets. Normal game/renderer exit/gate unload/proxy restoration/client hashes/settings PASS. Logged30post-start omitted Remix returns,max4consecutive,5185paired. These do not establish SFC game-frame loss; sponsor smoothness is not zero-overlay-omission evidence. Shuttle native CPU preparation5.449451s remains a separate late-latency finding.
- Initial enhancements published0.468s/0.963s; shuttle publication42.205sfromfresh discovery. First logged player-FCA replacement-DDS processing00:18:38.874follows shuttle master00:18:38.804333(~70ms); its enhanced stage existed00:17:57.515273. Repeated live evidence supports missed/delayed initial enhancement consumption, not slow initial image preparation. Exact watcher/reload/installation/pixel-transition mechanism unproved; no material-ready ACK. Keep base mapping independent and do not restore rejected touch workarounds.
- Review/documentation only; no new source/config/build/test/game launch. Run197549Python/normal040602/candidate040746+040900and both preflights remain current, not new Run198 tests. Raw capture/logs/results retained; generated duplicates may be SHA-verified ZIP archived. No active manually managed server needed; original rendering remains. Normal1.5.2and optional1.6.1separate,API parked. Accumulated changes unstaged/uncommitted on93e8dba,no push. See Run197 for exact changed implementation files and rejected experiments.
- **Exact next action: isolate first material publication/notification versus runtime reload using the repeated live capture and existing effective material controls; preserve the now-working initial mapped display.** No additional sponsor run is needed to confirm recurrence. Do not redo seam/camera/owner discovery, block base display on enhanced readiness, retune appearance, unpark API or hand-stamp source qualifications.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-26 Run197 initial Remix mapping corrected; enhancement update OPEN

- [Run197 implementation, changed files, controls and continuation](runs/2026-10-26-codex-remix-initial-mapping.md); [evidence](reconnaissance/evidence/20261026-remix-initial-mapping.json). Read [Run196 actual live result and rejected notification experiments](runs/2026-10-25-codex-initial-material-update-review.md). Actual022855was fast(~2s sponsor/first matched0.975s/FCAadmission1.298s), game normal and hashes/cleanup passed, but enhanced materials waited until another model. Fast base-first is accepted; fully enhanced sub2s and reliable material updates remain OPEN.
- Remix worker corrects first BGRA upload before native admission, using the same image-origin policy as enhanced DDS. `remix_coordinates.py`/`parallel_assets.py`/`material_binding.py`; native material hashes use actual converted bytes, base identityv2. Canonical geometry/UV/normals/groups/original images unchanged. Neutral exporter/plain D3D9 do not inherit this Remix correction; future adapters define their own conversions. No render-callback work/waits. Existing256MiBworking/20GBoutput bounds retained. Exact files and provenance in Run197.
-549Python PASS; matching candidate build/native-light checks/normal040602qualification PASS. Candidate initial040746600/600and zero post-start misses; late040900595/600and three isolated misses(max1). Four owners/three assets/381selected files each; exact geometry/enhanced image bytes except documented base conversion/material binding names and exact declared fixture pose/frame. HUD/scene exact,state0,resize/recreate/normal owned exits/no invalid/rejected/partial. Shared geometry can finish under either declared owner: checker validates known exact pose rather than assuming completion order. Clean-process checker import covered. Both actual read-only gameplay preflights PASS; no Codex SFC launch or gameplay acceptance of this change.
- Enhanced-update investigation resumed, not resolved. Immediate/next-return touches withdrawn; changed pixels were not proof of correct materials. Pinned public USD source registers callbacks after initial processing is applied; returned frames/directory logs are not material ACKs. No public USD reload/material-ready API found; package/source instruction parity unverified. Existing private warm-up remains diagnostic-only. Earlier zero-emission control was invalid(generated5despite reported0); corrected041031generated0and showed material response. Long-idle041129produced both snapshots/596of600but missed recreation(resized1,recreated0): fixture/top-level host exit1, native renderer job0/remaining0. Useful PARTIAL, not PASS. Live missed update still not reliably reproduced. Do not restore rejected notification workarounds or enable private warm-up in gameplay.
- Normal1.5.2and explicitly opted-in1.6.1remain separate. API parked, original drawing intact. No active game or persistent server required. Completed generated duplicates SHA-verified ZIP archived; raw gate packets/BMPs/logs/results retained. Qualified candidate duplicates recoverable; newest normal040602loose. Superseded normals archived after replacement qualification. All accumulated Run194–197 work unstaged/uncommitted on93e8dba; no push. Further source edits invalidate receipts: renew through actual tests, never hand-stamp hashes.
- **Exact next action: distinguish notification/stage reload/installed material state under the actual live activation schedule, using retained KFF/FCA packets and a verified material control.** Keep initial mapping independent. Existing `start_d3d9_multiship_session.ps1 -AsyncMaterialCheckout` is qualified for a mapping check: correctly mapped base textures from first appearance, same camera-left copies/current settings, no magenta/on-off cycle. That does not claim enhanced updates fixed or request another discovery run. Do not redo seam/camera/identity discovery or unpark API.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run195 checkout startup serialization fixed

- [Run195 root cause, correction, evidence and retry command](runs/2026-10-25-codex-checkout-startup-serialization.md); [evidence](reconnaissance/evidence/20261025-checkout-startup-serialization.json). Sponsor run021701failed before SFC launch(target_pid=null): private WindowsPath backend entries leaked into public qualification, then full-support manifest JSON failed. Observation host exited0, proxy restored, accepted/test hashes and launcher settings unchanged. Not a GPU/semantic/gameplay failure; prior Run194 graphics evidence remains valid.
- Public qualifier now returns serialized backend receipt; private verification keeps Path objects. Actual gameplay preflight explicitly serializes qualification before side effects. Regression tests actual qualifier/full-support metadata roundtrip and preserves verifier inputs. No generic default=str masking, native/render/data/settings/client changes or relaxed gates.
-543main Python PASS including10checkout cases; actual qualification plus failed-manifest metadata roundtrip PASS. Matching candidate x64/WX build, native-light workers, normal native source/graphics qualification refreshed normally. Final normal022038retained; candidate initial022127381exact/598of600/two isolated post-start misses; late022221381matched except capture frame ID/596of600/two isolated misses. Four owners/three assets, no invalid/rejected/partial, native HUD/scene exact/state0/resize+recreate/normal owned exits. Both actual read-only gameplay preflights now PASS including serialization. No Codex SFC launch; sponsor acceptance pending.
- Four duplicate asset trees SHA-verified archived; logs/BMPs/raw packets and newest normal fixture retained. Existing20GB/90s/285s limits intact. No owned process/channel. HEAD93e8dba; Run194+195 changes unstaged/uncommitted, no push. STATUS/checked Obsidian refreshed. No new sub2s or formal milestone claim.
- **Exact next action: sponsor retries the same existing multiship launcher with `-AsyncMaterialCheckout`, then review actual SFC appearance, continuity, cleanup and hashes.** Original ships plus textured camera-left copies with current settings; exit on runner request. No further discovery or renderer redesign needed for this audit-data fix. Do not bypass/rewrite source qualifications or call preflight an SFC PASS.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run194 optional asynchronous-material checkout ready

- [Run194 implementation, files, evidence and exact launcher](runs/2026-10-25-codex-async-material-checkout.md); [probe](reconnaissance/probes/D3D9-ASYNC-MATERIAL-001.md); [versioned evidence](reconnaissance/evidence/20261025-async-material-checkout.json). READY FOR SPONSOR RUNTIME TEST, not actual SFC PASS or sub-two-second loading. Parent93e8dba was committed/pushed; this run is unstaged/uncommitted, no push. API remains parked.
- Integrated explicit `-AsyncMaterialCheckout`/`--async-material-checkout`: per-relay verified1.6.1 backend/header, child-only async True, parallel base-first assets, four-group IO and one complete enhanced stage per asset through existing flat publisher. Normal1.5.2/default launcher remains separately qualified. Do not combine with older `-ExperimentalParallelAssets` or Test mode. No global backend mutation, new loader, imported model template, SDK geometry or vendor patch. Same offset/light/material/image/quality settings; original ships/UI remain rendered.
- Production parallel alias lifetime bug now corrected: queued alias consumers cancelled before shared dependency release, running tasks retain arguments, other owners retain shared values. Nine targeted regressions. Checker also now matches model/geometry content rather than assuming concurrent folder completion order. Initial GPU run passed; its fixed-folder content check was a harness rejection, not unusable rendering evidence. Final-source controls repeated.
-542 Python PASS; matching candidate x64/O2/WX build, native light worker qualification refreshed normally, Test/Performance native source identity + normal multiship qualification PASS. Final candidate initial020046: four owners/three assets/381files exact/600of600/zero post-start omissions. Late020227: four ACKs/381files matched except captured frame ID/596of600/one isolated post-start omission. Both native HUD/scene exact/state errors0/resize+recreate/no rejected or partial/normal exits. Startup first3.206s, last initial distinct admission3.956s; still not under2s. Normal015852 slow9.455s first output retained, not a controlled speedup claim.
- Separate `artifacts/d3d9-proof/async-material/qualification.json` binds current code/binaries/config/backend and initial+late actual fixtures; diagnostics cannot qualify it. Normal receipt independently renewed. Both read-only gameplay preflights and PowerShell launcher syntax PASS. No SFC launched, no new gameplay/client-hash PASS claimed. No owned process/channel. Existing bounds preserved; SHA-verified asset archives for six trees, raw logs/packets/BMPs and protected/current normal fixtures retained. Exact sizes/receipts in versioned evidence;20GB cap unchanged. Package5a7eec84/public0a6cd5b parity caveat retained.
- **Exact next action: sponsor runs the existing multiship launcher with `-AsyncMaterialCheckout`, then analyze actual SFC appearance, full-interval delivery, startup/late assets, cleanup and client hashes before any normal-runtime promotion.** Usual skirmish/camera transitions/movement, optional shuttle/fighter; exit on runner request. Original ships plus textured camera-left copies, no magenta/on-off cycle. Do not rebuild or edit source/settings before that run without renewing qualifications. No more discovery/proxy architecture changes or API unpark required.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run193 asynchronous single-file material route works in isolation

- [Run193 experiments and limits](runs/2026-10-25-codex-candidate-hot-reload-qualification.md), [versioned evidence](reconnaissance/evidence/20261025-candidate-hot-reload-qualification.json). M1 performance continues; API remains parked. Fourteen standalone GPU attempts, twelve completed/two partial. No SFC launch or production promotion. Matching candidate1.6.1 host/header built; explicit async option logged. Packaged5a7eec84/public0a6cd5b source-parity caveat remains.
- Confirmed: layered async publication misses accepted material response; async initial loading and existing-material edits do work. Existing `material_library.flat` with async loading restores response without the long update gap. Full/zero-emission and late distinct-asset controls pass: final flat tests1/1/3 post-start omissions, longest one record; settled596/595/595 of600. Native HUD/scene exact, state errors0, resize/recreate, four owner ACKs, no rejected/partial, normal owned exits. Flat positive381 selected files exact; late control differs only captured frame field200001→200318. Not bit-exact pixels or arbitrary asset coverage.
- Startup still OPEN: first matching output3.208s, final distinct initial asset admitted3.957s; first match is not all ships visible. Complete-library-before-device8.4s control is diagnosis, not a fix. Retouch, preserve-path switch and API handoff failed recovery. Exact vendor internal cause not proved; do not claim all async reload broken. Failed/outlier evidence retained.
- Queued alias-consumer/shared-dependency lifetime bug reproduced; probe-only correction tested, production still needs fix. Candidate/flat/parallel mode is isolated diagnostic; normal CLI restrictions/qualification remain intact. Diagnostic results explicitly ineligible for production qualification.
- Validation:22 parallel-asset/11 candidate/5 material-library tests; alias3 cases and transaction self-check; two matching x64/WX builds;14 GPU attempts and final AST/JSON/path/diff checks. Generated duplicates SHA-verified archived2.862GB→177.9MB; raw logs/BMPs/packets preserved, protected normal/golden fixtures loose. Ledger+extras18,826,181,177B before final small docs, under20GB;1GiB launch reservation unchanged. No owned process/channel. HEAD9ff2d3d; prior dirty work preserved, all unstaged/uncommitted, no push. STATUS/checked Obsidian refreshed.
- Sponsor requested a commit with reference notes. The accumulated implementation/tests and Run177–193 evidence are checkpointed together, parent9ff2d3d. A fresh pre-commit run passed all533 main Python tests. The Run193 practical-benefits section records what was fixed, why base-first/late assets benefit, and why first output3.208s/final initial admission3.957s do not meet the two-second objective. Earlier unstaged/no-commit statements are historical execution-time state; this checkpoint supersedes those descriptions only. No runtime promotion or push. Use `git log -1` for the checkpoint commit ID.
- **Exact next action: integrate an explicitly isolated candidate+flat+parallel qualification path with the alias-consumer lifetime correction, then run normal material/delivery/cleanup regression gates before offering a gameplay checkout.** Keep normal1.5.2 unchanged until qualified; do not promote diagnostic8s ordering/retouch, retune appearance, restart discovery or unpark API.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run192 directly relevant NVIDIA hot-reload fix found

- [Run192 upstream research, exact sources and candidate caveats](runs/2026-10-25-codex-upstream-hot-reload-fix.md). Read-only research; no runtime/source/settings/game/test changes. Earlier async-setting research missed specific REMIX-5883, commit25d18f6(authored2026-09-09), officially listed under1.6runtimeperformance. Source adds worker-built changed assets and selective frame-boundary invalidation. Our1.5.2pinb81a7b5 lacks it; release-linkedcandidate0a6cd5b contains it, verifiedfixancestor(ahead134/behind0). Pin-v-fix histories diverge; inspected implementation, not a false linear ancestry claim. Knownproblemclass/relevantfix, NOT proof SFC's exactstallresolved.
- Crucial: candidate async rebuild requires asyncAssetLoading=True+loadedstage. Run150/151 workaround setsFalse to restore missing material response, therefore it disables this path and is NOT a failed test of newasync reload. Retain that real material-response regression. Packagedcandidatebanner5a7eec84vsrelease-linked0a6cd5b remains unresolved source-parity caveat; don't claim exactDLLinstructions frompublicsource. No normalruntimepromotion, APIunparking/customloader or shader/materialretuning. AllRun191timing/partialfixtureevidence remainsvalid.
- HEAD9ff2d3d/priorchangesunstageduncommitted/nopush; thisrun addsresearchrecord andupdateshandoff/status/Obsidian. Source/ancestry/manifests/references/diffchecks only,no newperformancePASS. Noownedprocess/channel. Existinglimitsapply.
- **Exact next action: prepare an isolated1.6.1ordinary-D3D9 completed-material checkout with the documented asynchronous rebuild route active, matching current host/header, and checks for the prior missing-material response, full-interval delivery/final materials/cleanup before promotion.** This supersedes immediately preparing an old1.5.2trace; useprofilingif supportedfixstillleavesan attributiongap. Do not blindlydisable the old workaround in gameplay or resumeparkedAPI.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run191 completed-stage transactions tested; completion stall remains

- [Run191 probe, validations, results and exact next action](runs/2026-10-25-codex-complete-material-transactions.md). M1 performance work continues; API remains parked. Diagnostic process-only implementation retains four-group image IO but publishes one complete enhancement stage per asset, independent of other owners/bootstrap. Base publication and native/synchronization/atomic retry paths unchanged.22focusedPythonPASS+5selfcheckcases; isolatednative/O2/WXbuildPASS. No production source/binary/runtime/settings/launcher change or promotion.
- Ordinaryhost233122: masterwrites43→3, bootstrap3.374→0.698s, firstmatching6.107→3.716s fromdiscovery; NOT paired physical/game benchmark. Still167poststartomissions,longest165records/2.779sspan, despite later598/600. Fourownersack/0reject/partial/HUDsceneexact/state0/resize/recreate/normalexit. Final381geometry/images/materialsexact; lateROI~0.25/255notbitexact. Bases0.673/0.925/1.700s, enhancedstages4.720/4.893/5.739s inheavierstandalonefixture, notlive2shipprep. Repeatedwrites avoidable but not sole remainingstall; do not promote asfix.
- Slow-framehost233420changes only one deferred timing-log condition. Iteration117/source201874drawPresent886us/copy1us/**querywait3416894us**/post1754us/peer1149us; assetservicecumulative21.742ms/alladmissions earlier. Pending completion can carrylongstall afterPresentreturns; internalmaterial/upload/shadercostsplitunknown, notproof CPUquerypolling isexpensive. Bootstrapoutlier25.641s causeunassigned; diagnosticexe/cache/schedulingnotcontrolled. Nativeexit0/no guardstop/nochildren BUTfixtureexit1 because resize/recreatewerenotreached; no600window, firstmatching36.573s. Preserve useful timings asPARTIAL, notpass. Fourowners/3writes/final381hashesexact; existingruntimeinternaldisposalwarningstillpresent.
- Evidence:`docs/reconnaissance/evidence/20261025-complete-material-transactions.json`;versioned`20261025_material_transaction_{probe,analysis}.py`;full`artifacts/material-transaction/analysis.json`. Bothnewgpu/assetstrees SHA-verifiedarchived287313296→17816021B; rawlogs/packets/screenshots/partialresultpreserved,currentnormal221209/golden222711untouched. Existing100s/32MiB/1GiBreservation/20GBcaps; finalledgerincuratedJSON. NoSFC/process/channelremaining. Normalhashesunchanged. HEAD9ff2d3d/priorworkpreserved/unstageduncommitted/nopush. HANDOFF/STATUS/Obsidianupdated; newdiagnosticcode only.
- **Exact next action: prepare a bounded process-only NVIDIA trace for the current pinned1.5.2 ordinary host under this completed-stage control, reserving output space and verifying OS elevation before launch, to attribute material/upload/shader work during the completion stall.** CurrenttokennotOSadmin; existingNsightprocedure requires elevatedparent. No exact-control trace launcher prepared yet: do that before asking sponsor for help. Do notreuseold1.6.1candidateevidence, promoteprobe, removecompletionchecks, switcharchitecture or repeatgameplay.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run190 Present/material publication attribution

- [Run190 findings, source references, probe, full-interval result and failed control](runs/2026-10-25-codex-present-material-attribution.md). Current M1 integration/performance increment; API route remains parked. No game launched or production source/binary/runtime/configuration changed. Existing Run188 qualification/defaults and Run189 actual checkout remain authoritative for implementation/gameplay. New versioned probes/analyzer plus curated evidence, this checkpoint/STATUS/Obsidian only; all prior dirty work preserved, HEAD9ff2d3d, unstaged/uncommitted/no push.
- CONFIRMED pinned ordinaryD3D9Ex presentation waits on queued work; device output registration does not switch to external swapchain. USD master watcher change invokes unload/load/processUSD; frame-end replacement change clears scene. Our four-group enhancement drain rewrites master repeatedly:43writes retained220919,28newdeferred224552. Writes are NOT measured reload count. STRONG HYPOTHESIS material consumption/reloads cause substantial stalls; no internal stack attribution to parsing/upload/shaders or exact wait. Do not call tiny draw-issuance measurements completeGPUcost.
- Isolated process-only wrapper holds enhanced publication until existing native postbootstrap/ACK selected signal; same normal nativebinary/runtime,24Presents/sleeps/basepipeline/final381files/4visualconfigs. Bootstrap3.374→0.888s; Present+service3.130→0.646s; drawissue~2ms. BUT afterrelease238poststartomissions(longest164records/2.804sspan),520/600delivery vsold79omissions/594/600. Pause moved later: not a fix/default promotion/sub2s/seamless claim. Final381geometry/images/materialsexact; lateROImeanerror~0.25/255,notbitexact orwholeintervalappearanceproof.4ownersack/0assetreject/partial/HUDsceneexact/state0/resize/recreate/normalownedexitPASS in deferred run.
- Matching new normal-publication224644FAILED native0xC0000005/17.016s, no guardstop/nochildren; secondary additivepoolerror; deferredstartupmarks lost. No known crashingmodule/stack/rootcause. Preserve failedlogs/result/ZIP; do not count it as valid timing/pixelcontrol or SFC crash. Existing runtime teardown '[40] common device objects were not disposed of' remains in successful replay too; process exit0 is not proof of perfect internal disposal.
- Evidence/probes:`docs/reconnaissance/evidence/20261025-present-material-attribution.json`;`docs/reconnaissance/probes/20261025_present_publication_{probe,analysis}.py`;`artifacts/present-stall/analysis.json`. New224552+224644generatedassetduplicates SHA-verifiedarchived287313287→17816011B; logs/screenshots/packets preserved,currentnormal221209/golden222711untouched. Aggregate~18.733GB<20GB. Both actualstandaloneattempts,archivereanalysis,AST/JSON/path/diffchecks; prior615tests not rerun/relabelled. Noownedprocess/channel. Nsight process-only profiling needsOSadmin,currenttokenisn't; do not reuseold1.6.1candidate trace for1.5.2 or change globalinjection/security. No sponsor action needed for next offline control.
- **Exact next action: test one standalone completed-enhancement-revision publication per asset instead of repeated partial-group master refreshes, retaining immediate base-textured display; compare full-interval delivery and final pixels before changing the launcher.** Do not simply defer material publication, blindlyremove24Presents/readinesswaits, deleteacceptedmaps, patchNVIDIAinternals or resumeparkedAPI.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run189 live upload path verified; no noticeable arrival improvement

- [Run189 actual checkout review and remaining Present evidence](runs/2026-10-25-codex-live-owned-upload-result.md). Actual222203-640797experimental/parallel/progressive/nativeinitialdata alltrue.61initial uploads(KFF5/FCA56),0staged/unsupported,2ownersack,5410drawseach,0assetrejected/partial. Sameinitialcontentsignatures and all4visual-configbytes asRun185. Sponsor reports no change in appearance time; no explicit all-controls/no-issues statement supplied or invented.
- Firstmatching returnedframe3.683827s vsRun1853.890227s, no meaningfulwholepipelinespeedup demonstrated. FCA ownbase399ms/enhanced1010ms/nativeCPU829ms/resourceadmission8.965ms. Bootstrap draw/present2838ms,query24ms,post1.49ms,peer216ms;servicecumulative9.47ms. Durations overlap; no naive addition. ExistingRun188offline24marksplit: stagedlargestPresent+service2239ms/allservices15.6ms;initiallargest2398ms/allservices8.6ms;all24draws~1.8ms. LongPresent-sidewait confirmed; internalcauseunassigned.24iterationpolicy isours; historicalsinglePresent lackedaccepted enhancedappearance, do not blindlyremoveit.
- 5393paired/0provenancefailure/auditdrops;12poststartomissions,longest4records/51msspan. PriorRun185hadlatefighters/96omissions; notcontrolledstabilitycomparison. One combinedinputqualification skip(subreason/timeunknown),source/completion/inputinvalid0,cohortlookup/decode/projection0; no crossassociationevidence/assetrejection. No lateassetsinthisrun. Normalexit/gateunload/controller0/renderer0/proxyrestore/clienthash/settings/finalreportPASS;147sworkflow,93.45MBrun/122KBtextlogs. No ownedprocess/channel. Freshcapture keptavailable forofflineanalysis.
- Reviewonly: no new implementation/game/test run. Run188qualifiedsource/nativeproofs/defaultpolicy remain. HEAD9ff2d3d/allpriorchangesunstageduncommitted/nopush. Newcuratedevidence+runrecord/HANDOFF/STATUS/Obsidianupdated. Rawresult sponsor-behaviorpendingfield not rewritten; sponsor timing observation captured separately.
- **Exact next action: attribute the long startup Present interval using pinned-runtime supported profiling/source and retained standalone controls, preserving final material/lighting output.** No repeatgameplay neededtoverifyactivation orrediscoverstaginglock. NativeCPU829ms is another remainingcost, notproof everymillisecondisvalidation. No normalpolicy promotion/sub2s/seamless/formalTRL claim.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run188 owned initial-pixel staging integrated; experimental checkout ready

- [Run188 ownership/compatibility/activation/tests/controls/launcher](runs/2026-10-25-codex-owned-initial-textures.md). Actual shared Renderer adds TextureUpload::InitialData; prepared vectors MOVE into owned uploadBacking, disk inputs likewise, destroyed after COM members. Same one-mip/BGRA/sourcebytes/UpdateTexture, no extra image copy/graphics thread/wire/runtimepatch. Existing resident/decode caps retained. D3DERR_INVALIDCALL only triggers per-Renderer old-staging fallback; allocation/device errors propagate, counts reported. Normal default staysStagedLock/env0; progressive experimental/env1. Both bootstrap and later cohort usepolicy. CLIoffline--texture-upload supportsmatchedcontrols; actualnativeflag/countersreported.
- Systemnative x86/x64 classic+Ex301193checks eachPASS: old/newpixels exact, reset/recreate, sourcevectorsmoved/clearedbeforeDraw.3fastEx/1classicfallback each; initialclassicINVALIDCALL led explicitcompatibilitypath, not relaxedvalidation. Nativepending-query23state/pixel/threadchecksPASS including3pixelrow. Finalx64/WX/nativeexistingchecksPASS;615PythonPASS(533+82). Native-lightqualificationcurrent; normalmultishipqualificationrequiresnewownership/pixelproofbotharches.
- Integrated matchedsource/settings controls220718staged vs220919initial: largeradmissions13.776/5.992→8.202/3.682ms;107initial/0staged/unsupported onnewpath,381assetfilesexact. Firstmatching6.267→6.107s, both594/600, fullpoststartomissions80/79. ControldidNOTreproduce1.48sstall; do notclaimwholepipelinespeedup. Late221059newpath6.006msadmission/107fast/0fallback/4ack/0invalid/rejected/partial/normalexit/HUDsceneexact/resize+recreate BUT167poststartomissions/94record~1.602sgap. NativeCPUprep~0.8–0.9s remainsunattributed. Streaming/sub2s/formalTRLstillOPEN.
- Finalnormal221209-968233594/600/normalexit/HUDsceneexact/stateerrors0/resize+recreate; normalreceipt renewedthroughadjudicator/finalsourcebinarylocks. ExperimentalreadonlypreflightPASS; NOactualSFCgame launched. No activeownedprocess/channel. Eightgeneratedduplicatetrees SHA-verifiedarchived1149160434→71259444B, receiptsartifacts/staging-integration/*-archive.json. Current221209qualfixture/golden222711stayloose; combinedledger+probetrees18,542,908,571B<20GB. HEAD9ff2d3d/allchangesunstageduncommitted/nopush. STATUS/Obsidianupdated.
- **Exact next action: sponsor runs Run188's existing launcher with -ExperimentalParallelAssets in the usual skirmish, then review actual native fast-upload counts, owner/content identity, visible behavior, cleanup and bounds before any normal-policy promotion.** Same textured offset ships and visual settings, no new on/off cycle/manualtimestamps. Remaining startup/material waits are separate work; no seamless/sub2s claim. Run187 generator targets frozen pre-integration source: do not regenerate it blindly over this constructor; useintegrated--texture-uploadcomparison.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run187 staging LockRect stall identified; supported avoidance tested in isolation

- [Run187 call attribution, pinned references, probe/limits/controls](runs/2026-10-25-codex-staging-lock-stall.md). Isolated instrumented host only; NO production source/binary/runtime/SDK/settings/game edits. Fresh16KiB SYSTEMMEM staging LockRect(flags0) measured1839.4133/1476.4589ms within1850.4404/1483.1906ms construction; recordedthreadCPU0(coarsecounter). Morethan99% atthatcall, not CPUimagecopy. STRONGHYPOTHESISsource-matched LockImage→WaitForResource→command-threadsync joins priorqueuedwork; internalpriorwork unassigned, nointernalstacktrace/vendorpatch.
- Microsoft-documented singlemip/tightpitch/SYSTEMMEM CreateTexture initial-pixel pointer via pSharedHandle avoidslock/copy/unlock, retainsUpdateTexture. Diagnostic initial/late controls affectedconstruction3.9863/3.8469ms. Sourcepixels alive untilstagingRelease; pinnedinitializer copies them; materialhash stillcomputedfromCPUbacking. GeneralnativeD3D9/Ex/lifetimemustqualifybeforeproduction. NotnewGPUsharinghandle/loader/graphics thread/APIroute.
- Four standalonefixtures213454/213559(lock),213854/214030(initialdata):4ack/0invalid/rejected/partial/normalexit/nativeHUDsceneexact/resize+recreate. Deferred770/449records,0drops. Initialpair381assetfiles exacthashes; latepaironlyonecapturedframenumberdifferent, allgeometry/images/materialsexact. Final3texturedcontentsinspected; pixelROImeanerror~0.25/0.21per255, NOTbitexact/earlyappearancePASS. Initialalternative491/600failsdeliverythreshold;late595/600still91poststartomissions/88record~1.52sgap. Initialcontrolfirstmatching22.386soutlierretained; nofullstartup/streamingPASS from local4msresult.
- Probe/analysis atartifacts/resource-stall/,actualdiagnostichost/source/runtimehashes ineachresource-probe.json. Qualificationlocks removedfromdiagnosticresults/eligiblefalse; originalsnormalhash unchangedasserted, normalreadonlypreflightPASS. Existing613Python/nativechecks notrerun/relabelledasnew;twodiagnosticvariants compile/WX,4actualgraphicschecks. GeneratedassetSHA-verifiedarchives two~287MB→17.8MBeach;finalledger18,846,873,115B<20GB;consolecombined598967B. No activeownedprocess/channel. HEAD9ff2d3d/allpriorworkunstageduncommitted/nopush. STATUS/Obsidianupdated.
- **Exact next action: integrate the documented initial-data staging path into ordinary-D3D9 consumer with explicit source-memory lifetime and native D3D9/Ex pixel/state plus Remix identity checks, then compare full-interval delivery.** No sponsor gameplay needed yet. Keepcurrentnormaldefaults untilqualification; do not claim the remaining material/update/startup waits solved, patch vendor internals, or resumeparkedgeometryAPI.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run186 renderer-thread admission implemented; startup target remains open

- [Run186 implementation, final-source controls, safeguards and evidence](runs/2026-10-25-codex-renderer-admission-service.md). AssetService invokes existing cohort.assets on owning renderer thread during bootstrap boundaries/query/post-fence/peer waits; no new graphics thread/game hook. Real query/fence/ACK/ownership/deadlines preserved. Explicit SFC_D3D9_ADMISSION_SERVICE=1 only experimental relay; stable sets0. Two bounded startup records distinguish Present/copy/query/post/peer. Existing24-Present policy unchanged, not NVIDIA requirement.
- Same finalsource/binary/settings OFF211540 andON211621: first native admission3.874→3.053s, final distinct5.280→5.355s, first matching returned5.331→5.670s. **NO complete startup speedup demonstrated.** OFFfirstcohort query1387ms; ONwork shifted into bootstrap Present3209ms, firstquery10ms. Internal texture/shader/material attribution unassigned. Finalgeometry/texture/material hashsets identical;4owners/0rejected/partial/normalexit/HUDsceneexact/resize+recreate. Fullpoststart omissions68/73 despite596/600settledwindows. Lateasset211727595/600 BUT220poststartomissions/85consecutive~1.49sspan; NOT seamlessstreamingPASS or provenSFCframe loss.
- FirstON211016failed atomic masterpublication with Windows sharing conflict; bounded progressive-only later-cycle PermissionError retry implemented, previousbase/stage retained, no sleeps/delete/regeneration/securitychange;persistent5sfailure. Finalcontrols each1successfulretry.23actualnativeD3D9Exstate/pixel/thread/reentrancychecksPASS;existingx64/x86checksPASS;613PythonPASS. Finalstable211854592/600/normalexit/HUDsceneexact;normalmultishipqualificationrenewednormally, experimentalreadonlypreflightPASS. NoSFClaunched;noactiveownedprocess/channel;no client/settings/runtime/SDK/protocolchanges. HEAD9ff2d3d/allchangesunstageduncommitted/nopush. Experimentalgeneratedduplicates SHA-verifiedarchived;goldens/finalstablefixture retainedloose.
- Final review corrected pre-existing shared non-atomic require() diagnostic counter to thread_local in d3d9_replay.cpp; validations unchanged, printedcounts percallingthread. Nativechecks rerunPASS. FinalON212507596/600/4ack/0rejected/partial/normalexit/HUDsceneexact/finalassethashesidentical; firstmatching3.205s does NOT mean allships displayed:thirdadmission5.297s, including1483ms existingRendererconstruction/uploadblock;108poststartomissions. No timingcause assigned tocounterfix. Callbackcanblockinresourcecreation, not guaranteedasyncGPUupload. Finalstable212600593/600 supersedes211854forfinalsourcequalification;receipt renewednormally/preflightPASS. Finalaggregate18,615,357,321B<20GB. Noownedprocess/channel.
- **Exact next action: attribute the blocking startup Present/query and Renderer resource-creation work using pinned NVIDIA runtime documentation/source, then compare a supported consumption change offline with final pixels preserved.** No further gameplay is needed merely to verify scheduling. Do not promote this as a startup-speedup/default, remove synchronization, patchruntimeinternals or resumeparkedgeometryAPI. Knownlate-materialrisk remains;existingexplicitexperimentalgameplayauthorization persists.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run185 live asset prep improved; visible startup did not

- [Run185 actual review and remaining renderer sequencing](runs/2026-10-25-codex-live-two-phase-result.md). Actual204448-465037experimental/parallel true. Sponsor~3s/no clear speedup; occasional camera flicker unchanged, new-addition flicker seemed shorter. Same initial KFF/FCA geometry as192053. FCA own-discovery base1154→466ms/enhanced1781→984ms, but firstmatching returned frame3.488→3.890s from firstdiscovery. **Do not claim visible improvement from faster prep.** NewFCA globalbase0.635s/enhanced1.153s/admission3.614s; KFFadmit1.480s. Remaining output wait unassigned.
- Two late KFT owners base30/31ms, enhanced38ms/canonical+alias/nativeadmit55.068s;4ownersack/no rejected/crossassociation/partial.96post-start omissions includes69record~1.14sgap nearfighterarrival. Not comparable to prior5misses/nofighters as controlled regression; no seamlesslate-update claim. Normalexit/gateunload/controller0/renderer0/proxy/hash/settings/finalreportPASS. No newgame/source/settingschanges in review. HEAD9ff2d3d/allchangesunstageduncommitted/nopush.
- CONFIRMEDsource relationship: host services cohort.assets viaownerInput.next idleWork, not during frame0bootstrap or its blocking output waits; next pass followsPresent/copy/wait9/postFence/peer. Oneadmission/pass, oneasyncprepare future. This serial dependency is a nexttarget, not proof everysecondhasonecause. **Exact next action: attribute existing renderer startup/output waits and make admission serviceable independently on the same renderer thread, preserving bounded readiness/state.** No new discovery/gameplay, unqualifiedD3D9threads, runtimepatch or geometryAPIresumption.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run184 base/enhancement phases split; renderer streaming gaps remain

- [Run184 source changes, identities, CPU/renderer evidence and limits](runs/2026-10-25-codex-base-enhancement-split.md). Sponsor explicitly requires base-ready models proceed immediately; enhancements generate concurrently and apply independently. ParallelPipeline now queues derived maps before bundle completion, primary tasks/base take priority, secondary IO/failure cannot block qualified base. Missing secondary is enhancement partial. Newbase identity sfc.base-asset.v1 coversgeometry/LOD/primarycontent+declaredsecondaryassociations; enhancedactualhash/conflicts retained, originals immutable during session assumption. Identicalbase+associationaliasesreusecanonical; no pointer IDs. No new wire.
- Ready bases publish before enhancement IO; bounded four-ready-group drain per cycle yields to new assets/state, no batch timer. Atomic stage/material validity unchanged, pending work reported partial on shutdown. Existing worker DLL extended with SAMEFNV64catalog and pinnedRemixXXH3 (FNV32 unchanged); identities computed from bytes being written, no helper process or producer file rereads. Consumer still verifies samecatalog/files. Build/source/header/DLL receipt frozen, nativeoracle parity PASS; no new SFC DLL/dependency. Formerbase-stage split93mswrite+692mscatalogprocess; then observed616mstextureprocess eliminated too.
- FinalFCA CPU194725base514ms/firstenhancedstage550ms/allpieces1139ms, exactoriginalgeometry/images/allDDSmetadata+hashes/finalstage parity. Capturedcase only, not visible/sub2s/universalclaim. 611PythonPASS incl18parallel/3nativeidentity; stalls/failures prove true phase separation and base-first ordering. Standardcontrols/templates unchanged.
- Actualnew-model fixture1948034owners/3contents/no rejected/partial/fullfinalassetparity/normalexit/HUDsceneexact/resize+recreate: steady598/600 BUT159post-start omissions (79+77longruns ~1.3s). Delayed-group194859steady599/600 BUT63post-start omissions(longest62~1.03s); finalmaterials6.818sbeforefirstcohort7.517s. **NOT a seamless streaming/genuine delayed-consumption pass**. Examine wholeinterval; later600frame window hides transition gaps. These are missing returned layers, not proven SFC freezes. Native/runtime internal attribution unproved; Run163watcher/reload relevant. Knownexperimentalrisk persists; default staysstable, explicit -ExperimentalParallelAssets stillauthorized.
- Finalsource stablecontrol195237595/600PASS; normalnative/multiship source/binarylocks renewed via normaladjudicator, experimentalreadonlypreflightPASS. NoSFC/nativehook/protocol/runtime/SDK/settings/originalclient edits or activeownedprocess/channel. HEAD9ff2d3d/allchangesunstageduncommitted/nopush. GeneratedCPUduplicates recoverablyarchived afteranalysis, rawcaptures/analyses/renderer evidence retained;20GBbounds retained.
- **Exact next action: qualify supported non-disruptive Remix material consumption over the full streaming interval, preserving base-first submission and in-memory identities.** Do not report only settled600framegate, resumeparkedgeometryAPI, patchruntimeinternals, use staleoutput or claim full loading target achieved. Currentexperimentalcommand unchanged; lateupdate interruptions remain known.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run183 experimental live checkout successful; full loading still above2s

- [Run183 activation/timing/delivery/limitations](runs/2026-10-25-codex-live-parallel-checkout-result.md). Actual192053-388603-in-game confirms experimental_parallel_assets/parallel_parts/experimental_live_checkout true, performance mode. Sponsor~3s/~2s faster and explicitly **no flicker or other issues noticed**. Exact KFF/FCA content signatures+geometry match prior190849stable. Common discovery-origin first paired output4.491866→3.488309s (~1s measured; sponsor estimate separate); KFFadmit1.227371/FCA3.368412 vs4.355950/4.398148s. Not physical display timing or<2s success.
- New KFFdiffuse292ms/enhanced420ms; FCAdiffuse1154ms/enhanced1781ms from its own discovery139ms later. Final enhanced stage published1.929s after first discovery, beforefirstpaired3.488s; remaining downstream interval unassigned. Twoowners admitted/ack/no rejection/partial;5410/5408draws. Buffered5399paired/zero provenance failures/auditdrops,139omissions ofwhich134startup+5post-start(longest2records),versus22post-startstable. Sponsornoticednone; do not claim flawless output. Allcleanexit/gaterestore/proxy/hash/settings/finalreport checksPASS/errornull. No newlaunch/source/settingschange in review.
- Successful first real checkout within two-content fixture; stable default unchanged and explicit opt-in remains. Run180 genuinely delayed-material stress gate still OPEN: publication completed before first paired output here, so no stress-gate reclassification/default promotion/formal milestone/universal coverage. HEAD9ff2d3d/allpriorchangesunstageduncommitted/nopush/noactiveownedprocesschannel.
- **Exact next action: attribute retained enhanced-stage-ready→native admission/first paired output delay, preserving working experimental path; track non-disruptive genuinely late material consumption separately.** No repeat same-fixture run needed to verify activation.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run182 explicit experimental gameplay checkout READY

- Sponsor explicitly authorizes live checkout of Run180 parallel/progressive path after Run181 confirmed previous launcher was stable. [Run182 option/service/tests/instructions](runs/2026-10-25-codex-experimental-parallel-checkout.md). `start_d3d9_multiship_session.ps1 -ExperimentalParallelAssets` forwards through5.1 wrapper to Python `--experimental-parallel-assets`, requiresmulti-ship+performance and selects new relay with experimental_live_checkout=True. No switch stays stable. Console banner plus manifest/result experimental_parallel_assets and report parallel_parts/task/publication/experimental_live_checkout distinguish actual activation. No deliberate material delay in gameplay.
- Progressive live permission is explicit opt-in, not a reclassified gate PASS or default promotion. Run180 late-material interruptions remain known. Service starts before first asset after verified process launch; main poll delegates to one coordinator, renderer launch cannot start duplicate service; existing stop/join protects mapping. No native/SDK/runtime/settings/assets/suppression changes.
- 521main Python checksPASS incl13focusedparallel,PowerShellsyntaxPASS,invalidoptinCLIrejected. Native light qualification rerun PASS; final-source normal fixture191727-004117595/600/normalownedexit/stateerrors0/HUDsceneexact/resize+recreate; shared source/native multiship qualification renewed normally. Experimental readonlypreflight printsenabled banner+PASS. No actualSFC/live-service/progressive-consumption newPASS claimed. No process/channel remains;HEAD9ff2d3d/allchangesunstageduncommitted/nopush.
- **Exact next action: sponsor runs opt-in command in Run182, same ships/skirmish, observes initial arrival/material transitions/camera flicker and exits at two-beep cue.** Then analyze new evidence before default promotion. Run180 blocked gate remains relevant; user explicitly permits this checkout despite it. No new approval needed.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run181 stable live policy verified; Run180 progressive gate still failed

- [Run181 live-mode verification](runs/2026-10-25-codex-live-performance-mode-review.md). Sponsor4–5s loading/no apparent improvement. Latest190849-779718-in-game ran **stable Performance**, both material reports confirm comparisons off/cache on/four workers. Run180 parallel_parts/progressive path NOT enabled, as explicitly described with supplied stable launcher. No activation defect; this run does not test new pipeline benefits. First asset prepared353ms/second1391ms; initial activation1500ms; native GPU admissions4356/4398ms after discovery. Prewarm already ready~9.91s before discovery. Admission is not first physical pixels; downstream2.86–2.90s remains unattributed.
- Two owners5393draws each/no rejected assets/partial/error; normalgameexit/gateunload/controller0/renderer0/proxyrestored/original critical hashes+settings unchanged/final report complete. Sponsor only reported load timing here; do not invent full visible-behavior confirmation. Prior190802was early normal exit before full window, not new-route failure. No game/renderer/settings/code changes during review. Run180 implementation/gates/next action below remain authoritative; no new sponsor test required. HEAD9ff2d3d/all changes unstaged/uncommitted/no push.
- **Exact next action: resolve supported pinned-runtime material consumption during delayed publication before enabling Run180 progressive gameplay.** Continue with retained standalone evidence; do not send the same stable launcher as if it exercised the new pipeline.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run180 parallel preparation implemented; progressive consumption gate failed

- [Run180 implementation, controls, bounds and blocker](runs/2026-10-25-codex-parallel-progressive-assets.md). Sponsor-approved within-ship AND across-ship parallelism implemented in parallel_assets.py/progressive_scene_relay.py. Four execution workers/no worker-future waits/four active contexts/64 descriptors; shared image reads/decodes and content+role+settings derivative tasks. Immutable capture decode passed to geometry/image/bundle tasks; correct1920x1080 written once, no new-route resize/revalidation/rewrite. First diffuse-ready supported asset bootstraps; no job1/quiet-window/all-initial-assets barrier. Each complete material group updates its model stage without waiting for remaining groups/ships. Atomic images/stages and coordinator publication; original game untouched.
- **PARTIAL, NOT gameplay-promoted.** Standalone `run_return_fixture.py --multi-ship --multi-ship-resources --prewarm --startup-profile --pipeline-mode performance --parallel-assets`; delayed-group control adds `--parallel-material-delay-ms 5000`. Other runtime/API/loading experiments rejected. New Relay refuses actual gameplay until supported non-disruptive material consumption qualifies. Existing gameplay launcher remains original qualified mode, not a silent feature switch.
- Serial CPU controls185742 baseline2.5793763s→185748 parallel1.4719835s with exact captured geometry/original images/all derived metadata+hashes/material-stage parity. One pair/cache variation, not universal result. Earlier isolated FCA diffuse778ms/enhanced1209ms. Actual GPU no-delay184840 output2.719s/cohort2.971s/FDDdiffuse3.417s; full scene<2s NOT achieved. Current settings/material orientation unchanged.
- Actual four-owner/three-content standalone: initial184629delayed431/600 exposed50ms supervisor-task scheduling amplification; fixed progressive-only2ms polling/dependency priority. Corrected184840no-delay596/600;185029delayed538/600 **fails existing540 minimum**. All4admitted/sharedinstance/zero rejection/partial and exact final FCA/RCA/FDD material/image parity, normal owned exits/nativeHUD+sceneexact/resize+recreation. Delayed USD publication correlates with loss; individual GPU-consumption timing/internal cause NOT proved. Pinned UsdMod watcher/reload source backs concern (Run163), not permission for internal API/runtime patch/stale frames. CPU publication is not GPU readiness.
- 600Python tests PASS (518main incl10new,36recon/13survey/6effects/5API/22early). Final-source stable fixture185841595/600 PASS; normal native/multiship adjudicator refreshed receipt, read-only normal performance preflight PASS. No native/protocol/SDK/runtime/sponsor settings/client file changes or SFC launch. Prior rejected observer/normal Performance qualifiers unchanged except expected current multiship source locks. No lock bypass. No active owned processes/channels/daemon/helper/agent.
- Generated CPU outputs recoverably archived to artifacts/initial-readiness/run180-cpu-generated.zip (542678747B→40237508B,1404files SHA-verified before removal; receipt adjacent). Rawgate packets/analyses/profiles/reference assets/GPU test evidence retained.20GB/output bounds retained. New per-context working-image accounting256MiB/four active contexts; conversion temporaries additional, NOT a process-memory cap; native256MiBbacking/output limits unchanged.
- HEAD9ff2d3d; all Run178–180 implementation/test/doc changes unstaged/uncommitted; no push. API remains parked. **Exact next action: isolate supported pinned-runtime material consumption during delayed stage publication, correlate with existing output gaps and establish a non-disruptive update before enabling progressive gameplay.** No additional native discovery/gameplay, appearance tuning, unsafe suppression, internal runtime patch or architecture switch.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run179 performance baseline implemented

- Sponsor: **performance is baseline; SFC is source of truth.** [Run179 changes/tests/limits](runs/2026-10-25-codex-performance-baseline.md). Public launcher already performance; corrected gameplay CLI and relay fallback defaults. Performance material preparation skips repeat source-packet/reference and intermediate primary-image comparisons; Test retains those plus pixel comparison. Required content/Remix identities, bounds, packet/owner/synchronization/path/material-conflict/cleanup checks retained. No prepared-ship external truth or guessed materials.
- Material inputs cached only within preparation,32MiB decoded LRU per worker/four workers128MiB cache allowance; role/content/settings derivative lookup before encode.16focused/508main tests PASS, including exact Test/Performance parity, changed-source diagnostic distinction, secondary conflicts and eviction. Captured FCA replay cpu-20261025-180901-800248 exact accepted geometry/images/material-stage/derived-image hashes PASS,77,671,995B. **No measured speedup:** profile2.038s vs prior1.804s under different concurrency/cache;147→142DDS encodes means small win for mostly unique FCA images. Do not claim baseline<2s or blame removed comparisons for all delay.
- Actual standalone ordinary-D3D9 fixture20261025-181033-525694-return-fixture PASS:4owners/3contents/shared asset/no partial/593of600early delivery/normal owned exit/nativeHUD+sceneexact/resize+recreation. Native light qualification rerun, current multiship receipt renewed via existing native tests/adjudicator; normal performance read-only preflight PASS. Restricted failed attempt181022 WinError5 preserved as infrastructure-only. No SFC launched, no native/SDK/runtime/settings/original game file edits. No owned process/channel remains.
- HEAD9ff2d3d/not pushed. Run178+179 docs,4 changed code/test files and README remain unstaged/uncommitted; no receipt lock bypass. API parked,20GBaggregate/current90s gameplay bounds retained. Existing first complete-output2.16s attribution still unresolved; progressive materials secondary priority unchanged.
- **Exact next action: split existing first-cohort output-copy/readiness/postprocessing interval with low-volume isolated-host timing, preserving current performance baseline and exact material output.** No new native discovery/gameplay needed to locate that downstream wait.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run178 downstream startup attribution

- Requested checkpoint committed as **9ff2d3d**,28 reviewed text files,586 Python tests PASS; not pushed. [Delivery priority](decisions/2026-10-25-progressive-material-readiness-priority.md) recorded: complete appearance fast first; prompt correct diffuse-textured geometry with enhanced materials later is secondary fallback, not automatic promotion of historical incomplete control.
- [Run178 attribution/method/caveats](runs/2026-10-25-codex-downstream-startup-profile.md). Reference first complete cohort output5.1703892s; parent activation2.077316s; preparation overlaps device startup. Initial24-Present bootstrap546.46ms, not all delay. Cohort draw-end→complete output2163.44ms remains unsplit across output-copy/readiness/postprocessing: do not label entirely shaders/uploads/watcher. Single-Present2.57756s remains incomplete enhanced materials/poorer early delivery.
- New bounded CPU-only captured-FCA replay: identify383.64ms/bundle212.43ms/extent48.43ms/materials1159.67ms;1.80417s total with profiling/cache caveats. Exact geometry/original image/material-stage/all derived image metadata+hash parity PASS.77,671,185B evidence at artifacts/initial-readiness/cpu-20261025-173730-049878. Repeated image resolution/decoding and encoding before dedup confirmed in source; four workers and batch hash utility already present. First hash process529ms vs repeat41/34ms does not prove algorithm cost. No SFC/Remix/Toolkit/GPU launched, no source assets/settings/production source changed.
- Follow-on analysis docs remain unstaged/uncommitted. Existing20GB bound/API parked/native observer qualification retained. No owned process/channel remains. Historical dirty/no-commit descriptions below refer to their original closeouts, superseded by9ff2d3d for reviewed checkpoint files.
- **Exact next action: isolate bounded per-preparation source/derivative reuse and compare exact accepted output hashes; then split first-cohort copy/readiness/postprocessing timing using low-volume isolated-host marks.** No further gameplay/native discovery, architecture change or automatic single-Present production switch.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run177 actual early native loading measured

- Sponsor subsequent instruction: commit current checkpoint, then investigate downstream delay. [Approved delivery priority](decisions/2026-10-25-progressive-material-readiness-priority.md): fast complete appearance remains first; prompt correct diffuse-textured ship with enhanced materials arriving later preferred over blank output as secondary fallback. No automatic production change/full-parity claim/unsafe suppression/API resumption. Historical unstaged/no-commit statements below describe original run closeout; this checkpoint is now authorized for commit, not push.
- [Run177 review/timing/caveats/next action](runs/2026-10-25-codex-early-model-timing-result.md), [curated raw-derived evidence](reconnaissance/evidence/20261025-early-model-timing-result.json). Actual early-20261025-171918-511526:94records48256B/90.0450336saftergate/timerstop/zero loss/issues/readfault/busy/uncertainty;2qualified named ship chains. Source/build manifest exactly current qualification; independent parser repeat equals stored report. All9bytes restored/active0/hookedfalse/fileclosed/game normalexit0/host0/clientcopied+acceptedhashes/configunchanged. Sponsor explicitly confirms normal rendering/HUD/targeting/controls. No new game or runtime changes during analysis.
- FCA native full-load90.8858ms (parser36.6085,remaining54.2773), completed117.4186msbefore first semantic entry; KFF13.8198ms (parser7.0463,remaining6.7735), completed13.8709msbefore entry. Request→entry208.3085/27.6921ms. Post-load→owner attachment~0.004ms. Earlier native route confirmed; **NOT a seconds-long head start, faster Remix load, GPU readiness or visible-pixel timing.** ~47spre-gate period includes menus, not ship preparation. No actual cache hits; all18loadercalls parsed/17success1fail. Position pointers unchanged in these two chains; optional scale still a static branch.
- FCA58primary IDs/31secondary-enabled groups, KFF5/5, zero missing referenced IDs in both. First8pairs sampled, not complete image provenance. Separate _BRK resources not living owners;5constructor/3retire events include same pointer epoch4retired→5before KFF association. Nonship LFT load failed natively, cause unrecorded; no original-game issue observed. Nonship data22out-of-range diagnostic includes inactive secondary words (background secondary flagoff); do NOT infer corrupt textures. XWPzero primaryIDs unresolved. No runtime fixes made merely to silence diagnostic limitations.
- Sponsor reiterates native loading milliseconds versus excessive seconds downstream. Existing Run163ordinary-D3D9first-correct-material boundary remains relevant:5.170saccepted vs2.578sfastwithout enhanced materials. Do not subtract unrelated fixtures as A/B, blame every second on watcher/shader, repeat blind warm-up toggles or silently resume API. Exact translation cost not measured here. Native timing question sufficiently answered; no more discovery run needed for it.
-22observer testsPASS/read-onlypreflightPASS/raw arithmetic/source qualification PASS. HEAD6d847dd/indexempty/Run174–176dirtyworkpreserved/allunstageduncommitted/nopush. Added run/curatedJSON, updated findings/probe/STATUS/HANDOFF/reviewed Obsidian snapshot. No runtime/sourcehook/settings/nativebinary changes, no deletion/new owned process/channel/helper/agent/daemon.20GBcap/API parked retained; FuelGuard existing hook attached.
- **Exact next action: review retained accepted-scene delivery/material readiness/first-correct-output timing on the ordinary D3D9 route using existing assets/Run163 evidence; identify smallest attributable downstream change before implementing.** No further native discovery/gameplay, early geometry export, API resumption or renderer architecture change justified by this result alone.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run176 launcher polling fixed and requalified

- [Run176 diagnosis/tests/receipt](runs/2026-10-25-codex-early-model-launcher-fix.md), [curated current qualification](reconnaissance/evidence/20261025-early-model-launcher-fix.json). Sponsor attempt early-20261025-171118-187044 failed parent-side .snapshot().error on a DICT; no native report/verified-child output, not a completed timing or cleanup proof. Its client/config hashes unchanged/host0. Subsequent read-only process inventory found no SFC; no process killed by Codex. Earlier PID24396 blocker was separately closed by sponsor.
- New early_model_probe/supervision.py and7tests; run_probe.py now uses dictionary status and routes BOTH fixture/game through verified-child polling. Shared readiness helper already correct; native hooks/wire/binaries/rendering/limits unchanged.22parser+supervision tests PASS;58native checks rerun; exact-current actual startup-loaded fixture artifacts/remix-runtime/runs/early-20261025-171338-086475:3live status checks/46records23680B/4namedjoins/zero issuesloss/all9restored/active0/hookedfalse/normalchild+host0/client+copied+configunchanged. WindowsPowerShell5.1CheckOnly PASS. Refreshed qualification.json exactlocks; Run175receipt historical, no bypass/weakening. Actual SFC model timing remains pending.
- HEAD6d847dd/indexempty/Run174–175dirtyworkpreserved/allunstageduncommitted/nopush. No native rebuild/game/renderer launch during fix, no files deleted/owned process/channel/helper/agent/daemon. Existing20GB and all90s/5min bounds retained. API/effects work remains PARKED. FuelGuard trusted hook attached. Update/inspect code via current receipt, not historical Run175source hashes.
- **Exact next action: sponsor retries SAME tools/early_model_probe/start_early_model_session.ps1 command in elevated PowerShell, familiar multi-ship skirmish, play normally, exit at two-beep request. No extra Remix ship.** Analyze fresh actual capture before early geometry export; failed launch is harness evidence, not a rendering-path result.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run175 earlier model timing observer ready

- [Run175 implementation/tests/limits/iterations](runs/2026-10-25-codex-early-model-timing-observer.md), [wire/ABI/launcher/cleanup](../tools/early_model_probe/README.md), [probe](reconnaissance/probes/EARLY-MODEL-AVAILABILITY-001.md), [curated receipt](reconnaissance/evidence/20261025-early-model-timing-observer.json). Sponsor approved observer implementation after Run174. **READY FOR SPONSOR RUNTIME TEST**, no actual SFC timing/early geometry capture/backend change/milestone claim. API/effects implementation remain PARKED; prior static findings retained.
- Isolated tools/early_model_probe startup x86DLL:9pinned Detours hooks request004156F9/full loader0042F51A/parser0042FEF9/attach00413A8D/ship render004162B9/selected mesh0042E4B2/visual destructor0042F918/ship ctor004146A7/ship destructor004158C1. Owned004162B9also marks existing tactical gate; DO NOT install separate m1_gate/controller there concurrently. Observe after worker-ready before scenario loading, not guaranteed process-entry coverage. Full-client SHA/process path/10entry bytes/ABI qualified offline; no model/image arrays, GPU or worker-native loader calls.
- Fixed1MiBring/16MiBtrace(warn8)/32MiBancillary/4096entries per owner+visual book/8TLSdepth/256namebytes/256source counts plus first8IDpairs.2reserved terminal records ring+disk. Token chains/epochs/retirement/actual caller0042FDD5/source/child checks; cache before observed completion remains unqualified. Unknown render nesting masks outer owner; first semantic entry not pixels/GPU readiness. No refresh cap/per-frame log. Existing20GB aggregate/120sentry/90stactical/285sprepared/300slauncher. Worker restores9entries/verifies16bytes each/drainsactive up to2s/closesfile; DLL/storage process-owned until normal exit, no hot unload/game kill.
-58strict native checks PASS, including actual hooks, call/return/stack/LastError/FPU/SSE/SEH/nesting/concurrency/cache/failure/reuse/caps/slowwriter/inflight stop. Negative2954EXPECTEDdrops/3exceptions/oneunfinishedscope/earlycacheflags remain PARTIAL with restored9/active0footer. Exact-current actual startup-loaded fixture artifacts/remix-runtime/runs/early-20261025-164257-830193:46records23680B/4namedjoins/2owner epochs3asset epochs/zeroissueslossfaultbusyuncertainty;all9restored/normalchild+host0/clientcopied+acceptedhashes+launchersettingsunchanged. No game/Remix/Toolkit/GPU launched.15parser testsPASS; final regressions/preflights in Run175. Fixture-specific caller comparison bypass flagged; normal predicate independently tested.
- Qualification artifacts/render-survey/early-model-probe/qualification.json freezes exact source/tests/binaries/deps; launcher refuses stale receipt/no rebuild. Normal renderer/survey/effects/API code/qualification unchanged. Run174dirtyworkpreserved; HEAD6d847dd/indexempty/allunstageduncommitted/nopush. Small governed outputs, no files deleted; no owned process/channel persists. FuelGuard existinghookattached; no helper/agents/daemon. Scoped fixture registry permission rerun only, no security policy change. Source changes require requalification.
- **Exact next action: sponsor runs tools/early_model_probe/start_early_model_session.ps1 from established elevated PowerShell, familiar multi-ship skirmish within120s, play normally, exit at two-beep request after90stactical capture. No extra Remix ship should appear.** Then assess named request/native completion/cache/attachment/first-draw lead, coverage/lifetime/normal behavior/cleanup/hashes. Do not start early geometry export/renderer changes/API work from synthetic fixture timing.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run174 earlier model availability

- Sponsor redirected current investigation to earlier model identities/readiness. [Run174](runs/2026-10-25-codex-early-model-availability.md), [findings](reconnaissance/early-model-availability.md), [curated evidence](reconnaissance/evidence/20261025-early-model-availability.json), [DEFINED ONLY probe](reconnaissance/probes/EARLY-MODEL-AVAILABILITY-001.md). No game/runtime hook/backend/settings/assets/native binary changed; API stays PARKED. Prior exact effects UV/state work deferred, not discarded. No new milestone/performance claim.
- CONFIRMED static: ship creation00409793 input inline+38→004156F9→factory0042F39A→004304E4→loader0042F51A. Loader compares/shared-name cache008F5974; on miss parser0042FEF9 builds string/group/LOD arrays, then outer loader acquires textures and optionally scales/replaces position pointers before nonzero return.00415757→00413A8D writes owner+88. Separate _BRK.mod request must not become another living ship.49anchors/5vtable entries/2196instructions/52direct factory callers byte-verified.
- Cache constructor0042F858 publishes BEFORE initialization/parse; cache presence not ready. Parser success before texture requests/optional geometry scaling0042F74C→0042FBD4→0042E650, so parser return alone too early. Outer return is only a candidate, not universal resource/lifetime readiness: null/unsupported LOD/resources remain possible. Existing snapshot expects render-manager context absent at this point; do not fabricate it, call render, or retain raw pointers for worker copies without qualifying lifetime.
- Existing M0 traces100033/100901 have17/16actual parser entry events returning0042F5DC before some generic draws. No names/completion/tactical gate/usable lead time; breakpoint timing not current performance. Exact hashes/times in Run174. No complete mission roster/preselection notification recovered. Static analysis does not establish sub2sload or universal coverage.
- New offline verifier/test plus findings/probe/evidence/run; updated STATUS/HANDOFF.36recon tests PASS; final regression/preflight in Run174. Source runtime qualifications unchanged. Published baseline6d847dd; this increment unstaged/uncommitted/nopush. Small metadata outputs/existing20GBcap/no deletion; no active owned process/channel/helper/agent. FuelGuardexistinghook attached. No runtime launcher prepared for new probe.
- **Exact next action: implement/offline-qualify EARLY-MODEL-AVAILABILITY-001 metadata-only request/completion/owner-attachment/first-semantic-draw observer armed before loading.** Keep tactical gate as marker, not installation trigger. Qualify original flow/ABI/failure/cache/nesting/lifetime before gameplay or early geometry export. No new capture needed for already verified static facts; no API resumption/effects renderer/appearance work.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run173 offline rendering inventory

- Publication closeout: sponsor authorized commit and push on2026-10-25. Findings are preserved in the canonical inventory and Run173; related Run163–173 source/tests/probes/evidence notes reviewed together. Final publication checks:555Python tests PASS, text-only publication set, credential-pattern scan clear; raw captures/game assets/binaries/screenshots remain excluded. Earlier unstaged/no-push statements below describe the original run closeout, not this later authorization. No further rendering implementation authorized by publication. Verify actual commit/remote with Git; do not infer it from this note alone.
- [Run173 provenance/tests/limits](runs/2026-10-25-codex-offline-render-inventory.md), [canonical inventory](reconnaissance/rendering-executable-inventory.md), [versionable metadata](reconnaissance/evidence/20261025-offline-render-inventory.json), [probe](reconnaissance/probes/OFFLINE-RENDER-INVENTORY-001.md). Current SFC-15; API PARKED. Targeted offline characterization only; no game/renderer/hooks/settings/native build/assets changed and no new milestone claim.
- 64qualified native classes/65vtables/908method entries, not908distinct draw functions.38effects includes37derived plus base;10derived observed as Run172 list membership,27static-only.37bounded effects graphs/40486byte-checked indexed instructions/41literal acquire sites/38distinct filenames. All21recorded light return sites match original call operations. Final ignored inventory artifacts/render-survey/offline-render-inventory-20261025-final.json SHA7DCF78AC5F59962EFD43E93A1B0435E1B8BE20C8B2A1C325F3AFDFD11E5286A3; preliminary outputs superseded, inputs unchanged.
- Phaser00500312→00500306→004FFE39 has fx1-or-zero texture selection and mode7quad path. Photon selects photons-2.bmp. Plasma00501FED selects seven-image00966ACC table indexed by owner+3C, UVtable00966B38; auxiliary path00501E80 separate. Exact branch/index/UV/width contract still partial. Organian004FFB42 uses its own Organian.bmp; supersedes tentative fx4 artwork identification, examined Hellbore usesfx4. Shared atlas/static request does not prove live load, UV region or pixel owner.
- Scene light setup004BA652/004BA696 and effects overrides004B9CB7/004B9CDD→dispatcher004B9CEC explain pass-dependent slot0/1 changes; global gate toggles are not physical light births/deaths. Exact weapon-light attachments/GI/physical conversion unresolved. Two light-creator RTTI names are leads only. Indirect/external calls and UI/background functions without relevant RTTI remain uncovered. Explicit Phaser004F24DF depth bound; do not call graph complete.
- New inventory tool and15tests;27recon/13survey parser tests PASS. Corrected bounded range/shared stub, wrapped disassembly bytes, false literal matches and import path offline; no cap increase. Final regression/preflight/path checks in Run173. HEADfd79ce5/indexempty/priorRun163–172dirtyworkpreserved/allunstageduncommitted/nopush. Existing20GBcap, no deletion or bulk assets. No active owned process/channel or hidden session. FuelGuardexistinghook attached; no helper/agents.
- **Exact next action: extract byte-backed phaser/plasma UV, width, drawing-state and variant rules into a small renderer-neutral transient-primitive contract proposal using existing captures.** No new runtime hook/interface implementation, API resumption, appearance work, gameplay request or blanket engine scrape; request a new capture only for one explicitly missing live association.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run172 Federation/Romulan expanded surveys reviewed

- [Run172 results/light caveats/storage diagnosis/next step](runs/2026-10-25-codex-expanded-survey-review.md), [curated results](reconnaissance/evidence/20261025-expanded-survey-review.json). Sponsor firstFederation/secondRomulan/thirdcouldnotstart. Both actual traces complete90.00293/90.00139s,342556800/216971136B,2676224/1695086records,zero drops/errors/overflow/incompletefragments;normalexit/gateunload/native4hooksbyte-restored/proxyrestored/criticalhash+launchersettingsunchanged. Sponsor explicitly confirms normal rendering/HUD/targeting/controls BOTH runs. Current SFC-15/API PARKED; no new runtime work.
- Census+pinned RTTI resolves10classes:Phaser,Drone,Photon,Plasma,Explosion,DisruptorMuzzleFlash,HeavyDisruptor,MineBlast,Tractor,Transporter.7/8classes perrun,5shared;20/15process-local addresses,NOT lifetimeepochs. Priorfx0concrete007AA050/004EFA4Ais tFx_Drone. Exact vtable/draw pairs/RTTI locators in Run172+derived native-survey.review.json; originalcapturesunchanged. Concrete list membership does not prove a primitive/pixel owner or all attached-effect coverage.
-84211/78351complete lightrecords/all64initialslots;slots0–5/0–6everenabled;enablednative types0,1,5BOTHfulltraces. Slot0alternates establishedscene-like direction and(0,0,-1);slot1togglesabouttwice/frame. Do not call everytogglephysicalbirth/death/weapon; per-pass override relationship open. Slots2+position/contributionchangesconfirmed; exactweaponowner/physicalconversion/GIunproved. Nativeunknown tailfields must stayraw/type-specific.15coarsestatefamiliesboth/25vs24callchains.83353/34035completestacks;16/7samplesafterfinalPresentstats explaincounterdifferenceexactly/zeroloss.
- Thirdattemptconsoleerrornotprovided/noartifact. Reproduced currentadmission error:ValueError: Survey source/archive reservation exceeds20GB output cap. Bothcleanupreceipts/currentprocess+hashchecks clean. Verified archival of3morecompletedoldDDSfixtures saves295888056B; no originalassets/rawtracesremoved. Current15502586452governedbefore smalldocs+4311744512source/archive reservation<20GB. SameunchangedlauncherCheckOnlynowPASS. No cap/safety weakening or runtime patch needed.
- New offline tools/recon/analyze_native_survey.py+tests/test_native_survey.py,12recontestsPASS; existing second-pass graphicsreviewranboth. Survey source/binaries/config/qualification unchanged. Run172/map/STATUS/HANDOFF updated; HEADfd79ce5/indexempty/priorworkpreserved/allunstageduncommitted/nopush. No activegame/host/channel/newruntime/helper/agent. FuelGuard trustedhookattached.
- **Exact next action: offline join named tFx_Phaser/tFx_Plasma paths to actual resources/atlas and primitive/state requirements, and separate per-pass light overrides from persistent scene lights using these captures/pinned source.** No thirdgameplayrun needed yet, no effectsrenderer/APIresumption/universalcoverage/milestone claim.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run171 expanded survey with lights ready

- [Run171 implementation/validation/archival/workflow](runs/2026-10-25-codex-expanded-survey-with-lights.md), [curated qualification](reconnaissance/evidence/20261025-expanded-survey-with-lights.json), [updated probe](reconnaissance/probes/RENDER-FAMILY-SURVEY-001.md), [wire/operating contract](../tools/render_survey/README.md). Sponsor authorized broader capture up to2GiB and added lights. SFC-15 characterization/API PARKED; **READY FOR SPONSOR RUNTIME TEST**, not gameplay/renderer/milestone PASS.
- Version2 survey:2016MiBraw+32MiBancillary=2GiBtotal/90secondtactical/five-minute prepared/16MiBring/20GBaggregate. Full-rate enumerated draw/state/resource metadata, no geometry/images/shader/constant payloads; origins every8draw/max64perPresent/32addresses. No fx0-only filter. Four pinned native hooks:lightset006A9AB0/enable006A9C40/gate006A9C20/globaldispatch004ECFB3. Full-rate setter scalar light records+64slot first-bank snapshot; global-list pre-dispatch census max4096nodes/8lightbanks. Not actual draw/epoch/weapon identity; attached paths/direct bank writes remain gaps. Diagnostic006AB410OFF, normal renderer/narrow effect probe/settings/source assets unchanged.
- Native21ring+119hook/SEH/cycle/byte-restoration checksPASS;13parser+504existingPythonPASS. Actual-proxy finalshort050635-693778:10s/588frames/21995records/2815488B/1238complete light records/2types. Finalendurance050717-941853:90s/5341frames/194291records/24869376B/10744lightrecords/2types. Bothzero drops/faults/busy/overflow, state/resize/recreation/normalexit/all4hookbytesrestoredPASS. Exact-sourcequalification refreshed, componentSHAFAF0FC56194F60DD43714C3C90795C7B2B3FDC1EBB74BEAE61E1B871E31AC509; survey and normalPerformance readonlypreflightsPASS. InitialsandboxWinError5 retained; scoped standalone repeat passed/no security change.
- Archived exactgeneratedDDS in85completed runs:4039649856B ->195901086BZIP;3843748770Bsaved, decompressed+sourceSHAverified and per-run survey-admission-images-archive.json restore receipts. Loose duplicates removed only; no originalgameimages/meshpackets/logs/traces removed. Restore before replaying historical GPU inputs requiring those DDS paths. Currentgoverned15213970424Bbefore smalldocs+4311744512reservation<20GB. Do not silently raiseaggregate; admission rechecks.
- Allprior dirtywork preserved/HEADfd79ce5/indexempty/newworkunstageduncommitted/nopush. No helper/agent/SFC/Remix/Toolkit launched. No active owned fixture/channel/session. FuelGuard trustedhook attached; repositorycheckpointdurable. Reviewed Obsidian tracker refreshed with concurrent-edit hashguard/identical finalSHA. Historical Run170 facts still hold; its proposed next sampling increment is superseded by this broader prepared capture.
- **Exact next action: sponsor launches tools/render_survey/start_render_family_survey.ps1 from established elevated PowerShell, enters skirmish, brief quiet/camera then normalcombat/shieldhits/destruction if practical, exits normally at final90s/two-beep request.** No exacttiming/bothshipsvisible/manualRE/UAC. Then classify fresh type/light/rendering evidence before implementation; no unchangedfx0rerun/APIresumption/universalcoverage claim.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run170 effects atlas follow-up

- [Run170 static atlas/branch findings and limitations](runs/2026-10-25-codex-effect-atlas-followup.md). Continued processing existing three Run169 captures only. No runtime implementation/gameplay/API work. Run169 remains execution/cleanup evidence. Captured owner variant3/branch0x101 enables main quad and separate circular-history segmented path; do NOT assign all122820quads to one atlas cell.
- Main UV table0x009339F8, variant3[192,191,255,128]/256; segmented table0x00933A48, variant3[66,255,87,128]/256. Initializers0x004EED96/0x004EEF2E, normalizer0x005050E2, UVsetter0x006AD320, segmented0x004EFEC1/helper0x004F0044. Static intended values, not runtime UV readback. Native image vertical sampling remains unqualified; don't import Remix-only row flip or name exact burst colour as proved. Original256x256fx0 SHA and source anchors in Run170. No proprietary payload added.
- Sponsor atlas labels preserved with uncertainty; only fx0 has actual captured filename join. Other two traces cannot retrospectively reveal unrecorded concrete vtables or synchronized lights. All prior normal-exit/hash findings unchanged. API stays PARKED; no milestone/effects-renderer claim.
- Run170/map/STATUS/HANDOFF documentation only; HEADfd79ce5/indexempty/prior dirty work preserved/allunstaged/uncommitted/nopush. No runtime session, bulk output or deletion;20GBcap retained. External Obsidian snapshot not refreshed this checkpoint. No callback/source/binary/config/qualification changed.
- **Exact next action: implement/offline-qualify bounded quad counters/samples plus concrete dispatch census as recommended in Run169; retain branch/UV evidence where practical.** Native image orientation is the smallest remaining atlas relationship. Do not repeat unchanged capture or infer lights from older runs.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run169 three real effects captures reviewed

- [Run169 findings/stop cause/limitations/next increment](runs/2026-10-25-codex-three-effect-surveys.md), [curated review](reconnaissance/evidence/20261025-three-effect-surveys.json), [family map](reconnaissance/rendering-family-map.md). Current SFC-15 characterization/API PARKED. Sponsor ran3times, increased game speed2/3 and confirms normal rendering/HUD/controls all3. No implementation change or new runtime launch this review. **One real native producer/resource/quad join confirmed; broader classification PARTIAL.**
- Actual paths artifacts/remix-runtime/runs/effect-20261025-041038-445910, effect-20261025-041203-910238, effect-20261025-041407-812374. First16MiB/131071records/111drops stops reason2BYTECAP at35.2043tacticalseconds, NOT missingweapons/inactivity/death or simulation-speed timer. Last2reason1TIME90.0551/90.0502s,45/78records,zero drops. Their24/42global-list births19/34retirements and980239/124792unscopedfinalizers do not name effect types.
- First actual0x007AA050draw/0x004ED080caller544scopes, fresh owner273528712epoch5/UVvariant3/branch0x101;2488snapshotrequests identifyassets/textures/fx0.bmp. Full raw stream122820four-corner nativepolycontexts all owner/epoch/scope/manager/resource-qualified, zero unmatched,26.102–35.146s. Existing parser stores32768examples/90052summaryomissions distinct from111capture drops. Do not claim32768is total. Most records are repetitivequads (~93.7%); full336-corner finalizers1402times. Unknown exactweapon/visual role; not1:1D3D11/pixels. Capturecutsinsideactive scope; no firstStopped/Statistics footer or fullownerretirement. Headerstatus3/error0andrunnerfileclosedhandshake reports native shutdown, but no durablefooter/independent effects-byte audit. Separategatebytesrestored/unloaded verified all3.
- Runs2/3no selectedconcreteDraw, not no weapons/rendering. NativeStatsfault/busy/identityuncertainty0, stoppederror0/active0. Other vtables/calltargets notcaptured bynarrowprobe. Do not infer game speed caused pathmix, tagunknownbirthsasexplosions or broaden scope silently. All3normalexit/gateunloaded/host0/accepted+copiedhashes+launchersettingsunchanged; sponsorvisiblebehaviornormal. Repeatparserreportsexactmatchstoredresults; independentrawstreamcounter verifiedfirst. Sixparsertests/read-onlypreflights/JSON/paths/diffPASS. Original evidence unchanged.
- Updated Run169/curatedJSON/map/probe/STATUS/HANDOFF and reviewed Obsidian snapshot. HEADfd79ce5/indexempty/priorRun163–168dirtyworkpreserved/allunstageduncommitted/nopush. Source/binaries/config/qualification unchanged; no agents/helper/game/GPUrenderer launched, FuelGuardexistinghook attached. No active owned session. No deletion;19,001,892,446governedbytesbefore smalldocs/20GBcap, reserve before morecapture.
- **Exact next action: implement/offline-qualify bounded per-finalizer counters plus sampled native-quad detail, preserving semantic/resource/lifetime changes and terminal footer; add bounded scalar concrete-type/call-target census at global-list dispatch.** Review call-site ABI and original-flow preservation before new hooks. Then prepare one targeted run. Do not repeat unchanged launcher, raise cap as substitute, enablebulkgeometry, resumeAPI, implementeffectsrenderer or claimmilestonePASS.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-25 Run168 targeted effects observer ready for gameplay

- [Run168 full implementation/tests/failed attempts/next action](runs/2026-10-25-codex-targeted-effect-probe.md), [probe](reconnaissance/probes/EFFECT-RESOURCE-JOIN-001.md), [operating/transport/cleanup contract](../tools/effect_probe/README.md), [curated qualification](reconnaissance/evidence/20261025-targeted-effect-probe.json). Current SFC-15 metadata characterization; API remains PARKED. **READY FOR SPONSOR RUNTIME TEST**, not actual SFC join/effects renderer/milestone PASS.
- Isolated tools/effect_probe x86 startup DLL detours six verified native entries:0x004ECD72birth/0x004ECDD6unlink/0x004EFA4Aconcrete draw/0x006AD3E0resource select/0x006AC900finalize/0x006AC830polygon metadata. Existing pinned MicrosoftDetours transaction/thread enrollment/relocation, existing copied-client startup path/hash checks/private mapping/automatic gate. No ReShade/proxy, normal renderer/survey/config/runtime change; no model/image arrays or image file access.
- Epoch4096/nesting8/explicit late or uncertain identities; missed lifecycle disables association rather than stale reuse. Scope+manager+resource validation, sequence/QPC/thread/caller/raw scalar state/native mode/count. No invented frame number or one-to-one D3D11 draw ownership. Resource filename worker snapshots/rechecks current registry/object/entry/surface/fullname; observed identity, not unobserved allocation epoch. LastError/ABI/FPUcontrol/original exception propagation tested; /EHa scopes unwind on SEH.
- Native strict build/44checks PASS, including actual detours/byte restoration/pointerreuse/mismatch/nesting/SEH and deliberately paused writer:8243records/8610EXPECTEDdrops, original calls continue. Six parser tests PASS0.027s;504existingPython PASS7.845s. Exact-current actual startup-DLL fixture artifacts/remix-runtime/runs/effect-20261025-040539-722150normalchild+hostexit0/41records5376B/zero loss/4joinednativepolygons/twopointers3epochs/all6bytesrestored/fileclosed. ONE intentionalSEH is correctly parserPARTIAL; fixture admission expects precisely that negative then recovery. Notgameplay/actualweaponcoverage. Native receipt artifacts/effect-probe/offline-20261025-040537-351639. Source lock artifacts/effect-probe/qualification.json;componentSHA10D1624FF05AA26172B97BA03E5FC0F1D0F408469A53F58E863A9AB273306559. Loaderordinal1failure0xC000007B and sandboxregistrydenial preserved;fixed/scoped fixture rerun, no security-policy change.
- Bounds90sautomatic tactical/285sprepared/300sownedlauncher,16MiBtrace(warn8)/1MiBring/32MiBancillary/20GBaggregate; new effect outputs counted/admission reserves archive coexistence. No callback IO/allocation/waits; lock/full drops explicit. Worker disables/restores hooks, drains callbacks+records, closesfile/signals paddingoffset184. StartupDLL/storage process-owned until normalexit, NOT hot-unloaded. Game never killed. Existing gate independently restores/unloads. Actual game behavior/hash/cleanup still pending sponsor run.
- Effects/survey/normalPerformance readonlypreflights/JSON/paths/sourceparse/diffPASS. New tools/effect_probe,Run168/curatedJSON; updated probe/map/STATUS/HANDOFF, reviewed Obsidian snapshot refreshed with hashguard. HEADfd79ce5/indexempty/priorRun163–167workpreserved/allunstageduncommitted/nopush. No owned fixture/host/channel remains; no game/Remix/Toolkit/helper/agent launched. FuelGuardexistingadvisoryattached, availablecredits authorized;no daemonspawn. ~18.98GBgoverned/20GBbefore finaldocs, no deletion.
- **Exact next action: sponsor runs tools/effect_probe/start_effect_resource_session.ps1 from established elevated PowerShell, usual skirmish/normalcombat/incominghits/destruction if practical; exit at two-beep request after90s.** No extra ship/visual change expected; no manual timestamps/RE/UAC/build. Then adjudicate fresh producer/resource/native polygon association, unchanged-client/cleanup and sponsor behavior; lack of qualifying object is PARTIAL, not grounds to broaden or guess. Do not resume API, broadlogger, new effects support or appearance work.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run167 concrete effects/resource path qualified offline

- [Run167 scope/files/tests](runs/2026-10-24-codex-effect-resource-path.md), [static path](reconnaissance/2026-10-24-effect-resource-path.md), [curated anchors](reconnaissance/evidence/20261024-effect-resource-path.json), [defined probe](reconnaissance/probes/EFFECT-RESOURCE-JOIN-001.md). Current SFC-15 characterization only; API stays PARKED. This completes Run166's bounded static caller/resource investigation, not effects integration or runtime association.
- CONFIRMED concrete global list0x0092F470/vtable0x007AA050/draw0x004EFA4A(appears in both prior gameplay chains). Constructor0x004EF0BD loads assets/models/missile/missile.mod; method includes model+350 and separate four-corner primitive. Resource initialization0x004ECE2A/80 resolves fx0..fx6 with BMP/PCX fallback; draw uses live fx0IDslot0x0092F5FC ->manager+134/0x006AD3E0 ->field+1F24 ->0x006AC900 mode7/0x006ACE58 ->four-corner submit. Instance+44is UV VARIANT, not proven animation frame. Actual acquiredfilename/epoch/weapon/owner/coordinate convention not yet captured. Sharedimage is not object identity.
- List constructor0x004ECD72/unlink0x004ECDD6 qualify candidate lifetime boundaries; base constructor precedes derived vtable, cannot classify type there alone. Attached dispatcher0x0041043B calls slot8; explosion-relatedvtable0x007978FC slot8=0x0041F5F5update/sideeffects versus slot12=0x00413AC3model render. Do NOT hook/label generic slot8as dedicated explosiondraw. Prior lateburst type remains hypothesis; flush contexts may draw older batches.
- Added read-only tools/recon/verify_effect_resource_path.py and tests/test_effect_resource_anchors.py:38actualclientanchorsPASS,4new/8totalreconhelperPASS,504existingPythonPASS7.655s. Survey+normalPerformance readonlypreflightsPASS/Pythonparse/JSON/links/diffPASS. No game/profiler/Remix/Toolkit/nativebuild/runtime/sourcehook/config changes. Existing survey/renderer qualifications retained. No new bulk output/deletion;~18.96GB/20GBdated inventory, check admission before new run.
- EFFECT-RESOURCE-JOIN-001 is DEFINED ONLY: default-off concrete producer epoch/resource/UV/nativebatch observations, bounded registry filename snapshot, nested/delayed flush negative controls,16MiBmetadata/4096epochs/8nest/90s/fiveminute/unchangedclient/20GBcap. No model/image dumps or broadparalleltrace. Must qualify ABI/state/originalflow/restoration before runtime use. No launcher is ready from this definition.
- Changed verifier/test, staticpath/probe/curatedJSON/Run167, familymap/STATUS/HANDOFF; Obsidian tracker refreshed with hashguard. HEADfd79ce5/indexempty/priorRun163–166dirtyworkpreserved/allunstageduncommitted/nopush. FuelGuardexistinghookattached; nohelperagent/ownedprocess/channel/session. No hidden state to resume.
- **Exact next action: implement and offline-qualify the narrowly defined EFFECT-RESOURCE-JOIN-001 producer/resource observation before preparing its gameplay check.** Keep original effects/UI/ship path, no new effects renderer/API resumption/appearance/replacement/milestone claim.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run166 two gameplay surveys reviewed; transient producer join next

- [Run166 scope/files/tests/next action](runs/2026-10-24-codex-render-family-survey-review.md), [updated family map](reconnaissance/rendering-family-map.md), [curated evidence](reconnaissance/evidence/20261024-render-family-survey-review.json). API stays PARKED/SFC-01; current SFC-15 is characterization, not new effects implementation. Sponsor ran twice and reports destroying enemy in second before end; exact event timestamp/visible-regression assessment not supplied. Do not invent either or require manual timestamps.
- Actual runs artifacts/remix-runtime/runs/20261025-031353-637016-in-game and20261025-031610-737979-in-game. Both normal game exit/gate unload/controller+observerexit0/client+launcherunchanged/proxy+copiedcriticalrestored/finalreportcomplete. Each256MiB/2,097,151records; cap at85.3618/85.2027s, aggregate drops195/323. **PARTIAL coverage**, not full90s/no-loss/all-effectsPASS. Final seconds absent; cannot prove exact destruction inside capture. All original captures/results preserved; no deletion.
- New offline tools/recon/analyze_render_families.py and tests/test_render_family_review.py reassemble raw origins and correlate effective static/dynamic state, resource/view epochs and per-second activity. Derived render-families.review.json beside each capture ~503KB. Raw origins9868/9839,20/21SFCchains, no incomplete origin; second completed-interval stats9838is not final raw count. Coarse state signatures15/12, versus fine243/267; neither is semantic family count. Pipeline retirement clears matching bindings, no recycled-handle revival.
- CONFIRMED triangle modulation/opaque/additive, point and line variants require different blend/depth/order. Second late additive nonwriting/depthtested lines817at73.79–85.19s vs61at72.92–73.91s first; distinct child-list dispatch0x0041043B in second. Combat/destruction relationship STRONG HYPOTHESIS only. Most stacks at0x006A88E7/A2 or0x0069E6F2/E61B/EC3E/ECB2are texture/state FLUSH contexts, not original producer/owner. Incoming resource can differ from queued batch. SurfaceLock/Flip contexts do not establish HUD.0x0083BDE4string is tETrait_DoomsdayMouth, not explosion: generic dispatcher cannot be named after special-case string. No sprite/beam/shield/damage/UI owner/resource join yet. Resource residency != object lifetime.
- Existing4newhelper/8survey/504PythonPASS; both survey and normalPerformance read-only preflightsPASS, no gameplay/renderer started by review. No survey/native/runtime/normal-rendering/config changes, no new hooks/builds. Pythonparse/JSON/paths/diffcheckPASS. Existing Pillowdeprecationwarnings only. Source backing uses pinned ReShade/installed WindowsSDK/actual bounded client disassembly; no unverified upstream feature introduced.
- HEADfd79ce5/indexempty/priorRun163–165workpreserved/allunstageduncommitted/nopush. Changed this review: analyzer/test, Run166/curatedJSON, familymap/STATUS/HANDOFF; Obsidian snapshot refreshed with concurrent-edit guard. FuelGuardexistingdaemonattached; no helper/agent. No active owned runtime/session/channel; no hidden state needed. Governed evidence18.958GBbefore finaldocs/20GBcap; retain cap and check admission before another broad capture.
- **Exact next action: offline inspect producer/vtable callers feeding0x0041043B and0x004ED080; join one transient producer to resource selection before queued drawing is flushed.** Only if missing, define a bounded default-off producer/resource/lifetime observation, not another unchanged broad run. Ordered state envelope/transient-batch support recommended, NOT implemented. Preserve UI/effects and ship path; no API resumption/appearance/replacement/TRL claim.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run165 API parked; metadata-only rendering-family survey prepared

- Sponsor parks API experiment; **do not resume camera/API/startup work automatically**. Tracker SFC-01 holds restart point. Current SFC-15 broader effects/background/UI characterization. [Run165](runs/2026-10-24-codex-render-family-survey-preparation.md), [family map](reconnaissance/rendering-family-map.md), [probe](reconnaissance/probes/RENDER-FAMILY-SURVEY-001.md), [curated evidence](reconnaissance/evidence/20261024-render-family-survey-preparation.json), [observer/run instructions](../tools/render_survey/README.md). Initial map uses existing actual broad metadata/static anchors; effect-to-owner/draw classifications remain UNKNOWN/HYPOTHESES until new gameplay. No new rendering-interface support or requirements implemented.
- Isolated tools/render_survey observer/bin/drivers/provenance/qualification. Enumerated full-rate resource/view/target/draw/state/texture/sampler/buffer identities and static state descriptors; bounded sampled call stacks/module ranges; no geometry/image/shader/constant payloads, no known-ship draw filter, no native diagnostic geometry hook or mesh exporter, no Remix/Toolkit. Same verified copy/private channel/automatic gate/proxy rollback;accepted client/assets/normal D3D9source/settings/binaries/qualifications unchanged.
- Bounds90stactical/256MiBtrace(warn128)/16MiBring/4MiBmodule/32MiBancillary/20GBaggregate;existing285sprepared/300sgame limit. Gate-only observer wait120s. No callback allocation/fileaccess/waits/readback/symbols;false interception. Origin every64th admitted draw,max8walks/Present/32addresses. Actual module/call site is not semantic owner. Tables/deferred/indirect/OS cursor and filename joins remain gaps. Raw cap/drop/analysis overflow yieldsPARTIAL; summary truncation explicit/raw retained.
- Actual current-proxy short012827-50994110s15,829records/2,026,240bytes/19origin;endurance012115-83117990s139,531records/17,860,096bytes/167origin. Both zero capture drops/empty origins/analysisoverflow,9syntheticfamilies,state+resize+recreation+normalhost/fixtureexit0. Not SFC gameplay or actual weapon classification. StrictnativePASS/ring14checks/existing504Python7.935s/new8parser0.024sPASS;survey+normalPerformance read-only preflightsPASS. ObserverSHA71538710B8CEA0586A5DBB42CA43F076ED487CE8D7875A23798211846C7522B4. Exact-source artifact qualification binds current short plus same-native90s evidence. Earlier empty-stacks/25sfixture/60slauncher failures retained;corrected isolated fixture-only scaffolding,not game limits. Legacy stale broad-preflight replaced only for this new observer with its own qualification.
- FuelGuardexistinghookattached/nohelperagent/SFC/Remix/Toolkit. PriorRun163/164workpreserved/HEADfd79ce5/indexempty/allunstageduncommitted/nopush. No owned test processes/channels; no archive/delete this turn. GovernedoutputincludingisolatedAPI/surveybuilds~18.395GB<20GB. Tracker master and Obsidian snapshot updated; no hidden session state required.
- **Exact next action: sponsor runs tools/render_survey/start_render_family_survey.ps1 from established elevated parent; quiet view, camera movement, normal combat/shield impacts/explosion if practical, exit at final cue. Then classify actual state/resource/origin changes before any interface extension.** No manual timestamps/RE/new renderer/appearance tuning or blanket all-effects claim. See Run165 for full file list,scope,gaps,failed tests and rollback.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run164 isolated API scene proof; startup/camera parity partial

- Sponsor authorized **Api path**. [Run164 implementation/results](runs/2026-10-24-codex-api-scene-proof.md), [probe](reconnaissance/probes/REMIX-API-SCENE-001.md), [curated evidence](reconnaissance/evidence/20261024-api-scene-proof.json), [experimental operating instructions](../tools/remix_api_proof/README.md). New isolated tools/remix_api_proof host/renderer/material sidecar/build lock/mock+Python tests/fixture. Normal capture/D3D9/return implementation, settings, runtime1.5.2/API0.6.4, gameplay launcher and normal qualification unchanged. API hostSHA BF8E0118D50DFCA948739C181485E8680C836E933E855CFADE5B0C63CFC52A82; normal5e59d67ece5c34101c98c7326062c6099dfb4bbe32f6877647347b10ef2b1314. This is SDK mesh/material submission, NOT ordinary-D3D9 indexed-draw qualification.
- Actual four clean API GPU controls: four owners/fourACK/threecontents/threeSDKmeshes/110materials/ordinarydraws0/noassetpartials/same432imageSHAs/settings. No watched USD publication. First-output emission response demonstrated by emission-off negative; first nacelle blue422/429vs234, settled441/440vs322. First-image convergence noise still present; NOT all-material/pixel parity. Full initial cohort4.217/4.244s vs historical accepted24reference5.170s; NOT sub2s. Late third content also admitted;564of600delivery vs full594/592; omissions remain.
- Two initial SDK-Present attempts failed teardown (timeout/0xC000041D), retained as PARTIAL. Current SDK scene + registered-device PresentEx + mesh-before-material retirement/unpublished retirement frame/drain gives allfourexit0/owned0/retirementfailures0. No vendor patch/refcount guess. Existing common-device-object vendor warning also exists normalRun163; no leak-free claim. Source finding in wrapper is NOT proven packagedDLL failure cause.
- Open: API viewport placement/scale differs accepted interception. Algebraic transpose/viewport testsPASS, real projection parity unresolved. Do not silently rescale/delete fold or claim apples-to-apples cross-route image comparison. Keep API backend offline-only/unselected. Native mock354747checksPASS(noGPUclaim), new5PythonPASS0.018s/existing504PASS8.040s; normalPerformance readonlypreflightPASS. Initial temp-permission testfailure resolved by process-local workspaceTEMP, no policychange. NoSFC/Toolkit/helper/agent. FuelGuardattached. Existing20GBgovernedcap preserved/~18.300GBplus small APIbuild/report, no deletion; wholeartifactsincludesdepsoutsideoutputscope. No owned runtime/channel/session survives.
- Closeout independent source/binary/configlock/Pythonparse/UTF8docpaths/evidenceJSON/whitespace/diffcheckPASS; governedoutputincludingAPIbuild/reports18,305,414,545bytes<20GB. HEADfd79ce5/indexempty/Run163dirtydocspreserved/Run164allunstageduncommitted/nopush. Exact files/validation/discoveries/rollback in Run164+README. No stage/commit authorization. **Exact next action: qualify API camera/viewport placement against the existing captured projection oracle offline, before preparing any opt-in gameplay backend.** Do not repeat semantic discovery, upgrade runtime, change normal24startup, certify normal receipts from API controls or claim startup/replacement/milestone resolved.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run163 initial-material readiness investigated; boundary decision required

- [Run163 evidence/adjudication](runs/2026-10-24-codex-initial-material-readiness.md), [probe](reconnaissance/probes/REMIX-INITIAL-READINESS-001.md), [curated results](reconnaissance/evidence/20261024-initial-material-readiness.json). Six isolated first-image controls completed; NO production source/binary/settings/runtime change. Started clean fd79ce5. Normal host SHA5e59d67ece5c34101c98c7326062c6099dfb4bbe32f6877647347b10ef2b1314 and qualification unchanged;24startup retained. This is PARTIAL, not resolved/sub2s/materialready or milestone PASS.
- CONFIRMED fast first image is effectively replacements-disabled: single1vsnegative0.217RGB/255, only16pixels delta>3; settled22.394RGB difference. Ordinary diffuse textures still present, enhanced material response missing early. Accepted24GPU5.170s/595of600; single2.578s/446of600; vendor texturewait6.355s/595; shaderfinalizewait5.182s/593; complete-before-device+syncasset5.857s/595. No fast correct-first output qualified; no option promoted. All6cases same432imageSHAmultisets/settings/4ACK/3contents/noassetpartials/ONEpublication/ownedexit0. Not late-shuttle or altered images.
- Exact pinned source: initial device ingests empty mod, later publication uses1000ms USDwatchdog/frame-end reload. GPU fence is NOT consumption readiness for a later watcher operation. Private areAllReplacementsLoaded flag is not public API; no guessed internal call or fixedwait added. Filewatch contribution STRONG HYPOTHESIS, not every millisecond or a new proved vendorbug. Public CreateMaterial handles do not automatically bind ordinaryD3D9 draws; CreateMesh/DrawInstance would change current proof boundary. Do not silently pivot geometry or upgrade1.6.1.
-504PythonPASS7.568s, normalPerformance readonlypreflightPASS, source paths/diffchecked. FuelGuardexistinghook; no helper/agent/game/Toolkit. No owned runtime remains. Evidence17.159GBbefore smalldocs/20GBcap retained, no deletions. Only probe/curatedJSON/run/HANDOFF pending unstaged/uncommitted; no push. Exact next action: obtain sponsor direction to pursue upstream-supported D3D9 dynamic-material readiness/binding, or authorize isolated backend material-delivery work that may require SDK mesh submission.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run162 live lifetime cutoff corrected and offline-qualified

- Repository checkpoint: sponsor authorized commit of the reviewed accumulated source/tests/docs/curated evidence after Run162. Prior run statements that changes were uncommitted describe those historical execution states. No runtime binaries, game assets, screenshots or bulk captures are included; no push authorized. Technical next action and runtime qualification below remain unchanged.
- [Run162 implementation/validation](runs/2026-10-24-codex-live-lifetime-cutoff.md). IF09 fixed: no6,001-iteration ceiling in live host; source-stop plus original elapsed watchdogs govern lifetime. Offline replay counts unchanged. New allocation-free run_lifetime.h policy used by real loop/input check; no new sleep, throttle or buffer. Native x86/x64 multiscene93checks each PASS, including simulated60/120/240/1000attempts/s110s and all-omitted output, deadline edges, source-stop and offline limits. Qualification now requires93-check receipts.
- Strict native host build and light11/deferred/poll/actual combined-postGPU65checks PASS;504PythonPASS9.061s. Standard1.5.2 fixture221455-060160: fourowners/threecontents/all4ACK/noassetpartials/785transfers/592of600/HUD+state+border/resize+recreation/ownedexit0. Refreshed exact-source multiship receipt; BOTH Performance/Test read-only preflightsPASS/noSFC. Initial sandbox221442failed WinError5 retained as setup failure; scoped outside-sandbox repeat succeeded, no UAC/security-policy change. Native host SHA5e59d67ece5c34101c98c7326062c6099dfb4bbe32f6877647347b10ef2b1314; old isolated1.6.1 requires rebuild.
- 24-Present startup, relay ACK/fences, legacy anchor/projection gate, union coverage, settings and vendor pins unchanged. This fixes lifetime exhaustion, NOT startup delay or independent hiccups; no replacement/seamless/milestone claim. Device recovery tests remain resource/compositor tests, not automatic host recovery.
- Fuel Guard existinghook attached; no helper/agent/game. HEADfe2eaf7/indexempty/allpriorworkpreserved/unstaged/uncommitted/nopush. No active owned runtime/channel; no deletions/capchange. Exact next action: qualify existing NVIDIA initial-material lifecycle against first and settled output before removing transitional24 startup.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run161 second interface audit; implementation unchanged

- [Run161](runs/2026-10-24-codex-interface-second-audit.md), [full second audit](reconnaissance/2026-10-24-live-interface-second-audit.md). Review only. Run160 IF01/IF06 corrections hold; normal native host/runtime/settings and exact-source qualification unchanged. Prior serial relay, single-owner gate/oracle, material-readiness and pinned-interop limitations remain open. No clean-interface, seamless delivery or replacement claim.
- New CONFIRMED IF09: live host outer loop ends after 6,001 iterations (bootstrap included; skipped attempts also count), independently of 110s input watchdog. Can truncate faster sessions; NOT proven cause of brief observed hiccups. IF10 standard settled-window qualification does not certify correct first material pixels; IF11 native resource reset/rebuild tests do not implement host recovery; IF12 background CPU preparation still admits GPU resources on render worker. No new vendor defect inferred.
- 504 Python tests PASS7.825s; Performance read-only preflight PASS; no game/renderer/GPU/profiler started or native binaries rebuilt. Fuel Guard attached existing hook. Only audit/run/HANDOFF documentation changed this turn; HEADfe2eaf7/index empty/prior dirty work preserved/unstaged/uncommitted/no push. No new live tool/session state; existing 20GB cap and Run160 evidence/rollback remain intact.
- Do not remove ACK/fences or 24-Present startup blindly, promote isolated 1.6.1, reinterpret union coverage as per-owner identity, or attribute independent non-arrival hiccups to late assets. Exact next action: correct the live iteration lifetime ceiling with a deterministic fast-input/omission regression while retaining elapsed watchdogs and source-stop semantics.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run160 first interface corrections validated; startup replacement not promoted

- [Run160 implementation/controls/rollback/next action](runs/2026-10-24-codex-interface-cleanup-first-pass.md). IF01fixed: DEFAULT VB/IB/textures + SYSTEMMEM/UpdateTexture on D3D9/Ex. Actual system32/64native tests255760checkseach/classic-Ex exactpixels/reset+recreationexact/noRemix. IF06fixedunusedACKformattinginPerformance/vendorpickingretentionoffadditive/unioncoverageclarified. Owncoverage/protocolACK/GPUfences/identitychecks retained. Native build+postGPU65testsPASS; all504PythonPASS6.194s. User settings/client/capture/nativehooks/runtime1.5.2 unchanged; no SFC/game/profiler/helper/agent launched.
- IMPORTANT IF04decision: live one-Present startup EXPERIMENT delivered earlier GPU output2.66s vs5.38s but first-image shading/emission differed and independent early600framewindowonly433deliveries. All4assetsinitial/ONEpublication—NOT a late-shuttle/reload event. Do not callmaterialsready or2sPASS. Standardsettledwindow600/600hidesearlypause. Tested pinnedNVIDIA asyncAssetLoading=0 childonly (215932), firstGPU2.615s/firstmatchinggamemuchlater/595of600, still notfirstimageparity/readinessproof; NOTpromoted. Normal source RESTORED24startup explicitly labeledtransitionalcompatibility, NOTNVIDIArequiredreadiness; ongoingliveupdates1Present. No new magicdelay/readinessAPI. ExperimentalB701binarypreservedignored/notselected.
- Final stable nativehost SHA5C06EEFB59DD36124AB18C1F4DFF00B126F3FEE7D438DEAC6277DEE6E0A65820; final standard220322-8417454ACK/3contents/noassetpartials/HUD/state/resize/recreation/ownedexit0,595/600,firstGPU5.182s. Same432images/settings;vsoriginal203405meanRGB1.198post/0.749settled,notexactparity. Exactsourcequalificationrefreshedfrom220322;Performance/TestreadonlypreflightsPASS. Candidate1.6.1mustrebuildafterchanges;notcurrentqualifiedsource.
- IF02serialrelay,IF03single-ownergate/oracle,IF05materialreadiness andIF07pinnedinterop remainOPEN; independentsteadyhiccupsNOTclaimedfixed. Next smallest action: qualifyvendor-supportedinitialmateriallifecycleagainstFIRSTandsettledoutputbeforeretiring24;thenboundedhost-ownedoutputpooltoqualifyrelayremoval. No extra broad diagnostics or new sponsor run needed now. Do not loosenfences/sourcechecks/replacementorappearance.
- Original andcleaned24/onepresent binaries preserved artifacts/interface-cleanup-baseline; these are rollbackevidence,notauthoritytobypasslocks. Thirteencompleted432fileimagesetsZIPdecompressionSHAverifiedbeforeexactlooseremoval/net1,983,384,039bytessaved;restoreperrun generated-images-archive.json. All captures/geometry/BMPs/logs/profilerpartialsretained/20GBcapunchanged. fe2eaf7/indexempty/allpriorworkpreserved/newchangesunstaged/uncommitted/nopush.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run159 interface audit precedes further diagnostics

- Sponsor directs documentation-first interface audit before new hiccup instrumentation. [Run159](runs/2026-10-24-codex-live-interface-audit.md), [complete source/doc audit and cleanup order](reconnaissance/2026-10-24-live-interface-audit.md). Verdict functional but NOT clean portable-interface signoff. Normal1.5.2/API0.6.4 pins unchanged; candidate1.6.1 remains isolated. No implementation or runtime changes, no game/GPU/profiler launch.
- IF01: Device9Ex host reuses classic-D3D9 MANAGED VB/IB/textures, contrary to Microsoft's Ex contract; pinned Remix success is not universal Ex compliance. IF02: project x86 relay copies/fences/ACKs every output serially, not vendor-mandated; cannot remove ACK without replacing ownership. IF03: old single-owner/bootstrap projection gate precedes multi-owner scene, then per-instance oracle repeated. IF04:24Presents is proof policy not documented readiness. IF05:USD publication/geometryACK not materialready. IF06:Performance still formatsOUTPUT_ACK eachframe and requestsunusedvendorpickingretention; unioncoverageNOTperownerpicking. IF07:pinnedBGRA/R32interopnotgenericnativeExguarantee. Do not claim any singlefindingprovenhiccupcause.
- Preserve actual NVIDIA outputcopy, standard indexedD3D9submission, captureidentity/content/camerabounds, producer/consumerfences, N-1wholeframepairing, nonblockinggamecallbacks, cleanup/pins/clienthashes. No architecturepivot/newloader/SDKgeometry. Cleanup execution not done: first supported Ex resource/upload policy plus unused test-work isolation, offline native+Remixpixel/ownership qualification; then investigate direct bounded host-owned outputpool instead of mandatoryrelay. Do NOT start additional Run158 instrumentation first. No sponsor gameplay needed yet.
- Existing504PythonPASS6.798s/normalPerformance readonlypreflightPASS; notnativeExcomplianceproof. fe2eaf7/indexempty/priorworkpreserved/allunstaged/uncommitted/nopush/helper/agent. Audit/runrecord/HANDOFFonly; no evidence deleted or active runtime state.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run158 steady-state hiccup hypotheses reviewed

- [Run158 diagnosis/evidence/next action](runs/2026-10-24-codex-steady-hiccup-hypotheses.md), [joined independent-window evidence](reconnaissance/evidence/20261024-hiccup-cause-review.json). First run independent gaps have observer completions up to9/13frames (~157/215ms) behind while game callbacks continue. Second independent gaps reach2frames. Strict N-1 exactframe readiness explains omission mechanism, not upstream cause. No reset/old-epoch/expired/age/closed input rejects. Camera hashes change in successful AND missedframes; not proof camera-caused.
- Native unqualified36/4 are plausible source skips but not timestamped/reasonclassified; do not labelprojectioncause or disablechecks. Alternative transient render/transfer/ACK/worker scheduling delay plausible; perstage Performance timing absent. No evidence allhiccups causedbyshuttle, objectretirement orscenecomplexity. Recommended next smallest implementation: bounded memory tail-events/aggregates for explicit native rejection reasons and external render/transfer/publication deadlines; flushonexit, offlinevalidatefirst. NOT implemented/no sponsor rerun needed yet. This was diagnosis-only; pin/settings/client/implementationunchanged/indexempty/nocommitpush.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run157 two live regressions reviewed; sponsor feedback pending

- CORRECTION after sponsor clarification: separate non-shuttle hiccups ARE present. Full-timeline recheck: two-ship misses clustered69.317–69.785s(17) and88.332–88.817s(24), respectively29.65/48.67s after shuttle publication; six-ship independent misses21.957s(2),30.674–30.941s(3),37.441–37.491s(4), far before shuttle91.55s. Cluster spans are not continuous freeze durations. No retained buffer callback interval>30ms. See Run157 clarification and reconnaissance/evidence/20261024-live-hiccup-recheck.json. Steady-state delivery misses are a distinct unresolved issue; material-arrival stalls do not explain all sponsor observations. No fix implemented or new run needed for this finding.

- [Run157 independent review](runs/2026-10-24-codex-two-live-regression-review.md), [curated timing/coverage/gap evidence](reconnaissance/evidence/20261024-two-live-regressions.json). First live211419: KFF/FCA/FMS all3ACK/draw; six-ship211721: KFF/FDD/FFF/FCA/KDD/RDE/FMS all7ACK/draw/noassetpartials. Shuttle admitted134/158ms from own discovery; late second shuttle182draws. Draw submissions do not prove individual-object pixel visibility. Sponsor visual feedback deliberately not incorporated yet.
- Initial preparation1.357/2.080s; actual first matching game output4.237/5.694s from first captured discovery. Still notsub2s. Bootstrap2.503/2.997s, dominant Present~1.75/2.36s; finalfirstcohortcopy16.8/19.4ms. Second KDD/RDE onlyfirstcaptured~11.55s; do not blame that wholeintervalonconversion.
- Buffered paired5278/5402(97.705%)/5233/5402(96.872%) afterfirstpair. Largest gaps65frames~1.07s and77frames~1.27s; secondlate-shuttle65framegap~1.07s. Gaps followlateUSDlibrarypublication: stronghypothesis materialconsumption/firstuse stalls, vendorinternalcauseunproven. OriginalSFCdrawingnot suppressed; counters cannot establish originalgameflicker. No mixedframe/depth/resourcefailure. Source-lead recorderPARTIAL(twoinvalidobservationsboth,twosnapshotmissesfirst,33892diagnosticrecorddropssecond); separatebufferjournalzero drops—do notconfusediagnosticdropswithrenderloss.
- Both normalgameexit/gateunload/controller+rendererexit0/jobowned0/originalhashesunchanged/copiedcriticalrestored/launchersettingsrestored. Evidence~102.5/223.6MB; conservativeartifactinventory19,461,200,284<20GB. No deletion thisreview; compactcompletedgeneratedsetsbeforeanotherlargeconcurrentreservation. fe2eaf7/indexempty/allpriorworkpreserved/unstaged/uncommitted/nopush/helper/agent; noimplementationchange. Normal1.5.2pinunchanged.
- Exact next action: receive sponsor's offered independent visual feedback, compare with startup/latearrivalgaps, then target existing materialpublication/consumption path. No additional sponsor run needed yet; do not claim seamlessdelivery, visualparity or milestonePASS.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run156 trace reviewed; packet verification faster; gameplay regression ready

- [Run156 implementation, evidence, limitations and next action](runs/2026-10-24-codex-annotated-trace-native-checksum.md). Sponsor annotated trace 201958-4495912 now has useful NVTX/Vulkan correlation, but did NOT reproduce the ~1.2s unprofiled pause: longest bootstrap boundary ~45.9ms; shader work moved before device readiness. No proven shader/GPU bottleneck attribution. Profiler-only 60s shutdown still PARTIAL; outer owned0, native final audit absent. Normal nonprofiled fixtures clean. Do not repeat broadly or weaken normal cleanup.
- Performance preparation now uses exact existing packet FNV32 in native worker helper, releasing Python GIL; all validation retained, Test mode Python reference unchanged. Five new tests/all504PASS; strict native buildPASS; same decoded geometry and 432generated image hashes/settings. Candidate preparation 2.2024/2.0194s vs reference2.4865s; firstcohort4.4350/4.0980s vs4.6536s. NOT sub2s; firstusepause persists. Normal1.5.2 native2.0543s preparation/5.3916s output vsPython2.3353/5.6569. Normal matched settled pixels differ2.1412RGB/255: visual parity unresolved, do not hide it. Curated reports reconnaissance/evidence/20261024-native-checksum-controls.json and 20261024-native-checksum-normal-controls.json.
- Four-owner/three-content controls allACK/draw/noassetpartials/HUD/state/resize/recreation/normalexit/owned0; normal qualification refreshed and both Performance/Test read-only preflightsPASS. Normal1.5.2 remains pinned; candidate1.6.1 isolated. Original SFC drawing/assets and all tuning settings unchanged. No SFC launched this run. No replacement/TRL claim.
- Four generated image sets verified ZIPcompacted/net610,272,012bytes saved; restore perrun generated-images-archive.json. Qualified normal203405-713587 raw; captures/geometry/BMPs/logs/traces preserved. No active owned renderer/game/profiler; no session state needed. fe2eaf7/indexempty/earlierdirtyworkpreserved/allunstaged/uncommitted/nopush/helper/agent.
- Exact next action: sponsor runs existing tools/d3d9_proof/start_d3d9_multiship_session.ps1 -StartupProfile from established AdministratorPowerShell; usual skirmish, check texture/lighting, camera transitions and startup, exit at request. Then review real timing and any visual difference before targeting remaining first-use boundary. This is regression, not runtimeupgrade or two-second completion.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run155 bootstrap tested; NVIDIA-marker correlation trace ready

- [Run155 analysis/controls/action](runs/2026-10-24-codex-bootstrap-controls-nvtx-preparation.md), [curated evidence+NVTXprovenance](reconnaissance/evidence/20261024-bootstrap-controls.json). Existing trace readiness3.6559s/firstVulkanPresent3.8427s; next3sVulkanAPInone>39.125ms. NativePresentEx boundary notsameasVulkanPresent; profiledordering differs/unprofiled1.2sstallnotdirectlycorrelated. Do notblamewholepauseonshadercompilation/GPU. Exactmissingmeasurement is application phase markers, now using official installed NVIDIA NVTXheaders perguide, no customtracer/vendorpatch.
- Isolated constant-only bootstrap24→4 cases200451/2006524.077s/4.246s vs24control2005374.440s, all4owners/3contents/ACK/noassetpartials/HUD/state/resize/recreation/exit/jobowned0;594/595/595of600. Mainfirstuse1.20–1.42sstallpersists; same432generatedimage/nativehashes+settings, settledpixels~2RGB/255vscontrol (notexactparity). Minor0.19–0.36simprovement notsub2s/readinessproof/productionfix. Normalnative/candidatehost/source/settings/pinsunchanged.
- Isolated artifacts/candidate-nvtx host keeps ORIGINAL24behavior/maincppidentical; separate startup_profile.h emits nvtxMarkA(label:index) at existing enabledstartupmarks,max128,externalhostonly. OfficialNsight2026.5.1bundledSDK/headerSHAmanifest. /W4/WXbuildPASS/fullsmoke2008474owners/3contents/594of600/HUD/state/device/normalexit/owned0;4.303snotperformanceclaim. No actual NVTXtraceyet; smokeisnotcaptureverification.
- Exact next action: sponsor AdministratorPowerShell runs artifacts/start_candidate_nsight_trace.ps1 -Annotated (fullcommandRun155). Existing narrow15s Vulkan+NVTX trace, noCPU/systemwide/SFC;outer180s/1GiB/2MiB+20GBreserve. Corrected primarywait/showoutput/profiled-only60steardown wait remains tobeverified. Then verifyNVTXrows/phasecorrelation/nativeexit andattribute1.2sbootstrapPresentExboundary. This repeatjustifiedspecificgap, not anotherdiscoveryrun.
-11candidate testsPASS0.200s/normalPerformance readonlypreflightPASS; full499historicalRun151. NoownedGPUprocesses. ThreecompletedgeneratedsetsZIPverified/net457,704,009bytessaved; latestNVTXsmokeraw/allcapturesgeometrylogsBMPsreportsretained. Governedevidence15,300,441,053beforefinaldocoverhead<20GB. fe2eaf7/indexempty/oldworkpreserved/currentversionableeditsRun155+curatedJSON+HANDOFFonly/allunstaged/uncommitted/nopush/helper/agent. FuelGuardexistinghookattached/nodaemon; noactivechannel/trace/globaloverride.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run154 first NVIDIA trace readable; profiled teardown partial, no immediate repeat required

- [Run154 review](runs/2026-10-24-codex-first-nsight-trace-review.md), [curated report](reconnaissance/evidence/20261024-nsight-first-trace.json). Sponsor launched elevated preparedtrace. Actual7,273,057byte nsightreport at artifacts/d3d9-proof/nsight-candidate-20261024-195309-6113982, exportedSQLite18,927,616bytes/367367events.357128API/4628GPU/113pipelineevents, APIonlyourPID24076.111compute pipelinecalls1.747–3.797s/aggregate10.997THREADseconds/MAX482.5ms;2raypipelinecalls543msaggregate. DO NOTcall11sserial loading. renderer-readyQPC maps3.6559s; manyshadercallsbeforeready, notprooflaterbootstrapstallentirelycompilation. NoCPUcontexts/sampling; GPUbatchduplicates/overlapmustnotbesummed.
- Fixture195312-767178 childexit0,595/600/HUD+border/state/resize/recreationpass. OverallPARTIAL: supervisor10swait for profiledguard timesout (“Live fixture: Owned live GPU workflow failed to retire normally”),innerjobresult/nativefinalauditabsent; outerjobexit1/stopreason0/owned0. IndependentownedGPUinventoryempty. TraceusefulbutNOTcleannativeunloadPASS. Exporter/wrapperfinalizationleadingexplanation, notprovennativeretirement. Native deferredstdoutmissingin15sreport, no directbootstrapQPCcorrelationforthisrun. NoSFC/client/normalruntimechange.
- Ignored profilingwrapperONLY preparedcorrection: waitprimary/showoutputtrue and exactprofiledguard10swait→60s,outer180s/1GiB/2MiBunchanged. Parseronly/notrerunverified. Allrawtrace/SQLite/images/logspreserved, nothingdeleted. CurrentversionablechangesRun154/curatedJSON/HANDOFFonly; priorworkpreserved/fe2eaf7/indexempty/allunstaged/uncommitted/nopush/helper/agent. FuelGuardexistinghookattached/nodaemon. No activeownedprocess/trace.
- Exact next action: read-onlyfirst-use timeline analysis using actualAPI/GPU+stderr; only if absentapplicationtimingblocksattribution justifycorrectedboundedcorrelationrepeat. No immediate sponsoraction. Do notaskrerunmerelytocaptureagain, claimoverallPASS/capturefailure, promotespeedfix/runtime, orsumoverlappingthread/GPUdurations.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run153 bounded elevated trace launcher ready; awaiting sponsor execution

- [Run153 launcher definition/action](runs/2026-10-24-codex-candidate-nsight-trace-prepared.md). User available to assist. Prepared ignored artifacts/start_candidate_nsight_trace.ps1 + profile_candidate_nsight.py; parserPASS/nonadminrefusalPASS; NOT executed elevated/no trace yet. Sponsor runs documented one-line in AdministratorPowerShell, no SFC/gameplay. InstalledNsight2026.5.1 traces ONLY exact owned candidate renderer tree, Vulkan15s/CPU+ctxswoff/detoursnotglobal/batchGPU; outerownedjob180s/1GiBtrace/2MiBconsole,2GiBreservedwithin20GB; standardnativefixture32MiB/timeboundsretained. Unique artifacts/d3d9-proof/nsight-candidate-* output, inputs/supervisor/job receipts; no overwrite/securitybypass/driverchange. Normal1.5.2/implementation/client/settings/sourcequalificationsunchanged; no stage/commit/push/helper/agent. FuelGuardattachedexistinghook/nodaemon.
- Exact next action: after sponsor reports completion, inspect newest trace folder plus referenced standard candidate fixture, verify actual trace/cleanup/bounds, correlate~1.2sbootstrapPresentstall with NVIDIA timeline. Do not claim launchprepared means captured, GPU-bound diagnosis, speedfix or runtimepromotion. Run152 findings/blocker preserved below.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run152 startup split; rejected minor fixes; native trace requires Windows elevation

- [Run152 measured investigation and blocker](runs/2026-10-24-codex-startup-boundary-investigation.md), [curated phase/worker/cache/negative evidence](reconnaissance/evidence/20261024-startup-boundary-controls.json). NVIDIA pinned initializer/options/texturemanager/statecache documentation/source consulted. No versionable implementation/native/tuning/runtime change; normal1.5.2 remains pinned. Candidate correct-material policy from Run151 unchanged. No SFC/ToolkitGUI/helper/agent/stage/commit/push.
- Existing QPCs localize candidateinitial to~2.41–2.50s discovery→prepared,~0.03–0.09s prepared→activation,~1.46–1.62s bootstrap with a~1.17–1.25s Present call stall, then~0.16–0.18s bootstrapreceiverack and milliseconds cohort draw/copy. Native device init overlaps preparation, do not doublecount. Present stall is NOT proof GPU execution; exact shader/upload/loader attribution unknown.24bootstrap iterations include~0.24s sleeps, are NOT material-ready contract; not removed blindly.
- Narrow thread-local external-worker timers194000/194107 clean4owner/3content/ACK/noassetpartials/HUD/state/resize/recreation/exit/jobowned0,595/600+599/600. FCAprepare~1.83s includesmaterial1.44s; external subprocess waits~0.72s inclusive/scheduling-sensitive. Isolated actualhelpers~14–57ms; /O2texturehasher saves only4–8ms forlargerassets, allhashoutputsidentical. NOT a justified seconds-levelfix; normalhelper/build/safeguardsunchanged. CPUcontention/scheduling onlyhypothesis.
- Vendor statecachepath seed194327/reuse194407 clean593/600+599/600, firstcohort4.319/4.425s; cache stays12byteheader/no usefulentries. No cachepolicy promoted. All4successfulcases same432generatedimage/nativehashes+confighashes; settledpixels residual0.06–1.00RGB/255, not exactparity. Failed concurrentcProfile193842 error “Another profiling tool is already active” makes2assets partial; fixture/hostexit1, ownedjob0/owned0; INVALID excluded, not SFCfailure. Rawpartialkept.
- ACTUAL BLOCKER: installed Nsight2026.5.1CLI Windows tokenadminfalse. One-second owned no-opchild probe --trace=vulkan --sample=none --cpuctxsw=none --duration=1 --kill=false --injection-use-detours=true exits1: “Failed to register Vulkan extension JSON file(s). This operation requires registry writing permissions.” No trace captured/registrypolicyUACchange/systemwidecapture. Installedversion rejects online --kill=none; usebooleanfalse. Sandboxapproval is NOT Windows elevation.
-11candidate testsPASS0.197s/normalPerformance read-onlypreflightPASS;499fullpasses historicalRun151. Independent finalownedGPU/nsysprocessinventoryempty. Threecompletedgeneratedsets verifiedZIPcompacted/net457,704,009bytes before receipts; latestdetailed194107 raw+allcapturegeometrylogsBMPs retained. Governedevidence14,780,377,397bytes beforedocoverhead<20GB/time/logcapsunchanged. fe2eaf7/indexempty/priorworkpreserved/currentversionablechangesRun152+curatedJSON+HANDOFFonly/allunstaged/uncommitted. FuelGuardattachedexistinghook/nodaemon; no activechannel/globaloverride requiredafterrestart.
- Exact next action: legitimate elevated Windows parent for ONE bounded ownedprocess-tree-only Nsight Vulkan trace of existing candidate standalone fixture; correlate~1.2sbootstrapPresentstall before alteringreadiness/bootstrap/nativework. NoSFC/CPU/systemwidecapture/securitybypass/normalruntimepromotion. User input needed only for real Windows elevation.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run151 standard candidate initializer option qualified offline; normal1.5.2 unchanged

- [Run151 implementation/results](runs/2026-10-24-codex-standard-candidate-initialization.md), [curated evidence](reconnaissance/evidence/20261024-standard-candidate-initialization.json). Added default-inherit `--candidate-asset-loading synchronous` to standalone fixture ONLY; requires isolated candidate1.6.1/multiship/prewarm, rejects other loading-policy overrides. Relay's candidate child receives just rtx.initializer.asyncAssetLoading=False and matching env0; other shader/texture/preparation policies untouched. No native/callback/vendor/game/tuning change or normal runtime upgrade.
- Standard unchanged-native initial+late fixtures192321/192359 pass with candidate setting, matched normal1.5.2controls192447/192531 pass; unchanged candidate-loading negative192617 reproduces missing material response. All4owners/3contents/ACK/draw/noassetpartials/HUD/state/resize/recreation/normalexit/jobowned0. Same432generated image/native hashes and config hashes. Settled candidate vs normal differences2.3863initial/2.4155late RGB/255, candidate inherit vs synchronous22.5098; residual parity/roughness/universal support unresolved. Standard BMPs are AFTER allassets: use Run150 for actual pre-arrival/emission proof, do not relabel.
- Loading still ABOVE2s: initialcohort output discovery interval4.434s(candidateinitial)/3.540s(candidatelateinitialcohort), normal5.676/4.720s. Single/cache-varying observations, not final-material-ready/display/late-arrival latency. Incorrect-material negative2.900s cannot count as equivalent speedup. Exact initializer/publication vendor defect still unproven; source0a6cd5b vs binary5a7eec84 caveat persists. No customloader/flattening/retuning/TRL claim.
-499PythonPASS9.576s/11candidate tests, candidate x64host rebuilt matching SDK/source receipt, normal native unchanged. Normal late192531 successfully requalified current source/nativeworkers and BOTH read-only gamepreflightsPASS; candidate cannot certify production. No SFC/Toolkit launched. Current-run code changes runtime_candidate.py/run_return_fixture.py/multi_scene_relay.py/test_runtime_candidate.py, plus d3d9README/runrecord/curatedJSON/HANDOFF. Preserve earlier dirtywork; fe2eaf7/indexempty/allunstaged/uncommitted/nopush/helper/agent. FuelGuardexistinghookattached/nodaemon; no active ownedprocess/channel/globaloverride.
- Three completed generated sets verifiedZIPcompacted,457,704,009bytes net before receipts, recover via perrun generated-images-archive.json. Both latest late candidate/normal raw retained; captures/geometry/logs/BMPs retained. Existing20GB/32MiB/time caps unchanged, vendorcommonobjectwarningspersist. No runtime leak-free claim.
- Exact next action: use correct candidate material path to split remaining startup delay at existing preparation/publication, nativeactivation/firstuse and returnedoutput boundaries on a matched initial fixture. Keep maps/materials/normal1.5.2 unchanged; no sponsor gameplay needed, no blind runtimepromotion/newloader.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run150 repeatable candidate-only initializer workaround; normal runtime unchanged

- [Run150 result and controls](runs/2026-10-24-codex-initial-loading-material-workaround.md), [probe](reconnaissance/probes/REMIX-LATE-MATERIAL-001.md), [curated evidence](reconnaissance/evidence/20261024-late-material-controls.json). CONFIRMED stock1.6.1 larger THREE-content/FOUR-owner fixture restores material response with ONE NVIDIA option: child-only rtx.initializer.asyncAssetLoading=False / matching DXVK_ASYNC_ASSET_LOADING=0. Initial and late materials/emission work; full-material repeat reproduces. All other loading/shader/texture policies and preparation workers unchanged. Normal1.5.2 stays pinned; no promotion/performance/sub2s/roughness/TRL claim.
- New true BEFORE-arrival snapshot proves default candidate materials were already essentially disabled before late asset publication (0.060758RGB/255 vs disabled). Async-off differs24.591362initial/22.517400settled from disabled, differs2.376355/2.342669 from working1.5.2, emission0 changes4.541434/5.581494; repeat residual0.059652/0.894176. Same432generated image/native SHA multisets. Do NOT mislabel old first snapshot as pre-arrival: normal fixture waited for all owners. Separate initial snapshot in ignored native diagnostic copy only; production source/binaries untouched.
- STRONG HYPOTHESIS initial-library publication/asynchronous initializer ordering interaction; exact internal vendor defect UNPROVEN. Source0a6cd5b vs packaged5a7eec84 caveat persists. This switch is NOT a public texture-residency barrier or turning off all threading. Do not flatten libraries, retune assets, patch vendor or blame late arrival alone.
- Seven successful offline controls, all4owner ACK/3contents/noassetpartials/state/HUD/resize/recreation/normalexit/owned0. First three-BMP attempt exceeded existing32MiB cap and is PARTIAL/excluded, not hidden; corrected diagnostic supervisor lossless-PNG with decoded equality check, no cap increase/callbackconversion. Six432file sets verifiedZIPcompacted, net915,408,018bytes before receipts; latest restored repeat raw. Captures/geometry/logs/comparisonimages preserved. Existing vendor commonobject warnings remain; no leak-free claim.
-495PythonPASS7.323s; BOTH Performance/Test read-only launcher preflightsPASS, no game started. No SFC/ToolkitGUI/client/tuning/dependency/normalimplementation changes. fe2eaf7/indexempty/prior dirtyworkpreserved; current versionable changes Run150/probe/curatedJSON/HANDOFF only, all unstaged/uncommitted/nopush/helper/agent. No active ownedprocess/channel/OSenvironment state. FuelGuard attached existinghook/nodaemon. Existing20GB cap retained.
- Exact next action: expose this ONE initialization policy as explicit candidate-only standard standalone harness option, then rerun unmodified initial/late-arrival qualification with matched pixels/controls before any runtime upgrade or sponsor gameplay. Do not promote ignored supervisor monkeypatches to normal configuration blindly.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run149 workspace audited/cleaned; ready to resume Run148 investigation

- [Run149 audit/deletions/verification](runs/2026-10-24-codex-workspace-audit-cleanup.md). User requested cleanup BEFORE next material increment; no renderer/source/config/client changes. Approximately5.9GB reclaimed.102historical image sets5,883,562,448bytes→373,268,322ZIP bytes, net5,510,294,126, ALL entries decompressedSHAverified before exact loose-file removal. Restore via owning generated-images-archive.json; original captures/geometry/logs/BMPs/configs retained. Six qualification-referenced fixture roots inclnormal164956 kept raw. Existing20GBcap unchanged, governed evidence now13,256,574,897bytes before small docoverhead.
- Permanently deleted207disposable compiler/cache/temp files2,514,980bytes, TWO superseded benchmarkgpu trees385,230,286bytes (gate+result kept), CLEAN publication-verification clone12,828,059bytes (HEADd9c7445 equalled actualorigin/master, no local/ignored work), obsolete backup_retired_toolkit.py3,667bytes. MainGit/history, workingtreechanges, GameAssets/References, M1/preM0 originals, Toolkit/pinnedruntimes/currentanalysis/qualification retained. Deleted outputs have no ZIP backup but are disposable/rebuildable/reclonable; manifests are provenance not recoverypayloads. Detailed audit artifacts/workspace-cleanup-20261024; old historical references to the verificationclone/two obsoleteGPUtrees/onehelper are now retired, not missing required current inputs.
-1,028preexisting source/docs/tests/root hashes matched before intentional handoff/docupdate.495PythonPASS8.228s (24targetedalsoPASS); BOTH Performance/Test read-only launcher preflightsPASS/no game/renderer started; diffcheckPASS/indexempty. fe2eaf7/prior dirtyworkpreserved/current versionable editsRun149+HANDOFFonly/nocommitpush/helperagent. FuelGuardexistinghookattached/nodaemon. No active runtime state. Old Toolkit fullrollbackZIP still deleted; not restorable from manifests.
- Active technical finding remains [Run148](runs/2026-10-24-codex-full-library-factor-controls.md): basic full61material library and emission work on1.6.1; blanket inactivity diagnosis corrected, flattening unnecessary; larger incremental-material path and roughnessresponse unqualified. Normal1.5.2 unchanged; no runtime upgrade or new success claim.
- Exact next action: larger THREE-content/FOUR-owner late-arrival fixture with explicit replacement-disable control and matched initial/late material-response checks, distinguishing initial material success from table behavior after incremental publication. Preserve normal maps/values and1.5.2; no sponsor gameplay or blind loader/hash/layout fix.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run148 full two-asset material library works; earlier blanket diagnosis corrected

- [Run148 full-library controls](runs/2026-10-24-codex-full-library-factor-controls.md), [curated metrics](reconnaissance/evidence/20261024-library-factor-controls.json). CONFIRMED basicFCA/RCA stock1.6.1 existing layered full61materials differs strongly from EXPLICITLY disabled control24.6145RGB/255; full-flat vs layers0.0882, same image hashes/values. Emission0 vsflat4.4935/4,316pixels>3 proves texture-based emission response. Normal1.5.2 vs candidate2.4944, residual version differences NOT fully qualified. No runtime upgrade/fix/speed/milestone claim.
- IMPORTANT CORRECTION: Runs145–147 broader "candidate library inactive" interpretation does NOT generalize; retain their larger432-file/3-content raw findings, investigate that path specifically. Prior one-normal-material root derivative and new absolute-path derivative match disabled(~0.062/~0.067), not successful restorations. Do not promote a flatten/root/path repair. Root-only VALID declaration close to layers0.458; initial root-declaration derivative175809 had invalidUSD and is EXCLUDED (preserved, corrected/parser-before-publication rerun180207). Roughness-only positive control NOT reliably distinguished from control variation; keep unresolved.
- Current standalone cases: absolute175854, flat175950, working1.5.2control180049, validroot180207, emissionoff180335, roughness180537. All native/HUD/state/resize/recreation/jobexit0/owned0; invalidUSD175809 additionally transport-completed but NOT materialPASS. Rawfactoranalysis artifacts/library-factor-analysis.json; scripts artifacts/trace_library_factor.py, analyze_library_factors.py. No normal source/native/config/vendor/client changes, no SFC/ToolkitGUI. Source-vs-packaged-build caveat unchanged. Existing normal1.5.2 qualifier stays valid.
-24targeted PythonPASS0.218s; full495historical. Eleven completed image sets272files/102,477,040bytes each recoverably ZIPped6,572,793bytes, EVERYentry decompressedSHAverified before exact generated originals removed; net1,054,946,717bytes before receipts. Per-run generated-images-archive.json restores; original captures/BMPs/logs/geometry retained. Final evidence19,148,476,109<20GB; one roughness reservation refusal created nofixture, compacted then retried, capunchanged. Vendorcommonobjectwarningpersists. No active owned processes, no state needed. fe2eaf7/indexempty/allunstaged/uncommitted/nopush/helper/agent; prior dirty work preserved; current versionable edits Run148/curatedJSON/HANDOFF. FuelGuardexistinghookattached/nodaemon.
- Exact next action: larger THREE-content/FOUR-owner late-arrival fixture with explicit replacement-disable control and matched initial/late material-response checks, distinguishing initial material success from table behavior after incremental publication. Preserve normal maps/values and1.5.2; no sponsor gameplay or blind loader/hash/layout fix.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run147 known replacement reaches pixels; publication path implicated

- [Run147 positive control and normal-material derivative](runs/2026-10-24-codex-known-material-positive-control.md). CONFIRMED known hash1054E15B0EBB90A7 replacement reaches returned pixels on stock1.6.1: root-layer diagnostic green+emission20 produces566new FCA green pixels (baseline0);6,243ship pixels delta>3. This supersedes blanket inactive/cannot-apply interpretations, not Run145 raw full/empty comparisons. No game test, production fix, runtime promotion or milestone claim.
- Root-authored EXACT normal known material (unchanged images/values; paths rebased, original sublayers retained) changes late output24.6134RGB/255 over25,919ship pixels;22,458delta>3. CONFIRMED path/publication-sensitive result, NOT equivalent-material correctness or a validated fix. Other ship pixels change too. Root prim authoring/path anchoring/timing co-vary; exact cause UNPROVEN. Earlier all-flat-library negative result retained; do not blindly flatten or retune.
- Two bounded offline basicFCA/RCA fixtures172143-140985(green),172435-519182(normalroot), both595/600steady/HUD/border/state/resize/recreation/jobexit0/owned0. ManagedUSD checks, comparisonreceipt in latter run. Ignored scripts artifacts/trace_material_override.py and artifacts/analyze_material_override.py; no source/native/settings/client/vendor changes. NVIDIA input-name/deserializer/merge/layerresolver inspected, source-vs-packaged-build caveat unchanged. Normal1.5.2 stays qualified; candidate compatibility gate OPEN.
- Current-turn versionable edits only Run147+this checkpoint; all prior dirty work preserved, fe2eaf7/indexempty/unstaged/uncommitted/nopush/helper/agent.7targeted candidate testsPASS0.036s; full495historical. Independent inventory no active owned processes. Governed evidence19,309,344,607bytes<20GB; archive completed generated outputs before further reserved fixtures as needed, never increasecap. Vendorcommonobject warning persists. FuelGuard existinghookattached/no daemon. No session state needed for resume.
- Exact next action: full-library standalone A/B separating root prim authoring from texture-path anchoring/publication timing, preserving accepted maps/values and comparing final output to normal1.5.2 before any publication fix or runtime upgrade. No sponsor gameplay required.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run146 material hashes verified; replacement application unresolved

- [Run146 documentation-backed trace](runs/2026-10-24-codex-material-binding-trace.md). User authorized tracing, not production fixes. NVIDIA release-linked loader/lookup/scene/capture/options inspected; actual packaged build5a7eec84 unavailable in public commit lookup, source/binary caveat retained. Normal1.5.2 unchanged; candidate NOT promoted. No milestone/speed/appearance success claim.
- CONFIRMED all61 native material hashes from FCA/RCA fresh fixture match NVIDIA's own stock1.6.1 export; no missing/unexpected hashes. Known group37/texture0/512x128 upload hash1054E15B0EBB90A7; captured DDS equals upload pixels exactly, not flipped. Captured mesh+instance bind it. Generated replacement shader composes, diffuse/emission/roughness paths resolve with correct content hashes; emissionTrue/5 and roughness0.4 preserved. Runtime reaches some replacement textures. Hash mismatch hypothesis superseded FOR THESE TESTED ASSETS; loading a texture is NOT proof replacement selected/applied.
- Probe171212 capture refused because replacements enabled, per NVIDIA restriction; probe171521 used documented process-only DXVK_DISABLE_ASSET_REPLACEMENT=1 and exported one frame120 capture24,971,814bytes/61materials. This second probe intentionally cannot attest replacement appearance. Both standalone fixtures completed jobexit0/owned0/HUD/state/resize/recreation; no SFC or Toolkit GUI. Vendorcommonobject warning persists. Raw receipts/capture and material-trace-analysis.json in latter run; ignored diagnostic scripts artifacts/trace_candidate_material_capture.py and artifacts/inspect_material_trace.py. Never use this capture-disable environment in normal launcher or count capture time as performance.
- Remaining STRONG HYPOTHESIS boundary effective policy/table publication or selection/legacy material merge/application; exact vendor defect UNPROVEN. Do not retune maps, rewrite hashing/loader, flip UVs, repeat broad capture, upgrade runtime or request gameplay to hide it. Prior Run145 empty/full/startup-enable/flat tests still stand.
- Current turn versionable edits only this checkpoint + Run146 record; previous dirty work preserved, fe2eaf7/indexempty/allunstaged/uncommitted/nopush. No tools/tests/native implementation changes; prior495tests historical,7targeted candidate testsPASS now. Twofixtures/USDhashpixelpath checks/diffcheck completed. Governed evidence19,054,172,146bytes<20GB, no active owned processes. Managed Toolkit/pinned dependencies/client untouched. FuelGuard existing hook attached; no daemon/helper/agent. No session state required for resume.
- Exact next action: isolate ONE known hash1054E15B0EBB90A7 in existing standalone candidate fixture with an unmistakable diagnostic material override, then distinguish effective replacement policy/table selection from merged-material application using pinned supported interfaces/source. Preserve normal settings and1.5.2; no sponsor input needed.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run145 stock1.6.1 return compatible; material binding blocks promotion

- [Run145 implementation/tests/adjudication](runs/2026-10-24-codex-stock-remix-161-qualification.md), [dependency and curated evidence](reconnaissance/evidence/20261024-stock-remix-161-candidate.json). User authorized isolated runtime qualification/A-B. Official x64 release ZIP557,087,446bytes/SHA7dd1d44492a609050e44b0e3581cec31135d1ed88b4a91123b4faae91955716a; release-source header0a6cd5b/API0.6.5 pinned, actual DLL reports5a7eec84 (do not conflate source gitlink with binary-build attestation). Separate dependency `artifacts/remix-runtime/deps/candidate-1.6.1`/192files1,195,949,692expandedbytes, realvendor `runtime/d3d9_x64.dll` (not old .trex layout). Separate host built SAME adapter source with matching header, build/source/hash receipt. No managed install or normal1.5.2 runtime/binary/settings upgrade.
- Candidate output/API/transport: nine successful offline fixtures across normal/candidate/diagnostics all4instances/3contents, textures recognizable, no identity/decode/projection/asset partials, buffer failures0, HUD/state/resize/recreation/normal jobexit0/owned0. Actual SFC NOT launched. Firstcandidate matched image19.443s, repeat3.104s; not cold-cache proof. Late candidate3.036s vsold4.523s; 5s after late publication1without-ship record vs82consecutive old. THESE ARE NOT VALID EQUIVALENT-MATERIAL SPEED GAINS: 432generated image hashes and settings same, but material/glow output differs strongly.
- CONFIRMED candidate supplied library has no observable intended material effect: full vs intentional-empty late RGB difference0.0578/255 over31314ship pixels; candidate vsold22.6455. Startup-enable replacements and equivalent flat-library diagnostics also match candidate(~0.063/~0.059), no fix. STRONG HYPOTHESIS replacement binding inactive/unmatched; exact hash/USD resolver/material fault UNPROVEN. Preserve maps/material values/UVs; do NOT retune to hide it, promote candidate, request sponsor gameplay, or claim shader fix/sub2s/TRL. Bounded source checks APIUser-layer setter, XXH3 default unchanged/obsolete false, disable-assets env absent; not complete attribution. Minecraft0.16package remains separate future question.
- Added `runtime_candidate.py`, candidate build PS and7tests; standalone fixture only accepts explicit candidate+multi/prewarm, optional default-OFF initial-enable diagnostic, stores provenance. Normal qualification explicitly rejects candidates. Two old test partials163008/163602 were20GB reservations, excluded. Offline preflight now reserves1GiB for extended assets/768MiB basicmultiship; total cap unchanged.15completed generated-image sets archived with every entry SHA/decompression checked (net2.288GB before receipts); source captures/logs/BMPs retained, restore via owning `generated-images-archive.json`. Final normal164956raw kept.
-495PythonPASS, candidatex64build/PSparse/diffcheckPASS. Final-source NORMAL1.5.2 fixture164956-518231 all4owners840draws/steady592of600/no partials/HUD/reset/cleanexitPASS; native collector Test/Performance passed; normal qualification refreshed and BOTH read-only game preflights PASS. Governed evidence18,774,010,065bytes<20GB; source/native/client/protected dependency baseline preserved. Vendorcommonobject40/43warnings remain, not leak-free claim. No taskdaemon/helper/agent/commit/push. fe2eaf7; prior/current changes unstaged/uncommitted. No active owned game/test/tool state required. Old Toolkit full rollback ZIP is still deleted; do not resurrect old restore instructions.
- Exact next action: trace ONE known upload texture hash to its resolved USD replacement on stock1.6.1, demonstrating emission/roughness controls affect pixels before promoting any loading result or gameplay launcher. No new model-discovery run or sponsor input needed; normal1.5.2 launcher remains usable. This material compatibility gate supersedes Run144's untested-upgrade recommendation.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run144 SFC Watch reviewed; stock1.6.1 qualification recommended next

- [Research, claim adjudication and ordered actions](reconnaissance/2026-10-24-sfc-watch-action-review.md). User requested investigate/list actions, NOT runtime upgrade/implementation. Official release/source checked against current project and prior Run136–140 experiments. New important CONFIRMED source finding: release-linked0a6cd5b material loader has a worker/independent context, dirty-entry processing and merge into existing table. STRONG HYPOTHESIS addresses our activation/late-asset stalls; no SFC binary/performance qualification yet. Recommend existing-fixture isolated stock1.6.1 A/B before more custom warmup/loader work; bounded Nsight attribution as needed.
- Toolkit installed1.6.1, ACTUAL game host still pinned1.5.2. Managed bundled runtime presence is not a qualified standalone package. Existing API output/lights/config already used alongside ordinary D3D9 geometry. Minecraft's0.16.0 header/package remains distinct from release-linked0.6.5; never mix. Direct memory resources/retained instances are a subsequent isolated backend experiment reusing the neutral scene contract, NOT permission to discard D3D9/D3D12 goals or current return synchronization.
- Host NOW reports4070Ti/621.01, different from old617.42 records; no driver change performed here. New A/B must use the same current driver/settings/assets. Sparse rendering is sampling/memory optimization, not first-load fix. DLSS feature/hardware/output-composition support must be checked individually; no4070Ti DLSS5 support claim. Current supersampling>1guard remains necessary until filtered resolve qualified.
- Changes this turn: research document and this handoff only. No source/settings/dependency migration/download/runtime startup/new capture/build/suite/stage/commit/push/helper/agent. Read-only local version/path/source checks + official NVIDIA sources and diff/link-path checks. Current fe2eaf7 implementation and prior488passes remain unchanged, not newly tested. Cleanup regression accepted with late-exit report caveat; full backup ZIP deleted, only original vendor download/manifests retained. Older checkpoints are historical.
- Exact next action: with implementation authority, pin a separate stock1.6.1 runtime/header/dependency pair and qualify current deterministic D3D9/output fixture, preserving1.5.2 and normal launcher/settings; then A/B initial material activation and late-asset reload. No sponsor gameplay required for that first offline qualification; no automatic production upgrade.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run143 cleanup regression accepted; full rollback ZIP deleted

- [Run143 evidence/adjudication and deletion](runs/2026-10-24-codex-cleanup-regression.md). Sponsor reports good regression; reviewed actual `20261024-160129-809815-in-game`. KFF/FCA/FMS all admitted/drawn, zero asset partials/identity/decode/projection failures; 4,692 matched compositions, zero buffer failures. Normal game exit, controlled hook restoration/unload, renderer/job exit0/zero owned leftovers, client/launcher unchanged and proxy restoration confirmed.
- Raw report remains PARTIAL: `Normal game exit not yet confirmed; do not kill SFC`. Initial30s wait expired, final cleanup then confirmed normal exit and launcher CHILD_EXIT0. Retain caveat/raw evidence; targeted cleanup regression accepted with sponsor observation, NOT unconditional runner/milestone PASS. No report/source patch implemented.
- User-authorized deletion completed ONLY `C:\Project\RTXRemix-Standalone\rollback-20261024-115425\portable-toolkit-full.zip` (2,245,407,607 bytes), after exact path/size/SHA256/reparse checks. Permanent deletion; full old-tree rollback no longer available. Manifest/verification JSON retained for provenance, NOT restorable payload. Original vendor ZIP retained, but cannot restore local modifications. Older Run142 instruction to preserve/restore FULL archive is now HISTORICAL/SUPERSEDED.
- Managed Toolkit, pinned Remix1.5.2 game runtime, all RemixJobs/client/evidence unchanged. Historical Toolkit tools remain retired; no migration or runtime upgrade. Commit remains fe2eaf7; cleanup and this review docs unstaged, no stage/commit/push/helper/agent. No new game/GPU capture/build/full suite; evidence review/deletion checks/diff check only. No live tool state required to resume.
- Exact next action: resume approved bounded Nsight startup-loading investigation, preserving current D3D9 baseline/material interpretation; sub2s goal remains OPEN. Do NOT repeat cleanup regression or claim deleted full backup exists.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run142 committed; portable Toolkit retired with verified rollback

- [Run142 cleanup/rollback record](runs/2026-10-24-codex-toolkit-cleanup.md). User authorized commit then cleanup. Current implementation/research committed as `fe2eaf76b756f4aa1fab3353cec44d42f85fd771`; no push. Full-history publication heuristic: zero blocked/credential-review findings. No game/render source changes after commit.
- Removed ONLY old extracted `C:\Project\RTXRemix` after full backup and decompression/SHA256 verification of all 42,472 files (4,914,104,839 bytes). Rollback `C:\Project\RTXRemix-Standalone\rollback-20261024-115425\portable-toolkit-full.zip`, 2,245,407,607 bytes, SHA256 `5247602b31eb5fdc3400d5d1fddaa7d0f5b69be973bf0b41e998845e3a019e51`; adjacent manifest/verification JSON. Preserve this archive! Original vendor ZIP also retained. No Kit process/reparse entries; exact target, inventory and archive hash rechecked before removal. Restore only into absent exact old root, verify archive and extracted manifest first; see run record.
- Managed Toolkit1.6.1, both project-pinned Remix1.5.2 runtime trees, saved jobs, clients and per-user preferences preserved. All 2,287 job-file hashes and protected managed/pinned hashes unchanged. Current game path uses NEITHER Toolkit. Three historical offline tools explicitly retired in tool READMEs, source/guards preserved: run_mesh_preview.py, run_remix_ingest.py, inspect_intercept.py. Do NOT bypass pins/space checks or silently point them at Program Files; restore old Toolkit or separately qualify migration.
- Post-removal 488 Python tests PASS (7.869s), Performance/Test read-only game preflights PASS, diff check PASS. No new game/GPU run/native build; previous native/GPU qualification retained unchanged, not new gameplay proof. No owned process/debug state left. Follow-up documentation only remains unstaged/uncommitted; index empty. Ignored backup/inventory scripts are not pipeline additions. No helper/agents/security/driver/renderer change.
- Performance sub2s goal and Nsight internal-loading investigation remain OPEN; cleanup is not a speed fix, milestone PASS, upgrade or new architecture. Older Run141 no-cleanup status now superseded; its original-ZIP-only warning remains valid because the full backup preserves local changes.
- Exact next action: sponsor runs `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Project\SFC-Modernize Engine\tools\d3d9_proof\start_d3d9_multiship_session.ps1"`, checks normal gameplay/HUD/controls and textured returned ships, exits when prompted; adjudicate that post-cleanup run before new renderer work.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run141 two Toolkit installations audited; no cleanup executed

- [Run141](runs/2026-10-24-codex-remix-install-comparison.md), [comparison/cleanup scope](reconnaissance/2026-10-24-remix-install-comparison.md). Userrequestedcompare/figureoutcleanup, NOTdelete. Managed `C:\Program Files\NVIDIA Corporation\RTX Remix`1.6.1-0+1-6-1-0.30549.7d65b007.gl9,375,146,294filebytes;portable `C:\Project\RTXRemix`1.6.0-dev+main.30229.3f23f80a.gl4,914,104,839bytes;originalZIP2,118,847,088bytes;separateRemixJobs130,965,303bytesPRESERVE. FilebytescompressionadjustedNOTexactclusters;zeroerrors/reparse/sharedfileIDs. Managedpackagehasdifferentadditionalrendererpayloads, doNOTstripDLLs/Installer2byhand.
- Currentgameusespinned1.5.2runtime, NEITHERToolkit. Threehistoricaldependenciesstilloldroot: run_mesh_preview.py/run_remix_ingest.py(version+whitespacechecks),inspect_intercept.py(USDparserlibrary). Removingportablewithoutmigrationexplicitlyretiresthoseofflineentrypoints, notgamepipeline. Noautomaticpath/versionbypassorrewritinghistoricalevidence. Shortcutsmanaged;bothKitexecutablesvalidNVIDIAsignature/sameSHA, appsdifferentversion/schemaidenticaldoesNOTqualifymigration.
- RetainedZIPhashmatches83F3E5C2B6094CCF5084EE3AE2652D91D6F43F3F729274519741C130FDAFB781. FullCRCdiffattemptstoppedat180sboundbeforecompletereport: doNOTclaimportableunmodifiedorZIPalonebacksupcurrentchanges. BeforeANYdeletioncompletecheckpointeddiff+verifiedoverlayORfullyverifycompletebackup. Installmods/capturetreesnosavedUSD/imagecandidatesobserved;preserveallRemixJobs/per-userprofilesregardless. No backup/deletion/extraction/move/uninstall/code/runtimechange thisrun.
- Rawinventory `artifacts/d3d9-proof/install-audit-20261024.json` andone-offignoredscripts. Onlycomparison/run/handoffdocsadded. HEADd40f8f2/indexempty/priorworkpreserved/nocommit/push/helper/agent. No newbuild/test/capture/appstartup; prior488passesunchanged. Nosource/clientmodification. NsightinstalledfromRun140; actualboundedtimelineSTILLpending.
- Exact next action: getcleanupauthorization, thenpreserveverifiedportablechangesandexplicitlyretireorqualifythreelegacytoolsbeforeremovingexact `C:\Project\RTXRemix`. RecommendedkeepmanagedToolkit+pinnedruntime+savedjobs+initialvendorZIP;~4.91GBextractioncandidate, notpromiseexactreclaimafterbackup. No managedDLL/cache/userprofile/runtimecleanupinferred. ResumeNsightprofilingseparatelyaftercleanupdecision; noarchitecturepivot.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run140 Minecraft API review; Nsight installation confirmed

- [Run140](runs/2026-10-24-codex-minecraft-api-watch-review.md), [bounded source review](reconnaissance/2026-10-24-minecraft-remix-api-review.md). Userrequestedlimitedarchitectureconsiderationwhileinstallingprofiler. Official1.6.1releaseverified, but releasedrepositorydxvkgitlink0a6cd5b1ee814ec390c358e0c9c32ece8895ddc0headerAPI0.6.5 differsfromMinecraftcommitf2c6fdaa763f45676f1576e63f8e054bf4ef16afheaderAPI0.16.0/specialpackage minecraft-rtx2-71a581da-win64-release. DoNOTmixheader/DLLorassumeordinary1.6.1containsallMinecraftAPIcalls; nobinaryqualificationperformed.
- Memorytexturecreation/update, retainedSceneInstanceAdd/Update/Remove, Submit andexplicitoutputinteroparemeaningfuloptionalbackendcandidates. DirectAPIalreadyexistsinSFCreturn_host.cpp/ship_live_host.cpphistoricalproofs, notanewdiscovery/reasonstartover. CurrentordinaryD3D9baselineunchanged. Reusesemanticcapture/neutralregistry/ownerframes/camera/lights/sync/cleanup; preservefutureD3D9/D3D12adapterobjectives. MinecraftOpenGLinteropisNOTqualifiedD3D11crossprocessreturn. SpeedbenefitsSTRONGHYPOTHESISonly, noguaranteedsub2s/milestonePASS.
- NsightnowINSTALLED, x64CLIat `C:\Program Files\NVIDIA Corporation\Nsight Systems 2026.5.1\target-windows-x64\nsys.exe`, version2026.5.1.161-265138896106v0. Localhelpconfirmedadminrequirements/processdetourvsystemwideflags. No trace started; installationdoesNOTelevatecurrentshell. Driver617.42confirmedunchanged/meetsstated616.92floor, notqualificationofallnewfeatures. PinnedRemix1.5.2unchanged.
- Noimplementation/config/runtime/gamecapture/build/testsuite/stage/commit/push/helper/agent. Prior488testpasses/currentnormal145322qualificationpreserved, NOTnewarchitecturevalidation. HEADd40f8f2/indexempty/priorworkpreserved. Onlyresearch/run/handoffdocsadded. Run139NOTinstalledblockerisnowhistorical; remainingcaptureprivilegemuststillbeverified.
- Exact next action: preparealreadyapprovedfixed-duration/storage-reservedNsightprocess-tree-onlystandalonecapturewithinstalledx64CLI andactualelevatedparent. Neverusesystem-wideinjection/unrelatedapps/SFC/driverpolicychange. KeepcurrentperformanceinvestigationbeforeoptionalMinecraftbackend; isolatepairedSDKavailabilityandoutputownershipasfuturegate, notimmediatepivot.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run139 Nsight setup requires Windows elevation

- [Run139](runs/2026-10-24-codex-nsight-installation-checkpoint.md), [evidence](reconnaissance/evidence/20261024-nsight-installation-checkpoint.json). Sponsor approved Nsight installation. Downloaded actualofficialNVIDIAlink, validNVIDIAAuthenticodesignature,663,678,976bytes/SHA256379C0A15A9CF7B8028081073FDD1D9798B9AAA618FB46C6A01785B69ED01D5F2. Existingignoreddependencycache installer `artifacts/remix-runtime/deps/nsight-systems-2026.5.1.161.msi`; tracebudgetunchanged. CorefeatureONLY/nooptionalVCredists/noreboot. No differentprofiler substituted afterwingetnoSystemsentry.
- ActualWindows-tokenadministratorfalse. OneMSIattemptreturned1603; logexplicitly: “Setup requires Administrator privileges to install.  Please install using an administor user account. Application has not been installed.” Installed-statechecksconfirmNOTinstalled. SandboxescalationisNOTWindowsUACelevation; doNOTchangepermissions/securitypolicy/forceperuserorclaimsuccess. MSIlog `artifacts/remix-runtime/deps/nsight-install-20261024.log`. OSInstaller serviceleftalone, notatestorphan.
- NoSFC/fixture/trace/newcode/build/testsuite/runtime/graphicsdriverchange. PriorRun138488tests/qualificationspreserved, NOTnewpasses. HEADd40f8f2/indexempty/priorunstagedworkpreserved/nocommit/push/helper/agent. Onlyrun/evidence/handoffdocsadded. Noactiveownedtestsession; signedinstallerready.
- Exact next action: user runs the one-time UAC-elevated core-install command in Run139 (inlinePowerShell, noPS1policychange), then CodexverifiesinstalledCLIversion/help/privilege. Continue with oneboundedprocess-tree-onlyVulkancaptureofexistingstandalonefixture/nativehost. No system-wide injection/unrelatedapps/driverpolicychange/SFC. CaptureCLIalsorequiresWindowsadminperNVIDIAdocs; iftokenstilllimited, prepareboundedadmin-parentlauncher, doNOTbypassOSsecurity. Remainingprofilingnotcomplete; exactdelaybreakdown/sub2stargetstillOPEN.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run138 NVIDIA loading paths tested; native profiler setup next

- [Run138](runs/2026-10-24-codex-vendor-texture-loading-paths.md), [evidence](reconnaissance/evidence/20261024-vendor-texture-loading-paths.json). Used pinned NVIDIA documentation/source, no customloader/vendorpatch/nativecodechange. Offline `--material-texture-loading stream` makes session-only sibling stages changing ONLYpreloadbool; originalstages/images/shadingvalues untouched. `--loading-policy rtxio` selects already-packaged NVIDIA backend; native config recognized/providerregistered/noRTXIOerror. Both OFFnormally/rejectedbyqualification. Source confirms even nonforce firstpreload schedulesinitialstagingwithasyncfalse; stream flag is NOT proof nonblockingfirstupload.
- Performance original5.453s/stream3.186s/RTXIO5.422s discovery→matching; finalsource normalTest5.772s. Singlecases/cachevariance, no dependablefix/sub2sPASS. Preparation alone2.35–2.73s exceeds2s in these runs. NativebootstrapPresent62–93ms can coexist with3.04–3.08spostactivationgap; doNOTblamewholegapongraphicscopy or bootstrap. Actual material/residency/first-use timeline unresolved, not enough stocklog/publicAPIreadinessdata.
- All4cases4owners/3contents/noassetpartials/HUD+state+resize+recreation+normalexit+owned0PASS. First3casesall432generatedimagefilesSHA-multisetidentical; lateBMPsvisuallyrecognizable but nonidentical. Early-latechanges2.35/9.68/13.67overcoveredpixels; materialloading OR temporalconvergencepossible, not a pixel-derived readiness latch. NormalTest145322 qualifies current source,783draws/owner,594paired,593/600steady.
-488PythonPASS/nativecollectorworker+lightqualificationPASS/bothread-onlygamepreflightsPASS; nativebinariesunchangedfromRun137. NoSFC/newbuild/driverchange/helper/agent/stage/commit/push. HEADd40f8f2/indexempty/priorworkpreserved. Accepted/copyclient+proxyhashesunchanged. Noactiveownedtestsession.5completedgeneratedimage sets recoverably archived,762,840,015bytes saved, allentriesdecompressedSHAverified. Latestnormal145322intact; comparisonBMPs/logs/packets/sourcecapturespreserved. Governedartifacts18,960,507,810bytes beforecurateddocs<20GB.
- Exact next action: obtain sponsor approval to install official NVIDIA Nsight Systems (notfoundonPATH/standardlocations/installedrecords), then prepare one fixed-duration/process-tree-only Vulkan capture of existing standalonefixture+nativehost. NVIDIA docs support profiling unmodifiedruntime onWindows; doNOT use system-wideinjection/captureunrelatedapps/newloader or silentlyrebuildRemix. Tracy is alternative but documented enable_tracy rebuild required; samecommitinstrumentedbuild onlyif separatelyapproved/needed. No gameplay requested; noexperimentalgameflagpromoted.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run137 public texture-cache preload tested, not promoted

- [Run137](runs/2026-10-24-codex-public-texture-prefetch.md), [evidence](reconnaissance/evidence/20261024-public-texture-prefetch.json). Public API preload reaches shared texture cache; actual worker/native overlap CONFIRMED (first call1.453s before activation),268paths/3incremental requests. Private materials never drawn; geometry still ordinaryD3D9. Queued command drain is NOT asynchronous GPU texture residency completion. API external material registry remains distinct; forceLoad/demotion policy differs from USD path. Pinned1.5.2 unchanged, no vendor patch/custom loader.
- Standalone/defaultOFF API flags tested: batch5.259s/overlap5.252s discovery→matching output vs normal3.338s (60sidle); final0sidle normal5.817s/overlap5.162s. Single samples/cache conditions, NOT dependable speedup; sub2s target OPEN. All successful cases4owners/3contents, no partial, normal cleanup/owned0. Do NOT enable API preload in game or qualify experimental fixtures as normal.
- Important pixel finding: normal early→late mean RGB change21.429/255 over31315coveredpixels; API2.343. First matching geometry does NOT prove final-material-ready. Final pair all432generated image files SHA-multisetidentical; late images visually much closer but nonidentical (2.502mean over differingpixels/7461pixels delta>3); appearance equivalence unresolved, no color/default changes justified. Optional profiled standalone now saves at most2boundedBMPs, no continuous/game readback.
- Incomplete142745/143128/143403 cases explicitly refused asset reservations against20GB cap, then cohort/fixture failed; NOT shader/preload timing evidence.7completedgeneratedimage sets recoverably archived,1,067,976,021bytes saved; each432files/162,619,600bytes→10,051,597byteZIP after full decompressedSHAcheck. Receipts perrun, ZIPs artifacts/remix-runtime/archives. Latestnormal143326 and overlap143542 intact, allsourcecaptures/packets/BMPs preserved. Governedartifact18,960,723,811bytes<20GB.
-485PythonPASS/native64light11+combined65/nativefixture37/13/14/22PASS. FinalsourceNORMALTest143326 qualifies:783draws/owner,594paired,593/600steady,HUD/device/exitPASS. Nativeworker/lightmappingtestsPASS via approved outside-sandbox execution; bothread-onlygamepreflightsPASS. Client/proxyhashesunchanged. NoSFClaunched, noactiveownedjobs, HEADd40f8f2/indexempty/allworkunstaged/uncommitted/nopush/helper/agent. Sourcefiles/limits/commands/knownvendorwarning in runrecord; olddirtyworkpreserved.
- Exact next smallest action: separate replacement-material stage activation from texture-upload/first-use completion using supported pinned-runtime profiling on the SAME accepted library. Establish a material-ready boundary before another startup optimization. Keep API preload OFF; do not repeat warmups/drop maps/change translators/claim sub2s or ask sponsor for another broad game capture.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run136 built-in loading tested, no speed fix promoted

- [Run136](runs/2026-10-24-codex-built-in-loading-investigation.md), [evidence](reconnaissance/evidence/20261024-built-in-loading-investigation.json). Pinned Remix1.5.2 source confirms async initial USD loading/shader preparation, but later library changes follow frame-end unload/load processing with a1000ms watchdog. Runtime texture preloading can still use synchronous staging when forced waiting is OFF. Our early host has an empty library then receives changed full materials; late ingestion is a STRONG HYPOTHESIS, exact cost split unresolved. No vendor patch or custom loader.
- Configuration correction CONFIRMED: old fixture `ENV` async=False goes to observation wrapper, NOT automatically to the actual native host (separate `os.environ` launch). New `gpu/loading-inputs.json` shows no inherited loading overrides in baseline. Explicit async options recognized in native runtime log did NOT fix delay. Baseline5.111s/async5.721s/async+flat-material-file5.097s/async+error-only-logging5.458s discovery→matched output; one sample each, NOT statistical improvement/regression. All432generated image/native files byte-content-equivalent (318distinct content entries, NOT318materials), all4owners840–841draws, no partials, sampled31315changedpixels, background/HUD/state/exit/zeroownedPASS. Steady600frame windows600/592/600/595matched; no claim universally seamless.
- New offline-only `loading_policy.py`/`material_library.py`, flags on standalone profiled prewarm fixture; no normal shader/material/light/image/quality change. Flat experiment rebases generated references without modifying image files, values, UVs or geometry. All experimental loading/library/logging cases refused by normal qualifier. Optional profile fixture saves one sampled actual compositor BMP, not continuous capture or first-image residency proof. Normal layered publication/normal logging retained.
- Final-source NORMAL Test053427-819810 qualifies:4owners802draws/3contents,610paired,594/600steady, no partial, HUD/border/device/exit/owned0PASS. First matching postactivation0.711s/full3.018s without experimental flags; confirms intermittent fast cases, NOT new speed fix.482PythonPASS; native fixture37/13/14/22PASS; light/native transport qualification and both read-only game preflightsPASS. Existing native64host unchanged. No SFC launched; accepted/copyclient/proxy hashes unchanged.
- Extra upstream `RTX_PREWARM_ALL_VARIANTS=1` control053736-954145 FAILED supervisory time/output cap110s including teardown; incomplete cohort (2preparedcontents/3admissions), no matching-image/clean API shutdown/job-result receipt. Exact cause unresolved; failed finalization also lost detailed multi-preparation report. Do NOT call this a timing/appearance comparison, fix, or proof all-variant prewarming itself caused the failure. Independent approved process inventory after forced cleanup found NO owned leftovers. Partial evidence retained; no blind repeat or promotion.
- Recoverable generated-image compaction of8completed experiments (Run135044939/045226/045536/045933 and Run136052333/052518/052832/053101): per run432files162,619,600bytes→verified10,051,597byte ZIP, ALL entries decompressed+SHA256checked before exact generated files removed. Total1,220,544,024bytes recovered. Each run retains `generated-images-archive.json`, logs/results/packets/single BMPs; ZIPs in ignored `artifacts/remix-runtime/archives`. Restore entries relative to corresponding run root. Latest normal053427, failed053736 and original source captures remain uncompressed/intact. Artifact18,763,498,782bytes<20GB. HEADd40f8f2/indexempty, all work unstaged/uncommitted/no push/helper/agent. No active owned game/test job.
- Exact next smallest action: qualify public Remix `CreateMaterial` texture-preload/cache reuse for the SAME generated DDS resources while individual assets finish preparation, not SDK mesh submission. Source confirms API queues work and returns before completion; ordinary-D3D9 replacement registry remains distinct. Prove resolved-path/cache identity and actual queued processing/completion before expecting overlap or counting pixels as ready. No further dummy warm-up or map removal; sub2s target OPEN, earlier SFC asset discovery still deferred.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run135 rendering warm-up not promoted

- [Run135](runs/2026-10-24-codex-render-prewarm-experiment.md), [evidence](reconnaissance/evidence/20261024-render-prewarm-experiment.json). Tested actualrenderwarmupOFFnormal/standaloneonly:empty24framesfailedtotriggerearlyraytrace;private1triangle24frames+32blankframesDIDinitializeRTXbefore60sidle,butpostactivationstill3.206swithsingle2.473sPresentstall. Corewarm-upaloneNOTsufficient,uses~4.19GiBprivatevs~2.21device-readywhileidle. No normalstartup/appearancechange,noSFCgame.
- DiagnosticwithsameprivatewarmupbutmastermateriallibraryWITHHELD:postactivation0.718svsfull3.206s;all432generatednativeimage/DDSfiles(318uniquecontententries)SHA-multisetIDENTICAL. Runtimepublicationispathdifference,butOS/cachevarianceuncontrolled. Withheldcasechangedpixelcount170015vsnormal31315,NOTacceptableappearance,still2.869send-to-end. Materialingestion/first-usepathSTRONG HYPOTHESISmajorcontributor;exactUSD/texture/shader/presentershareunresolved. DoNOTdisableglow/roughness/materiallibraryorclaimfastunqualifiedpixelsasfix.
- Newexperimental`render_prewarm.h`andstandalone`--render-prewarm empty|triangle`/`--isolate-initial-material-library`requireprofile/multi/prewarm;gamerelaystripswarmflag,qualifierrejectsbothdiagnosticmodes. SyntheticwarmgeometryNEVERpublished,notshipcapture;stateblock/GPUfencebeforeactivation,retainedprimitiveabsenceNOTuniversallyqualified. Noordinarybootstrap/sleep/discovery/tuningchanges. Existingprofileradds4firstCOMPLETEcohortpointswithin128bound.
-475PythonPASS(native11/combined65PASS);final-sourceNORMALTest050416-088363all4owners788drawseach,steady596/600,598paired,0partial/invalid/rejected,HUD/device/exit/zeroownedPASS. FirstcompletecohortDraw+Present2.962ms/copy10.853ms/ACK1.704msinthisfastcase;postactivation0.956s,end-to-end3.392s. Confirmsintermittence,notcontrolledspeedup. Exactsource/lightqualificationandbothpreflightsPASS,clients/proxyunchanged. Previous045933controlbootstrap0.568sbutpostactivation3.405smeansstallcanoccurAFTERbootstrap/laterassetfirst-use.
- HEADd40f8f2/indexempty,allprior/currentworkunstaged/uncommitted,nopush/helper/agent. Rawexperimentsretainedignored,curatedrecordsversionable;artifactinventory18,959,296,830bytes<20GB(~1.04GBheadroom). No activeownedtestprocess;archiveconsumedgeneratedbulkbeforemorelargeexperiments,doNOTraiseallowanceblindly. No usergameplayneededthisrun.
- Exactnextengineeringaction:qualify supportedpreload/cache/reuseofACTUALgeneratedmaterialresourcesconcurrentwithpreparation,oravoidrepeatedmaterial-stageingestion,keepingexactacceptedmaterialpolicyandD3D9semanticinterface. Isolateinternalmaterialloadingcostfirst;doNOTadoptprivatewarmupasprovenfix,blamegeometryupload,disablematerialpreloadblindly,claimsub2s/milestonePASS,orreopenearlierdiscovery. OptionalnextnormalSFC`-StartupProfile`stillavailable,notrequiredtorepeatofflinefinding.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run134 first-output profiler

- [Run134](runs/2026-10-24-codex-first-output-startup-profile.md), [evidence](reconnaissance/evidence/20261024-first-output-startup-profile.json). InvestigatedRun1333.603sgapoffline. Optionaldefault-OFFnativeprofile128fixedQPC/memorypoints,84retainedinprofilefixtures,noSFCcallback/filework;standalone0/60sidleexperimentandpubliclauncher`-StartupProfile`added. Noappearance,bootstrapcount/sleep,identity/fenceordefaultstartupbehaviorchange. Thisisdiagnosticwork,NOTspeedfix/sub2sPASS.
- CONFIRMEDstallcanoccurinsideearlyRemixPresent:longidlePerformance04383524bootstrap2.543s,DrawCPUtotal5.077ms,Presenttotal2.293s,singlePresent1.993s. Parse/API/receiver/assetsetupmillisecondscale;vendorlogsdeferredmaterialingestion/raytraceinitialization/presentermodechanges. ExactinternalcauseNOTisolated. ShortPerformance/Testbootstrap0.391/0.371s;repeat60sidleTest0.362s. IdlealoneisNOTsufficientcause;shadercache/USDparse/swapchaincausationunproven. Removing~240msexplicitsleepsalonecannotfixwholegap.
- Startupnativeprivate~2.2GiBdevice/~4.3GiBfirstoutput,notwholePCcommit;nopeak/leakproof. Longidleinitialattempt043620hit60sfixturewatchdog,partial/ownedcleanupretained;onlyexplicit60sexperimentwatchdognow100s,ordinaryfixture/gameboundsunchanged. NoSFCgameopenedthisrun.
-471PythonPASS,loadedlight11/combinedGPU65/returnwire37/expanded13/broad14/calibration22PASS;launcherparsePASS. Final-sourceTest60sidle044102-656244all4owners801draws,steady596/600;default-OFFPerformance044404-661245all4owners798draws,steady593/600,noSTARTUP_PROFILElines. HUD/resize/recreation/normalexit/zeroownedleftPASS. Exactsourcequalification+bothpreflightsrefreshedPASS;clients/proxyunchanged. Artifactinventory18,088,389,968bytes<20GB;approachingallowance,checkbeforemorebulkfixtures.
- HEADd40f8f2/indexempty,allprior/currentworkunstaged/uncommitted,nopush/helper/agent. Exactnextengineeringaction:separatedeferredmaterialingestion/presenterruntimeinitializationinsidePresentandtestactualrenderpipelinewarmup(notjustdevicecreation)if supported. ForNEXTnormalSFCrun,useusualmulti-shiplauncherwith`-StartupProfile`toattributeactualgamegapwithoutfulltracing. NoimmediateextrabroadcaptureorsponsorREneeded. DoNOTclaimsleepsremoved,undocumentedvendorcause,orunder2sachieved.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-24 Run133 stable early-start game retry

- [Run133](runs/2026-10-24-codex-launch-time-stable-runtime-review.md), [evidence](reconnaissance/evidence/20261024-launch-time-stable-runtime.json). Actual042240-261146 game retryerrornull; sponsor reports loaded/stable,initialwaitstill>2s. Fourinitialowners plus3laterrevisions,6uniquecontents,total7instancesallACKed/drawn;0assetpartials/identity/decode/projectionfailures. Nativejobexit0/Shutdown0/noownedleft,normalgameexit,hooksrestored/unloaded,client/launcherchecks/proxyrestorePASS. Early-start path now corroborated in ONE actualgame,not universal/seamless/TRLclaim.
- CONFIRMED discovery->activation2.179857s->firstmatchinggamecomposition5.783051s;postactivation3.603194s. Rendererready56.558sbeforefirstdiscovery. Initial4nativeassetCPU+GPUadmissiontotal0.087958s,alladmittedby3.130240sfromdiscovery. DeviceinitoverlapdoesNOTeliminateasset-dependentfirstoutputdelay. Run129actual6.600scomparisonhasdifferentmodels;~0.82sdifferenceNOTcontrolledA/Bproof. Selectedpreparation62.547sincludesmenus,NOTmodelconversiontime.
- Returnedcohort5262matchinggamecompositions/5568auditrecords,304withoutship,1warmup/1reset,0bufferfail;noCPUdetailCSVsinPerformance. Sponsorstableappearanceobserved,NOTzeroomissionclaim. Sevenowners[KDD,FDD,FFF,FCA,KFF,KFF,FMS],sharedKFFcontent;lateunique5/6layermaterialrewritesremain,deferredblipnotfixed.
- Startupmemory21.79GiBphysical/36.48GiBsystemcommit;failedrun24.22/43.91. Moreheadroomconsistentwithpressurehypothesis,butchangedmodels/environmentandnosynchronizedpeaktelemetrymeanRun131allocatorcauseSTILLunresolved. No need blindlyreverttheearly-startpathorclaimmemoryfixconfirmed.
- Review/docs-only,noimplementation/configchange,newgame/GPUtest/helper/agent/stage/commit/push. Priorworkpreserved,HEADd40f8f2,indexempty. Artifactinventory17,210,529,459bytes<20GB. Exactnextengineeringaction(withauthority):profile3.603spostactivationthroughmaterialactivation/bootstrap/runtimefirstoutputusingcapturedassets;retainappearance/identity/fences,doNOTreopendiscoveryorclaimnativeuploadtakesseconds. Boundedmemorysamplingremainsusefulifallocatorfailurerecurs.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run132 system-memory cross-check

- [Run132](runs/2026-10-23-codex-system-memory-crosscheck.md), [evidence](reconnaissance/evidence/20261023-system-memory-crosscheck.json). Read-only comparison corrects interpretation:43.91GiB is SYSTEM commit,notSFC/RemixRAM. Failedrunphysical24.22/31.84GiB;priorSUCCESSFULgame000410-735623physical26.69/31.84GiB,commit43.46/47.84GiB. Failedstartupcommitonly0.45GiBhigher,physical2.47GiBlower. Highcommit alone doesNOTexplainfailure. Run131's memory-pressure-contributor STRONG HYPOTHESIS is downgraded to possible/unproven;allocatorfailure itselfremainsCONFIRMED.
- Host-readonly snapshot:32GiBphysical,16GiBpagefile,automaticmanagementfalse;pagefileusage339MiB/peak362MiB (postrun,notcrash). Systemcommit40.12/47.84GiB,availablephysical9212MiB. FLC-ownedWebViewchildren4.801+3.833GiBprivate (~8.63GiB);previousRun131rounded3.93+2.53 (~6.46GiB),growthsuggestionNOTleakproof. OtherappgroupsaccountforseveralGiB;noorphanedSFC/Remix/harness/Pythonprocessesfound. Noapptermination/settingschanges.
- Bothclienthashes/copiedproxyunchanged;noextraGPU/game/capture/test,source/configedits,stage/commit/push. Priorworkpreserved,HEADd40f8f2,indexempty. DoNOTattribute43.9GiBtoourassets,assertVRAMexhaustion,diagnoseFLCleakfromtwosnapshots,orclaimno transientharnessgrowthwithoutmeasurements.
- Exact next engineering action with implementation authority: add bounded systemcommit+ownedprocessmemory sampling around launch,menuidle,assetactivation andfirstoutput; compare long-idle/near-tactical startup using SAMEcapturedassets/settings,not anotherbroadcapture or speculativequalityreduction. Closing/restartingunusedFLC mayfreeheadroom ifsponsorchooses,but isNOTprovenrenderfix or prerequisite replacingstartupdiagnosis.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run131 first-game allocation failure

- [Run131](runs/2026-10-23-codex-launch-time-allocation-failure.md), [evidence](reconnaissance/evidence/20261023-launch-time-allocation-failure.json). Sponsor attempted Run130; actual010857-214073 game run failed before first returned ship. Native renderer/device ready, four fresh asset packets/prepared models, activation delivered, then pinned Remix CS thread reported `DxvkMemoryAllocator: Memory allocation failed` (4,423,680byte request). Hostexit1/ownedguardstop0/noownedleft; receiver rejected disconnected producer. Recovery-service/pool-layout messages are downstream failures, NOT proven root identity/protocol defects.
- CONFIRMED startup log43.91GiB/47.84GiB system commit used,24.22GiB/31.84GiB physical used; at failure runtime heap0driverallocated1857MB/budget11228MB. TotalVRAM exhaustion NOT established. STRONG HYPOTHESIS memory pressure contributes; OS/driver allocation cause and early-start causal relationship unresolved. Do NOT attribute this to20GBdiskcap, giantmodels, heap2alone, or remove safeguards/reduce appearance settings blindly. Prior Run130 also recorded concurrent synthetic memory failure; final sequential fixtures passed.
- Normalgameexit/client+launcherunchanged/proxyrestored confirmed by runner; gatecontroller8 explicitly `Target exited before controlled component removal.` Therefore controlled hook restoration/unload NOT demonstrated here. No new user-visible gameplay claim or startup-performance measurement. Runtime resultPARTIAL,not acceptance. Early startup remains implemented/offline-qualified,NOT game-qualified.
- Read-only investigation plus durable records only,no source/config change or new game/GPUtest. Read-only host memory inventory approved outside sandbox; unrelated processes NOT stopped. No active owned host/receiver/game left. HEADd40f8f2,indexempty,allpriorworkpreservedunstaged/uncommitted,nopush.
- Exact next action: sponsor frees memory by closing unused heavy applications or restarting Windows, then retries SAME default Performance multi-ship launcher. No automatic app termination, pagefile/driver/security change. If repeated with adequate headroom, isolate menu-duration vs near-tactical initialization using current captured assets before editing the rendering path. Preserve original files and all failed evidence.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run130 launch-time renderer baseline

- [Run130](runs/2026-10-23-codex-launch-time-renderer-baseline.md), [evidence](reconnaissance/evidence/20261023-launch-time-renderer-baseline.json), [mode/operating contract](reconnaissance/pipeline-modes.md). Sponsor requested costly comparisons OFF and renderer initialization at game launch. Performance now also skips native VB/IB/texture upload readback comparisons; Test retains them. Required schema/bounds/content/session/owner/fence checks remain.
- The SAME real 64-bit Remix/D3D9 host now starts immediately after copied SFC PID/path verification, before component readiness. Initializes devices/shared outputs/shaders, then sleeps without Presents or dummy geometry. One immutable104-byte session/PID/catalog activation loads the fresh scene after complete initial material publication. Replacement assets OFF only during empty idle; supported runtime config API enables them at activation. No Toolkit/OBJ/prepared-ship substitute or earlier asset discovery. Image/quality settings frozen at launch; menu-time edits require restart.
- 467PythonPASS, native build/loaded-light11/combinedGPU65PASS; final-source standalone Performance004135-988733 and Test004236-434695 both PASS,4owners/3contents/noassetpartials,steady595/600 and596/600,HUD/device/reset/normalexit/ownedcleanupPASS. Exact-source qualification and both read-only preflights PASS. No SFCgame launched this turn. Accepted/copy client and copied proxy SHA unchanged.
- Sub2s target STILL OPEN. Synthetic discovery->firstmatchedcomposition6.155s performance/6.481s test,activation->match3.337s/3.305s. These fixtures start renderer only~0.27s before discovery, NOT a menu-time performance measurement. 24asset-dependent bootstrapPresents/10mssleeps remain; do not report allstartup moved/removed. Idle cancellation/wrong-session rejection proved, but vendor teardown~13.2s; cancellation grace30s, owned guard285s. One concurrent suite/GPU allocation failure preserved; sequential reruns pass.
- Prior work preserved,HEADd40f8f2,indexempty,allchangesunstaged/uncommitted;nohelper/agent/push/securitychange. Generated artifacts16,789,906,111bytes<20GB at final inventory. No owned renderer/test process left. Earlier discovery,fighter-arrival reload blip,appearance tuning,replacement and CDD completion remain outside this change.
- Exact next action: sponsor repeats the familiar six-ship skirmish with the default Performance `tools/d3d9_proof/start_d3d9_multiship_session.ps1`; judge fresh-asset-to-matching-in-game-image, normal controls and initial copies, exit at two LOW beeps. Compare against Run129's6.600s actual game result; do NOT equate prep subtotal or synthetic clocks to user-visible improvement.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run129 actual performance startup

- [Run129](runs/2026-10-23-codex-performance-startup-runtime-review.md), [evidence](reconnaissance/evidence/20261023-performance-startup-runtime.json). Actual UTC000410-735623 run reviewed. Sponsor7–8s initial wait confirmed by instrumentation: collector discovery->prepare2.569s->hostlaunch2.695s->allinitialnativeadmissions6.270s->firstmatchinggamecomposition6.600s. Physicaldisplay/exactfirstengineavailability not measured; manifest tacticalpreparation6.859s separately.
- Remaining hostlaunch->firstmatchedoutput3.905s dominates, not included in old2.37s subtotal. Native4assetCPU+GPUadmissiononly0.140s. Runtime/device/bootstrap/material/first-output substage attribution still needed; don't claim RTX throughput or a specific vendor feature is the cause. Source still has24bootstrapPresents/10mssleeps; inspect/measure before removing.
- Performance policyactive; all8owners/5contentsACKed/noassetpartials, original4models drawn5340each,5307paired,123withoutship/0bufferfail. Auditstarts6.136s,so doesNOTcoverinitialload. Normalexit/hooks/ownedcleanup/client+launcherchecksPASSperrunner. Known00509843 finite7202; no new exception RE.
- Exact next action with implementation authority: offline native startup substage instrumentation using captures; total freshasset->matchingin-gameimage is acceptance clock, subtotals not substitutes. Earlier discovery and fighter-arrival blip fix deferred by sponsor. No new game/source/config changes, commits/push; prior work preserved,indexempty,HEADd40f8f2.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run128 performance/test modes

- [Modes/launcher](reconnaissance/pipeline-modes.md), [Run128](runs/2026-10-23-codex-performance-test-modes.md). Public multi launcher defaults Performance; `-Mode Test` retains bounded detailed evidence. Mode explicitly reaches native capture/host/receiver; essential source/live/epoch/fence paths remain. No appearance changes or earlier discovery.
- Historical asset-worker inventory scans/lock convoy removed: pregame snapshot + concurrent reservation/actual-commit ledger. Performance disables census/detail/lifecycle journals, duplicate light files, cohort snapshots, CSV/per-output lines; fresh packet/reference hashes protect reuse of validated decode. Shared lighting/current scene updates still work. Fixed protocol/correspondence audit buffers/final summaries retained, not confused with scene refresh limits.
- 463PythonPASS; native builds/light/shared-publication/persistent/receiver/combinedGPU tests PASS. Final GPUtest215402-299547 and performance215456-184002:4owners/3contents/all841draws,595/600vs596/600steady,Hud/device/exitPASS,noassetpartials. Performance CSVs absent/cohort0; native performance has no detail/light mirrors. Current exact-build qualification and both preflights PASS; client/proxy hashes unchanged.
- Sub2s target OPEN: fourasset complete identify+prepare2.395/2.371sperformance,2.690stest; one preflightinventory2.6s outsidegame, runtime/GPUstartup additional. No false speed claim. Late unique material reload still known. Exact next action: offline profile remaining essential preparation and native startup; earlier discovery deferred. Sponsor launcher available for comparison, not acceptance of the2s target.
- No SFCgame launched/helper/agent/commit/push; HEADd40f8f2,indexempty,priorworkpreserved,allchangesunstaged. Sandbox native mapping tests required approved outside-sandbox synthetic execution; no Windows security changes. See record for tools/reproducible commands, generated evidence and limits.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run127 pipeline diagnostics audit

- [Canonical audit](reconnaissance/pipeline-work-and-diagnostics-audit.md), [Run127](runs/2026-10-23-codex-pipeline-diagnostics-audit.md). Documentation-only inventory of essentials, safeguards, diagnostics and test policy in active ordinary-D3D9 multi-ship path. Audit IDs are not requirement IDs.
- Confirmed expensive historical-budget scans/lock convoy; several always-on diagnostics lack independent controls. Mixed dependencies include update-journal provenance, asset/material input files, source/live flags and shared-light capture. Do not disable those blindly. CSV/census/current-run walks/light mirrors are audit findings, not independently proven stall causes.
- Prior read-only profiling now recorded durably: four-model batch16.264s vs isolated inventory-snapshot2.148/2.100/2.057s,499 files byte-identical; one-time inventory2.362s additional. Not a production fix or end-to-end sub2s PASS. User defers earlier discovery until current loading meets target.
- No source/config/runtime changes, no game/helper/agent, staging/commit/push. Prior work preserved. Exact next action with authorization: implement correct session budget accounting off asset critical path, preserve safeguards/appearance, then profile initial batch and separate host startup. Audit lists optional evidence controls as proposed, NOT available today.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run126 actual parallel loading latency

- [Run126](runs/2026-10-23-codex-parallel-runtime-latency-review.md): completed actual 205121-223108 run. Sponsor reports loading worked but approximately17s is unacceptable. Four concurrent preparation workers CONFIRMED; initial identification0.278–0.443s, fullpreparation9.412–12.269s, renderer launch12.866s after firstdiscovery. No substage attribution yet; do not blame rendering effects or claim morethreads solves it.
- Six jobs/fivecontents/onealias; fifth firstoffered14.307s, sixth25.133s. Those are discovery times, not exact displayed appearance. Normalexit/unload/client/launcherchecks pass per runner. Noimplementation, compression, gameplay launch, staging, commit or push; prior work preserved.
- Exact next action: offline substage/CPU-vs-wall profile using these captured assets; isolate scene conversion/material binding/proof hashing/capacity checks before further optimization. No sponsor run needed for profiling.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run125 parallel preparation/initial batch ready

- [Run125](runs/2026-10-23-codex-parallel-preparation-initial-batch.md),
  [evidence](reconnaissance/evidence/20261023-d3d9-parallel-initial-batch.json),
  currentcontract/probe. Sponsor authorizedmultithreading+initialshipsbatch.
  4boundedworkers/64descriptors,duplicatecontentcoalesced,coordinator-onlycatalog
  mutation. Fullconversion/proofhashingoffcoordinator;deviceworkstillowningthread.
- Initialknownsetseals750ms/200msquiet,max2s;25spreparewatchdoginsideexisting
  workflow. OnemateriallibrarypublicationBEFORERemixstartup,thenexplicitnative
  initialcatalogGPUreadinessgate. No newSFC hook/ABI,earlierloaderdiscovery,
  appearancechange,suppression,stale-frameholdornewrendererarchitecture.
- 4x256MiBtemporarydiskreservationsunder20GB;resident/protocolboundsunchanged.
  Immutablegate/sessionmetadataavoidsparallelmanifestraces. Budgetinventory
  toleratesatomiclatest-lightnames. Workerjoin/cancelbeforemappingrelease.
- 456PythonPASS,actual4threadoverlaptestPASS,50nativewirechecks/arch,persistent18/
  arch,lightworker/loaded11/combinedGPU65PASS. Finalinitialfixture201728-165994:
  3asset/4owner,3overlappingprepares,all4drawn841times,one3layerinitiallibrary,
  mask15readybeforevisibleoutput,594/600steady,max17.794ms/no>50msGPUwaits.
  Batchready10.416sfromdiscoveryinthatofflinefixture,NOTproductioninstantloadclaim.
- Deliberatelatefixture201855-869087PASSsurvival/all4owners/595of600steady;
  oneadditionalmaterialrewriteand1439.768msstallremain. Late-reloadNOTfixed;
  lastnativeowner29.9sdiscoveryfromRun124stillrequiresearlierinventorywork.
- Exactbuildqualification/read-onlypreflightPASS;client/copy/proxyhashesunchanged.
  NoactualSFCrunthisturn. Artifactinventory13.465GB<20GB. HEADd40f8f2,indexempty,
  allworkunstaged/uncommitted,nopush;noactiveownedprocess/helper/agent.
- Exactnextaction:sponsorrepeatssixshipfixturewithFCA+duplicateKlingons,same
  start_d3d9_multiship_session.ps1;120sentry,normalplay/cameras,exitattwoLOWbeeps.
  Assessinitialcopiesappearingtogetherandlateloadsflickerseparately. Donotreopen
  provenownershiporclaimarbitrarymissioncoverage/formalTRLcompletion.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run124 all six ships;loading bottleneck

- [Run124](runs/2026-10-23-codex-six-ship-fixes-runtime-loading-review.md),
  [evidence](reconnaissance/evidence/20261023-d3d9-six-ship-loading-runtime.json).
  Actual194205-307246complete:all6owners/epochs,allACKed/drawn,FCAincluded,
  5residentcontents+1KFFalias,zerocontextmismatches/retirements/assetpartials/
  lookup/decode/projection/admissionfailure. Ownership/imagebudgetfixescorroborated.
- Sponsor:almost30stoallships,serialCLIloads,wholeRemixsceneflickersperload,
  originalSFCunaffected. CONFIRMEDsinglepreparer/fourlatematerialrewritesandfour
  outputwaits1.116–1.570s. Afterframe2000max15.366ms,no>50mswaits. SharedKFFalias
  addsNOmaterialrewrite. Allreturnedshipsinoneimageexplainswholecopyomissions.
- First4nativecaptures0/47/63/78ms;KFF5firstobserved20.672s,KFF6=29.906s.
  Last30sappearanceNOTsolelyconversioncost;currentrenderseamofferslateobjects
  late. End-to-endPythonpreparecostnotfullytimed;backend2–30msreadstage/0–4ms
  GPUadmissionexcludesimage/materialgenerationandreload. DoNOTmisreadselected
  preparation26.125sasconversiontime(itincludesmenus).
- Images217153856bytes/168images,retained105951816byteswithinbound. Normalexit,
  hookrestore/unload,renderer/ownedcleanup/client/proxy/launcherPASS. Paired5044/
  5411,365withoutship,notseamlessdeliveryPASS. Knownload/reloaddeficiencyopen.
- Read-onlyreview;onlydocs/evidencechanged. HEADd40f8f2,indexempty,priorwork
  preservedunstaged/uncommitted;nogamelaunch/helper/agent/commit/push.
- Exactnextaction:withauthorization,profilePythonpreparationandremoveglobal
  materialreloaddisruptionusingexistingcapturedbeforeanothergameplayrun.
  Earlierloading-timeassetdiscoveryremainsseparatelyunqualified. Do notreopen
  provenowner/geometrysharingorselectnewrendererjusttoavoidthisbottleneck.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run123 ownership/resources fixed offline

- [Run123](runs/2026-10-23-codex-shared-owner-and-resource-fixes.md),
  [evidence](reconnaissance/evidence/20261023-d3d9-shared-owner-resource-fixes.json),
  currentcontract/probe. Sponsor authorized shared-owner fix,image-limit removal
  andtestrestrictionaudit. Modelstage nowpreservesqualified nativecontext,
  rechecksship/link,andrejects ambiguous/no-context andstaleepochs safely.
- Scene-wide128MiB/256image testcaps removed across admission,game/standalone
  supervisors,qualification andownedjob. Useauthorized20GBdiskallowance/free
  spacewith32MiBevidencereserve;not20GBVRAM. Per-ASSET128MiBdecode/256resources/
  4096²,256MiBpending+resident,32owners/64revisionsremainexplicitformat/memory
  safeguards. Noappearancechange,originalsuppression orlimitlesscoverageclaim.
- Offline fixture delays stayoffline;normalworker stripsinheritedfixtureflags.
  Removedirrelevantcamera-recovery actioncues inmulti-ship. Leftoffset,exitcue,
  120sentrywait/90scapture/285stotal remain. Knownmaterialreload/~5sfirstload
  notfixed;earlierpreloadingstillnotimplemented.
- 448PythonPASS,13identitychecks/archPASS;actualrecorder3sharedowners/zerochoice
  mismatches+3negativeguardsPASS;M1/nativepersistent/lightworkerregressionsPASS.
  5ownedjobtestsPASS. ExtendedGPU193719-104356:3assets/4ownersincludingFCAalias,
  157271228imagebytes,144463338actualscratch>old128MiB,allACK/noassetpartials,
  zerolookup/decode/projectionfailure,595/600steady,Hud/state/resize/exitPASS.
- Exactbuildqualification/read-onlypreflightPASS;original/copiedclient/proxy
  hashesunchanged. NoactualSFCtestthisturn. HEADd40f8f2,indexempty,allprior/new
  workunstaged/uncommitted,nopush. Noactiveownedprocess;ignoredrawfixturesretained.
- Exact next action:sponsorrepeats6shipfixturewithFCAandduplicateKlingonsusing
  same start_d3d9_multiship_session.ps1;cycleeachintoview,playnormally,exitattwo
  LOWbeeps. Reviewownerassignment/FCAadmission,boundsandcleanupbeforefurtherwork.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run122 shared-owner cause CONFIRMED

- [Run122](runs/2026-10-23-codex-shared-visual-runtime-review.md),
  [evidence](reconnaissance/evidence/20261023-d3d9-shared-visual-runtime.json).
  Completed191630-707670:47censustuples/114287observations,zeroomitted,full120s.
  Sixnative ships,11epochs NOT11ships. Sponsor reports2distinctKlingonmodels,
  onemissingKlingon. Fourreturned instances:KDD/FDD/FFF/KFF.
- CONFIRMED actual two KDDships0x18FB37A8/0x18F84F88sharevisual0x18D676B8.
  Modelcallback enters with qualified secondshipowner5,butfind_by_visual chooses
  firstowner1;4482wrongchoices including later secondship epochs7–11. Missing
  duplicate never reaches persistentcapture;5renderretirements are bookkeeping,
  not proven nativeidentity change. No more discovery run needed for thiscause.
- FCAowner3captured but stillimagebudgetblocked:133335826/134217728bytes,
  115images. Priorinstrumentation didNOTfixthis. Separate from sharedownerbug.
- Normalexit,hookrestore/unload,rendererexit,launcher/original/copiedhashesPASS.
  PARTIALcoverage;41projectionrejects/268unpaired presentations andknownlate
  materialreload issues remain. No sponsor all-behavior acceptance invented.
- Only reviewdocs/evidence changed;no source/config/budgetfix or newgame.
  HEADd40f8f2,indexempty,allpriorworkunstaged/uncommitted;nohelper/agent/push.
- Exact next action:withauthorization,preserve validated incoming nativeowner
  through modelstage and reject ambiguous visual-onlyassignment;test sharedasset
  instances independently. SeparatelyauditFCAaccounting/dedup withinexistingcap.
  Earlierassetpreparation remains futureoptimization,not implemented.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run121 retry restored

- [Run121](runs/2026-10-23-codex-multiship-selection-timeout-recovery.md).
  Actual190828-113725timedout in selection before gate;zero ship evidence.
  Component hooks restored/unloaded but game remained open,so proxy rollback
  deferred. No game running at review;exact backup recovery completed and
  recorded in recovery.json. Historical PARTIAL result preserved.
- Fixed recovery eligibility for known recorded D3D9additive/multi transactions;
  all hash,path,liveprocess and ambiguity checks retained. Multi-ship gate wait
  now120seconds in both controller/runner,console instruction and manifest.
  Overall285seconds/capture90seconds unchanged;no renderer/identity/material fix.
- Startup11/fullPython442testsPASS;nativeworker qualificationPASS;standalone
  fixture191449-284367twoassets/592of600steady/HUD/state/resize/normalexitPASS;
  exact-buildqualification andread-onlypreflightPASS. All7criticalcopyhashes
  restored;original/clienthashesunchanged. No actual game launch.
  HEADd40f8f2,indexempty,prior work preserved,allchangesunstaged/uncommitted.
- Exact next action:same six-ship identity test,enter tactical scene within
  120seconds of setup message;normal two-low-beep exit request. Same launcher.
  Earlier preload investigation remains read-only suggestion,not implemented.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-23 Run120 full-window identity census

- [Run120](runs/2026-10-23-codex-full-window-identity-census.md),
  [probe](reconnaissance/d3d9-retained-multiship-probe.md).
  Sponsor authorized small full-window native identity observations. No ownership
  correction yet;actual shared-visual cause remains STRONG HYPOTHESIS.
- Multi-ship only:component-local27,680byte fixed table,256distinct native
  ship/visual/model/source/context/chosen-owner/guard tuples,repeat counters and
  first/last time/frame. Continues after120frame detail cap;no callback IO or
  allocation. Post-stop summary section<128KiB;overflow explicit PARTIAL.
- Production recorder synthetic test reproduces3native ships sharing1visual and
  2existing first-match context mismatches after9265ms/frame600. This confirms
  diagnostic coverage,NOT actual Klingon sharing. Portable9checks/arch and
  Python439testsPASS;M1 regressions,light observer and persistent testsPASS.
- Existing rendering/material/image settings and capture caps unchanged. No
  extra hooks or memory-field discovery. Image-output rejection and late-material
  reload stall remain separate limitations. Original ships remain drawn.
- Exact source/binary qualification refreshed. Standalone fixtures042843-170556
  and042921-889275:594/600 and600/600steady draws,two assets,Hud/scene/state/
  resize/recreation/normalexitPASS;read-only launcherpreflightPASS. Actual
  collector120updates/onecapture/retire/stopPASS. SeeRun120final evidence.
  Original/copied client and baseline proxy hashesunchanged. No SFC run this turn.
  HEADd40f8f2,indexempty,prior dirty work preserved;no stage/commit/push.
  No active gameplay/tool session needed after offline validation.
- Exact next action:repeat the six-ship fixture with three identical Klingon
  enemies,cycle cameras,and inspect the full-window census before fixing owner
  assignment. Same start_d3d9_multiship_session.ps1 launcher. FCA may still hit
  existing image budget;this diagnostic is not a six-ship display PASS.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run119 six-ship coverage PARTIAL

- [Run119](runs/2026-10-22-codex-six-ship-runtime-review.md),
  [evidence](reconnaissance/evidence/20261022-d3d9-six-ship-runtime.json).
  Larger completed run034948-568962. Sponsor:3of6displayed,initial flicker quickly
  settled;cycled ships initially offscreen;three identical Klingon enemies.
- CONFIRMEDfour captured owners:FDD/FCA/FFF/KFF;onlyFDD/FFF/KFFadmitted/displayed.
  FCA blocked by conservative image-output budget127,424,806of134,217,728bytes,
  NOTGPUmemoryexhaustion(resident60.7MB<256MiB). Ownercap32,nooverflow. Two repeated
  Klingon instances missing at capture/registry stage,not explained by image cap.
- Static first-match`g_owners.find_by_visual`at model observation can collapse
  different ships IFthey share a visual. STRONGHYPOTHESIS for repeated Klingons,
  actual sharedvisual tuple evidence absent. Do not declare sharing confirmed,
  assume four assets means four instances,or silently weaken identity guards.
 5454semantic rejections begin78.906s;visualreason2/modelreason12,not independently
  linked to missing initial ships. Capture/detailed CSV alone is not full census.
- Oct23follow-up:full native tuple CSV stops at2015ms/frame119;first Klingon
  capture9265ms/frame555. All raw asset headers/lifecycle/summary checked;onlyone
  Klingon ship/visual tuple retained. Movement/cohort evidence is downstream of
  owner assignment and cannot prove a collapsed identity. Shared-visual cause
  remains hypothesis. If needed,retain first-seen/changed identity tuples across
  the window,not a broad full-rate trace. No new gameplay/probe requested yet.
- Zero cohort lookup/decode/projection/admission failures.5227paired/5405records;
  initial82/69frame gaps coincide1.288/1.108sGPU waits(material reload known).
  Afterframe1000:4707paired/4711. Normalexit/cleanup/clienthashesPASS;40runtime
  commonobjects still unresolved. No source/config/budget change or new game.
- Only review records/evidence/HANDOFF changed;HEADd40f8f2,indexempty,all prior
  work preserved unstaged/uncommitted. No active session needed;no helper/agent.
  Exact next action:qualify repeated-owner association at existing semantic seam;
  then separately review image accounting/dedup. No replacement/material-cache
  implementation authorized by these observations.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run118 actual repair review

- [Run118](runs/2026-10-22-codex-multiship-delivery-runtime-review.md),
  [evidence](reconnaissance/evidence/20261022-d3d9-multiship-delivery-runtime.json).
  Actual run034547-144070:KFF/FCA captured/retained,5403/5401instance draws.
  Sponsor reports no noticed flicker despite aggressive testing.
- CONFIRMEDzero incomplete-cohort lookups and zero admission rejections.
  Raw audit5392paired/5410records;afterfirstmatch11missing/5403(0.204%),versus
  Run116692/5405. Ten early-settling misses,one later isolated miss(frame4383).
  Afterframe600:5132paired/5133. No>50msoutput wait(max27.491ms). Not literal
  zero-omission/universal/replacement PASS. One projection rejection remains.
- Persistent14394publications/7196offscreen,zero failed updates. Normalexit,
  restoration/unload/proxy/launcher/client hashesPASS. Images91.5MB<128MiB,
  samples91<120.40runtimecommonobjects unresolved atshutdown. Late material
  reload issue NOT exercised by this two-asset run;prepared caching is laterwork.
- Sponsor is running a larger fixture. Second034948-568962 exists but reports
  IN_PROGRESS/stageprepared/final_report_complete=false at inspection. Do not
  treat result.json existence as completion,modify code/config mid-run or clean
  active captures. No gameplay launch or source change by Codex during review.
- Only records/evidence/HANDOFF changed;HEADd40f8f2,indexempty,prior work preserved,
  no stage/commit/push/helper/agent. Exact next action:review larger run after
  sponsor completion and final report,including all owners,limits,stalls/cleanup.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run117 delivery repairs prepared

- [Run117](runs/2026-10-22-codex-multiship-delivery-repair.md),
  [evidence](reconnaissance/evidence/20261022-d3d9-multiship-delivery-repair.json).
  Sponsor authorized Run116 fixes. Complete cohort now precedes anchor notification;
  actual compositor closed-frame watermark replaces multi-mode2ms input cutoff.
  Legacy mode unchanged;no extra buffering,stale image hold or original suppression.
- One CPU asset future prepares immutable mesh/images;D3D9 creation remains on
  owning worker.256MiB pending+resident bound;shutdown drains future. Stage reason
  counters and asset timings added. No lighting/material/image/offset TOML changes.
- 434PythonPASS,new native45checks×2,legacy51/ingress142/shared9×2,persistent18×2,
  GPU history33×2,slot649,combinedpost65 and M1 regressions PASS. Final normal-material
  actual offline fixtures033707-223604 and033751-568413:595/600 and600/600steady,
  zero cohort lookup or admission failures,two assets ACKed,HUD/scene/state/resize/
  cleanupPASS. Native120update/onecapture/retire/stop PASS;read-onlypreflightPASS.
  Exact source/binary/config receipt current. No actual SFC test this turn.
- REMAINING BLOCKER:normal late material-list reload still stalls output about
  1.11–1.12seconds. Offline A/B033158-986947 skips ONLY late material publication:
  maximum20.296ms,no>50mswait. Marked negative diagnostic,cannot qualify normal
  appearance and unavailable in game runner. Source-tag review links reload to
  stopping/joining a1000ms watchdog (STRONG HYPOTHESIS for shipped-binary stack).
  Do not patch vendor runtime,drop materials or claim seamless late arrivals.
- Original/copied client hashes unchanged,baseline proxy restored. Six completed
  fixture generated copies recoverably archived493MB→41MB;raw evidence retained.
  Artifact inventory16.215GB<20GB. HEADd40f8f2,indexempty,all prior work preserved,
  all changes unstaged/uncommitted,no push/helper/agent. No active owned session.
- Exact next action:assess frequent-flicker repairs with existing multi-ship
  launcher if sponsor chooses,with explicit residual late-material pause;otherwise
  adjudicate a supported nonblocking material-binding approach before proceeding.
  Original replacement remains separate. Do not redo camera/pose discovery.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run116 flicker diagnosis

- [Run116](runs/2026-10-22-codex-multiship-flicker-diagnosis.md),
  [evidence](reconnaissance/evidence/20261022-d3d9-multiship-flicker-diagnosis.json).
  Actual offset run `20261023-024532-240443-in-game`:KFF/FCA/KFT all delivered,
  including fresh fighter; sponsor reports frequent flicker and disappearances.
- CONFIRMED692/5405 post-first-match returned-image omissions (12.803%),versus
  prior aligned655/5407 and accepted single-FCA3/5400.690 misses have no completed
  output record. Persistent poses continue:18293 publications,11094 offscreen,
  zero failed updates/destruction. Not evidence of geometry repeatedly unloading.
- CONFIRMED source-order race:anchor input becomes visible before full cohort
  publication;host consumes anchor then drops it if one exact-cohort read fails.
  STRONG HYPOTHESIS substantial frequent-flicker cause;exact counts uninstrumented.
 5162 accepted inputs,4718 live outputs,186 aggregate failed admissions;control-flow
  accounting bounds lookup failures258–444. Two-ms admission unchanged despite
  multi-ship GPU median10.405ms/p9516.171ms (single5.646/6.912).
- CONFIRMED65-frame gap3370–3434 with1073.464ms GPU query wait. Fighter first
  drawn3315;runtime warmup/material reload link STRONG HYPOTHESIS,not isolated.
  Eleven instance rejections/eight unprepared omissions remain unlocalized.
  No new source/config/rebuild/test session;diagnosis only. Cleanup/exit/hashes
  pass,source timing partial(2invalid/2snapshotmiss),40runtime objects unresolved.
- HEADd40f8f2,indexempty,prior Run113–115 work preserved unstaged. Only review
  docs/evidence changed;no stage/commit/push/helper/agent or active session.
  Exact next action:fix/test atomic cohort readiness with stage counters before
  another sponsor test;then address actual admission budget/late-asset GPU stalls.
  Implementation requires authorization;do not redo camera RE or start replacement.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run115 previous offset restored

- [Run115](runs/2026-10-22-codex-multiship-offset-diagnostic.md),
  [evidence](reconnaissance/evidence/20261022-d3d9-multiship-offset.json).
  Sponsor requests previousleftoffset toinspect copies without coincidentdepth
  interference,before optimizing/replacement. READY FOR SPONSOR OFFSET TEST.
- `tools/d3d9_proof/multi_ship.toml`:camera_left_distance15.897722721099854,
  exactacceptedFCA Run20261022-042653-754380distance. Samecamera-lefttranslation
  for ALLreturnedinstances,not per-model rescaling;sourceheight/scale/pose,
  lighting/material/image settings,originaldrawing unchanged. No newbuffer or
  suppression. Zeroalignedlayout is now historicalRun113/114,not nexttest.
- 433PythonPASS;host/receiver/addon strictbuild/nativeGPU checksPASS. Actual
  two-model offsetfixtures20261023-023729-602838 and023920-264420 yield581/600
  and550/600steadycohorts;offset matchesfloat32at bothends,HUD/scene/state/
  resize/recreation/cleanupPASS. Native-light sourcegate refreshed by actual
  offline tests;newmulti-ship receipt locks currentconfig/source/binaries.
  Read-onlypreflightPASS,client/proxyhashesunchanged;nogameplayed thisturn.
- Run114655post-startupmisses remain unresolved;movingcopies doesNOTfix them.
  No actualstability/replacement/TRLclaim. No helper/agent,newrenderer design,
  stage/commit/push. HEADd40f8f2,all priorunstagedwork preserved,indexempty.
  No activesession needed;do not hand-editqualificationreceipts or repeatRE.
- Exact next action:run`tools/d3d9_proof/start_d3d9_multiship_session.ps1`from
  established elevatedparent,two differentmodels,brieflybothvisible,keepalive,
  move/switchcameras normally,watchleftcopies andexitafterfinaltwoLOWbeeps.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run114 actual multi-ship overlay

- [Run114](runs/2026-10-22-codex-multiship-overlay-runtime.md):actualrun
  `artifacts/remix-runtime/runs/20261023-020135-192159-in-game`(UTCfolder,
  sponsor localOct22). FreshKFFowner1/rev1 andFCAowner2/rev2 loaded/retained,
  4757/4756instance draws. Sponsor:precise overlays,clipping-like surface conflict;
  unable to assess flicker. Original suppressionOFF,zerooffset.
- CONFIRMED5506paired-buffer records:4752matched,752unmatched,onewarmup/reset;
  97initialmisses,655latermisses. Mostisolated;NOTseamlessPASS. No invalid output,
  overwrite/resourcefailure/auditloss. Onebackendinstance rejection/oneunqualified
  input unlocalized. STRONGHYPOTHESIS coincident depth/coverage conflict,not
  isolated classicz-fighting. Unioncoverage is NOTnative ownerpicking/suppression.
- Actual two-model fresh aligned delivery demonstrated;presentationstability
  PARTIAL. Controller0,hookrestoration/unload,normalexit,hashes/proxy/configPASS.
  Pinnedruntime logs40undisposedcommonobjects atshutdown:unresolveddiagnostic,
  not a zero-leak claim. Images91.5MB<128MiB;92cohort samples<120;capturesbounded.
- Reviewonly this turn,no source/config/build/game changes. NewRun114+HANDOFF;
  priorRun113unstaged work preserved,HEADd40f8f2,indexempty,nocommit/push/helper.
  No runtime session required to resume. Do not redo camera/pose discovery or
  assume overlay conflict proves a texture regression or missing gameframes.
- Exact next action:inspect existing owner-specific suppression and compositor
  depth/coverage for the smallest controlled replacement test;do not implement
  broad geometry suppression or silently dismiss measured output omissions.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run113 multi-ship aligned overlay ready

- [Run113](runs/2026-10-22-codex-d3d9-retained-multiship.md),
  [contract](reconnaissance/d3d9-retained-multiship-contract.md),
  [probe/instructions](reconnaissance/d3d9-retained-multiship-probe.md),
  [curated evidence](reconnaissance/evidence/20261022-d3d9-retained-multiship.json).
  READY FOR FIRST SPONSOR MULTI-MODEL SFC TEST;not runtime/replacement/TRL PASS.
- Sponsor expanded generic fresh D3D9 retained ships to first replacement-or-
  overlay test. Selected **aligned overlay**,zero displacement,original ships
  underneath;no suppression. Test is **different models**,not “mixed race”.
  FCA-only diagnostic remains separate;do not silently broaden its selector.
- New default-off`SFC_D3D9_MULTISCENE=1`:existing persistent simulation registry
  publishes same-camera tracked-set frames;worker admits fresh supported assets,
  original images/material-only policy;one retained ordinaryD3D9 scene/onePresent
  through pinned Remix and existing paired GPU/D3D11 return. NoOBJ/MODgeometry/
  Toolkit mesh/SDKmesh/per-ship renderer processes. No30Hz source cap.
- Map107072bytes at15MiB−128KiB,NOT12MiB(source-timing occupies that region).
  32owners,8frame slots,64immutable asset ACK entries;whole-set hash binds return.
  Anchor is scheduling/light context,not native player flag or per-pixel owner.
  Coverage is union of qualified submitted instances;not owner-suppression proof.
  Native geometry hook remainsOFF. Existing transforms/addresses/ABI unchanged.
- CONFIRMED offline:431Python PASS;newwire29×2,persistent18×2,GPUbuffer33×2,
  slots649,combinedpost65;actual native120full-rate offscreen publications,one
  geometry capture,retirement/worker stop/checksum pass. Finaltwo-model fixtures
  `061042-924464` and`061206-530221`:568/600 and569/600 steady matching overlays,
  two different historical packet assets(FCA/RCA),late second admission after
  ≥90displayed outputs,material sublayer reload,unchanged native HUD/scene pixels,
  state/resize/recreation/owned cleanup. Synthetic poses,NOTactualSFC evidence.
- Asset backing45,271,248bytes conservativeCPU+GPU;images91,506,338bytes(<128MiB,
  above64MiBwarning);sampled full-cohort frames17/16(<120cap). All omissions
  retained separately from steady window;not zero-flicker/instant loading claim.
  Actualdeath/retired Remix pixel removal,arbitrarydeformation/alpha/effects,
  all-model/stress coverage remain unqualified. Keep ships alive firsttest.
- Source/copy client hashes unchanged`4D6576…320C29`;copied baseline proxy restored
  `E35E4E…44CAB7`. Read-only`run_return_game.py --multi-ship`preflight PASS.
  No active game/owned fixture/map/service needs preserving. Nine completed
  fixture generatedcopies recoverably archived under ignoredruntime archives;
  original source captures/assets/logs retained. Artifact inventory11,293,274,781
  bytes of20,000,000,000cap after compaction.
- HEAD remains`d40f8f230fc7504023e4a052c99a81b5a08ce6b4`;all Run113source/docs/
  tests unstaged/uncommitted,indexempty,no push/helper/agent. Exactfiles inRun113.
  New mode receipt`artifacts/d3d9-proof/multiship-tests/qualification.json`
  locks current sources/binaries/config. Rebuild/edits invalidate qualification;
  legacy source-locked receipts may need refresh before legacy launcher reuse.
  Do not rerun simulation/camera discovery,replace original assets,enable broad
  geometry logs or claim actual replacement from this aligned overlay.
- Exact next action:run`tools/d3d9_proof/start_d3d9_multiship_session.ps1`from the
  established elevated parent,enter a two-ship skirmish with different models,
  briefly show both then move/switch cameras normally,keep them alive and exit
  after final two LOW beeps;analyze fresh assets/cohort/cleanup before expanding.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run112 demo video linked

- [Run112](runs/2026-10-22-codex-readme-demo-video.md):sponsor-approved latestgood
  test video nowlinked viaREADMEthumbnail:https://youtu.be/NCYvT6ypXLY.
  CaptionFCA/additivecopy/360lighting;no videofileordesktopcaptureadded toGit.
- Documentationonly,source/runtime/configstate remainsRun111,c583248baseline.
  Sponsorauthorizescommit/push ofthisupdate;containingcommit identifiesit.
  Noactivegametest needed;nohelper/agent/newrenderingimplementation.
- Exactnextaction:defineboundedgeneric-asset/multi-ownerD3D9extensionusing
  existingcapture/registry,retainFCA diagnostics,thenpreparemixed-race/all-visible
  tests. Genericcoverage/originalreplacement/formalTRLremainNOTdelivered.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run111 publication checkpoint

- [Run111](runs/2026-10-22-codex-readme-pipeline-publication.md) accompanies the
  sponsor-authorized commit/push ofRun103–110reviewed source/tests/evidence and
  expanded [README](../README.md). The containingcommit supersedes historical
  "unstaged/uncommitted" status below;parent0fc1300. No newrenderingimplementation.
- README explains native32-bitsemanticdetours→boundedbridge/workerassets→64-bit
  ordinaryD3D9draws→Remixinterception→sharedGPUoutput/x86receiver→ReShadeD3D11
  in-gamecompositor;noOBJ/model-fileconversion orSDKmeshinput oncurrentpath.
  PreservesFCA-onlyscope,bufferedomissions,early-unloadcaveat andrecordingunknowns.
-425Python,native18×2registry/649slot/33×2GPUtests,bothread-onlypreflights PASS.
  Clientsunchanged. CurrentrepoPUBLIC verified;sanitizedbranch→masteronly,
  nolocalmaster/recoveryrefs/images/binaries/rawassets. Post-push verification
  receipt lives atignored`artifacts/publication/20261022-d3d9-checkpoint-receipt.json`.
- Noactivegametest/sessionrequired. Use currentHEAD/remoteSHA to identifythis
  publishedcheckpoint,notanyhistoricalruntime-onlyqualificationreceipt. A fresh
  clone needspinneddependencies/ownedcapturefixtures/localpaths/nativeGPU gates.
- Exactnextaction:define boundedgeneric-asset/multi-ownerD3D9extensionusing
  existingcapture/registry,retainFCA diagnostics,thenpreparemixed-race/all-visible
  tests. Genericcoverage/originalreplacement/formalTRLremainNOTdelivered.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run110 generic-model coverage next

- [Run110](runs/2026-10-22-codex-model-selection-scope-review.md):sponsortried
  Romulan,noextraimage;asksaboutfullmodeltest. CONFIRMED currentselector hard
  filters`assets/models/fca/fca.mod`,uniquematchingownerandcontentrebindonly.
  Notactualplayerflag. Native32-ownerregistry != multiassetD3D9displaybackend.
- Latest045558-548894/045744-572970 noqualifiedimagewithin30s,noselection;
  normalgameexit,controlledunloadNOTconfirmed. Subsequentempty-poolanalysis
  errornotgeometryevidence. FixedFCAexclusionstrongexplanation;noRomulanformat
  failureconfirmed. Do NOT repeattransform/cameradiscovery orblameRemixformat.
- Run109correctedbufferresults remain valid below;noadditionalrenderingchanges
  thisreview. Source/configunchanged;Run110/HANDOFFonly,allpendingunstagedon
  0fc1300,indexempty,nocommit/push/helper/agent/newruntime.
- Exactnextaction:defineboundedgenericasset/multi-ownerD3D9extensionusing
  existingcapture/registry,retainingFCA diagnostics,thenpreparemixed-race/all-
  visible-shiptests. RemovingfilenamefilteraloneisNOTthemultiassetimplementation.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run109 actual buffer greatly improved

- [Run109](runs/2026-10-22-codex-buffered-runtime-comparison.md),
  [evidence](reconnaissance/evidence/20261022-buffered-runtime-comparison.json).
  Sponsor:unrecorded run stable/minor camera-LOS flicker;NVIDIArecorded run no
  noticed flicker. Both actual correctedbuffer runs,samebuild/runtimeconfig.
- CONFIRMED:first042446-5650575382paired/24missing;second042653-7543805395/5.
  Zerooverwrite/invalid/retired/resourceerrors;stableowner2/rev2,retainedasset.
  Constant alternateframe regression fixed inactualSFC;notzero-omission PASS.
- Offeredinput→completionmedian10.620→6.854ms,p9514.179→8.119ms;sourcelead
  ~15.2msandhistoryage~16.66msunchanged. Querysleep~540→543us,not evidence of
  improved timer granularity. These CPUelapsed intervals are NOTGPU-only time.
  Recordingstate sponsorreported;causalityunresolved. GPUclocks/scheduling/warm
  state/gameplaydifferencespossible,SPECULATIVEmechanisms;notmeasured.
- Firstnormalexit/hash/proxyPASS,butcontroller8,controlledunloadNOTconfirmed.
  Secondcontroller0,hookrestoration/unload/nativeworker/persistentstop/normal
  exit/clienthashesPASS. Secondtwoassetscaptured/transferred,14388poseupdates,
  no failures;no reload evidence. Noactiveownedprocess;newlaunchfreshsession.
- SecondgeneratedinputsrecoverablyZIParchived/rawretained;firstpartialleft
  untouched. Artifacts12.716GB<20GB. Source/configUNCHANGEDthisreview. Only
  Run109/evidence/HANDOFFadded;allpendingworkunstagedon0fc1300,indexempty,
  nocommit/push/helper/agent/newgame. No recordingmedia copied into repository.
- Do NOT require NVIDIArecording asfix,claimcausalproof/seamless/formalTRL,
  treatmissingnativeunloadreceiptasrendering-evidenceinvalidity,orredoidentity/
  assetdiscovery. OriginalshipsON;boundeddefault-offbufferandallcapsunchanged.
- Exactnextaction:localize residual readinessmisses using existing worker
  input/output timestamps before another codechange or sponsor runtime request.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run108 ownership fix READY FOR RETEST

- [Run108](runs/2026-10-22-codex-buffer-ownership-fix.md),
  [contract](reconnaissance/synchronized-buffer-contract.md),
  [probe](reconnaissance/probes/D3D9-SYNC-BUFFER-001.md),
  [evidence](reconnaissance/evidence/20261022-buffer-ownership-fix.json).
- CONFIRMED offline reproduction ofRun107:early-ready fixture041110-375397
  298/600draws. Corrected buffered READY-image protection plus independent
  worker GPU-read fence completion;no wait/contextlock/extraimagebuffers.
  Game thread Signal only;worker polls device-child fence,never immediatecontext.
  Explicit child mode propagation required;intermediate041648hadwrongpolicy,
  retained as intermediate NOTqualified final. Unbuffered path unchanged.
- Final early041830-729796589/600,late041923-373411588/600,bothzerooverwrite,
  workerrelease590/589,threeowner/revision epochs,exactnativeHUD/scene pixels,
  state/disable/resize/normalfixtureexitPASS. Unbuffered042011-310157595/600.
 425Python,649nativeslotchecks,33actualGPUchecks eachx86/x64 PASS. Both-phase
  source/binary/config gate andboth launcherpreflights PASS. Details inRun108.
- Does NOT establish zero omissions,seamlessSFC or physical latency. Actual
  correctedbuffer SFC gameplay PENDING;Run107 failure remains historicalfact.
  Device-removal guard notactualfaultinjected;unsupportedfences omit effect.
  Actualdeath/multiobjectdisplay/firstlaunch/vendor40warning remain as before.
- Exactsourcefiles inRun108. No semantic ABI/hook/light/material changes;
  originalshipsON,diagnosticgeometryOFF;oneframe/50msexpiry andallcapsunchanged.
  Conservative116,121,600GPUbytes;artifact12.606GB<20GB. Fivegeneratedsets
  recoverablyZIParchived,rawretained. Clients/proxyhashesunchanged/restored.
  Noactiveownedprocess/session;newlaunchfreshIDs. Allprior/newworkunstaged,
  indexempty,HEAD0fc1300,nocommit/push/helper/agent.
- Do NOT remove GPU ownership fences,reintroduce READY overwrite inbuffered
  mode,only forbid overwrite without completion retirement,or certifybuffer
  fromshort-lead alone. Do not redo position/assetdiscovery orappearancework.
- Exactnextaction:sponsor runs `tools/d3d9_proof/start_d3d9_buffered_scene_session.ps1`
  ONCE,freeformcamera/movement,keepbothalive,normalexitfinaltwoLOWbeeps;then
  review actual flicker/control feel andpaired/cleanup evidence beforeexpansion.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run107 buffered runtime REGRESSION

- [Run107](runs/2026-10-22-codex-buffered-runtime-regression.md): actual buffered
  run040533-028542 ended early by sponsor:constant flicker. Do NOT recommend
  another unchanged buffered test. Run106 READY means offline preparation only.
- CONFIRMED:215paired/215withoutship,206overwrites,428paired/missing status flips
  across430usableauditrecords. Identity stable,zero retired/invalid/resource
  failures;no asset reload evidence. Maxsavedage19.206ms;no age-cap explanation.
- STRONG HYPOTHESIS supported by code/counters:two-slot latest-wins writer
  overwrites deliberately retained next-frame output while other slot awaits
  GPU-read completion. Offline short-lead test missed early-ready phase. Keep
  fences,exact-frame matching andoriginaldrawing;do not solve by stale hold.
- Normal process exit/client hashes/proxy restoration confirmed;controlled
  hook unload NOTconfirmed(controller8/earlyexit,missingnativefinalsummaries).
  Noactiveownedprocess. Source unchanged this review;Run107/HANDOFFonly added.
  Everything remains unstaged/uncommitted on0fc1300,indexempty,nopush/helper.
- Exact next action:standalone early-ready/pending-GPU-lease reproduction,then
  bounded slot-ownership correction coveringearly/late delivery before another
  sponsor run. Simple no-overwrite can still dropalternateframes;not sufficient.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-22 Run106 synchronized buffer READY

- [Run106](runs/2026-10-21-codex-synchronized-buffer-implementation.md),
  [contract](reconnaissance/synchronized-buffer-contract.md),
  [probe](reconnaissance/probes/D3D9-SYNC-BUFFER-001.md),
  [evidence](reconnaissance/evidence/20261021-synchronized-buffer-prepared.json).
- Default-off one-adjacent-frame history pairs saved full native scene/HUD/depth
  with its exact returned ship sequence/camera hash. No old pixels on a new
  scene, prediction, Reflex, original suppression, new hooks or appearance work.
  One frame intended;50ms hard expiry, not target delay. Missing ship output
  leaves advancing saved original scene; invalid/disconnect/disable flushes.
- CONFIRMED offline:424Python tests;23GPU checks each x86/x64;native build and
  separate buffered/unbuffered qualifications/preflights PASS. Final buffered
  fixture035401-772393:593paired,4withoutship,4warmup,1reset,602records,
  zero failed/dropped;native scene/HUD exact;state/disable/resize/exit safe.
  Scene age median16.965ms,p9517.459ms,NOTphysical latency measurement.
  Unsupported resize/recreation may need fresh session;no auto-recovery claim.
- Sponsor concurrent actual unbuffered run034936-435486 normal,5378drawn/3stale,
  clean exit/unload/restoration;reported no camera-model reload delay. Useful
  persistent-path result,NOTnew buffered gameplay proof. Actual buffered SFC
  continuity/control response still PENDING;no seamless/formalTRL claim.
- Exact file list/commands inRun106. New files include synchronized_frame.h,
  scene_frame_buffer.h,audit decoder/qualifier,GPU/Python tests andlauncher.
  Native pose/identity/geometry sources unchanged;diagnostic geometry hook OFF,
  original ships ON. Registry32owners;displaybackendstilloneplayerfixture.
  Actual destructor4158C1 still untested;vendor40warning/firstlaunchlimits remain.
- ExtraGPU33,177,600bytes,conservative total116,121,600<128MiB;audit8192records.
  Four fixturegeneratedsetsZIParchived recoverably;raw retained;artifacts12.48GB
  <20GB. Clients unchanged,proxyrestored,noactiveownedprocess/session. No helper,
  agent/stage/commit/push. PriorRun103–105andnewchangesallunstagedon0fc1300.
- Do NOT redo pose discovery, discard resident assets on camera absence, use
  current-Present equality to reject intentional N−1 pairing, overwrite the
  unbuffered qualification withbuffered proof, or imply SFC buffered success.
- Exact next action: sponsor runs `tools/d3d9_proof/start_d3d9_buffered_scene_session.ps1`
  ONCE,freeform play/camera switches,keepbothalive,exitfinaltwoLOWbeeps;then review
  buffer provenance,visible continuity/control feel and cleanup before expansion.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run105 bounded efficiency pass READY

- [Run105](runs/2026-10-21-codex-bounded-delivery-efficiency-pass.md),
  [evidence](reconnaissance/evidence/20261021-bounded-delivery-pass.json).
  Sponsor authorizes ONEimproving pass,then move on,not endless Remixpolishing.
- Existing recorded audit/source/input joins support deadline misses,NOTasset
  reload. Largest96audit-mismatch cluster1.583s is NOT visible-gap duration;
  latercompositormaydraw. No positionrediscovery or newgame needed for diagnosis.
- Implemented one MRTworkerpass combining SAME nonneutral colourgrade and
  depth-sentinel ownercoverage;no appearance/pose/lifetime/framecheckchanges,
  no stale-camera hold. Neutralgrade retains existing coverage-only path.
  No new texturepool or API/architecture. Exact files/commands in Run105.
-415Python PASS,new65actualGPU checks EXACTcolour/alpha/owner/sentinel at1920,
  nativebuilds/light/persistentworker requalified PASS. Eight timestampbatches
  median45.595->38.368us,15.85%less THISsmallstage,NOTwhole-renderer speedup.
  FinalactualRemixfixture031459-406014595/600delivery,state/resize/exitPASS,
  ACK3/reject0;overallfixture deliveryUNCHANGED,no fewerSFCblips claim.
- Firstlaunchshortbudget NOTfixed;deathhook/multiobjectdisplay/vendor40warning
  remain. PS5UTF16testlogfixedexplicitUTF8;archiveusedmodernpwsh,notsecuritychange.
  BothfixturesgeneratedcopiesrecoverablyZIParchived/rawlogsretained;clients
  unchanged. No active ownedprocess. OfflinepreflightPASS;noSFCgameplaythisturn.
- Allprior/newsource/docsunstaged/uncommittedon0fc1300,indexempty,nopush/helper/
  agent. No active mapping/session must survive restart;newrunnerfreshIDs.
- Exactnextaction:sponsor runs `tools/d3d9_proof/start_d3d9_persistent_scene_session.ps1`
  ONCE,samecamera/movementcues,exitfinaltwoLOWbeeps. Reviewbetter/same/worse,
  continuity/timing/safety,thenmoveonperdecision;doNOTstartanotheroptimization
  loopwithoutapproval orpromote this toseamless/replacement/formalTRL PASS.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run104 residency CONFIRMED, gaps remain

- [Run104](runs/2026-10-21-codex-persistent-scene-runtime-review.md) reviews actual
  runs025117-824436(first,no image) and025321-515918(second,working/manycamera
  swaps,briefreturngap). Sponsor asks seamless feasibility;diagnosis/docs only.
- CONFIRMED second:2persistent owners,14396poseupdates/publications,0failures/
  rejections,2captures/transfers TOTAL,generation1retained,zero rebinds. No
  visibility-triggered model unload. Counter7197offscreen_updatesalsoincludes
  later-visible-this-frame objects;NOTindependent invisibility measurement.
-5174drawn,136stale,33expiredinputs,47unqualified;sourceinvalid2/snapshotmiss6.
  Normalgame/rendererexit,controller0,controlledunload/workerstop/config/proxy/
  clienthashesPASS. Actualdeathhooknotexercised;vendor40warning remains.
- First actually generated1655outputs,but0drawn/1507stale;availableleadmedian
  3.6223msvsGPUoutput5.9585ms,strongtiming-budgethypothesis. Aborted30sprep;
  process exited beforecontrolledunload(controller8),native summariesmissing.
  Not missing-model proof or cleanupPASS. Raw partial results preserved.
- Secondlead15.4ms,GPUmedian9.442ms/p9512.727ms/max22.579ms;registrytwo-owner
  mean4.6247us/max63.3us. Notcontrolledbenchmark or measuredcamera-returndelay.
  Remaining briefgapSTRONGHYPOTHESIScurrentcamera/frameadmission/delivery,NOT
  confirmedassetreload. SeamlessruntimeNOTPASS;noformalTRL/replacementclaim.
- Only Run104/HANDOFFmodified this review;Run103source remains as-is,unstaged/
  uncommittedon0fc1300,indexempty,nocommit/push/helper/agent/newgame.
- Exactnextaction:join existing source/input/output/audit timestamps around
  camera-state changes to isolate residual delivery/readiness mismatch and
  first-launch budget BEFORE scheduling changes or another gameplay request.
  DoNOTrepeatpositiondiscovery,displayold-cameraimages,disablelifetimechecks,
  inferregistryfailurefrombriefpixelgap,orhidefailurewithlargertimeoutalone.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run103 persistent scene READY

- [Run103](runs/2026-10-21-codex-persistent-scene-implementation.md),
  [contract](reconnaissance/persistent-scene-contract.md),
  [probe](reconnaissance/probes/PERSISTENT-SCENE-001.md),
  [evidence](reconnaissance/evidence/20261021-persistent-scene-prepared.json).
  Clean starting commit0fc1300;implementation authorized,not another proposal.
- Implemented fixed32-entry living registry, retained geometry/asset revision,
  simulation-derived full pose, per-qualified-scene-frame publication with NO
  fixed-Hz pose cap. Existing diagnostic log sampling is not publication rate.
  Visibility no longer retires registered living owners. Initial backend still
  displays one FCA player-fixture ship,not32ships or a native-player-flag claim.
- Pose from getter00419DD2/base00413B34 arithmetic:base+34/+38/+3C,8192-period
  angle composition,additional+980matrix,+E6/+EA/+EEtranslation. Native trig
  tables used. Double-read/finite/affine checks and actual supplied+6F4admission
  oracle. NEVERpoll shared manager as retained ship pose or call game getter.
- New default-off destruction hook004158C1 before teardown;static5-byte MOV
  prefix and deleting-wrapper/free chain verified. Existing register/flags/
  FPU/SIMD preservation/trampoline reused; actual destruction invocation still
  runtime-pending. Invalid links/model/LOD quarantine. No disabling lifetime
  checks,holding old camera frames or fabricated fresh light timestamps.
- Source protocol2,existing ordinaryD3D9->Remix->GPU->game return path retained.
  Current wrapper provides camera/world-directional bank;derived light context
  preserves original bank owner/model and capture time. Original drawing ON,
  diagnostic geometry hook OFF,all visual settings unchanged. No modelOBJ.
-415Python tests PASS,x86/x64registry18each;native realworker120synthetic
  offscreenframes,onecapture/generation,120publications,explicitremoval/no stale,
  stop/join PASS. One-owner timedupdate~2.28usmean/6.6usmax,NOTgame benchmark.
  Actual v2GPUfixture010604-302271595/600,ACK3/reject0,state/resize/exitPASS.
  Earlier010339failed stalev1receiver;rebuiltrepeatPASS,partial retained.
- No SFC gameplay this turn; seamless camera transitions/current full rotation,
  actual death/destructor coverage and multi-object display remain pending.
  No aggregate gate/TRL claim. If no qualified current-camera wrapper exists,
  no fresh frame is fabricated. Vendor40shutdown warning remains unresolved.
- New launcher CheckOnly/native qualifications/builds/PS5parsers/diffcheckPASS.
  Both clients4D65761D...20C29unchanged. GeneratedfixtureinputsrecoverablyZIP
  archived with hashes;rawlogs retained. No active game/ownedworker/renderer.
  No session/channel survives restart or is needed;new runner creates fresh IDs.
- Files changed exactly in Run103;all current changes unstaged/uncommitted on
  0fc1300,index empty,no helper/agents/commit/push. Earlier Run101/102state is
  historical. Do NOTrepeat position discovery,remove freshness/death validation,
  use old camera-recovery runner or infer multi-object success from registry32.
- Exact next action:run `tools/d3d9_proof/start_d3d9_persistent_scene_session.ps1`
  in familiar FCA two-ship fixture;follow moving own/enemy camera cues and exit
  at twoLOWbeeps. Review persistent summary,asset/identity continuity,frame
  timing,reported blips,cleanup/hashes BEFORE extending multi-object rendering.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run101 offscreen updates CONFIRMED

- [Run101](runs/2026-10-21-codex-offscreen-position-runtime-review.md). Actual
  `artifacts/remix-runtime/runs/20261022-001430-318823-in-game`;sponsor reports
  much faster,still blips. Review only,no code change/new run/formal gate claim.
- CONFIRMED direct external ship-local position changes INSIDE three selected
  render-observation gaps:24/28/94stable samples across1.202/1.419/4.725seconds,
  all distinct base positions ANDcached translations. Same seeded ship/visual/
  model checks,no quarantine. E6additional translation stayszero;true varying
  base inputs+34/+38/+3Cand+9C4cachewere ALSO recorded. Automatic criterion
  wrongly used E6alone as total position,so raw automated PARTIALis retained.
  No duplicate test needed;correct interpretation from existing data.
-3741stable/21changing-during-read rejected;no error/saturation,worker joined/
  handle closed. No recorded FCAoffer inside these windows;source invalid2/
  snapshot_miss4remain,not exhaustive no-render proof. Cache/base can differ
  slightly during update phases;not atomic pose snapshots. Native generation/
  removal/full rotation remain unqualified. No probe data feeds renderer yet.
- Actual normal game/renderer exit,controller0,hook restoration/component unload,
  hashes/config/proxy restore NOWCONFIRMED.4835draws,75stale,39expired admissions,
  ACK4/reject0,0light omissions. Sponsor faster/blips not assigned a numeric cause.
  Initial additive preparation5.922s;48.375sselected timer is broader start clock,
  NOT asset-conversion duration. Raw95.52MBpreserved,no cleanup/promotion.
- Changed only Run101record/HANDOFF;diff check PASS. HEADd29111f7,index empty,
  prior/new changes unstaged/uncommitted,no helper/agent/commit/push.
- Subsequent sponsor commit authorization:[Run102](runs/2026-10-21-codex-d3d9-checkpoint-commit.md)
  checkpoints accumulated Run69–101source/tests/curated evidence.410tests and
  read-only preflight rerun PASS;generated/game assets excluded,no push. Resolve
  containing checkpoint via `git log -1 --format=%H -- docs/runs/2026-10-21-codex-d3d9-checkpoint-commit.md`;
  prior unstaged status above is historical once that commit succeeds. Technical
  limitations and exact next action unchanged;this is not a gate-PASS commit.
- Exact next action:correct pose contract/analyzer total-position interpretation
  using existing base/cache captures,then qualify persistent lifetime/full pose
  consumption;do not rerun identical camera test or simply disable retirement.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run100 offscreen position probe READY

- [Run100](runs/2026-10-21-codex-offscreen-position-probe-preparation.md),
  [probe](reconnaissance/probes/OFFSCREEN-POSITION-001.md),
  [evidence](reconnaissance/evidence/20261021-offscreen-position-prepared.json).
  Sponsor go authorizes targeted position/visibility test,not another speed-only
  run. No actual game run here,no lifetime fix or formal TRL/gate claim.
- Exact original-PE12anchors confirm getter00419DD2FLOAT32ship+E6/+EA/+EE
  source and ship+9C4render cache. New default-off EXTERNAL read-only worker,
  process access0x1010,path-verified copied PID,current fresh captured ship/visual/
  model checks,double reads. NO remote getter/calls,writes,new hook or ABI change.
  Shared manager+6F4NOT polled. Same-vtable pointer reuse/lifetime still unproven;
  no diagnostic sample drives renderer. Epoch retirement unchanged intentionally.
- Two ships,<=20Hz each,120sreader max,2700rows/ship,8MiBdetail;existing90sformal,
  five-minute workflow/32MiBlog/128MiBimages/20GBaggregate. Read/identity failure
  quarantines track;worker joins before read handle release. Existing geometry
  hook OFF,original drawing ON,all visual settings unchanged.
- `OFFSCREEN-POSITION-001.jsonl`+worker summary capture raw position/cache/
  rotation comparison and external QPC. Analyzer joins conservative interior
  render gaps from same-session source timing/lifecycle;requires3changing stable
  positions and zero missing-ship render offers. Constant readable memory doesn't
  pass. Positive result is offscreen UPDATE observation,NOT generation/death or
  allocation-safe lifetime proof. Detailed schema and safety limits in probe.
-410Python tests PASS,12new external-reader/worker/QPC tests,exact12PEanchors,
  native light/lifecycle worker reruns PASS;no new native build. Existing actual
  D3D9/Remix standalone replay115840-152608595/600delivery,ACK3/reject0,
  invalid0/unqualified0,state/resize/cleanup PASS. Vendor40warning persists.
  PS5parser,NEWlauncher CheckOnly,diff check PASS. Both clients4D65761D...20C29
  unchanged. Fixture generated copies recoverably hash-verified ZIP archived;
  raw evidence retained,11.951GB/20GBartifacts. No active game/owned worker.
- Exact files in Run100. HEADd29111f7,index empty,all prior/new changes unstaged/
  uncommitted;no helper/agents/commit/push. Do NOT use old camera-recovery script
  for this new question,turn off retirement,show cached poses,or infer fresh
  rotation/lifetime from readable cache. Initial load/actual unload remain open.
- Exact next action:sponsor runs `tools/d3d9_proof/start_d3d9_offscreen_position_session.ps1`,
  accelerates OWNship at15scue,leaves it moving while enemy camera is selected
  at25/60s,returns at40/75s,keeps both alive and exits only after two LOWbeeps;
  analyze position changes inside gaps before implementing persistent tracking.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run99 offscreen evidence review

- [Run99](runs/2026-10-21-codex-offscreen-position-evidence-review.md). Sponsor
  asks to check existing short camera breaks,no implementation/new run authorized.
  Run98prepared build remains intact;no formal gate change.
- CONFIRMED Run97FCA2→3andKFF1→4→5fresh packet ship/visual/model/manager/source/
  caller/list/base addresses SAME across our epoch changes. FCA stationary;
  moving KFFtranslation changes across1.063s and14.906s detail gaps. Our tracker
  retires via `retire_before(frame-2)`,NOT native destruction. No evidence SFC
  actually changed persistent identity. Address continuity isn't lifetime proof.
- STRONG HYPOTHESIS same ship persists and offscreen simulation/position updates
  continue. Existing collector has ZERO fresh missing-ship samples within those
  retired intervals;other ship keeps producing55/57/887offers. Thus before/after
  displacement supports sponsor's explanation,not direct continuous offscreen
  sampling. Offscreen drawing still SPECULATIVE and separate.
- Existing mapped ship getter00419DD2builds cache+9C4from translation+E6/+EA/+EE
  and rotation+92A/+92E/+980;render hands it to006AA550. Static candidate only:
  field formats/freshness/lifetime-safe offscreen reads not qualified. Manager
  +6F4is SHARED contextual state across both ships;do not poll it as a retained
  per-ship pose. Do not invoke getter from worker or assume cache updates offscreen.
- Docs only:Run99,this HANDOFF. Diff check PASS,HEADd29111f7,index empty,prior/new
  changes unstaged/uncommitted,no game/build/helper/agent/commit/push. Existing
  Run98tests/qualifications remain historical valid for unchanged code.
- Exact next action:qualify already mapped ship-local position/rotation source
  and lifetime protection from existing exact getter/setter evidence before
  designing any bounded offscreen probe;no repeat same-path gameplay capture.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run98 fast recovery offline READY

- [Run98](runs/2026-10-21-codex-fast-recovery-shared-lights.md),
  [evidence](reconnaissance/evidence/20261021-fast-recovery-offline.json),
  [amended contract](reconnaissance/d3d9-owner-rebind-contract.md),
  [probe](reconnaissance/probes/D3D9-CAMERA-RECOVERY-001.md). Sponsor go authorizes
  measured delay reduction;no new SFC run or formal gate claim.
- Dedicated external recovery worker exclusively drains fresh asset transfers,
  reuses validated decoded packets,stages new-owner lights BEFORE rebind request.
  Original native captureQPC carried via fixed shared-memory light cells,then
  existing Remix light adapter;no serial main50ms/recovery100ms/light100ms/file
  reader10ms handoff. Diagnostic files retained but not delivery dependencies.
  Existing16MiB current-user mapping,default-off explicit shared mode;no new
  detour,ABI change,30Hz cap,appearance settings or original suppression.
- Native render callback only adds QPC to fixed queue;worker publishes raw before
  files. Renderer rejects already-old input before GPU work/currentFrame+<=2ms
  offered age,not a guaranteed total render deadline. Freshness/identity/retirement
  checks retained,no old-light or stale-pixel fallback. Worker join precedes unmap;
  failed join forbids freeing its mapping. Exact changed files in Run98.
- CONFIRMED synthetic first-new-epoch→first-exact-matched-Present improved from
 66.11/66.25ms to33.19/33.10ms,repeat33.24/32.70ms. Actual ordinaryD3D9/Remix/
  GPU/x86receiver/proxy replay twice594/600delivery. Final782inputs,invalid0/
  unqualified0,ACK3/reject0,2stale/3light omissions retained,expired0. State/
  resize/recreation/owned exit PASS. Not camera/photon timing;synthetic binding/
  lights do not measure real SFC discovery delay. Game improvement still
  STRONG HYPOTHESIS,pending sponsor run—not "instant return fixed".
-398Python tests PASS,x86/x64 ingress142+owner/admission51+shared-light9+
  observer17checks each PASS. Dedicated capture/Direct64builds PASS,actual shared
  native worker/QPC/stopped-before-unmap,normal/tuning/lifecycle worker PASS.
  Actual Relay dedicated-worker ownership/decoded-transfer reuse PASS.
  PS5CheckOnly and diff check PASS;additive receipt requires fast-path evidence.
- Final fixture `artifacts/remix-runtime/runs/20261021-112631-606560-return-fixture`;
  first `20261021-112219-768773-return-fixture`. Generated copies recoverably ZIP/
  decompression-hash verified,raw logs/packets retained.11.942GB/20GBartifacts.
  Both clients4D65761D...20C29 unchanged. No active game/owned renderer/helper/
  agents. HEADd29111f7,index empty,prior/new changes unstaged/uncommitted.
- Still open:real game camera-return latency,Run97controlled-unload failure,
  initial~16.6s game preparation,vendor40-object warning,one-asset scaling.
  Don't bypass retirement/strict frame checks or tune appearance to hide omissions.
  Existing camera-recovery launcher and HIGHcues unchanged,keep both ships ALIVE.
- Sponsor clarification2026-10-21:epoch changes are CONFIRMED OUR tracker labels,
  not confirmed SFC identity changes. Working assumption:same SFC ship persists.
  Offscreen simulation/position updates are STRONG HYPOTHESIS from reported
  projectile/fighter behavior;continuous offscreen drawing is SPECULATIVE and
  separate. Selected-hook absence does not prove destruction or stopped motion.
  Clarification is documentation only,no implementation change or new capture.
- Exact next action:sponsor runs `tools/d3d9_proof/start_d3d9_camera_recovery_session.ps1`,
  switches enemy/own camera at HIGH cues twice,waits for two LOW exit beeps after
  restoration;then analyze first fresh-owner→matched-Present delay and unload.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run97 functional return;latency REJECTED

- [Run97](runs/2026-10-21-codex-recovery-latency-runtime-review.md),
  [evidence](reconnaissance/evidence/20261021-recovery-latency-runtime.json).
  Sponsor says works,slight offscreen-camera delay NOT acceptable. Actual062533run
  FCA2/2->3/3 ACK2/rejected0,resident content retained,new epoch fresh lights. Only
  ONE actual FCA rebind observed despite two camera cycles cued;KFF got other epochs.
- Raw QPC join:first fresh FCA3/3observation frame2613 ->first producing input
  offer365.061ms,first returned output381.399ms(frame2635),first strict matching
  Present580.309ms(frame2647). NOT actual camera/photon timestamps. Coarse ACK63ms
  alone understates total delay. Light omissions2627..2634,then outputs miss frame
  deadlines until2647. Confirmed our critical-path delay,not merely engine culling.
-5192draws,96stale;input invalid0/unqualified1,source timing invalid2. No all-zero
  anomaly/PASS claim. Initial preparation16.640s also unresolved. Original drawing
  ON. Sponsor functional report does not independently confirm full HUD checklist.
- PARTIAL controlled unload still:controller8,target exit before removal,no worker
  summary;normal game/renderer exit and hash/config/proxy restoration PASS. New
  watchdog wait exists;do NOT reassert old15s timeout as this run's cause. Exit
  timing relative to cue unresolved. No active SFC/owned renderer,vendor warning40open.
- Analysis/docs only,no implementation/test launch/helper/agents/stage/commit/push.
  HEADd29111f7,index empty,prior/new work unstaged/uncommitted;raw90.65MB retained.
  Do not ask repeated gameplay merely to confirm known delay or declare this baseline.
- Exact next action:bounded offline work to remove serial recovery/light handoffs
  and measured re-entry deadline misses from first usable-frame path,retaining
  fresh identity/provenance and resident assets;no stale pixels/retirement bypass.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run96 camera return/rebind READY;runtime pending

- [Run96](runs/2026-10-21-codex-owner-rebind-and-shutdown-fix.md),
  [contract](reconnaissance/d3d9-owner-rebind-contract.md),
  [probe](reconnaissance/probes/D3D9-CAMERA-RECOVERY-001.md),
  [evidence](reconnaissance/evidence/20261021-owner-rebind-prepared.json).
  Sponsor go authorizes shutdown fix then epoch reconnection. No new SFC run.
- Fixed wait against controller's actual gate-relative120s watchdog+bounded35s
  stop/unload allowance,not15s from formal end. Stop owned renderer before wait.
  Do not exit on "recording finished/restoring";wait for two LOW exit beeps.
  Real controlled unload remains unconfirmed until next sponsor run.
- Fresh packet/content+LOD/group/image SHA qualification,unique configured FCA
  fixture only. New128byte acknowledged generation control in verified mapping
  gap;current-frame/session/sequence/output checks unchanged. Keep resident assets
  and renderer,not full conversion/restart. Missing/changed/ambiguous content hides
  copy and reports partial. No stale pixels or pointer-only resurrection.
- Fixed additional first-two-epochs light collector limitation ONLY in live D3D9
  mode:reuse two fixed observation slots on retirement/staleness,fresh provenance.
  No replay fallback in SFC,death flag/new detour or ABI change. Original rendering ON.
-393Python tests PASS,x86/x64 ingress142+owner46+light17checks PASS,actual native
  normal/tuning/lifecycle worker tests PASS. Actual ordinary-D3D9/Remix061525fixture
  two rebinds,ACK3/rejected0,matched owners3/12/13:122/180/292;591/600delivered,
  state/resize/shutdown PASS. Synthetic lights clearly labelled,not game light proof.
  Final qualifications require matched presentation across both rebinds. PS5
  CheckOnly and parser checks PASS. Current control evidence exported128bytes.
- READY tools/d3d9_proof/start_d3d9_camera_recovery_session.ps1. Keep both ships
  ALIVE. One hold;two HIGH enemy camera;three HIGH own camera,repeat twice.
  No destruction this check. State/journal full window preserved. Real recovery
  latency/fresh lights still pending;initial~14s asset preparation NOT fixed here.
- Exact files in Run96. Both clients4D65761D...20C29 unchanged. Fixture generated
  inputs recoverably archived/hash-verified,raw logs/packets retained;10.273GB/20GB.
  HEADd29111f7,index empty,all prior/new changes unstaged/uncommitted,no active
  game/owned worker/helper/agents/commit/push. Existing vendor warning40unresolved.
  M1/component/adapter gate allocation unchanged,no new formal TRL PASS.
- Exact next action:sponsor runs dedicated camera-recovery launcher with usual
  Federation-cruiser/different-enemy fixture and confirms copy returns BOTH times,
  then exits at two LOW beeps so live removal and fresh-light recovery can be checked.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run95 lifecycle data useful;cleanup scheduling defect

- [Run95](runs/2026-10-21-codex-lifecycle-runtime-review.md),
  [curated evidence](reconnaissance/evidence/20261021-lifecycle-runtime-review.json).
  Actual053837run1829valid state rows through97.031s,6complete transition rows.
  FCA2/2retires33.094s,returns3/3at36.703s,then retires82.985s(component clock,
  NOT formal cue clock). Geometry/groups/resource associations identical across
  FCA return. Renderer pinned2/2,lastframe1984;no rebind. Run92 diagnosis repeated.
-1661draws,21stale,zero invalid/resource/depth errors;one source rejection retained.
  All source-timing anomaly counters zero,renderer0,game normal exit. Sponsor
  subsequently answers yes:alive camera-away/return then own-ship destruction at
  cue confirmed by human observation;no exact explosion timestamp. Terse answer
  does not separately describe rendering/control issues or their absence.
  Status2 still observation absence,NOT native death proof. No guessed fields/hooks.
- PARTIAL cleanup:controller8,no worker summary,controlled unload NOT confirmed.
  CONFIRMED static mismatch:controller waits120s fromgate;runner90sformal+actual
 4.625sprep+15swait can expire BEFORE controller reaches stop. Don't repeat test
  unchanged or mislabel data useless;fix stop synchronization offline first.
  No failed hook-restoration result exists;target exited before attempt.
- Original/copied critical baselines equal,launcher settings/proxy restored,
  client4D65761D...20C29 unchanged. Logs/CSV/JSONL2.088MB,total88.69MB. Raw partial
  evidence retained,no archive safety guard bypass. No active game/owned renderer.
  Existing vendor warning40unresolved. HEADd29111f7,index empty,all prior/new work
  unstaged/uncommitted. This run docs/evidence only,no launch/helper/agents/commit.
- Exact next action:correct controller/runner stop synchronization offline so
  journal/worker drain and live-hook removal complete BEFORE asking sponsor to exit.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run94 separate lifecycle runner READY

- [Run94](runs/2026-10-21-codex-lifecycle-runner-preparation.md),
  [probe](reconnaissance/probes/D3D9-LIFECYCLE-001.md). Sponsor ran anyway and asks
  separate tuned runner. Latest051331game1905draws,normal exit/hashes/proxy PASS,
  early exit/controller8 means NO controlled unload. First100detail ends~4.86s;
  no native death signal.044755late relay-exit error also retained as PARTIAL.
- New tools/d3d9_proof/start_d3d9_lifecycle_session.ps1;normal offset entry
  unchanged. Default-off opt-in keeps <=20Hz detail/2700rows per slot/16MiB for
  full120s watchdog,independent prefaulted256record transition ring/1MiB event log.
  Nonwaiting callbacks;worker serialization/drain,counters for missing evidence.
  Existing90s formal window,20GB aggregate,geometry hook OFF,exact-frame checks,
 8asset revisions,original drawing and frozen visual settings preserved.
- Prepared cues after image ready:15s one hold alive;25s two-high enemy camera;
 40s three-high return own ship alive;60s four-high destroy OWN ship;remain in
  mission until two-low exit cue. Cues are requests,not actual action/death evidence.
- Native normal/tuning/lifecycle worker tests PASS,381Python tests PASS,parsers and
  new CheckOnly PASS. Standalone052314fixture599/600,state/resize/shutdown PASS.
  Final native-light/lifecycle/additive dependency receipts current. Generated
  fixture copies hash-verified recoverably archived;aggregate10.157GB/20GB.
- Camera-return recovery is still OPEN and intentionally NOT fixed in diagnostic.
  Copy can disappear after look-away;continue test. Status2 is observation
  retirement,NOT death. No guessed health flag/destructor/new hook. Required late
  retirement/new-epoch journal receipts verified offline;no lossless runtime claim.
  Existing static owners2/2 pinned pipeline must eventually rebind by fresh content,
  not by pointer alone. Do not remove retirement or reuse stale output blindly.
- Exact files/commands/results in Run94. HEADd29111f7,index empty,all work unstaged/
  uncommitted;clients both4D65761D...20C29 unchanged,no active game/owned renderer.
  Fuel Guard SANDBOX_ACCESS_DENIED;no daemon spawned. No helper/agents/commit/push.
  No new formal TRL claim;vendor warning40unresolved. Tool handles/maps/jobs from
  offline checks closed;only durable generated receipts survive restart.
- Exact next action:sponsor runs dedicated lifecycle launcher from established
  elevated parent,performs alive camera-away/back then own-ship destruction at
  cues,waits for exit request,and reports whether destruction actually occurred.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run93 endurance archive cannot identify destruction

- [Run93](runs/2026-10-21-codex-endurance-destruction-evidence-review.md). Sponsor
  asks reuse old enemy-explosion endurance before short player destruction test.
  Correct run20261014-005117;archive SHA and all22entries match retained raw.
- Detailed semantic evidence only first2.109s/frames0..119,1189records. Summary9
  retirements over109688frames,not timed/per-owner death observations. Explosion
  near end un-timestamped;no native death flag/qualified destructor captured.
  CONFIRMED insufficient for death-vs-camera-gap distinction;endurance PASS retained.
- Sponsor can destroy selected player ship,but do not launch unchanged runner:
  current bounded detail/absence rule alone won't establish a destruction signal.
  Exact next action:prepare bounded before/during/after lifecycle comparison and
  qualify smallest native lifetime/death observation,then short camera-gap/alive
  followed by selected-ship destruction test. No broad RE or guessed death flags.
- Run92fresh-epoch recovery remains OPEN,no fix/probe implemented. NO NEW LAUNCHER
  READY. Retain safe retirement/identity checks;actual death detection is not a
  prerequisite to safe content-qualified fresh-epoch rebind if unavailable.
- HEADd29111f7,index empty,all dirty work unstaged/uncommitted. Audit docs only,
  no client/runtime change,helper/agents/stage/commit/push/active owned runtime.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run92 camera-switch epoch recovery OPEN,no fix yet

- [Run92](runs/2026-10-21-codex-camera-switch-epoch-loss.md). Sponsor target-camera
  switch/back loses overlay. Actual044306selected2/2,last display1798;fresh FCA
  returns4/4frame1864. Geometry/groups/resource associations IDENTICAL. Renderer
  did not crash;received1508,invalid0,unqualified0.914observer ineligible checks.
- CONFIRMED tracking retires owners absent>twoframes;return assigns fresh epoch.
  Source/renderer are pinned initial2/2and Relay stops selecting while process exists.
  Missing recovery/rebind,not texture or scale bug. Identical pointers are NOT
  authority to revive old epoch. Keep retirement/identity/stale-output safeguards.
- Exact next action:bounded fresh returning-owner/asset requalification plus
  acknowledged generation rebind;reuse resident assets ONLY by verified content.
  Test delayed old outputs,pointer reuse,mismatch/ambiguity,repeated camera changes.
  No implementation yet;do not expand all models or substitute enemy.
- Run91gap/Run90texture+viewport corrections retained. Latest normal game exit,
  client/settings/proxy restoration PASS,but incomplete tactical duration/controller8
  ->controlled unload NOT confirmed. Keep raw evidence;no clean-baseline/PASS claim.
- HEADd29111f7,index empty,all dirty work unstaged/uncommitted. Audit docs only,
  no helper/agents/stage/commit/push or active runtime. M1 CONTINUES,recovery OPEN.
  Existing launcher reproduces bug;NO CORRECTED CAMERA-RECOVERY LAUNCHER READY.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run91 smaller gap READY,same launcher

- [Run91](runs/2026-10-21-codex-smaller-diagnostic-gap.md). Sponsor one-third
  closer means gap reduced1.5->1.0captured bounds span;NOT camera depth/model scale.
  Shared helper supplies manifest/host env consistently. Camera-left anchoring
  retained:copy's world offset rotates with camera,explaining observed orbit.
  Earlier world-X variant was static;do not silently switch anchor mode back.
- Run90texture-origin/native-viewport fixes retained.377Python tests PASS;offline
 044105fixture599/600,pixels/state/resize/normal exit PASS. Receipt refreshed and
  no-launch preflight PASS. SAME start_d3d9_offset_ship_session.ps1 READY;no SFC launch.
- Generated copies recoverably archived/hash-verified,aggregate9,886,547,286B/20GB;
  clients untouched,warning40unresolved. HEADd29111f7,index empty,all work unstaged/
  uncommitted,no helper/agents/stage/commit/push/active owned runtime. M1 CONTINUES.
- Exact next action:sponsor SAME Federation-cruiser fixture;check corrected saucer,
  apparent size and closer left-hand copy,exit at cue for controlled unload.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-21 Run90 texture-origin/viewport corrections READY

- [Run90](runs/2026-10-21-codex-texture-origin-and-viewport-scale.md). Sponsor actual
 041259run fairly stable;5290/5402observer matches(~97.93%),5292draws,75stale,
  zero invalid/resource/depth errors. Normal game exit/hash/proxy restore PASS;
  controller8,target exited before controlled removal,so NOT controlled unload.
  Preserve partial cleanup classification,no evidence invalidation/clean-baseline claim.
- Found actual scaling defect:full-frustum1920x1080image treated as tactical native
  pixels instead of viewport[200,30,1720,1020]. Was11.63%wider/5.88%taller plus
  coordinate displacement. Fixed output sampling+depth mapping,NOT model scaling.
 3493positions*64captured rows agree with native projection within.000135px;
  camera-left depth change0. Real-game silhouette comparison still pending.
- Remix replacement DDS derivatives now vertically reverse rows once for ALL
  color/emission/roughness maps. Neutral captured UVs,ordinary D3D9uploads/source
  images and SDK path unchanged. Actual ordinary-D3D9/Remix quadrant control PASS,
  old topR/G ->corrected topB/Y. No global DirectX flip or double conversion.
-376Python tests,native mapping44+wire/source/state tests PASS;corrected actual-
  proxy fixture042218599/600,state/resize/normal exit PASS. Light qualification,
  additive source/binary/config receipt and no-launch preflight refreshed. READY
  SAME tools/d3d9_proof/start_d3d9_offset_ship_session.ps1;no SFC auto-launch.
- Raw source evidence kept;generated control/fixture copies recoverably archived,
  aggregate9,877,923,768B/20GB. Client hashes unchanged,warning40unresolved.
  HEADd29111f7,index empty,all dirty work unstaged/uncommitted,no helper/agents/
  stage/commit/push or active owned runtime. M1 CONTINUES,not universal PASS.
- Exact next action:sponsor SAME Federation-cruiser fixture,compare saucer markings
  and size across camera views;exit at cue so controlled unload can be verified.
  Keep one ship until satisfactory;do not expand all models or tune scale by eye.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 Run89 worker efficiency READY FOR ONE-SHIP SPONSOR TEST

- [Run89](runs/2026-10-20-codex-worker-efficiency-preparation.md). Fixed6MiB worker
  text/CSV buffers remove per-frame disk/pipe writes;flush at teardown,crash may
  lose buffered detail,saturation marked/rejected. /O2 /fp:precise worker builds,
  inherited compiler options cleared. SFC hooks/ABI/client untouched.
- Private250us wait replaces critical input/query Sleep(1),no global timer change,
  busy-spin,unrelated fence or stale hold. Actual D3D9completion/lease checks remain.
  Added query/input/pool-publication timing. Legacy0option OFFLINE only;qualified
  game preflight rejects policy override. No material/light/resolution changes.
- Optimized legacy median9.921ms/p9510.927;private8.485/9.290,repeat8.467/9.486ms.
  Actual final-query observation gaps~2.0ms ->.515ms median,NOT all pure wasted time.
  Query wakeups5->14;no CPU utilization gain claim. First private worst13.595ms,
  so no guarantee worst tails/flicker fixed. Synthetic lead,not SFC contention.
- Final offline599/600display window,pixels/state/border/resize/normal exit PASS.
 372Python tests,native timer/log safety/wire/light tests PASS. Source/binary/config
  qualification and no-launch preflight refreshed;READY same playerFCA launcher:
  tools/d3d9_proof/start_d3d9_offset_ship_session.ps1. No automatic SFC launch.
- Sponsor explicitly raised aggregate budget to20GB(decimal);central guards updated,
  per-run caps unchanged. Generated copies recoverably zipped/hash-verified after
  analysis;aggregate9,778,503,054B/20GB. Clients unchanged,warning40unresolved.
- HEADd29111f7,index empty,prior/current work unstaged/uncommitted. No helper,agents,
  stage/commit/push or active owned runtime. M1 CONTINUES,actual delivery OPEN.
- Exact next action:sponsor SAME Federation-cruiser two-ship skirmish,brief static
  camera then ordinary movement and brief fast camera changes;observe extra ship
  left of player,report flicker/load delay,exit at cue. Codex adjudicates logs.
  Do not expand all models or loosen identity checks before satisfactory result.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 Run88 frame-path efficiency audit;critical polling still present

- [Run88](runs/2026-10-20-codex-frame-path-efficiency-audit.md). Source confirms
  D3D9wait9 still GetData(FLUSH)+Sleep(1) every output;prior event fences only
  covered later D3D11stages. Input worker also Sleep(1)polls. Unitbuf per-frame
  logs flush synchronously on renderer/receiver path. Individual costs unmeasured.
- Render-ready wait is NOT pure GPU shader cost;includes polling/scheduler delay.
  Build scripts lack explicit optimized-release flags;verify build environment,
  no fast-math/ABI changes. Sample projection checks repeat per update;optimize
  invariant work only after measuring,not remove identity/finite safeguards.
- Single producer waits receiver GPU-copy ACK before reuse. Copy is~24.88MB/frame
  at1080p,not CPU readback. Cannot remove fences/ACK without new safe ownership.
  Assets/resources allocated once,live CPU image dumps disabled,one normal Present.
- Multi-model constraint:one shared scene/frame with resident asset cache and one
  output/grade/transfer,not per-owner full pipeline. Current draw clears each call;
  cannot simply loop it for all ships. Isolated-owner coverage not multiship IDs.
- Exact next action:bounded critical-path timing separating input/checks,D3D9poll
  wakeups,output readiness and ACK,with off-path logging and explicit optimized
  build comparison. Do not silently substitute unrelated D3D11fence for Remix work,
  busy-spin,hold stale ship pixels or add whole-frame buffering.
- Run86startup fix retained;Run87deadline diagnosis retained. M1 CONTINUES,delivery
  OPEN,NO NEW LAUNCHER READY. HEADd29111f7,index empty,all dirty work preserved and
  unstaged/uncommitted. Audit only;no runtime/client/source/build changes,helper,
  agents,stage/commit/push or active renderer/session. No sponsor action needed now.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 Run87 camera flicker deadline attribution;no rendering fix

- [Run87](runs/2026-10-20-codex-fast-camera-flicker-analysis.md). Offline Run84 join:
 475eligible observer misses,459with eventual output;457completion after observer,
 2input taken after observer,16without retained expected output. No completed-by-
 observer mismatch.346timed misses definitely pre-peer late,113transfer/ACK timing
 ambiguous. Observer and compositor callbacks differ;NOT431pool stale rejections.
- Camera-hash changed miss rate13.18%vs3.10%unchanged. State association CONFIRMED,
  not measured rotation speed or complete causality. Render-ready wait median
 13.053ms missed vs9.691matched;available14.628vs15.435ms. Light update.0042ms.
  Tight same-frame deadline + render/queue tails strongest supported explanation.
- Runtime rejects old image instead of drawing it;that makes misses flicker. Do
  not loosen exact identity checks,hold stale ship pixels or claim GPU wait equals
  ray-tracing shader time. Some startup/ACK-boundary uncertainty retained in Run87.
- Run86 startup fix retained:offline1.2..1.35s,identical images/settings. Delivery
  still OPEN,M1 CONTINUES;no new gameplay/native/rendering change or milestone PASS.
  NO NEW LAUNCHER READY. HEADd29111f7,index empty,all prior/current dirty work
  unstaged/uncommitted;no helper,agents,stage/commit/push or active runtime session.
- Exact next action:bounded offline critical-path experiment separating worker
  polling/queue from render-ready work using changing-camera inputs;no promise a
  wakeup improvement eliminates tails. Whole-frame buffering/pacing needs explicit
  decision if same-frame completion remains unreliable;no new sponsor action now.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 Run86 expensive texture readback removed;flicker next

- [Run86](runs/2026-10-20-codex-texture-preparation-readback-fix.md). Sponsor
  explicitly authorized removing per-load pixel verification;SFC already uses
  original images. Conversion roundtrip correctness now covered offline only.
  Runtime retains cheap RGBA/DDS layout/dimensions/byte bounds,resource limits,
  provenance/source associations and hashes. No image-quality or settings changes.
- CONFIRMED offline replay:material stage16.402s BEFORE ->1.097/0.983s AFTER;
  total preparation16.670s ->1.355/1.230s. Both produce identical image hashes,
  groups,settings,material USD hash and byte totals. No actual new gameplay timing
  or promise of instant first display;runtime initialization remains unmeasured.
-364Python tests PASS(including11material tests),client hashes unchanged,
  diagnostic generated copies recoverably archived;aggregate9,799,270,644B/10GB.
  No SFC/Remix launch,native changes,helper,agents,stage/commit/push.
- Fast-camera flicker remains OPEN:Run84 deadline/stale evidence retained;no
  stale-pixel hold,whole-frame buffering,quality reduction or replacement added.
  M1 CONTINUES;not satisfactory delivery or formal PASS. Existing launcher
  qualification stale;NO NEW LAUNCHER READY. HEADd29111f7,index empty,dirty work
  preserved,all changes unstaged/uncommitted;no active runtime session.
- Exact next action:investigate Run84 frame-delivery tails/stale-output rejection
  offline before changing synchronization or requesting another gameplay test.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 Run85 preparation bottleneck identified;fix NOT implemented

- [Run85](runs/2026-10-20-codex-startup-preparation-profile.md). Offline replay of
  Run84 fresh FCA packet:unprofiled geometry/original images0.248s,extent0.020s,
  material preparation16.402s. No SFC/Remix launch or game/client modifications.
- CONFIRMED:material_binding.prepare/save reopens generated DDS files for exact
  pixel validation;Pillow uses a pure-Python per-pixel decoder. Two profiled
  material passes~38.1s each,~36.2s in that decoder. Profiler magnifies millions
  of calls;38s is NOT actual runtime load. No OS cache flush/cold-boot claim.
- Next smallest action:replace only generated-DDS validation with a strict bulk
  validation path,retaining exact header/dimension/channel/pixel checks and output
  bytes/hashes. Add malformed/truncated/asymmetric-image tests;measure again.
  Do not remove validation,modify global Pillow,reduce quality or redesign capture.
- Run84 gameplay height/current appearance accepted;fast-camera flicker remains
  OPEN and independent. No steady-delivery/satisfactory-baseline/formal PASS claim.
  Existing source qualification stale;NO NEW LAUNCHER READY. No new gameplay needed
  for this diagnosis. Generated diagnostic copies recoverably archived after checks.
- HEADd29111f7,index empty,prior/current work unstaged/uncommitted. No stage/commit/
  push,helper,agents or active game/runtime sessions. M1 CONTINUES.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 Run84 actual height/appearance accepted;startup/camera delivery OPEN

- [Run84](runs/2026-10-20-codex-current-effects-runtime-review.md),actual UTC-folder
  20261021-024303(localOct20). Sponsor confirms correct scene height/good current
  settings and texture appearance;fast camera flicker remains,20s initial load
  explicitly unacceptable. Partial result,M1 CONTINUES,not satisfactory baseline.
- Formal90s completed after20.047s preparation. Normal game/renderer exits0;
  controlled hook restoration/unload and test-proxy/launcher/critical hashes PASS.
  No fresh explicit HUD/control attestation;do not infer one. Raw-owner source
  rejection1retained,separate source-timing validation has zero invalid/drop.
-4956/5430eligible presentation matches(~91.27%),474old/different;4965image draws,
  431stale,zero invalid/resource/depth errors. Do not divide by all5983publications
  to claim formal coverage:those include intentionally disabled teardown work.
  All-outputmedian13.218ms/p9515.753ms;through-last-display13.091/15.783ms.
- Current lights/materials remain applied;background light-checkp95.005ms. Remaining
  render/transferp9514.562ms;not repeated texture uploads. Sponsor's fast-camera
  observation CONFIRMED;individual miss/input causality not yet fully correlated.
- Two OPEN defects:startup preparation latency and frame-delivery tails. No new
  rendering implementation,stale holds,quality reductions or buffering authorized
  by this review. After satisfactory single-ship path:shared-scene stress,then
  identity survey. Agnostic adapter gates separate from Remix/game-result gates.
- Generated input copies compressed,196entries/decompressed hashes verified;
  original gate packets/logs/manifests retained. No game assets removed. Archive
  recorded in Run84;aggregate9,770,159,898B/10GB. Explicit completed-game archival
  guards added;old additive source qualification now stale. NO NEW LAUNCHER READY.
- HEADd29111f7,index empty,all prior/current dirty work unstaged/uncommitted. No
  owned processes/tool sessions,helper,agents,stage/commit/push. Warning40unresolved.
- Exact next action:offline profile cold/warm initial preparation stages using
  retained captures to isolate image/material work,runtime startup and first-ready
  time. No identical gameplay rerun;do not silently add whole-frame buffering.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 Run83 camera-left + light cache READY FOR SPONSOR TEST

- [Run83](runs/2026-10-20-codex-camera-left-and-current-effects-profile.md).
  Current lighting/material mapping preserved;four appearance TOMLs unchanged.
  Actual225915:playerFCA worked,height reportedly right,world offset behind and
  flicker (~77%submission) remained. Intentional exit0,not controlled live unload.
- Camera-left now uses exact view row0 each frame,not world-X;no camera-depth/up
  displacement. Raw game state/geometry/UV unchanged. Same576B pool version2;
  native rotation/projection checks PASS. Do not mix v1/v2 or old qualifications.
- Removed overwritten vendor picking copy only;depth/semantic coverage retained.
  Profiling found light-file IO on critical worker despite only3descriptors. New
  fixed-size background cache moves IO off that path;source/identity/checksum/
  frame/expiry validation unchanged,no renewed timestamp or API calls on IO thread.
  No SFC waits,stale ship hold,quality reduction,buffering or original suppression.
- Final offline actual-proxy231447:599/600fixed-window images,median9.8595ms,
  p9510.9348ms,max13.9169ms.16,120changed pixels,state/border preserved,normal
  owned exit and resize/recreation safe-hide. Replay lights/synthetic source lead,
  NOT actual SFC contention or live light-sync PASS. M1 CONTINUES.
-360Python tests,29wire/18timing/31pool,11loaded-light tests PASS;legacy SDK host
  compile-only compatibility PASS. Source/binary/config qualification refreshed;
  no-launch preflight PASS. SAME Federation-cruiser launcher,elevated parent:
  tools/d3d9_proof/start_d3d9_offset_ship_session.ps1. No magenta/on-off cycle.
- Client hashes/appearance configs unchanged. Vendor warning40 unresolved;startup
  prep not optimized. Assets upload once,not per frame;no universal scalability
  claim. No owned processes/tool sessions;handles require fresh session on restart.
- Generated copies recoverably zipped/decompressed-hash-verified,source evidence
  retained. Aggregate9,754,639,428B/10GB with192MiB reservation PASS. HEADd29111f7,
  index empty,all changes unstaged/uncommitted;no helper/agents/commit/push.
- Exact next action:sponsor repeats SAME Federation-cruiser fixture,follows cues
  and exits normally;Codex adjudicates left placement,current lighting/mapping
  and delivery before replacement/buffering. Do not claim in-game flicker fixed
  from offline result. Buffering still requires separate sponsor approval.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 Run83 camera-left/current-effects profiling IN PROGRESS

- [Run83](runs/2026-10-20-codex-camera-left-and-current-effects-profile.md). Sponsor
  means CURRENT lighting/material mapping,not weapons;preserve appearance settings.
- Actual225915:player FCA selection worked,height reportedly correct;offset behind,
  flicker remains.1883/2438submitted(~77%),531stale,median13.837ms,p9518.937ms.
  Current lights/material/image policy applied;textures/mesh are not reloaded each
  frame. Intentional early exit code0,not controlled hook unload;critical files/
  proxy restored. M1 CONTINUES;steady delivery FAIL remains,not a formal PASS.
- Camera-left correction uses source view row0,producer/game agree;poolv2 same576B.
  Removed overwritten vendor-picking copy only in additive mode;no policy reduction.
  Added GPU-stage/light-update profile counters. Native29/18/31checks,360Python PASS.
- Standalone profiling fixture active/pending. NO CURRENT QUALIFIED GAME LAUNCHER.
  No SFC,helper,agents,stage/commit/push;HEADd29111f7,index empty,dirty work retained.
- Exact next action:finish current offline600-frame fixture,adjudicate preserved
  pixel/state/camera-left behavior and real remaining GPU cost;qualify only a
  justified changed test,or seek separate approval for synchronized buffering.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 corrective player-fixture test READY; gameplay delivery unqualified

- [Run82](runs/2026-10-20-codex-offset-selection-and-delivery-triage.md): first
  game223526 delivery FAIL (23/1736 images),enemy-first selection. M1 CONTINUES.
  No formal PASS. Current correction is offline-tested,NOT gameplay validated.
- Explicit `tools/d3d9_proof/offset_ship.toml` selects assets/models/fca/fca.mod,
  the known Federation player-cruiser fixture. No first-enemy fallback;missing/
  duplicate matches reject. NOT a generic native player-ownership field. Use same
  Federation cruiser next run;other fixtures require deliberate requalification.
- Combined grade/coverage fence and D3D11.4 GPU completion events in RENDERER/
  RECEIVER WORKERS. No SFC callback waits,stale hold,appearance-policy change or
  original suppression. Unsupported event API fails safely. Added stage timings.
- Final actual-proxy offline fixture224656:588/600 fixed-window images (~10s,98%),
  median10.704ms,p9515.527ms,max18.280ms.935 exact source pairs,no invalid/drop/
  wrong-thread;pixels/state/border preserved,normal exit,resize hides safely.
  Offline lights replayed,not live proof. Earlier175/180corroborates improvement.
  Actual game contention and remaining omissions still require sponsor test.
-360 Python tests/native29wire+18timing+22pool and existing return/light checks
  PASS. Fixed600-frame delivery guard replaces occasional-success readiness.
  Source/binary/config qualification refreshed;read-only preflight PASS. Launcher
  unchanged:tools/d3d9_proof/start_d3d9_offset_ship_session.ps1,elevated parent.
- Intentional first-game early exit was launcher0,not crash;classification fixed
  for future runs. Controller8/process reclamation was NOT controlled live unload.
  Accepted/copied critical files unchanged/proxy restored. Four appearance TOMLs
  unchanged/frozen. No owned processes/tool sessions;new session on restart.
  Vendor warning40 unresolved. No helper,agents,stage/commit/push.
- Generated copies archived/decompressed-hash-verified,raw evidence retained.
  Aggregate9,705,574,806B/10GB,192MiB reservation PASS. HEADd29111f7,index empty;
  all previous/current dirty work preserved,unstaged/uncommitted.
- Exact next action:sponsor repeats SAME Federation-cruiser two-ship fixture with
  corrected offset launcher,observes player copy,follows cues/exits normally;
  Codex then adjudicates delivery fraction/latency and flicker. Do not claim game
  flicker fixed from offline98% or reuse old qualified binaries blindly.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 offset-ship delivery FAIL; correction under offline test

- [Run82](runs/2026-10-20-codex-offset-selection-and-delivery-triage.md) supersedes
  Run81's launch-ready checkpoint. Sponsor stopped223526 early:enemy selected,
  flicker/mostly absent. CONFIRMED23/1736 image submissions,1705 stale rejections;
  median28.188ms arrival vs15.616ms typical available time. This is delivery FAIL,
  not invalid geometry/texture evidence. Native light joins worked. M1 CONTINUES.
- Game launcher exit0; old runner mislabeled normal exit after early termination.
  Fixed future classification. Controlled hook unload NOT proved (controller8);
  process reclamation only. Accepted/copied critical files unchanged/proxy restored,
  renderer job exit0. Partial evidence retained; no new SFC test started.
- Explicit offset_ship.toml selects known player-fixture FCA,not first enemy.
  Missing/duplicate matches reject. NOT native generic player-ownership detection.
 357 Python tests PASS. Combined grade/coverage completion improved offline median
  to15.444ms,but p9520.638ms still insufficient to claim fixed flicker.
- Worker-only GPU fence-event correction and fixed180-frame delivery-window check
  now under standalone GPU test. New preparation guard>=90% does NOT amend CDD.
  NO VALID SPONSOR LAUNCHER:old receipt stale. No stale holds/buffering/prediction,
  SFC callback waits, original suppression, helper, agents, stage/commit/push.
- HEADd29111f7,index empty; existing dirty work preserved. Settings/client untouched.
  Exact next action:finish current standalone GPU session,adjudicate timed delivery,
  qualify only if responsible;otherwise report synchronization blocker for sponsor
  architecture decision. Check active tools/processes before rebuilding/compacting.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 ordinary-D3D9 offset ship READY FOR SPONSOR TEST

- [Run81](runs/2026-10-20-codex-normal-d3d9-material-binding.md) final section
  supersedes its WIP entries. [Probe](reconnaissance/probes/D3D9-ADDITIVE-001.md).
  M1 CONTINUES. No actual SFC image test or formal gate PASS claimed this run.
- Ordinary D3D9 geometry now uses native Remix material-only replacements for
  fresh primary textures, existing provisional emission/roughness, and unchanged
  sponsor light/material/image/quality settings. NO SDK geometry, OBJ or Toolkit.
  All5 KFF and56 FCA texture hashes independently matched saved runtime captures.
- Final standalone actual-proxy fixture `20261020-222142-946534-return-fixture`:
  120 exact-current image submissions,18,596 changed backbuffer pixels, original
  border intact; state_errors=0, resize/recreation exercised, normal owned exit.
  110 stale images omitted,21 unclaimed slots overwritten,zero invalid/resource/
  depth errors. This is NOT steady live-game delivery proof. Offline light input
  explicitly historical replay; actual same-session native-light join awaits SFC.
- Source/binary/config qualification and no-launch preflight PASS.353 Python
  tests PASS; native29 wire/18 timing/21 pool checks plus existing return/light
  regressions PASS. Accepted/copied client hashes unchanged. Full-event proxy
  temporarily installed in TEST COPY ONLY and restored after normal game exit.
- Launcher: `tools/d3d9_proof/start_d3d9_offset_ship_session.ps1`. Existing elevated
  parent,90s formal tactical test after up to30s preparation; five-minute workflow.
  Settings frozen for this test: do not edit TOMLs after qualification. One selected
  ship/asset, fixed world-X offset; original drawing remains ON. No magenta/cycle.
- Exact-frame gaps may flicker; no stale hold/prediction or waits added to SFC.
  Resize/device recreation hides this output generation until a new session.
  Vendor disposal warning40 remains unresolved, not declared harmless or repaired.
  No owned game/renderer processes or tool sessions left running. Current-user
  mapping and renderer processes will NOT survive restart; start a fresh session.
- Generated copies/derived images compacted into SHA-verified recoverable ZIPs;
  raw source captures, logs/manifests retained. Counted evidence9,667,896,417B of
  existing10GB cap, with192MiB next-run reservation passing. No game files removed.
- HEAD `d29111f7`, index empty. Existing dirty work plus this implementation/docs
  remain unstaged/uncommitted. No helper, agents, commit or push. Do not rebuild or
  reuse older timing qualification/launchers blindly: file changes invalidate gates.
- Exact next action: sponsor runs the offset-ship launcher, enters the usual
  two-ship skirmish, keeps both alive/visible, follows hold/camera/movement cues,
  exits normally at two LOW beeps, then Codex adjudicates the generated evidence.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 normal-D3D9 material binding observed; additive wiring IN PROGRESS

- Sponsor authorized proceeding. [Run81](runs/2026-10-20-codex-normal-d3d9-material-binding.md)
  closes Run80's material-binding blocker offline:all5ordinary texture hashes
  independently match prior runtime capture;native material-only USDA binds
  original images/provisional emission/generated roughness. NO SDK geometry.
- Material/image-quality/light A/B fixture212733:338covered pixels,197emission
  changed,319image/quality changed,253light changed. Light input explicitly
  historical replay with synthetic identity/time,NOT live synchronization proof.
  All4sponsor appearance TOMLs unchanged.350Python tests PASS.
- Native host reuses existing image/quality/light adapters. Default OFF. New
  two-slot GPU pool/schema576B at11MiB+128KiB is being wired;native21ownership/
  exact-identity checks PASS,x86 receiver/direct64/add-on builds PASS so far.
  Import worker,exact-current-frame consumer,scissored native-screen composition,
  depth-sentinel-derived coverage and GPU-fenced leases still need combined GPU
  qualification. Normal picking0can be real geometry:do not use it as background.
- Runtime/fixture runner additive branches and fresh native-light relay are WIP.
  NO SPONSOR LAUNCHER READY. Old source/binary qualification stale;do not reuse.
  No SFC launched,staging,commit,push,helper or agents. HEADd29111f7,index0;
  existing dirty work preserved. No buffering/stale display/original suppression.
- Exact next action:complete standalone actual-proxy additive fixture and verify
  output/state/depth/lease/cleanup before exposing a source/binary-qualified
  copied-game launcher. Inspect active build/session state before another build.
  Run81 has source changes,generated archive locations and remaining limits.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 live timing observed; insertion blocked on material binding

- [Run80](runs/2026-10-20-codex-live-timing-result-and-insertion-blocker.md):sponsor
  completed shadow test with no observed issues.1670GPU transfers;1511/1673eligible
  exact current-Present matches,median12.678ms,p9515.816ms. Selected output spans
  27.867s,not full90s;3538other audits ineligible,not extra delivery misses.
- Useful runtime evidence accepted separately from confirmed receiver60s timeout.
  Game normal exit,hooks restored/unloaded,critical hashes unchanged. GPUjob1
  due receiver timeout,no remaining owned processes;warning40 still unresolved.
- Receiver corrected to110s ONLY explicit live mode;offline60s/source90s/outer
  job limits retained.27wire+18timing native checks and344Python tests PASS.
  OLD LIVE QUALIFICATION IS NOW STALE. Do not give/reuse its gameplay launcher.
- Sponsor authorized extra-ship insertion using existing visual settings,original
  untouched. BLOCKER:ordinaryD3D9 uses primary textures/diagnostic state;prior PBR
  material/illumination settings attach only to SDK mesh surfaces. No qualified
  ordinary-draw material binding exists yet. All four baseline TOMLs unchanged.
  No additive image enabled;no source geometry redesign or silentSDK rollback.
- Exact next action:offline qualify one native Remix material replacement binding
  for ordinaryD3D9 fresh textures,including roughness/emission;then port remaining
  settings and qualify live receiver/composition before sponsor launcher. No new
  sponsor gameplay required now. No buffering/stale identity permission inferred.
- HEADd29111f7,index0;dirty work preserved,no stage/commit/push. Runtime raw evidence
  retained;full identity-only survey remains separate backlog item below.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 live-owner wiring READY FOR SPONSOR SHADOW TIMING TEST

- [Run79](runs/2026-10-20-codex-d3d9-live-owner-wiring.md) final section supersedes
  its early WIP checkpoint. [Probe](reconnaissance/probes/D3D9-LIVE-TIMING-001.md).
- Fresh raw semantic owner observations now traverse ordinary D3D9/Remix rendering,
  separate x86 GPU receiver ACK and exact current-Present metadata auditing.
  NO image composition, original suppression, prediction or complete-scene seal.
- Offline source/binary qualification PASS:1288 exact matches,one startup
  ineligible audit,zero invalid/rejected/dropped records; normal owned shutdown.
  Synthetic/replayed source,NOT actual SFC contention evidence.344Python tests,
  native conversion/inbox/component/proxy regressions and no-launch preflight PASS.
- Qualification is `artifacts/d3d9-proof/live-owner-qualification.json`.
  Old launchers/receipts must not be reused. Current wrapper:
  `tools/d3d9_proof/start_live_owner_timing_session.ps1`.
- One fresh qualified owner/revision only; source geometry from runtime packet,
  original images resolved off-thread. Geometry firehose OFF;appearance unchanged.
  Warning40,unsupported1280x360 and in-place deformation remain unresolved.
- Generated copies/compiler intermediates archived recoverably,source captures
  preserved;10GB cap retained. No SFC process/session must survive restart.
  HEADd29111f7,index0;all work unstaged/uncommitted,no push.
- Exact next action:sponsor runs the wrapper from the usual elevated parent,
  enters two-ship skirmish,keeps both visible,follows cues,exits normally.
  Expect unchanged picture;adjudicate real timing before wiring additive display.
- Future need recorded: [full identity-only rendering survey](reconnaissance/full-render-identity-survey-need.md)
  for a longer mission,including unknown/unassociated paths without mesh/image
  payloads. Bounded summaries,lifetime-safe identities and explicit coverage gaps;
  separate duration/budget approval/design before execution. Not implemented;
  current test and limits unchanged.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 live-owner wiring IN PROGRESS; NOT GAMEPLAY READY

- [Run79](runs/2026-10-20-codex-d3d9-live-owner-wiring.md) is active after sponsor
  explicitly authorized wiring. Prior Run78 results preserved below. No SFC run,
  commit,push,helper or agents. HEADd29111f7,index0;dirty work preserved.
- Default-off raw owner publisher before34ms throttle,128bit session/exact source
  sequence in calibration words94/95,worker native17word decoding,completion after
  actual GPU receiver ACK and current-Present exact-identity audit are being wired.
  Fixed1,154,688byte store at10MiB below existing12MiB timing store;four input/output
  slots,12,000audits. No display/suppression/prediction/whole-frame buffering.
- Native wire25checks each x86/x64 and existing142inbox checks pass. Positive
  captured-row conversion and integrated proxy/GPU qualification still REQUIRED.
  Semantic component native build was launched;inventory active tools/processes
  before starting another build. No game process started.
- OLD SOURCE/BINARY QUALIFICATIONS ARE STALE after these source changes. Do not
  run old launchers blindly or claim a combined launcher is ready. Next:finish
  synthetic-source offline proxy/GPU fixture and runner wiring/validation.
  Run79 records remaining work;no sponsor action required yet.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 offline latest-frame inbox and stall recovery; Gate3 CONTINUES

- [Run78](runs/2026-10-20-codex-d3d9-frame-ingress-and-recovery.md),
  [input contract](reconnaissance/d3d9-frame-ingress-contract.md),
  [curated receipt](reconnaissance/evidence/20261020-d3d9-input-recovery.json).
  Sponsor authorized autonomous offline tests. No SFC launch or image wiring.
- Experimental296byte immutable OWNER packet,1,344byte/four-slot input inbox,
  bounded CAS/no waits/allocations/I/O. Exact session/sequence/frame/epoch/revision/
  state/content key and deadline admission. Consumer keeps newest acquired state;
  never overwrite owned slots. NOT a complete-scene seal or production live wire.
- Native142checks each x86/x64 including100,000concurrent offers;actual private
  mapping x86producer/x64consumer normal/slow/disconnect/malformed/stop all PASS.
  Stop/join before unmap required. No active process/session to preserve.
- Actual ordinary-D3D9/Remix1080p host with independent synthetic60Hz source
  cycles3captured FCA states,NOT original-rate replay or live SFC. Final no-stall
  case053644-865593:300/300timely,median10.0281ms,p9510.530775ms,max11.0735ms.
  Inject35ms053706:299consumed,late75/77/78,first timely79;inject60ms053728:
  297consumed,late75and82,first timely79. Final input300reached both. Backlog
  clears,not persistent lag. Later82miss retained,not filtered out.
- Late outputs copied to OFFLINE private cache for full timing,no display exists.
  Admission helper tested separately,not installed into game compositor. Input
  source sequence differs from legacy output transport sequence;do NOT confuse
  them or claim actual current-frame matching. default-off --latest-input only.
- Default1080p pixels053840:IoU1,depth error1.58e-6,all3images byte-identical across
  processes.338Python tests PASS,native/fixture/build/parser/diff/hash checks PASS.
  Six finished runs'generated payloads177.4MB->10.1MB hash-verified recoverable
  ZIPs;raw source captures untouched. Counted outputs9,841,731,678B/10GB.
- Exact next action:bind fresh semantic raw OWNER snapshots to immutable input,
  qualify raw-to-neutral conversion and authoritative current-Present expectation/
  conflict/retirement invalidation offline. Then prepare combined SFC/renderer
  no-drawing timing test. No sponsor action needed until that workflow is ready.
  No automatic prediction,game buffering,stale display or original suppression.
- HEADd29111f7,index0,18modified tracked/93untracked individual files;all earlier
  work preserved,unstaged/uncommitted,no push. Component/old source-timing binary
  qualification unchanged. Geometry firehose OFF;four appearance TOMLs unchanged.
  Warning40and1280x360layout unresolved. Gate3 live binding/seal/contention remains
  open;Gates4–5 not executed. Credits-continuation authorization still active.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 actual source timing captured; Gate3 CONTINUES

- [Run77](runs/2026-10-20-codex-d3d9-source-timing-result.md) adjudicates actual
  game run051149-684568. Sponsor reports "done, no issues noted". Normal game
  exit,all hooks restored/unloaded,controller/host0,critical/client hashes and
  launcher settings unchanged. No Remix/image submission or original suppression.
- 14,832records/7,416exact owner-frame pairs/5,398observed frames;zero invalid,
  dropped,ambiguous,thread errors or pose/camera disagreement between callbacks.
  32snapshot misses explicit,not silently treated as complete tactical coverage.
  KFF epoch1 retires;fresh epoch3 captures same labels. FCA epoch2 spans5,397frames.
  Do not merge epochs or infer physical destruction. Geometry firehose remains OFF.
- Median source interval~16.98ms(~59Hz),not legacy30Hz. Typical source lead15.6ms;
  minimum6.938ms. Overlay adds only~0.144ms. Separate offline renderer p95~12ms
  is promising but some actual source windows are shorter. NOT simultaneous
  timing or a complete frame seal. No prediction/buffering/identity relaxation.
- Added offline analyze_source_lead.py and4tests;334Python tests PASS after
  approved unsandboxed rerun (sandbox temp-file access failed). Diff check PASS.
  [Curated receipt](reconnaissance/evidence/20261020-d3d9-source-timing-result.json).
  Actual metadata SHA256 and detailed per-owner distributions in Run77. Raw run
  retained,~5.3MB before derived analysis. Native sources/binaries unchanged;
  Run76 qualification not invalidated. No active owned game/host/session.
- Exact next action:implement/offline-test bounded immutable owner/frame
  publication,conflict/retirement invalidation and exact matching output;establish
  source completion/seal before live claims. Then measure renderer with SFC
  without drawing extra ship first. No repeat identical timing-only run needed.
  No sponsor action needed for the next offline unit. Gates4–5 not executed.
- HEADd29111f7,index0,18modified tracked/82untracked individual files;all prior
  work preserved,unstaged/uncommitted,no push. Credits continuation remains active.
  Unsupported1280x360GPU layout and warning40remain unresolved separate findings.
  Inherited manifest scene wording inaccurate;probe/mode/logs correct;fix runner
  wording on next preparation,not by rewriting original evidence.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 READY for read-only source timing gameplay

- [Run76](runs/2026-10-20-codex-d3d9-source-timing-preparation.md) prepared. Run75
  output/timing results below retained;actual SFC frame lead/sealing remains
  missing. NO SFC launch or additive image test in this unit.
- Added default-off calibration row89..93 first/last QPC extension with magic;
 96word layout/ABI and pose/camera words unchanged. Conflicting same-frame states
  still ambiguous. Metadata recorder at12MiB in existing16MiB current-user scene
  mapping:128byte header+32768x80byte rows,8owners/callback,counters after cap.
  Present/overlay observations perform no graphics calls,waits,allocation or I/O.
- Actual same-proxy final fixture050039-941168:416records/208exact synthetic
  frame-owner pairs,both callbacks,all loss/invalid/thread counters0;native graphics
  state/resize/recreation/exit PASS. No actual SFC lead measured. Native timing18,
  full M1 capture/QPC/worker and330Python tests PASS. Dry gameplay preflight,
  source/binary qualification,PowerShell parser/launcher checks PASS.
- First real-proxy standalone044913-635514:418callbacks correctly reject a
  synthetic publisher's uninitialized Snapshot header;graphics state/resize/
  recreation/exit PASS. Fixed publisher initialization only,not validation.
- [Curated receipt](reconnaissance/evidence/20261020-d3d9-source-timing-prepared.json),
  [probe/instructions](reconnaissance/probes/D3D9-SOURCE-TIMING-001.md).
  tools/d3d9_proof/start_source_timing_session.ps1 is ready from existing elevated
  testing parent. No rebuild during setup;exact qualification at
  artifacts/d3d9-proof/source-timing-qualification.json. No visible change expected.
- Exact next action:sponsor enters familiar two-ship skirmish,keeps both visible,
  does not pause;two HIGH beeps=small camera moves,three HIGH=move/turn own ship,
  single LOW=hold,final two LOW=exit.15secondsinitial settling and10second
  prep windows included.90second auto gate,five-minute workflow;no timestamps/RE.
  Then Codex analyzes source first/last lead and actual frame coherence before
  image wiring. Never infer sufficient lead from Run75's~12ms offline timing.
- Changes to semantic/add-on sources invalidate old source-qualified gameplay
  receipts. Requalify relevant source/ABI/proxy tests before gameplay;do NOT use
  an old launcher blindly. Existing client/proxy/security/appearance files remain
  untouched. All owned jobs/builds finished,no game/host/session to preserve.
  Generated fixture input copies and direct64payloads recoverably ZIP-compacted,
  hashes verified;initial partial kept. Counted outputs9,822,558,358B/10GB.
  18modified tracked/78untracked individual files,index0,HEADd29111f7;no commit/push.
  Credits-continuation authority still active;next progress requires gameplay.
- Intentionally OFF:geometry firehose,SDK image host in this probe,extra-ship
  display,source suppression. Fixed1080poutput pixels and short60Hz offline cost
  proven in Run75;1280x360layout remains unsupported and warning40unresolved.
  Do not repeat settled startup/OBJ/UV questions or blindly use old SDK launchers.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 one-present output and offline 1080p cadence confirmed

- [Run75](runs/2026-10-20-codex-d3d9-one-present-and-cadence.md) builds on Run74.
  One draw after each changed captured pose/camera matches actual output;24warm
  presents retained only for first startup. KFFIoU1,FCA>=.9997397866/depth<1e-6.
  Cross-process images byte-identical,private receiver GPU cache/ownership valid.
- Short artificial60Hz demand cycles3captured states,NOT original recording/live
  rate. First120update sampled run has5deadline misses including recording stalls.
  Timing-only960x540FCA300updates0misses;1080p polling has20misses. Retain both.
  Current-user event READY/ACK wake-up reduces peer overhead~6ms->~2ms. Final
  1080p300update timing-only043044-681667:0/299steady misses,p95~11.98ms,max14.04ms.
  No CPU pixels saved in timing-only cases;do NOT claim same-run pixel proof.
- Six final-event fault/normal/slow cases043220through043410 pass;normal/slow
  exact pixels,clean retirement/rejection. No SFC/Toolkit launch,SDK geometry,
  installation/proxy/security/appearance changes. Runtime warning40unresolved.
- New QPC stage CSV,analyze_schedule.py and tests;output extent override changes
  only consumer dimensions,not source viewport/camera/geometry. Optional sampled
  image outputs stay bounded/archive recoverably. No Map/files/waits in game.
- Portrait640x960controls043452IoU1;1280x360043513has CONFIRMED scrambled depth
  layout(allIoU0)despite matching transfer bytes. Root cause unresolved;GPU-layout
  hypothesis,NOT source camera error. Retain partial. Default adapter allowlist
  only960x540,640x960,1920x1080;explicit offline --investigate-extent otherwise.
- Actual1080pFCA final043953-529063 one-snapshot pixels:IoU1/deptherror1.58e-6,
  all3images cross-process identical. Guarded source binary validated. Analyzer
  now CLIexit2on failed pixel adjudication;do not treat transfer PASS as pixels.
- [Curated receipt](reconnaissance/evidence/20261020-d3d9-cross-process-and-cadence.json).
  323Python tests PASS,24native wire checks PASS. Both clients unchanged;four
  appearance TOMLs no diff. All owned processes exited;ZIPs hash-verified.
  Counted outputs9,811,055,015B/10GB. No unfinished build/capture.
- Exact next action:prepare read-only source-offer-to-
  presentation timing observation. Need actual game-frame lead/sealing evidence
  before live additive image wiring. No sponsor gameplay requested yet.
- HEADd29111f7,index0;all Run65–75 work unstaged/uncommitted,no push. Credits
  authorization remains active;only actual blocker or user stop parks work.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-20 standalone x86 output receiver CONFIRMED

- [Run74](runs/2026-10-20-codex-d3d9-cross-process-output.md) supersedes Run73's
  separate-consumer missing fact. Actual64bit ordinary-D3D9/Remix output opened
  by independent32bit native D3D11 process,same GPU. Normal KFF/FCA and slow
  receiver all color/depth/picking images SHA256-identical to local reference.
- One192byte current-user-only metadata mapping,128byte fixed wire,unique session,
  source/frame/state/scene hashes,owner/revision,resource epoch,GPU handles/LUID.
  GPU completion before READY/acquire;exact ACK only after receiver GPU completion.
  No overwrite while owned. Wrong ACK/invalid packet rejected;disconnect before
  and after acquisition retires generation,original ordinary rendering continues.
- Seven final-source cases041655 through041926 under direct64-runs all owned
  trees exit0/remaining0/API Shutdown0;invalid receiver expected exit1. Generated
  payloads ZIP-compacted and hash-verified. No active game launch,proxy change,
  SDK geometry,helper or agents. Warning40remains,not leak-qualified.
- 316Python tests PASS,21native wire checks PASS,x86/x64 builds PASS. Both clients
  hashes unchanged. All Run65–74 changes unstaged/uncommitted,index0,HEADd29111f7.
- Source contract still OFFLINE immutable held snapshots;waiting/Map/file output
  are diagnostics ONLY. Legacy shared handles are not ACL-secured NT textures;
  mapping restricts discovery,not malicious same-user isolation. Picking0does
  not mean no ship. No timing/live/in-game/appearance/TRL advancement claim.
- Sponsor explicitly added credits and authorized continued work until stopped;
  advisory fuel warnings alone do not stop authorized work. On user stop,park
  smallest unit and update this checkpoint with active-process state.
- Exact next action:test one-present pose/camera correspondence using the existing
  offline host,without24steady-state warmup presents,before cadence/scheduling.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 approved direct64 D3D9 output subproof CONFIRMED

- Sponsor YES approved bounded64bit ordinary-D3D9 helper after32bit output limit.
  [Run73](runs/2026-10-19-codex-direct64-d3d9-output.md),
  [receipt](reconnaissance/evidence/20261019-direct64-d3d9-output.json),
  [output contract](reconnaissance/d3d9-direct64-output-contract.md).
  HEADd29111f7 unchanged,index0;all Run65–72 dirty work preserved,no commit/push.
- Newx64 host reuses SAME parser/Renderer via types-only guard in native C++ file;
  ordinary Direct3DCreate9Ex/CreateDeviceEx,not SDK-created device/mesh/material/
  instance. Output API registration/copy/Shutdown only. Source geometry remains
  runtime BINs,original images via same-capture associations;no MOD conversion.
- Pinned64bit Remix exposes usable copy APIs. GPU shared triplet returned into
  native D3D11 matching GPU LUID;D3D9completion before consumer copy/readback.
  ALL THIS IS ONE PROCESS;not a separate receiver/live wire or timing qualification.
- Final KFF025637-591642 all3silhouette IoU1/deptherror<=3.28e-7 WITHOUT ordinary
  backbuffer readback or auto capture. FCA025141-248593 IoU>=.9997397866/depth
  <=8.24e-7;earlier host included extra offline backbuffer diagnostic. Independent
  asymmetric025019-125516 controls IoU1/depth.9±2e-7;plate black,NOT texture-color
  control. Paths under artifacts/d3d9-intercept/direct64-runs.
- Actual output FULL FRUSTUM,half-pixel samples;source viewport separate. Compose
  into source viewport,not entire game frame. Raw UVs/FOV/geometry unchanged.
  This actual pixel evidence resolves those snapshot camera projections without
  repairing USD vertical aperture. Do not silently change native integer sampling.
- Normal pickingID0 occurs on visible geometry as well as background;NOT old SDK
  explicit owner-ID contract. Isolated one-ship coverage proven by finite[0,1]
  depth vs -1234background,not black-color key. No multiple-owner/overlap claim.
- Initial024243empty outputs retained PARTIAL. Explicit raytracing config,message
  pumping and offline warmup make later runs valid;changes not individually
  isolated. Do NOT infer root cause or carry24present warmup/10ms sleeps/GPU waits/
  staging Maps into SFC callbacks. No image data CPU-transfer between APIs.
- 313Python tests PASS;native final025443-326239 PASS after shared types guard/
  explicit oracle modes;currentx64 build PASS. Runtime disposal37/40warnings persist,
  not qualified by exit0. Output color/lighting parity and lifecycle not claimed.
- Six direct64payloads179,655,221B ->8,148,493B recoverable ZIP;final native
 65,669,351B->2,079,711B. Decompressed hashes verified,metadata/PNGs retained.
  Restore exact generated ZIP into matching case to reanalyze. Aggregate~9.772GB.
- Gate1 PASS;Gate2 CONTINUES(output core subproof confirmed,cross-process receiver
  missing). Gates3–5 not started. No SFC/Toolkit launch,proxy/security/appearance
  settings change,SDK mesh calls,helper/agents/new daemon. No TRL claim.
- Exact next action:standalone32bit D3D11 consumer opens64bit host's shared triplet
  with bounded source-frame/completion/ownership metadata;test matching pixels and
  disconnect/retirement,then live-cadence offline scheduling. No gameplay yet.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 native D3D9 PASS;normal32bit bridge output BLOCKED

- [Run72](runs/2026-10-19-codex-d3d9-awake-and-output-capabilities.md),
  [curated receipt](reconnaissance/evidence/20261019-awake-d3d9-and-bridge-output.json).
  Approved [extra-ship execution plan](reconnaissance/d3d9-to-sfc-additive-execution-plan.md)
  Gate1 PASS,Gate2 BLOCKED;Gates3–5 NOT STARTED. HEADd29111f7 unchanged,index0,
  all Run65–71 dirty work preserved;no stage/commit/push.
- Sponsor woke desktop;same probe now Default/Default,all6devices succeed versus
  Screen-saver/Default0before. Same session/token/driver/adapters/EXE. Native
  startup recovery CONFIRMED without code/driver/security change. User says saver
  timeout60min;do not disable it. Avoid testing native D3D9 on inactive desktop.
- Final ordinary native reference023149-082425 PASS(both captured ships,oracles,
  Reset/resize,synthetic and6negative cases). Earlier awake022619-811119 also PASS.
  Generated payloads of EACH65,669,351B ZIP-compacted to2,079,711B with decompressed
  hashes;metadata/PNGs/startup logs stay loose. No source assets changed.
- New x86 capability probe initializes pinned bridge interface0.6.4 SUCCESS,
  but copy-output,external-swapchain,Vk-image,default-output,picking all NULL.
  Actual DLL result CONFIRMED,not assumption from source or API export. SDK mesh
  calls0;jobexit0/ownedchildren0/clientrefs0;runtime warning37remains unresolved.
  Evidence artifacts/d3d9-intercept/capabilities/20261020-023023-270504.
- Effective bridge config lives in PRIVATE .trex/bridge.conf,not beside client
  DLL. Corrected run_intercept.config and regression-tested. First API probe
  initialization11was wrong config location,NOT capability proof. Private config
  restored afterward;accepted/copied SFC unchanged. Run70 intended bridge settings
  did not establish effective settings;keep its actual logs/captures authoritative.
- Bridge binary label68edea01 differs from core source pinb81a7b56;record both.
  Official pinned-tree bridge source corroborates unset output entries;actual
  shipped initialized interface is decisive. Header hash verified,REMIX_ALLOW_X86
  used for interface inspection only,no vendor edits or32bit raytrace assumption.
- 309Python tests PASS,capability/native builds PASS;full native proof PASS.
  Actual normal-Remix pixel/camera parity,output transfer/depth/coverage and
  synchronized live delivery remain UNQUALIFIED. No SFC/Toolkit/SDKhost launched.
- Do NOT patch Remix,switch translator,send SDK meshes,inherit30Hz,or proceed to
  gameplay around missing public output interface. This blocks this planned route,
  not proof all D3D9 interoperability is impossible. No milestone/TRL advancement.
- Proposed alternative,NOT implemented/approved:separate64bit host submits ordinary
  D3D9 draws directly to64bit Remix and qualifies output API;SFC semantic component
  remains32bit. Existing SDK output supports feasibility only,not this combination.
- Exact next action:obtain sponsor approval to qualify that bounded64bit ordinary
  D3D9 host/output alternative. Then offline replay/output tests before frame
  scheduling or SFC. No repeat of already-confirmed missing-function probe.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 D3D9 Gate1 blocked by inactive input desktop

- Sponsor approved [startup-to-SFC additive execution plan](reconnaissance/d3d9-to-sfc-additive-execution-plan.md),
  EXTRA SHIP ONLY;originals stay ON. [Run71](runs/2026-10-19-codex-d3d9-startup-and-return-gates.md),
  [startup evidence](reconnaissance/evidence/20261019-native-d3d9-startup.json).
  HEADd29111f7 unchanged,index empty;all prior Run65–70 work preserved,no commit.
- Implemented bounded standalone native startup probe and ordinary-consumer
  admission. Both adapters/all three formats fail capabilities/device creation
  before assets,isolating failure from mesh/texture/camera data and adapter0 alone.
- CONFIRMED:thread desktop Default,input desktop Screen-saver,session1,WinSta0.
  Both sandbox and approved contexts actually TOKEN_ELEVATED0;do not call this
  elevated-vs-normal Windows testing. Probe logs identical. Driver/display changes
  not indicated by evidence. STRONG HYPOTHESIS:inactive desktop causes native
  device failure;requires awake-desktop paired test,NOT yet confirmed.
- `build.ps1` builds probe plus native replay;`startup.py --execute` creates small
  source/binary/log-hashed receipts. Native run021518-525578 now reports explicit
  BLOCKED_INACTIVE_INPUT_DESKTOP before asset tests;startup receipts021517-099306
  and021527-927934 under artifacts/d3d9-proof/startup. Source/client assets unchanged.
- Native builds PASS,302Python tests PASS;full native reference remains BLOCKED.
  New startup tests cover incomplete/ambiguous observations and prohibit calling
  startup availability a render PASS. No Remix/SFC/Toolkit launched,no geometry
  hook/appearance/security/display changes,no helper/agents/new daemon.
- Gate1 not passed;Gates2–5 unexecuted. x86 bridge's API export exists but useful
  output/completion/coverage are NOT demonstrated. Run70 geometry progress retained;
  camera USD omission and runtime warnings remain as historical unresolved findings.
- New probe/startup/test plus durable plan/receipt/run;build/runner/README/transition
  and HANDOFF updated. Nothing staged/committed;all original dirty work preserved.
- Exact next action:sponsor wakes/unlocks the normal Windows desktop;do NOT launch
  SFC yet. Codex reruns startup probe then native reference to test causality.
  Never bypass admission,switch desktops,disable monitors or change security.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 normal D3D9 Remix delivery CONFIRMED; qualification PARTIAL

- [Run70](runs/2026-10-19-codex-normal-d3d9-remix-proof.md),
  [receipt](reconnaissance/evidence/20261019-normal-d3d9-remix-proof.json),
  [instructions](../tools/d3d9_proof/README.md). HEADd29111f7 unchanged,index empty;
  all Run65–69 work preserved;new work unstaged/uncommitted,no push.
- Active engineering gate:renderer-independent boundary/D3D9 transition remains
  OPEN. Approved M1/M2 allocation and M1 closure disposition unchanged;this work
  adds no formal maturity claim. Reuse existing CDD/amendment,not old chat claims.
- Ordinary x86 D3D9 VB/IB/textures/transforms reaches pinned Remix1.5.2 without
  public SDK registration. Actual capture matches FCA6370tri/58groups and
  KFF452tri/5groups,all corner data and decoded primary-image assignments.
  Runtime BIN geometry,not MOD conversion;no saved template/USD ingestion.
  No SFC/Toolkit launch or installed proxy/appearance-setting changes.
- Final source-matched runs under artifacts/d3d9-intercept/runs:
  20261020-014701-350695(FCA snapshot2),014721-432618(KFF snapshot0).
  Historical FCA snapshot0 also matched. Source/capture/EXE hashes in receipt.
- Camera export PARTIAL:USD verticalAperture absent;view/horizontal projection
  match. Analysis-only source viewport reconstruction gives<0.00014px error,
  but raw export differs up to67.23px. Do NOT claim actual runtime camera/viewport
  parity or silently patch capture/UVs. USD exporter V/winding normalization
  belongs to comparison only,not D3D9/shared input.
- Native regression OPEN:final Windows D3D9 recheck fails before drawing,
  HRESULT8876086a windowed backbuffer compatibility;earlier CreateDevice8876086c.
  Final partial artifacts/d3d9-proof/runs/20261020-014807-215394.
  NVIDIA4070Ti,D3D9 mode1920x1080/XRGB60Hz;OS reports1920x1200 plus installed
  virtual displays. Cause unresolved;environment is a HYPOTHESIS. Temporary
  format/window/loading trials reverted. Do NOT bypass checks/disable adapters
  or use historical Run69 receipt to certify the final changed common source.
- Both builds PASS,296Python tests PASS after scoped temp-permission rerun.
  PSparse/diff/path checks in Run70 closeout. Both client hashes/four sponsor
  settings unchanged. Bridge jobs exit0/owned children0/client refs0;runtime
 37/40common-device disposal warnings remain unresolved.
- Harness:90s owned tree/128MiB scratch,2MiB console;private runtime generated
  extras64MiB/logs32MiB;120–600presents/export-marker drain. Process-local
  replacement-assets FALSE required for capture;initial refusal and truncated
  async export retained as partials. No runtime patches.
- Ten payloads303,241,287B ZIP-compacted to44,054,283B after decompressed hashes.
  Metadata/logs remain loose;restore exact named generated ZIP into matching run
  before reanalysis. Source captures unchanged. Combined outputs~9.752GB/10GB.
  Pinned507MB release input and local read-only USD parser do not travel with Git.
- No active owned game/host/bridge/replay;no new daemon/helper/agents. No sponsor
  gameplay needed. Park flickering SDK replacement,appearance work and suppression.
  Geometry delivery is NOT milestone/portability/TRL completion.
- Exact next action:reproduce and resolve native windowed-D3D9 compatibility
  failure with display/session state recorded;then independently qualify actual
  Remix camera/viewport output before the presentation architecture gate.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 plain D3D9 offline proof CONFIRMED

- [Run69](runs/2026-10-19-codex-plain-d3d9-proof.md),
  [neutral view contract](reconnaissance/scene-contract-v1.md),
  [source-hashed proof](reconnaissance/evidence/20261019-plain-d3d9-proof.json),
  [build/replay instructions](../tools/d3d9_proof/README.md).
  HEADd29111f7 unchanged,index empty;all Run65–69 work UNSTAGED/UNCOMMITTED,no push.
- Completed x86 ordinary Windows D3D9 replay of captured KFF452tri/5groups and
  FCA6370tri/58groups. Geometry from runtime packets,not MOD files;original image
  files resolved through capture associations. Three same-row camera/pose snapshots
  per asset. No Remix/SDK/USD/template or game launch. System PE32/module audit PASS.
- Independent native-composed masks IoU>=0.998;qualified primary-texture interior
  agreement99.49–100%,raw UVs unchanged/no Remix V flip. VB/IB/texture readbacks,
  known transform/UV controls,Reset/resize,primitive hide/reappear,zero final
  device/APIrefs and6native malformed/missing-input cases PASS.292Python tests
  PASS,PSparse and diff/link checks PASS. Both client hashes/R2settings unchanged.
- Final local proof`artifacts/d3d9-proof/runs/20261020-001211-991720` (UTC folder,
  local dateOct19). Exact source/binary/input hashes in curated result. Generated
  binary fixtures/readbacks recoverably ZIP-compacted after decompressed hashes;
  source captures,scene manifests/logs/PNGs preserved. Restore only exact named
  run inputs from generated archive before reanalysis. Do not publish game assets.
- New files listed in Run69:scene_bundle.py,new d3d9_proof directory,9test cases,
  contract/proof/run record. Existing production sources/settings untouched in
  this run;earlier dirty replacement/depth code preserved,not deployed.
- Partial:unlit primary only;secondary/lights unavailable to this consumer. No live
  frame sealing/timing,pointer reuse,simultaneous scene or native depth interchange
  qualification. Normal Remix interception NOT tested. SDK does not yet consume
  this exact neutral view;renderer-independence gate remains OPEN. No TRL claim.
- Fuel Guard attached,10%advisory during closeout;user asks handoff by5%. Final
  usage94%used(~6%remaining)before final record/link checks;all tests finished.
  Git13modified/29untracked files including prior work,index empty. Combined
  evidence9,704,951,833B;128MiB next offline reservation fits10GB. No new
  gate started during closeout. No active SFC/Toolkit/SDKhost/D3D9process/proxy.
  No helper/agents/new daemon/security changes. Ignored artifacts do not travel
  with Git;another model needs these local captures/dependencies to reproduce.
- Do NOT redo semantic RE,load MOD geometry,inherit SDK texture flip,tune appearance,
  resume flickering depth probe or silently substitute fallback for synchronization.
- Exact next action:review plain-D3D9 proof,then obtain authorization for normal
  pinned x86 Remix interception of the SAME replay without SDK mesh registration.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 D3D9 transition plan updated

- Sponsor directs D3D9 first,D3D12 afterward using shared scene boundary.
  [Run68](runs/2026-10-19-codex-d3d9-transition-planning.md),
  [updated plan](reconnaissance/d3d9-adapter-transition-plan.md).
  Planning only,not adapter implementation or gate approval/PASS.
- Park SDK-specific cadence fix/replacement and appearance work. Existing SDK
  backend remains reference;Run67 native depth finding and flicker remain PARTIAL.
  No further gameplay required before first offline D3D9 consumer proof.
- First proof:captured geometry/images/owner/camera via minimal neutral contract
  to ordinary x86 D3D9,WITHOUT Remix. Then separately qualify normal Remix D3D9
  interception. Explicit frame/presentation architecture gate before live integration:
  timing,ownership,depth/coverage availability and retained UI/effects correspondence.
  No arbitrary30Hz inheritance,no claim same-process alone solves synchronization.
- CDD playability intact;original fallback emergency-only,not steady-state fix.
  D3D12 remains coarse future adapter,not an input format to Remix. Do not redo
  SFC semantic RE,inherit Remix UV correction or rebuild lost shim blindly.
- HEADd29111f7 unchanged,index empty;all Run65–68 edits unstaged/uncommitted,
  no push. No game/host launched or runtime/config/client changes in planning.
  Local ignored receipts/dependencies may not survive new checkout.
- Exact next action:inventory fresh scene payload and isolate minimal neutral
  contract/dependency map for the offline D3D9 reference consumer.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 depth runtime PARTIAL; fix cadence before retest

- Sponsor clarification after Run67:playable synchronized replacement is the
  objective. Original-model fallback is a last-resort safety contingency,NOT
  the normal delivery strategy or acceptance of recurring gaps. CDD KPP-3 remains
  authoritative. Raw-result caching is only an intermediate diagnostic mechanism;
  unchanged-state reuse does not resolve moving-camera/ship correspondence.
  Next engineering action must qualify end-to-end capture/render/transfer/present
  timing and feasible frame scheduling before another visual test. Do not call
  blanking,indefinite stale pixels or control-blocking lockstep a solution.

- [Run67](runs/2026-10-19-codex-scene-depth-runtime-review.md):actual run
  `20261019-222440-846106-in-game`. Sponsor reports severe flicker and suspects
  copy low. Flicker confirmed;low-position cause unproven,not silently corrected.
- Native depth3646/3652qualified frames,zero unsupported/wrong-thread/failure.
 1060displayed/1227rendered,166state mismatches;display covers only29.1%of
  qualified receiver frames. Source resets display every frame and needs new
  asynchronous output. This is a delivery policy defect,not missing depth.
- Normal exit,unload,proxy restoration,client-critical hashes and launcher settings
  PASS. No original suppressed. Gameplay behavior beyond flicker not adjudicated.
  Initial offset was camera-right,not screen-down;later placement still unknown.
- No implementation fix this review. Source/settings unchanged;all Run65/66 work
  preserved,HEADd29111f7 unchanged,index empty,unstaged/uncommitted,no push.
  No game/owned host active. SDK40warning remains. No helper/security changes.
- Do NOT repeat this same sponsor test,hold old filtered pixels,read producer
  surfaces after ACK,relax identity or suppress original ships.
- Exact next action:implement bounded receiver-owned raw-triplet caching and
  re-filter against CURRENT native depth while pose/camera/identity remain valid;
  offline-qualify steady delivery before requesting another gameplay run.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 depth-first additive test READY

- [Run66](runs/2026-10-19-codex-scene-depth-preparation.md),
  [prepared probe](reconnaissance/probes/REMIX-SCENE-DEPTH-001.md),
  [offline receipt](reconnaissance/evidence/20261019-scene-depth-offline.json).
  Starting/current HEAD `d29111f7a513c4510c4d33aeeda2c355d98443a5` unchanged.
  Current work is a bounded replacement prerequisite,NOT replacement or a TRL claim.
- CONFIRMED sponsor observations:existing extra ship appeared under UI;normal
  grid passes through ships at a particular height. Preserve working UI callback;
  grid implementation/depth policy remains unknown,not the observed appearance.
- Completed default-off `-SceneDepth`:read-only public native draw callbacks retain
  actual R32/D32 8MSAA scene depth;SDK pixels map through native viewport offset;
  returned depth is filtered before the existing additive display. Originals ON.
  Current native frame,owner/revision and camera/pose guards refuse mismatches.
  Native depth is read,not overwritten. Full-support pinned proxy temporarily
  replaces only copied-test proxy through existing verified rollback.
- Validation CONFIRMED:66native GPU checks per x86/x64;283Python tests PASS;
  14existing actual return gates plus3new actual Remix/ReShade depth cases
  normal/slow/disconnect PASS. Both depth and regular tuning read-only preflight
  PASS after native light-observer qualification refreshed with actual worker test.
  Both client hashes unchanged4D65761D...62320C29;R2 settings untouched.
- Partial/unproven:actual SFC depth behavior,grid/effects visibility and owner-safe
  suppression. Extra copy may blink even stationary:30Hz asynchronous output
  against faster game frames;we omit unmatched frames instead of holding a stale
  depth-filtered image. No steady replacement claim or relaxed suppression gate.
  SDK40warning remains. No appearance/AA/supersampling changes.
- Exact changed-file inventory is in Run66. Prior Run65 work preserved. All
  changes UNSTAGED/UNCOMMITTED,index empty,no push. Generated fixture copies/images
  recoverably ZIP-compacted only after decompressed hashes matched;logs,packets,
  provenance,source and clients retained.10GBcap retained,384MiB test reserve fits.
- Runtime state:no game/owned renderer running,no test proxy deployed. Receipts
  and ignored binaries are local and may not survive another checkout. No helper,
  agents,new daemon or security changes. Geometry diagnostic remains OFF.
- Do NOT blindly redo the return path,change UI ordering,reset R2,arm suppression
  or infer a grid plane. User will pause manually AFTER entering normal skirmish.
- Exact next action:sponsor launches the prepared `-SceneDepth` command in the
  linked probe,pauses in tactical view and compares occlusion before brief motion.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 replacement foundation; NOT runtime-ready

- Sponsor authorizes proceeding with one-ship replacement. Clean starting HEAD
  `d29111f7a513c4510c4d33aeeda2c355d98443a5`,sanitized branch. [Run65](runs/2026-10-19-codex-replacement-depth-foundation.md),
  [contract](reconnaissance/ship-replacement-contract.md),[offline probe](reconnaissance/probes/REMIX-REPLACEMENT-OFFLINE-001.md).
- Completed:separate exact-current admission and native8MSAA depth compositor,
  synthetic GPU fixture/build runner;55native checks PASS each x86/x64,278Python
  PASS,existing read-only tuning preflight PASS. These new headers are NOT wired
  to SFC/no suppression. PARTIAL foundation,not replacement or milestone PASS.
- Changed files:7new listed in Run65;HANDOFF and replacement-readiness amended.
  Existing production sources/binaries/active R2 settings unchanged. No supersampling
  or appearance work. Original/copy client hashes still4D65761D...62320C29.
- Critical facts:semantic004162B9→0042FD3F→0042E4B2;primary wrapperreturn0042E55D,
  secondary0042E626,wrapper006AC5A0;006AB380flush/native006AB3C0 may batchowners.
  Whole Model0 skip bypasses state changes/restoration and secondary work. Native
  scene-end0069E41B alone is not a qualified pre-HUD insertion point.
- Open:ready-at-original-draw timing,owner-specific batch-safe suppression and
  native scene/UI/effects ordering. Current late ImGui additive callback and
 100ms policy deliberately permit old pose/camera;NEVER use them to hide original.
  New admission flags defaultfalse and exactframe may refuse all delayed requests;
  practical timing/stationary-reuse not yet qualified. Existing SDK40warning open.
- Runtime state:none,no game/host/proxy deployed. Geometry diagnostic OFF,existing
  accepted additive path retained. New fixture logs/binaries ignored (~1.1MB),no
  new asset/texture/image capture. No helper/agents/security changes. No sponsor
  gameplay requested yet;existing tuning command is NOT a replacement test.
- Final HEAD unchanged,index empty;2modified/7untracked,all UNSTAGED/UNCOMMITTED,
  no push. Public visibility intentional;never push recovery refs.
- Exact next action:implement and offline-validate a default-off read-only
  owner-boundary observation joining existing wrapper scope to native target,
  depth and draw ordering before preparing a runtime probe or arming suppression.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 authorized PUBLIC publication checkpoint

- Sponsor authorizes commit/push. [Run64](runs/2026-10-19-codex-appearance-controls-publication.md)
  records reviewed Run57–63 appearance controls,cache safety,tests,evidence and R2
  baseline. Implementation commit237686c;follow-on documentation records sponsor
  visibility clarification without rewriting history. Publication tip is that
  follow-on commit;resolve SHA through Git.
- 278Python tests and current source-matched read-only tuning preflight PASS.
  Generated/proprietary binaries,captures,archives and removed chat screenshot
  excluded. README now links current R2. No runtime changes in publication task.
- PUBLIC visibility is INTENTIONAL:sponsor confirmed making repository public
  this morning. Initial push hold resolved;commit-and-push authorization applies.
  Earlier private status is historical. No visibility change requested/performed.
- Publication uses only sanitized branch→master non-force refspec,then verify
  remote master equals HEAD and clean status. Never merge/push unsanitized recovery
  master or all refs. Next engineering action awaits sponsor direction;no new
  rendering implementation in this publication task.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 temporary appearance baseline revision2

- Sponsor requests updated [four-file baseline R2](reconnaissance/evidence/baselines/20261019-sponsor-temporary-appearance-r2/README.md).
  [Run63](runs/2026-10-19-codex-temporary-baseline-r2.md). Exact copies/hashes,
  schema checks PASS;active settings not rewritten. Prior snapshots preserved.
- Sponsor's material changes:roughness0.4,metallic0.2,anisotropy0.5,mapgamma0.4.
  Illumination5,mapenabled/strength0.9 unchanged. Lights/image/quality byte-identical
  to R1. Full R2 files are current restoration/comparison authority.
- Attribution correction:observed light contribution was NOT isolated to
  illumination maps. Metallic/material interaction may also contribute;cause
  remains unproven. Existing mapped emissive input is known code wiring,not proof
  that it alone caused the visual observation. Older CONFIRMED causal wording is
  historical;not another native light or a claim metallic emits light by itself.
- Documentation/snapshot only,no runtime/config/source changes,new test/gameplay,
  requirements change or milestone advancement. Run61 cache qualification and
  Run62 native-supersampling-first clarification remain applicable below.
  HEAD357bc70unchanged;all work UNSTAGED/UNCOMMITTED,no push.
- Exact next action:use R2 for the next authorized tuning run. Sponsor's intended
  order remains final settings→controlled replacement→native supersampling test→
  stage review. Do not implement those merely because baseline was recorded.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 tuning cache retirement OFFLINE QUALIFIED

- Run62 clarification:[native supersampling assessment](runs/2026-10-19-codex-native-supersampling-assessment.md).
  Earlier nearest-output-copy rationale was insufficient to require custom
  downsampling. Native internal-scale/final-resolve path must be tested FIRST
  if authorized. Current native1x/AAoff remains unchanged and supported;>1not
  dynamically qualified. No supersampling implementation or settings change yet.

- Run61: [record](runs/2026-10-19-codex-material-cache-retirement.md),
  [evidence](reconnaissance/evidence/20261019-material-cache-retirement.json),
  [amended probe](reconnaissance/probes/REMIX-ROUGHNESS-MAP-001.md).
- Fixed128MiB repeated-map accumulation,NOT system RAM exhaustion. Host atomic
  material receipt follows GPU completion and successful old-resource release;
  worker protects active/pending maps,serializes edits and reclaims only retired
  generated roughness DDS. Missing/stale/corrupt receipt pauses publication.
  Failed SDK cleanup never authorizes deletion. Asset publisher arriving after
  relay construction is adopted before cleanup. Source/emission files untouched.
- CONFIRMED:278Python tests,native material24checks per architecture,30edits under
  tiny synthetic budget;actual4map revisions/restore reclaim82,358,272B,6accepted
  profiles/1invalid rejection,no pending,normal exit.14final source-matched return
  gates and read-only tuning preflight PASS. Original128MiB/256edit safety caps
  retained. Genuine oversized/locked working sets can still reject with clear
  cache-budget wording. SDK40warning and missing independent specular remain.
- Sponsor's [temporary appearance baseline](reconnaissance/evidence/baselines/20261019-sponsor-temporary-appearance/README.md)
  remains current:all4active config hashes identical. No appearance changes,new
  gameplay,original suppression or TRL advancement. Both clients' hashes intact.
- Finished generated fixtures recoverably compacted after decompressed SHA checks;
  all provenance/logs/packets and originals preserved. Evidence≈9.548GB/10GB;
  next384MiB tuning reservation PASS. No active game/owned probe left.
- HEAD357bc70unchanged;all prior and current work UNSTAGED/UNCOMMITTED,no push.
- Exact next action:sponsor starts existing start_light_tuning_session.ps1 when
  ready and tunes normally from the accepted baseline. No new manual RE/timestamp
  test or routine UAC required;do not reset settings or blindly repeat full matrix.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 sponsor temporary appearance baseline

- Sponsor explicitly accepts current appearance settings as the new TEMPORARY
  baseline after reporting improved returned-ship appearance. Exact four-file,
  SHA-verified snapshot with restore instructions:
  [baseline](reconnaissance/evidence/baselines/20261019-sponsor-temporary-appearance/README.md).
  [Run60](runs/2026-10-19-codex-sponsor-temporary-appearance-baseline.md).
- Material roughness0.2,illumination5,generated roughness ON/strength0.9;
  image manual/local,brightness50,contrast1.12,gamma0.7,saturation1.2;
  quality16x,mip0,AAoff,denoiseron,SS1. Full snapshot controls all remaining values.
  Active files not rewritten;older snapshots preserved as historical,not current.
- Snapshot hashes/parser/range checks PASS. No new build/GPU/gameplay run or source
  changes;Run59 qualification still current. Sponsor visual acceptance is not
  native parity/physical calibration or proof of the washout mechanism. No gate
  advancement. Diagnostic geometry remains disabled;SDK40warning remains.
- HEAD357bc70unchanged,all previous and current work UNSTAGED/UNCOMMITTED,no push.
  No active SFC/host at check;no new tool session or runtime state introduced.
- Exact next action:use this saved four-file baseline for comparison/restoration
  in the next authorized tuning task;do not reset to older tentative/default values.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 optional roughness maps OFFLINE QUALIFIED

- Run59: [run record](runs/2026-10-19-codex-roughness-map-controls.md),
  [probe](reconnaissance/probes/REMIX-ROUGHNESS-MAP-001.md),
  [evidence](reconnaissance/evidence/20261019-roughness-map-controls.json).
- Sponsor material/light tuning preserved. materials.toml adds optional generated
  roughness map,OFF by default,with strength/levels/invert/gamma. Derived from
  primary image in worker;ARTISTIC approximation,not recovered SFC properties.
  Immutable DDS/provenance,atomic v2material packet,strict v1 compatibility;
  original geometry/UV/images and SFC hooks unchanged. Existing geometry diagnostic
  remains disabled. No independent opaque specular strength field in pinned SDK;
  do NOT invent a knob or substitute metallic/IoR/ray-sampling probability.
- CONFIRMED:275Python tests,native material20checks per architecture,SDK map
  enable/invalid-edit rejection/restore,14source-matched return gates,read-only
  tuning preflight PASS. Unchanged Run58 independent pixel proofs hash-revalidated.
  No new gameplay or visual-improvement/washout-cause claim. SDK40warning remains.
- Same 128MiB image/4096dimension/256material-edit limits;derivatives may consume
  budget after several map edits. Saturation retains last good. No render callback
  disk/decoding/generation/waits. Runtime evidence≈9.537GB/10GB after recoverable,
  decompressed-SHA-verified compaction of exact finished private fixture textures.
  Original assets/logs/packets remain;ZIP receipts in each fixture. Next384MiB
  tuning-run reservation PASS. Both client hashes unchanged. No owned process live.
- HEAD357bc70/codex/github-sanitized remains. All Run57/58/59 and user tuning
  UNSTAGED/UNCOMMITTED,no push. No renderer replacement or gate advancement.
- Exact next action:use existing start_light_tuning_session.ps1;hold camera steady,
  save roughness_map_enabled=true with strength0.25 in materials.toml and compare.
  Disable to return to uniform roughness. Do not reset user's lighting/image values,
  blindly repeat the whole matrix,or claim missing independent reflectivity exists.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-19 quality comparison profile OFFLINE QUALIFIED

- Run58: [quality controls](runs/2026-10-19-codex-quality-controls-baseline.md),
  [probe](reconnaissance/probes/REMIX-QUALITY-CONTROLS-001.md),
  [evidence](reconnaissance/evidence/20261019-quality-controls.json).
- New separate config/quality.toml enabled:explicit SDK Linear material filter,
  requested16x anisotropy,mip0,AAoff,denoiseron,native1x. Current SFC wrapper itself
  forces16x filtering/8x MSAA;Remix TAA is NOT MSAA. This is a suggested comparison
  starting point,NOT native parity. quality.example.toml/disabled restores previous
  native defaults AND material filter0. Existing appearance settings preserved in
  [newer user baseline](reconnaissance/evidence/baselines/20261019-quality-start/README.md).
- Critical discovery:zero-initialized SDK MaterialInfo.filterMode0 differed from
  pinned C++ default1/Linear. Global knobs alone incomplete. Enabled quality now
  sets1 and rebinds host materials/mesh safely after output completion;disabled
  restores0. Do not alter shared geometry,UVs,wrap or original images to compensate.
- CONFIRMED offline:TAA/NRD pixel effects,linear/point sampler difference,14final
  return cases+17image+10quality cases,271Python tests,native14quality checks per
  architecture/existing native checks. Reload/invalidSS/restore and read-only tuning
  preflight PASS. Global AF/mip visual impact still weak/unresolved;do not overclaim.
- Supersampling>1is NOT implemented. SDK output copy uses nearest sampling;real
  downsampling/coverage resolve remains required. SS1is enforced,not a fake knob.
  No milestone advancement,original suppression,gameplay or CDD change this run.
- Both client hashes unchanged. SDK40warning remains. No active owned probe.
  Repeated generated textures from enumerated offline fixtures recoverably archived
  after decompressed SHA verification;logs/provenance retained. Original game assets
  untouched. Total runtime evidence≈9.345GB/10GB;exact archive hashes inRun58.
- HEAD357bc70/codex/github-sanitized unchanged. Run57+58 and user's existing tuning
  remain UNSTAGED/UNCOMMITTED;no commit/push. Don't reset user settings or blindly
  repeat whole matrix;source-matched qualification already current.
- Exact next action:sponsor uses existing start_light_tuning_session.ps1,compares
  the added ship,then changes/saves ONE quality.toml setting at a time while holding
  view steady. Exit normally when finished;30minute safety ceiling.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 live image controls OFFLINE QUALIFIED

- Run57: [image controls](runs/2026-10-18-codex-remix-image-controls.md),
  [probe/contract](reconnaissance/probes/REMIX-IMAGE-CONTROLS-001.md),
  [exact evidence](reconnaissance/evidence/20261018-remix-image-controls.json).
- Separate tools/remix_runtime/config/image.toml, default enabled=false; restore
  with image.example.toml. Brightness/EV use supported native exposure; local/global
  tone-mapper and auto-exposure switches. Native global contrast/saturation;
  missing local grade plus gamma use bounded host-only GPU pass. Neutral bypass,
  last-good invalid-edit behavior, explicit disabled restoration. SFC original/HUD,
  source assets and light/material settings untouched. No geometry hook changes.
- Actual runtime rejects nominal rtx.userBrightness key; do NOT re-add it based
  only on associated source. Supported exposure implements its3-stop slider math.
  Native global grading is inert in local mode; do not double-apply grading.
- 267Python tests PASS; native image22checks per architecture, existing native
  tests PASS.13source-matched return cases +17pixel-control cases PASS. Live relay
  applies4profiles/rejects invalid gamma/restores baseline. Read-only tuning
  preflight PASS after correctly refreshing dedicated native-light qualification.
- Both clients' SHA unchanged. No gameplay this run, no probe/process left live.
  Existing SDK40 warning remains unresolved. No new milestone/replacement claim.
  Archive708,860B/183entries CRCverified; overall raw/evidence≈9.342GB within10GB.
  Do not repeat whole matrix or reset sponsor lights/materials unasked.
- Git357bc70 unchanged on codex/github-sanitized; all23 changes UNSTAGED/UNCOMMITTED;
  nothing pushed. Qualification receipts/binaries are ignored machine-local state.
- Exact next action: sponsor launches existing start_light_tuning_session.ps1,
  sets image.toml enabled=true, changes/saves one image setting at a time, then
  exits normally. No timestamps, manual RE or new routine UAC workflow required.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 README/CDD publication authorized

- Run56: [commit/publication record](runs/2026-10-18-codex-readme-cdd-publication.md).
  Sponsor authorizes committing and pushing reviewed Run54/55 documentation.
  Commit containing this entry is the checkpoint; resolve exact SHA through Git.
- README explains current research, setup and limits. Approved CDD v1.0 included
  unchanged with provenance/amendment links. Exact-path .gitattributes preserves
  its bytes through Git; original SHA256 remains BF5384D2586601AAA28DB36970937A3B40F598E12002B3450BF2E7D9562FA352.
- Prior262 tests PASS; links/diff/staged CDD hash/publication audit checked for
  this documentation-only commit. No code/settings/runtime/milestone changes.
- Use codex/github-sanitized → private origin/master only. Do not merge/push
  local recovery master or other refs. No new runtime/tool session active.
- Exact next action: await sponsor's next authorized engineering task after the
  scoped commit/push and remote verification; no further README/CDD work needed.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 approved CDD copied into repository

- Run55: [CDD import record](runs/2026-10-18-codex-cdd-repository-copy.md).
  Approved v1.0 is now included unchanged under docs/requirements/ with provenance;
  source/copy SHA256 BF5384D2586601AAA28DB36970937A3B40F598E12002B3450BF2E7D9562FA352,
  matching the original hash in approved SFC-GATE-20261014. No baseline change.
- README links the included CDD and amendment guidance. External template wiki-link
  remains untouched; no other vault content imported. Source original preserved.
- Run54 work retained. Both runs are documentation-only, unstaged/uncommitted;
  nothing pushed. Local links/hash/length/diff checks PASS. Prior262 tests PASS;
  no game, renderer or new active session. Runtime settings remain unchanged.
- Exact next action: sponsor reviews the combined README/CDD documentation before
  authorizing commit/publication. Do not rewrite requirements or repeat runtime work.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 reader-facing README prepared

- Run54: [README refresh](runs/2026-10-18-codex-readme-sharing-refresh.md).
  Starting clean d9c7445 on codex/github-sanitized; private remote remains synced
  to that committed checkpoint. README now explains project purpose, current
  additive Remix path, setup/test prerequisites, controls and explicit limits.
- Only README.md, this handoff and Run54 changed. Unstaged/uncommitted; no push.
  Runtime code, configs, original assets and technical evidence unchanged.
- All README local links and diff checks PASS. Python262 tests PASS using
  workspace-local temporary storage after sandbox default-temp permission errors.
  No native/GPU/gameplay or fresh-PC deployment test; no live tool/session started.
- Existing semantic/render state and unresolved issues below remain authoritative;
  do not restart runtime proof, reset sponsor tuning or merge local recovery refs.
- Exact next action: sponsor reviews README before authorizing commit/publication
  of this documentation-only update.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 private publication VERIFIED

- PRIVATE repository: https://github.com/tuhs1985/sfc-rendering-modernization;
  default branch master. Independent GitHub clone verified b7371ef (13 commits);
  final documentation receipt is pushed afterward. Resolve latest tip through Git.
- Develop on **codex/github-sanitized**, tracking origin/master. Explicit normal
  push maps only this branch to remote master; no tags. Original local master
  f0751b5 and Codex refs are UNSANITIZED LOCAL recovery history. Never merge or
  push those refs, or use --mirror/--all/force. Backups remain outside repository.
- Approved screenshot path/blob absent throughout published history, independent
  clone object store and GitHub blob API (HTTP404). All 12 original commit trees
  and metadata preserved except that image; four IDs changed. Run53 contains map,
  backup provenance and verification. Ten remaining game/renderer PNGs reviewed.
- Published source/tests/docs/configuration and curated evidence only. No game
  binaries/assets, SDK/runtime downloads, bulk captures, builds or credentials.
- 262 tests PASS; read-only preflight PASS; both client hashes unchanged. Runtime
  code/light/material settings unchanged. Existing engineering uncertainties stay
  open; publication does not advance any technical milestone. No active runtime.
- Exact next action: await the sponsor's next authorized engineering task on the
  sanitized branch; there is no remaining publication hold.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 sanitized branch VERIFIED,publication pending

- Active branch **codex/github-sanitized**,sanitized baseline74dece9;original local
  masterf0751b5 remains unchanged/LOCAL-ONLY. DO NOT switch to or merge/push master.
  Normal origin pushes explicitly map sanitized branch→GitHub master only.
- Run53 records approved screenshot removal,verified bundle backup,12/12tree and
  metadata/topology preservation,full sanitized audit:682blobs/9.01MB,no flagged
  secrets/binaries,ten visually reviewed game/renderer images. Exact image/blob
  absent even from sanitized clone's object store. Four commit IDs changed;map
  retained. Original local history/Codex refs/backup bundles never published.
- Runtime code and tentative light/material settings unchanged. Only screenshot
  removed from current worktree;original is recoverable from local backup/history.
- Exact next action:commit reviewed publication provenance/policy,verify PRIVATE
  remote still empty,push only sanitized branch,independently verify remote history.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 sanitized publication AUTHORIZED

- Run53:[sanitized publication](runs/2026-10-18-codex-sanitized-github-publication.md).
  Sponsor explicitly authorizes removing the desktop/chat screenshot from all
  published history. Original master history backed up outside project and stays
  LOCAL-ONLY. No change to rendering implementation or tentative settings.
- Rewrite ONLY fresh C:/Project/SFC-Modernize-Publish using pinned official
  filter-repo;retain commits/messages/topology and old→new map. Remove exact image
  path/blob,verify every commit tree differs only by that image,then re-audit.
- Adopt new codex/github-sanitized in this working directory tracking origin/master;
  configure explicit sanitized-only push. Never merge/push original local master,
  refs/codex/*,backup bundles or other refs. Do not use --mirror/--all/force.
- Private GitHub URL https://github.com/tuhs1985/sfc-rendering-modernization.
  No push until sanitization/audit complete. Run53 appends actual validation.
- Exact next action:finish authorized safe sanitization/publication,verify remote
  privacy/content and clean working state;do not start another rendering test.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 private GitHub prepared,PUSH HELD

- Run52:[publication preparation](runs/2026-10-18-codex-private-github-preparation.md),
  [publication decision](decisions/2026-10-18-private-github-publication.md).
  Created https://github.com/tuhs1985/sfc-rendering-modernization,verified PRIVATE
  and empty;origin configured. **Nothing pushed;existing11commits unchanged.**
- masterHEADa08ed6280a638990c5aab895736b0d975e3219fd. Entire selected ancestry
  scanned:675blobs/10.65MB,no recognized credentials/excluded binaries/bulk data.
  Ignore policy preserved. Never mirror app-local refs/codex/* or other refs.
- Actual blocker:saved20261016-live-camera-sponsor.png includes unrelated chat/
  sidebar content and exists in historical e96765a. Tip-only deletion cannot keep
  it out of a history-preserving push. No image edits/history rewriting authorized.
- Exact next action:ask sponsor to approve retaining that image in the PRIVATE
  repository,or authorize sanitized publishing history. Do not push until resolved.
  Final visual/privacy review and SHA/count/visibility verification follow approval.
- New audit tool/tests/report/decision/run record and this handoff are UNCOMMITTED;
  index empty. No rendering/config changes,gameplay or runtime session manipulation.
  Tentative appearance baseline/Run49qualifications remain unchanged below.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 approved lighting/material commit

- Run51:[commit record](runs/2026-10-18-codex-light-material-baseline-commit.md).
  Sponsor authorizes commit of completed Run40–50 light/material work and tentative
  settings. Commit containing this entry is the checkpoint;resolve hash with Git.
- Tentative settings/snapshots remain exactly Run50 below;no automatic retuning.
  Emissive-light benefit is sponsor-observed,not a new native-light discovery or
  milestone-completion claim. KnownSDK40and renderer-exit classification stay open.
- Commit validation:257Python tests PASS,read-only source/binary tuning preflight
  PASS,both client hashes unchanged. Run49 twelve final GPU gates remain valid.
  Factory-default material test isolated from sponsor's active settings;historical
  example/map labels clarified. No production runtime edits or gameplay this run.
- One cohesive commit,no generated bulk/binaries/original assets,no push. Run51
  records scope/checks;no additional implementation authorized by the commit request.
- Exact next action:preserve baseline and await sponsor's next approved test or
  integration instruction;do not reset settings or claim gate advancement.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 sponsor's tentative appearance baseline

- Run50:[baseline record](runs/2026-10-18-codex-tentative-material-light-baseline.md).
  Full immutable checkpoint:[settings and observation](reconnaissance/evidence/baselines/20261018-tentative-light-material/README.md),
  with both TOML snapshots/source hashes/manifest. Active settings left untouched.
- Roughness0.9,illumination0.35,metallic0.15,anisotropy0.5. Native-light conversion
  0.15/master1;both directional lights enabled,multiplier1each,angular diameters
  17/15degrees. Separate white dome enabled,intensity0.005. Full files retain all
  dormant settings. TENTATIVE sponsor baseline,not factory defaults/calibration.
- Sponsor confirms visually that restored illumination acts as a light source in
  Remix. Evidence class:CONFIRMED sponsor observation,not independently quantified.
  No new native SFC light discovered;no claim that returned light affects retained
  original SFC geometry. Implementation remains Run49's scoped emissive mapping.
- Documentation-only:no game/probe launch,implementation edit,session interruption,
  stage or commit. Preserve Run49 qualification/limits and known open issues.
- Exact next action:use this checkpoint unchanged for the next approved comparison;
  do not reset to Run49 defaults,retune automatically or start another test unasked.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 illumination and Remix material controls

- Run49:[material controls](runs/2026-10-18-codex-remix-material-controls.md),
  [probe](reconnaissance/probes/REMIX-MATERIAL-CONTROLS-001.md). Active bounded
  Remix return-path tuning;no milestone advancement or original-ship suppression.
- Added separate tools/remix_runtime/config/materials.toml:roughness1 and
  illumination_strength1,optional metallic/anisotropy at neutral
  defaults,ordered explanations in file/configREADME. Preserve sponsor lights.toml.
- Derived primary*secondary mask restored to Remix emission,not raw mask or whole
  hull glow. Fresh pair hashes/group association,unequal-size bilinear bake declared
  in manifest;source assets/UVs unchanged. Native exact lighting fidelity remains
  PARTIAL. Remix-only adapter,not a new D3D backend rule.
- Worker2Hz last-good56B settings;host completed-fence/idle-lease material+mesh
  revisions,256edits/session. No new game hook/geometry logging. Ordinary textured
  runs use initial settings;live reload requires existing wiring/tuning launcher.
- 257Python tests,native89/14/25and material14checks perarch PASS. Preliminary SDK
  material gate020736-930151PASS:0→2→1emission,.4→.7→.5roughness,invalid99rejected.
  Full matrix/preflight/archive pins recorded inRun49 after completion. No SFC launch,
  no stage/commit. Existing Run40–48 work retained,HEAD2fa8032,index empty.
- Do NOT infer sponsor visual confirmation from offline SDK tests. KnownSDK40and
  pre-task014955runner unexpected-renderer-exit classification remain unresolved.
- Exact next action AFTER final qualification: SAME start_light_tuning_session.ps1;
  observe restored markings,save materials.toml edits,exit SFC normally. No RE or
  repeat camera/UV discovery;no hidden live process/session required to resume.
- **READY FOR SPONSOR TUNING:**twelve FINAL source-matched GPU gates022120-968869
  through022538-965332PASS;read-only tuning preflight PASS. Run49 has exact receipt/
  archive/hash pins. Final receiptSHA3DEA262623CC30990F0C506C58DC9F0689B9F70DD20BC3BAE25E17985598FCD1.
  30illumination pairs on recorded fca fixture;not new SFC gameplay. No active game/
  renderer/test process. Total retained8,601,092,811B;both clients unchanged;
  current light values preserved. No stage/commit. SDK emission fallback is black.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 separate project dome plus reader fix

- Run48: [independent project light](runs/2026-10-18-codex-separate-project-dome.md).
  New optional project_fill entry,disabled/dome/.05,independent of native weights/
  conversion/master. Both captured lights and all sponsor tuning values preserved.
  Can change type too. One enabled dome total. Native200B packet unchanged;
  shape companion nowv2/808B/three rows,source-matched backend required.
- Run47 Windows share-delete snapshot reader/nonfatal busy recovery retained.
 252Python/native89/14/25perarch PASS; preliminary independent-dome SDK on/off/on
  PASS. Final11GPU/preflight/archive inRun48. No SFC launch,stage or commit.
- Exact next action after qualification: SAME tuning launcher;enable project_fill
  and adjust its own intensity;exit normally. Review new read counters/PROJECT
  light receipts/normal exit. Do not re-open native-light RE or infer captured GI.
- **READY FOR SPONSOR TUNING**: final11source-matched GPU gates and preflight
  PASS,including independent .05dome on/off/on;252Python/native89/14/25checks
  perarch PASS. Current active project_fill disabled;native settings preserved.
  Run48 has exact receipt/archive pins. Actual gameplay/recovery still pending;
  no stage/commit and no active game/renderer session.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 native light reader sharing fix

- Run47: [snapshot read fix](runs/2026-10-18-codex-light-snapshot-sharing-fix.md).
  Actual012229tuning run320.594s,15accepted edits,5566drawn/failed0,then uncaught
  snapshot PermissionError. Original result PARTIAL,normal exit/unload not proven.
  No game/controller remains at review;files/settings unchanged in original result.
- Python reader now explicitly shares read/write/delete with atomic replacement;
  skips busy/missing updates at next poll without extending native timestamp/TTL.
  New busy/recovery counters;malformed/other IO not hidden. No config edits/native
  changes/ACL relaxation.250Python tests PASS including actual Windows exclusive
  lock→failure→next-read recovery and handle cleanup. GPU/preflight pins inRun47.
- Exact next action after qualification: SAME start_light_tuning_session.ps1,
  continue tuning and exit normally;review read_busy/read_recoveries and result.
  Do not re-run short90s wiring test or force another movement exercise.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 interchangeable light types

- Run46: [per-light type controls](runs/2026-10-18-codex-interchangeable-light-types.md),
  [probe](reconnaissance/probes/REMIX-LIGHT-TYPES-001.md).
- Sponsor corrected scope: either light can change type, not just added-only dome.
  Active lights.toml now has type/settings on BOTH IDs; both still directional,
  existing .07 conversion/master1/angle1 values preserved. Dome/sphere/spot/
  rectangle/disk/cylinder supported as Remix overrides,not recovered native roles.
- Companion552B revision/checksum contract plus existing200B source packet;
  uniform or bounded8bit image-based dome,one enabled dome. Details/provenance/
  limits in probe. Native geometry diagnostic remains OFF;original rendering ON.
- Preliminary real SDK standalone type cycle PASS; final qualification recorded
  in Run46. Long tuning launcher unchanged;no game started by Codex. No staging/
  commit. Next exact action after qualified preflight: sponsor tunes desired type
  in existing light entry and saves;review actual gameplay/normal-exit result.
- **READY FOR SPONSOR TUNING**:247Python tests,89request/14UV/25wire eacharch,
  ten final GPU gates and read-only --light-tuning preflight PASS. Final011520
  SDK cycle all7types/123drawn/0failed; source-matched receipt requires new
  light_types_qualified flag. Archive/pins inRun46. No stage/commit. Change
  existing native_directional_1 type to dome (empty environment_image means
  uniform fill),not a new ID/section. Existing source identity remains unchanged.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 light tuning launcher

- Run45: [90s stop review](runs/2026-10-18-codex-tuning-mode-selection-review.md).
  Latest005324run explicitly light_tuning=false/MaxSeconds90,clean short-mode
  removal/normal exit/hashes. Not a demonstrated long-mode timer failure. Exact
  launch command unknown;do not blame sponsor or invent root cause. Read-only
  wrapper entry confirms LightTuning=True;preflight PASS. Next use tuning launcher,
  not similarly named wiring launcher;long-mode gameplay still unverified.
- Run44: [tuning preparation](runs/2026-10-18-codex-light-tuning-launcher.md),
  [probe](reconnaissance/probes/REMIX-LIGHT-TUNING-001.md).
- Sponsor confirms first wiring direction alignment; wants strength and softer
  shadows. Actual002556run SDK .75/.125,544native samples,clean controlled hook
  restore/unload,1150drawn/failed0. Final report PARTIAL due wrong analyze function
  name; corrected, original result preserved. Do not claim complete past exit report.
- New default-off start_light_tuning_session.ps1: edits config/lights.toml live;
  normal user exit ends session,30minute tactical/33minute total safety ceilings.
  Latest-only native bank/twoowners,100scene records/owner,5s presentation samples.
  Normal process exit is OS reclamation,NOT controlled live hook-restoration proof.
- No original suppression,weapon-light/GI mapping,architecture change or source
  asset edits. Diagnostic geometry remains OFF. Previous active config retained.
  Existing32MiB evidence/128MiB image limits. No staging/commit.
- **READY FOR SPONSOR TUNING**:243Python tests,native9/13 and89/14/19
  checks eacharchitecture,latest-only worker beyond90s,nine final GPU gates,
  read-only tuning preflight/parser/diff PASS. Exact receipt/archive inRun44.
  Active sponsor settings master.25/angular1degree preserved; configuration
  edits apply2Hz. No active game/renderer session required. Normal process-exit
  tuning cleanup remains to be exercised in actual gameplay;do not overclaim it.
- Exact next action: launch tuning runner,edit/save config while playing,exit
  normally; review runtime result. Long tuning gameplay not yet verified.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 first-pass live-light wiring ready

- [Run43](runs/2026-10-18-codex-live-light-wiring-controls.md):explicit normal90s
  `start_light_wiring_session.ps1`. Fresh type0slots0/1 feed2SDK directional lights;
  provisional light not drawn. Active config `tools/remix_runtime/config/lights.toml`,
  nativeRGB*scalar*conversion*master*per-light ratios,master.5 initially. Last-good
  reload2Hz,outside game. Type5weapon lights/GI NOT mapped in this increment.
- **READY FOR SPONSOR FIRST-PASS TEST**:240Python tests,89request/14UV/19wire
  checks eachx86/x64,9GPU gates PASS. Synthetic SDK test accepts.75/.125 then
  reloads.375/.0625;actual native runtime wiring still unproven. Source-matched
  light_wiring_qualified flag/preflight PASS;exact pins/archive inRun43.
- Atomic200B relay preserves session/owner/model/source/frame/native age;
  config edits do not freshen old observations.500ms light-age,100ms returned
  image-age;missing/invalid state omits extra copy,never native rendering. No SFC
  callback IO/SDK,source asset changes or original suppression. Baseline intact.
- Early atomic report checkpoint+exception fallback added;Run42missing-report
  root still unknown,not retroactively declared fixed/reproduced. New runtime
  report saving needs actual verification. No stage/commit;prior work retained.
- **Exact next action:**sponsor launches normal wiring test,usual skirmish/motion,
  exits at two-beep request. Review before preparing second,low-recording tuning
  mode that ends on sponsor's normal exit. Longer tuning is NOT ready;do not
  silently reuse90s limits or demand appearance tuning during first check.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 native lights captured

- [Run42](runs/2026-10-18-codex-native-light-runtime-review.md):actual223855run,
  641snapshots/533frames/89.937s,2owners/samebank. **CONFIRMED**2persistent white
  type0directional lights:slot0dir(.98893636,0,-.14834046),weight1.5;slot1dir(0,0,1),
  weight.25. Raw directions/weights stable despite384view/508supplied transforms;
  local-direction R.T match1282samples max3e-8. No physical radiance calibration.
- Slots2/3 transient native type5,orange/green;effect association hypothesis,
  standard point-light mapping unqualified. No confirmed3fixedlights or GI.
  Raw unused payload changes are NOT type0light movement. Current Remix inspection
  light still provisional;no captured light/config applied yet.
- Sponsor confirms weapons fire. Same-run active-only recheck:slot2orange moves
  across5samples61.141..61.953s;slot3orange across3samples61.344..61.750s,allowner2.
  Active position changes CONFIRMED,not stale disabled data. Speed/individual
  projectile identity unqualified;do not connect later green sample as same light.
- Worker641written/0drops/0rejected/0queued,3.95MBraw. Launcher exit0,controller
  restoration/unload log true,SDKshutdown0. Critical files/settings independently
  unchanged. **Open deficiency:**original result.json absent,root unrecorded;
  independent curated review is not a fabricated complete workflow report.
- Raw/archive/evidence inRun42;no active game/renderer/Python needed. No stage/
  commit,prior Run40/41 preparation retained. No new production change this review.
- **Exact next action:**offline diagnose/fix report persistence,then qualify
  two type0light conversion and bind controls. Do not guess type5/GI,redo broad
  capture or treat example config as active. No new gameplay requested yet.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 light discovery launcher ready

- [Run41](runs/2026-10-18-codex-native-lights-launch-preparation.md):prepared
  `tools/remix_runtime/start_light_discovery_session.ps1`. Dedicated observer DLL,
  accepted component untouched. Existing semantic callback/worker,5Hz/2epochs/
  max900raw6156Brecords90s,try-queue/no rendering-thread IO. Same textured extra
  ship remains;NO captured light applied yet. Geometry diagnostic OFF.
- **READY FOR SPONSOR RUNTIME TEST:**9core+10queue checks eachx86/x64,actual
  scene-worker drain/decoder test,235Python tests,8GPU gates/preflight PASS.
  Exact pins/archive inRun41. Normal installation hashes unchanged,indexempty;
  uncommitted Run40/41 scoped preparation retained. No active session needed.
- Three lights/GI is sponsor hypothesis,NOT confirmed or capture filter. Native
  ambient/material and Remix indirect illumination may not be discrete bank lights.
  Actual roles/units/world mapping/config binding/per-light shadow capability gap
  remain unresolved. Existing SDK40/startup-partial risks remain separate.
- **Exact next action:**sponsor runs prepared light-discovery launcher from
  elevated parent,usual two ships,brief hold then camera/move/turn/fire normally,
  exits at two-beep request. Analyze full bank/change/raw transforms before
  feeding native lights to Remix or treating settings example as active controls.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 native lights / config increment begun

- [Run40](runs/2026-10-18-codex-native-lights-controls-start.md) records sponsor's
  two goals:[identify native lights and per-light Remix controls](reconnaissance/native-lights-and-remix-controls.md).
  Start clean2fa8032. Existing light bank static41anchors reverified;NO actual
  bank values in current captures. Slot0 is not proven sun;no light IDs guessed.
- Completed offline raw6156B snapshot core/decoder and strict TOML validator/example.
  Renderer-neutral raw capture;backend-specific control policy separate.9native
  checks eachx86/x64,232Python tests PASS. No production hook inclusion,worker,
  runner switch or actual controls binding yet. **NOT ready for gameplay test.**
- Pinned public Remix SDK has no per-light shadow/non-raytraced illumination
  toggle. Request tracked as interface gap;unsupported config rejected,not ignored.
  enabled=false removes light entirely,not shadow-only. Existing textured light
  remains provisional until native values/coordinate mapping are qualified.
- Existing binaries/source qualification unchanged;read-only sponsor workflow
  preflight PASS. No game run/client writes/security changes,stage or commit.
  Working tree now holds this scoped new preparation;no active session required.
- **Exact next action:**connect tested core to default-off existing semantic hook
  with5Hz/2owner/900sample fixed queue,worker and bounded discovery runner;offline
  qualify before sponsor skirmish. Do not feed guessed lights or promote synthetic
  tests to runtime evidence. Then classify lights before wiring config to Remix.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 corrected textured return accepted

- [Run39](runs/2026-10-18-codex-remix-texture-runtime-commit.md):sponsor confirms
  "that did it,works great" and authorizes commit. Actual214915run normal exit,
  clean unload,controller0/renderer0,unchanged critical hashes/settings.1694outputs,
  1692acquired/drawn,failed0. Exact prepared image retained with curated evidence.
- Qualified ship's texture-origin correction **CONFIRMED by sponsor observation**.
  `v=1-v` remains ONLY in textured Remix SDK adapter,not raw capture/OBJ/images/
  bridge. Future D3D9/D3D12 adapters must qualify their own convention. Do not
  treat brightness/native light or other model conventions as solved.
- Earlier214803attempt PARTIAL before tactical gate:controller7,M1StartW failed5,
  root unresolved. Preserved alongside success,not attributed to UV correction.
  Known SDKwarning40 persists despite successful host shutdown. Original ships
  still ON;no replacement,milestone completion or renderer-independence gate claim.
- 223Python tests/preflight/parser/CRC/diff checks PASS;Run38 native8GPU gates
  current. Raw/generated/binaries ignored;reviewed return-path source/tests/docs
  included in sponsor-authorized checkpoint commit containing this section.
  No active process/session required;no push or new gameplay started by Codex.
- **Exact next action:**obtain sponsor direction for next bounded integration
  increment,using accepted additive textured return as baseline. Do not redo
  texture diagnosis,change shared UVs or begin original suppression automatically.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 Remix-only UV correction ready

- [Run38](runs/2026-10-18-codex-remix-only-texture-origin-fix.md):sponsor-approved
  correction only at textured Remix SDK vertex construction:v=1-captured_v,U same.
  Header `remix_texture_coordinates.h`,host log and material provenance explicitly
  label backend-specific policy. Raw captures/live-mesh/OBJ/images/bridge untouched.
  **Future D3D9/D3D12 adapters must qualify their own convention,not inherit this.**
- Native /W4 /WX build plus89request/14UV tests eachx86/x64 PASS;223Python tests
  PASS. Eight offline GPU safety gates PASS;capture-image/texture/visible readiness
  refreshed. Textured maskIoU0.998869,failed0,host/fixture/SDKshutdown0. Read-only
  sponsor workflow preflight PASS. Exact hashes/archive/evidence inRun38.
- **READY FOR SPONSOR RUNTIME TEST**,not yet native visual parity CONFIRMED.
  Original ships ON,continuous90s;no brightness/light/face changes. Both client
  hashes unchanged. Prior dirty work preserved,indexempty,no stage/commit;no active
  session needed. Historical standalone texture-control shutdown PARTIAL stays open.
- **Exact next action:**run `start_return_image_session.ps1 -CaptureShipImage`
  from established elevated parent;usual skirmish,compare extra saucer orientation
  with original,hold briefly for automatic image,and exit at two-beep request.
  No manual timestamp,on/off reproof,model recapture or original suppression.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 texture-origin mismatch isolated

- [Run37](runs/2026-10-18-codex-blender-remix-uv-comparison.md):actual completed
  210454game run normal exit/unload/controller0/renderer0,critical hashes unchanged.
  Saved prepared PNG already shows sponsor-reported saucer reversal;late insertion
  not its source. This is post-mask/pre-AddImage,not raw SDK output.
- **CONFIRMED:**actual Blender5.0.1 importer preserves19,110corner positions/UVs/
  materials;native mesh matches current run byte-for-byte. Both image/group audits
  pass. Asymmetric rendered control demonstrates Blender bottom-origin vs pinned
  Remix/DDS top-origin for identical UVs. Earlier byte equality did not test that.
- **STRONG HYPOTHESIS:**missing adapter origin conversion explains saucer.
  Native visual parity not confirmed. Smallest correction:Remix-only v=1-v,or
  equivalent derived-image row conversion,never both. No production fix made yet;
  captured model/images/OBJ and current qualification remain unchanged.
- Diagnostic probe/scripts/evidence archived;222Python tests PASS;indexempty,
  prior dirty work preserved,no stage/commit. Blender extension-cache write denied
  but import/render/quit completed. Earlier standalone Remix-control shutdown
  remains PARTIAL;brightness/face rejection separate. No active process needed.
- **Exact next action:**apply/offline-qualify the Remix-only origin conversion,
  then visually compare saucer against native ship before claiming parity. Do not
  recapture/rebuild model,flip source assets or start original-ship suppression.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 one-shot prepared ship-image capture

- [Run36](runs/2026-10-18-codex-prepared-ship-image-capture.md) implements sponsor-
  approved one-shot exact prepared-layer capture,not mirror/second render. Same
  private BGRA texture used by AddImage is copied once AFTER mask,BEFORE late SFC
  display-rectangle sampling. Do not call it raw Remix output or final screen image.
- Default-off `-CaptureShipImage` implies textured mode,automatic15s after first
  eligible copy;one PNG+raw256Bheader/BGRA+JSON provenance. External owned reader
  handles Map/IO;game only queues GPU copy/polls event without waiting. Capture
  failure never blocks original rendering. Device recreation cannot rearm/overwrite
  old reader lease. New [probe](reconnaissance/probes/REMIX-PREPARED-IMAGE-001.md).
- Same material/light/UV/mesh unchanged;220Python tests/native build checks PASS.
  **READY:**eight final guarded GPU gates PASS,worker-death isolation PASS,
  prepared_image_qualified=true,read-only preflight PASS;pins/results inRun36.
  Actual SFC one-shot image still pending. No screenshot hotkey or manual times.
- Sponsor confirms exported captured model correct in Blender. Texture reversal
  root remains unresolved;wrong pre-insertion image does NOT uniquely prove NVIDIA
  bug. Next compare actual saved layer before any guessed flip or original removal.
- No new renderer architecture,requirements,client writes,stage or commit. Prior
  dirty work preserved,indexempty. No active process/session needed.
- **Exact next action:**run `start_return_image_session.ps1 -CaptureShipImage` from
  validated elevated parent;usual skirmish,focus extra copy then hold briefly.
  No camera/movement cues this time;exit at two-beep request. Inspect saved PNG.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 captured cruiser exported for Blender

- [Run35](runs/2026-10-18-codex-live-capture-blender-export.md):sponsor accepts
  improved emissionOFF picture,still bright;not a native-light-fidelity claim.
  Latest actual202703run normal exit/controller0/renderer0,clean hook unload,
  original critical hashes unchanged. Saucer reversal remains unresolved.
- Sponsor specifically excludes installed MOD conversion. New OBJ is from fresh
  `20261018-202703-589843-in-game/assets/asset-2.bin` ONLY;fca.mod is label,not read.
  6,370triangles/58groups/56cached original-primary PNGs. Raw positions/normals/UVs/
  winding preserved;no test light/emission,axis flip,repair or secondary glow added.
- Ready `artifacts/remix-runtime/exports/20261018-202703-fca/ship.obj`,MTL/textures
  alongside;portable fca-blender ZIP in same exports parent. Source/image hashes and
  exact float32/group/material readback PASS;215Python tests PASS. Actual Blender
  import/view not yet performed. Reusable exporter refuses overwrite;--verify safe.
- No renderer/qualification change;prior dirty work retained,indexempty,no stage/
  commit. Export/source packet provenance and archived runtime hashes inRun35.
- **Exact next action:**sponsor imports this OBJ into Blender and uses Material
  Preview. Do not convert installed MOD or silently flip saucer texture. No new
  gameplay needed for inspection;subsequent RE stays scoped to sampler/face issue.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 whole-hull emission OFF test preparation

- [Run34](runs/2026-10-18-codex-hull-emission-off-preparation.md):sponsor authorizes
  washout correction/test. Textured material now uses primary map for surface colour
  ONLY;emissive path=null,intensity0,constant0. Original images,UVs,geometry,camera
  and continuous90s delivery unchanged. Secondary glow unapplied. First emissionOFF
  offline fixture too dark:tiny origin light~369units from ship. Textured mode now
  uses one white directional inspection light,radiance1,direction(0,-.7071,-.7071),
  .53deg. Necessary bounded alternative,not native-light recovery. Legacy unchanged.
- Expect less white/self-lit extra copy;may be darker under provisional lighting.
  No native-light parity claim. Saucer reversal remains unresolved/untouched.
  Do not apply guessed UV flips or change several lighting variables at once.
- **READY FOR SPONSOR TEST:**native build/request tests PASS;212Python tests PASS;
  all eight production GPU safety gates refreshed,preflight PASS. Textured normal
 60/60 steady samples,silhouetteIoU0.998869. Exact pins/archive/evidence inRun34.
  Known standalone UV diagnostic shutdown
  PARTIAL is separate;do not treat it as clean production-host evidence.
- Same limits,original ships ON,accepted client unchanged;indexempty,no stage/commit.
- **Exact next action:**run existing `start_return_image_session.ps1 -TexturedShip`
  from elevated testing parent;usual skirmish,observe extra hull colour/detail,
  follow camera/motion cues and exit at two-beep request. Collect/adjudicate run.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 washout diagnosed;flip still PARTIAL

- [Run33](runs/2026-10-18-codex-washout-texture-orientation-diagnosis.md):diagnosis
  only,no production fixes. Every primary map used as BOTH surface colour and
  emission intensity1,plus provisional200radiance light:confirmed configuration
  causing unfaithful shading,strong hypothesis major washout contribution. Exact
  fraction/exposure effects not measured. Do not say washout pixel fidelity proven.
- Actual FCA capture193951:19,110corner vertices/58groups/81images audited exact;
  native UVs,group/primary content assignments,PNG/DDS original pixels unchanged.
  Saucer group45 top.bmp1024square has byte/pixel exact derivatives. No saved
  exporter flip. Filename aliases deduplicate identical content,not wrong textures.
- Texture reversal cause remains UNRESOLVED:possible native image-origin/face
  sampling relationship,not permission for blanket1-v or saucer rotation. Positive
  BMP height alone does not prove native loader semantics. SDK external double-sided
  handling differs from native face rejection;do not guess a repair.
- Added read-only audit tool/tests/evidence/run record;210Python tests PASS.
  Renderer/launcher sources and qualification unchanged;continuous90s policy stays.
  No game/session needed,no client writes,indexempty,no stage/commit.
- Offline asymmetric corner/emission control subsequently captured correct corner
  placement through pinned SDK/DDS;red87→240 with emissionON,strong direct washout
  corroboration. Whole probe PARTIAL:failed after both fenced readbacks,before
  shutdown PASS. Unknown original native exit code;runner now records future code.
  No global SDK/DDS flip in this control. New standalone diagnostic defect logged;
  production binaries unchanged. Details/limits/sample evidence inRun33.
- **Exact next action:**qualify only native top.bmp row-origin/face relationship
  before selecting adapter conversion. No new sponsor run or blind texture flip.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 routine copy stays ON

- Sponsor accepts sharper in-game textured delivery and directs no repeated ON/OFF
  proof unless specifically warranted. [Run32](runs/2026-10-18-codex-continuous-textured-observation.md)
  updates `-TexturedShip` to stay ON throughout90s tactical observation,then stop
  before cleanup/two-beep exit cue. Camera/motion cues unchanged. Legacy diagnostic
  fallback cycle retained;no need for another game run just for schedule.
- Same identity/age safeguards,original ships ON,materials/full-HD path unchanged.
 207Python tests PASS;source qualification refreshed through bounded offline gates.
  Sponsor reports apparent saucer texture reversal/washed-out colours;unresolved,
  not silently fixed by UV flips or claimed native-light parity. No replacement.
- Prior dirty work retained,indexempty,no stage/commit. No active session required.
- **Exact next action:**continue only the next approved bounded visual correction;
  use continuous textured workflow for its test,not another delivery/fallback proof.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 blockiness resolution defect corrected

- [Run31](runs/2026-10-18-codex-textured-resolution-correction.md):two actual
  textured runs184126/184419 normal exit/unload/hash checks;738/737 and737/734
  produced/acquired. Sponsor screenshot confirms coarse extra ship. Do NOT treat
  full-HD transport alone as proof of full-HD rendering. Screenshot tooling out
  of scope per sponsor;no investigation needed there.
- Hidden producer window wrongly remained256x256. SDK Present resizes its swapchain
  to HWND client size,then output copy enlarged it. Fixed client to output size;
  verifies actual swapchain AFTER Present;explicit textured internal scale1.0.
  Full-HD offline maskIoU now0.998869 vs0.920925;edge outliers0,59/59 steady samples.
  Qualification now requires actual resolution marker AND textured IoU>=0.98.
  Prior relaxed textured gate superseded;old evidence preserved,not rewritten.
- Only producer/window/native-resolution qualification changed;original textures,
  original geometry,buffered identity policy,original ships ON unchanged. Brightness/
  provisional illumination not tuned. No original replacement or milestone claim.
- New source pins require final qualified binaries.206Python tests PASS;native
  builds PASS. Final GPU qualification details/evidence inRun31. No active session
  needed;dirty work preserved,indexempty,no stage/commit. SDK40/future-renderer gate
  and native occlusion/synchronized-replacement uncertainties remain OPEN.
- **Exact next action:**run same `start_return_image_session.ps1 -TexturedShip`
  from validated elevated parent;check extra-ship sharpness and exit at two-beep
  request. Do not investigate screenshot tools or suppress original ships.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 textured full-HD delivery READY

- [Run30](runs/2026-10-18-codex-textured-hd-delivery.md): implementation/offline
  qualification complete; **READY FOR SPONSOR RUNTIME TEST**, not gameplay PASS.
  [Probe/command](reconnaissance/probes/REMIX-TEXTURED-RETURN-001.md),
  [contract](reconnaissance/textured-additive-delivery-contract.md) authoritative.
- `-TexturedShip`: fresh original primary textures,1920x1080 actual GPU output,
  no magenta. Extra world-offset copy beside native ship; originals always ON.
  Explicit v4 buffered additive policy retains actual captured frame/pose/camera
  <=100ms source request-age at enqueue; no current-frame relabelling. Small lag
  possible. NOT suitable for suppression/replacement; strict v3 still available.
- Eight final GPU gates PASS;205Python tests;native request89/triplet67 eachx86/x64;
  textured59/59 steady synthetic samples;slow/dead renderer,expired output,disable,
  retirement and legacy strict gates pass. Textured footprint not pixel-perfect:
  rawIoU0.920925 with explicit3px edge/1px centroid criteria;old strict gate unchanged.
  Original81image hashes and both seven-file installation baselines unchanged.
- Fullbright primary illumination is provisional,not native glow/light recovery.
  Missing/alpha primary yields partial. Cold asset preparation not instantaneous;
  native scene-depth/UI overlap and replacement synchronization remain unqualified.
  SDK40 and future-renderer technical gate remain OPEN. No new game run this task.
- Four output surfaces~31.64MiB;images128MiB/logs32MiB separately capped;384MiB
  launch allowance reserve includes archive coexistence.90s tactical/300s workflow.
  Final eight fixtures archived28,713,068B;earlier partial/superseded evidence retained.
- HEAD e96765a,indexempty,prior dirty work preserved;no stage/commit. Files/commands/
  pins inRun30. No active process/session required;qualification pins must match.
- **Exact next action:**run `start_return_image_session.ps1 -TexturedShip` from
  validated elevated parent; familiar two-ship skirmish,follow audible camera/motion
  cues,exit at two-beep request. Adjudicate actual steadiness/textures/cleanup;
  do not repeat pure connection proof or suppress originals.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 future-renderer technical gate recorded

- Sponsor directs future-technology adaptability by design. Recorded
  [SFC-TECH-GATE-20261018-RENDERER-BOUNDARY](decisions/2026-10-18-renderer-independent-boundary-gate.md)
  **OPEN**:[Run29](runs/2026-10-18-codex-renderer-boundary-gate.md). Need versioned
  neutral scene contract,SFC/backend dependency separation,common replay through
  Remix and independent validation consumer,explicit output/lifetime/fallback
  contract,and bounded extension path before architecture freeze/reusability claim.
- Not new CDD requirements,TRL exit,DX12 commitment or second-renderer project.
  Keep current public Remix SDK path;future renderer adapters should reuse SFC
  capture. Do not call present experimental packets renderer-independent already
  or promise all future technologies will work. No immediate implementation here.
- Runtime checkpoint unchanged:[Run28](runs/2026-10-18-codex-offset-copy-runtime-review.md)
  genuine fresh ship visibly returned,285submissions;heavy flicker/coarse256² copy,
  original scene/HUD not blurred. Original ships ON;cleanup/client hashes PASS.
  No replacement,milestone PASS or new game run. SDK40/semantic limitations remain.
- HEAD e96765a,indexempty,prior dirty work preserved,no stage/commit. Documentation
  only;no transient process/session state. Older checkpoints below preserved.
- **Exact next action:**continue bounded stable delivery on real return path;
  carry OPEN renderer-independent gate into next relevant integration planning
  before freezing durable architecture. Do not build speculative abstraction now.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 fresh ship visibly returned to SFC

- [Run28](runs/2026-10-18-codex-offset-copy-runtime-review.md):actual170018-in-game
  completed;953SDKoutputs,285private AND285visible submissions,667rejections,
 0private failures. Sponsor saw copy:"works,flickers like crazy ... low rez".
  **RETURN PATH DEMONSTRATED — additive fresh-ship copy**,NOT replacement or
  milestone PASS. Fresh FCA owner2/rev2,no template. Original ships ON.
- ON→OFF→ON→stop phases behaved:192visible at30s,heldOFF,resumed285by60s,
  held after planned stop. No old Rendering stall. Sparse exact-frame acceptance
  (~6.3visible submissions/s in enabled windows) remains limiting;do not hide this
  by accepting stale pose.256² source is enlarged to native viewport and looks
  coarse. Native camera alignment supported by Run27 offline proof,not a new
  pixel-accuracy/occlusion validation in game.
- Sponsor clarified low resolution affects ONLY extra ship,not original scene/HUD.
  This is appearance corroboration,not exhaustive control checklist.
  SDK40,822semantic rejections/00509843count5398 remain
  separate open findings;not a global no-rejections result.
- Normal exit/controller0/renderer0;restored/unloaded hooks,both seven-file client
  sets independently unchanged;no owned processes/transient component files remain.
  Raw7,238,123B→CRCarchive1,586,949B;paths/hash inRun28. No implementation changes.
- HEAD e96765a,indexempty,prior dirty work preserved;no commit. No active transient
  state needed. No corner/private-only rerun needed to prove return again.
- **Exact next action:**choose bounded stable-delivery work on this actual return
  path before any original suppression;no further private/corner proof needed.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 beside-original offset copy READY

- [Run27](runs/2026-10-18-codex-world-offset-display-correction.md) supersedes
  Run26 inset. Sponsor correctly rejected corner placement;it was analyst scope
  error. -VisibleShip now draws complete SDK camera image in captured native
  viewport,NOT a corner or whole-window fit. Host's existing WORLD translation
  places magenta copy beside original;no additional2D shift/rotation/mesh change.
- Actual native viewport in fixture x200/y30/w1720/h1020;validate bounds against
  current display or omit. Exact current owner/frame/pose/camera checks retained.
  Original ships ON,transparent background,geometry firehose OFF,no stale hold.
  World offset chosen toward roomier side at initial camera;later view changes
  naturally change projected offset. Low256² output may be coarse/intermittent.
- Offline actual proxy/display mask matches independent native projection with
  bilinear alpha sampling IoU0.994603. Two initial oracle failures retained:
  whole-window and nearest-sampling assumptions corrected,not geometry. Top96
  ReShade banner rows excluded explicitly;no retained scene-depth/HUD-overlap claim.
 69native eacharch/199Python/fiveGPU gates PASS;visible_camera_qualified required.
  No actual SFC offset test yet;Run26 live947/20 timing limit remains historical.
- AddonSHA F534CC2BA47D6EB02E2A281CEA30DC1BFD54B1AFAA4DA442FB00750C963A62EE;
  host D2DDFDEA...07CE1F unchanged. Archive/pins/probe inRun27. No SDK40 fix,
  suppression,replacement or milestone PASS. Both client sets unchanged.
- HEAD e96765a,indexempty,prior dirty work preserved;no commit. No owned processes
  active/transient session needed. Old inset qualification cannot authorize test.
- **Exact next action:**run below from usual elevated parent,enter two-ship
  skirmish. Hold initial view briefly;look BESIDE ships for intermittent MAGENTA
  duplicate,usually left at initial view. Single beep small camera move;three
  gently move/turn;two EXIT normally. No extra private-only run or corner test.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Project\SFC-Modernize Engine\tools\remix_runtime\start_return_image_session.ps1" -VisibleShip
```

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 visible ship inset READY

- [Run26](runs/2026-10-18-codex-visible-ship-preparation.md):actual private retest
 145137-in-game continued through both ON intervals,OFF→ON resumed;947published,
 20strict-current private admissions,926rejected,0failures/cancellations. No old
  stall. publication_busy0;original stall cause still not independently confirmed.
  Extra movement/Alt-Tab reported;no precise focus markers or new issue claimed.
  Sparse admissions NOT smooth replacement. Exit/unload/hashes PASS;SDK40 and
 2588semantic rejections(two buckets)remain separate unresolved findings.
- Sponsor now authorized "good enough ... add the ship in". Implemented default-off
  -VisibleShip:real fresh SDK magenta ship in same upper-right256square diagnostic
  area used by triangle;transparent background. NOT world-aligned copy/replacement.
  Original ships/HUD drawing ON;source/camera/owner/frame checks unchanged.
- Initial pre-Present direct buffer draw overwritten;switched to proven late
  ReShade image stage. Native private target SRV displayed only if current source
  key still EXACTLY matches accepted frame/pose/camera/epoch;no stale hold/retarget.
  It may flash or be sparse. No game-thread waits/readback/files;four1MiB outputs.
- Offline actual callback512magenta pixels;outside corner below96 unchanged;
  top96 excluded due independently observed ReShade startup banner. Full SFC
  HUD/control preservation needs sponsor observation.197Python/62native eacharch,
  five GPU gates PASS;new visible pixel qualification mandatory;read-only preflight
  PASS. No actual SFC visible test yet;no milestone/scene-depth/suppression claim.
- New addonSHA5D491FF530ABDDC59C08D855D2C1FFCB07FA1423380349CB77D1F7140349E115;
  host D2DDFDEA...07CE1F unchanged. Details,failed attempts and CRCarchives inRun26.
  Normal return-bin/observer/client files unchanged. HEAD e96765a,indexempty,
  prior dirty work preserved,no commit. No owned processes/transient session left.
- **Exact next action:**sponsor runs command below from established elevated parent,
  enters usual two-ship skirmish;look at upper-right for a small intermittent
  MAGENTA ship copy. Initial beep holdstill;single beep small camera change;
  three beeps gently move/turn;two beeps EXIT normally. Do not require another
  private-only timing run. Review visible submissions and actual sponsor sighting.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Project\SFC-Modernize Engine\tools\remix_runtime\start_return_image_session.ps1" -VisibleShip
```

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 publication recovery READY for retest

- [Run25](runs/2026-10-18-codex-publication-retry.md):busy publication now retains
  completed GPU output;producer retries outside SFC with5s bound. Cancelled and
  invalid outcomes distinct;final host summary reports publication_busy.
  Wire layout/exact frame identity unchanged;no game callback waits added.
- Deterministic busy-guard regression62checks eachx86/x64;triplet65each;
  Python195PASS. Four actual SDK/native/proxy/slow/disconnect offline gates PASS,
  maskIoU1.0 where readback tested. Fresh source/binary qualification regenerated;
  read-only game preflight PASS. Actual SFC NOT launched this run.
- Run24 stall exact cause remains STRONG HYPOTHESIS,not proven by this fix.
  Sustained live/motion/OFF→ON recovery still pending. SDK40 and earlier semantic
  rejections remain open. Original ships ON,private target only;geometry hook OFF.
- HostSHA D2DDFDEA5DFB5AC02D673C3DFCEF54EB5E60DBA682F81E432CFFA4183207CE1F;
  addon/fixture unchanged. Four fixture runs134854/134924/134955/135026 archived
  with CRC;Run25 lists paths/pins. Both installations' seven hashes unchanged.
- HEAD e96765a;indexempty;changes unstaged/untracked,no commit. No owned processes
  left. No transient state needed. Do not use stale qualification or old host.
- **Exact next action:**run prepared -PrivateShip workflow below,usual two-ship
  skirmish. Initial cue hold still;10s small camera change;20s move/turn gently;
  two beeps exit. NO visual change expected. Review progress after10s and during
 45–60s reenable,not just final nonzero counter,before exposing returned ship.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Project\SFC-Modernize Engine\tools\remix_runtime\start_return_image_session.ps1" -PrivateShip
```

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 private return runtime PARTIAL

- [Run24](runs/2026-10-18-codex-private-return-runtime-review.md) is authoritative
  over Run23 READY status below. Sponsor completed prepared private test and
  reports no issues. Fresh FCA,owner epoch2/revision2,no saved template:202
  published triplets,68 exact-current private draw attempts,134 rejects,0 private
  failures. Private counters are not proof of nonempty/moving-pose pixels.
- Progress stops around9.72s;one cancelled publication leaves Rendering lease1
  through90s. STRONG HYPOTHESIS:publish try-lock returns false,host unconditionally
  clears inflight and cannot return to Idle. No contention-specific runtime
  reason counter;do not call exact cause confirmed. OFF/ON/motion recovery unproven.
- Normal exit,controller/renderer0,restored/unloaded hooks;both installations'
  seven critical hashes rechecked unchanged. Sponsor gameplay normal. SDK40 and
  component52 semantic rejections remain open;private invalid0 is a separate scope.
- Raw7,794,792B,CRC-checked archive1,630,171B;locations/hash in Run24. No new
  implementation/game launch;only documentation review. HEAD e96765a,indexempty,
  preexisting dirty work preserved;no commit. No owned game/host/controller active.
- Geometry firehose OFF;original ships ON;private target only. No suppression,
  on-screen ship-return claim or milestone PASS. Exact seam/ABI unchanged.
- **Exact next action:**add deterministic busy-publication regression and fix
  completed-output retry/cancellation in host;offline requalify before repeating
  private runtime. Do not blindly rerun the stalled build or loosen frame identity.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-18 fresh private return READY for gameplay timing test

- [Run23](runs/2026-10-18-codex-fresh-private-return.md),
  [contract](reconnaissance/ship-live-return-contract.md),
  [probe](reconnaissance/probes/REMIX-LIVE-RETURN-001.md),
  [curated evidence](reconnaissance/evidence/20261018-fresh-private-return.json).
  Active approved in-game Remix return-path investigation;prior semantic/M0
  conclusions unchanged. No aggregate TRL or ship replacement PASS.
- Fresh SDK host+worker and native receiver now implemented;actual copied-proxy
  Present callback qualified offline. Draws ONE PRIVATE256square target,never
  backbuffer/ImGui. Original ships/HUD untouched. Actual SFC NOT launched yet.
  First real test intentionally has NO visible copy;measures fresh-frame arrival.
- Exact current source PID/session/owner epoch/revision/model/source/LOD/thread/
  frame/pose/camera checks retained. No stationary-frame exception. Cross-process
  Interlocked reader explicitly adjudicated in contract. Source hooks/addresses
  unchanged:004162B9→0042FD3F→0042E4B2→manager→006AB410;geometry firehose OFF.
  Command592B/Seed176B/Registration184B added to existing4KiB tripletv3 envelope.
- Current source qualified by41native checks eachx86/x64,195Python PASS,actual SDK
  private GPU maskIoU1.0 and copied-proxy callback. Slow1.5s cannot overwrite;
  terminated producer stops admissions and pending GPU use drains. Final four
  gates/source+binary pins in ignored live-return-qualification.json;stale gate
  blocks launch. Rebuild reproduced pins/read-only preflight PASS.
- Fixed buffered startup message and C material alpha-test initialization(0
  rejected ray-traced surfaces despite picking;7 restores). First proxy harness
  misclassified normal host stop;corrected only with explicit PASS/exit evidence.
  Failures retained. Diagnostic magenta material/fixed light NOT native lighting
  recovery or appearance proof. Offline frames held then advanced;actual SFC
  timing and moving-pose pixel fidelity remain unproven. Zero admissions=PARTIAL.
- Added ship_live_* files,live_return.py,qualifier,builder/tests;compile-gated
  addon/game runner/startscript changes. Exact list/commands in Run23. Normal
  return-bin binaries and accepted observer DLL preserved. Older calibration
  source qualification now stale after addon/runner edits:do not bypass guards
  or blindly use old workflow. Fresh mode checks its own offline qualification.
- Four final runs under042305/042313/042322/042331-live-private,all<10s/<7MB.
  All16attempts archived15,179,960B/340entries/CRCverified;raw retained. SDK40
  warning stays open;SFC54/67not exercised. All7critical hashes BOTH installs
  unchanged. No SFC/host/fixture/controller active;no transient tool state needed.
- HEAD e96765a,indexempty;prior dirty work preserved,all edits unstaged/untracked,
  no commit. Ignored local evidence/qualification may require archive restoration
  in another checkout;never substitute old templates or skip validation.
- **Exact next action:**sponsor runs the command below from established elevated
  PowerShell,enters usual two-ship skirmish and follows cues:initial beep hold
  camera/own ship still;later single beep small camera change;three beeps move/
  turn gently;two beeps exit normally. No manual timestamps or extra UAC.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Project\SFC-Modernize Engine\tools\remix_runtime\start_return_image_session.ps1" -PrivateShip
```

Review real admission/timing/cleanup and sponsor normal-behavior report before
exposing the offset copy. Do not suppress original ships or claim on-screen proof.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 offset ship/masked compositor qualified offline

- [Run22](runs/2026-10-17-codex-ship-offset-compositor.md),
  [probe](reconnaissance/probes/REMIX-OFFSET-001.md),
  [curated evidence](reconnaissance/evidence/20261017-ship-offset-compositor.json).
  Sponsor authorized temporary3D offset with original ships ON. Actual Remix
  offset FCAposes120/720 pass independent shifted projection(maskIoU1.0,
  medianZerrors1.82e-7/4.49e-7),native x86 exact masked composite/background and
  tested graphics-state restoration. World translation,not finished pixel shift.
- Wirev3=496B/Key152B adds explicit diagnostic mode/world offset;source native
  pose hash stays intact. Bothx86/x64 65checks PASS.188Python PASS;22syntheticGPU
  checks on10_1,foreign owner/invalid depth/viewport rejected,two target sizes.
  Slow/exit faults leave published1/ACK0/accepted0/READY,no reuse. Positive child0.
- New compositor/analyzer/GPU+Python tests;wire/fixture/consumer/coverage runner/
  builder updated. Exact files/commands in Run22. Actual game addon/observer/
  runner unchanged. First sandbox child-ready failure exact cause unlogged;
  child logging added,scoped external GPU controls passed. Do not call initial
  failure a proven code defect or silently discard it.
- **PARTIAL in-game objective;NOT READY FOR SPONSOR TEST.** Current producer
  replays recorded source states,not a fresh game request. No SFC launched,no
  original suppressed,no milestone claim. Still need actual receiver adoption,
  fresh state scheduling,UI-safe insertion and lifecycle/visibility validation.
  Do not loosen exact-frame/pose validity to show old pixels. Default diagnostic
  material is dark;not a texture/appearance proof. No lighting tuning performed.
- Bounds120s/32MiB(warn16)/96frames;positive~5.42MB. Seven attempts archived
  1,700,179B/226entries/CRCverified;raw retained. SDK common-object warning stays
  open;SFC54/67not exercised. Both installations'all7critical hashes unchanged.
- HEAD e96765a,indexempty,all edits unstaged/untracked,prior work preserved,no
  commit. No live game/host/receiver or session needed for restart. No sponsor
  action needed yet. Preserve previous calibration and triplet evidence.
- **Exact next action:**connect receiver/compositor to a fresh request in the
  copied-game presentation path,originals ON;offline-validate state/lifecycle and
  UI-safe placement before preparing gameplay. Do not launch replay as live output.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 three-output return qualified64bit→32bit offline

- [Run21](runs/2026-10-17-codex-ship-triplet-return.md),
  [contract](reconnaissance/ship-triplet-return-contract.md),
  [probe](reconnaissance/probes/REMIX-TRIPLET-001.md).
  Actual RemixGPUcolor/owner-picking/corrected depth reach a separatex86native10_1
  consumer as one lease. Two freshFCAposes120/720,two packets each,12plane hashes
  exact. No SFC/Toolkit launched,no original ship suppression or milestone PASS.
- New tripletwirev2magic33544653,Wire464B/Key136B at offset512 in independent
  current-user GUIDmapping. Return AND original semantic session/PID,ownerepoch,
  revision,frame,pose/camera hashes,packetSHA,viewport,pickingID,resource epoch.
  Three shared outputs/one in-flight triplet;producerGPUcompletion→READY,
  receiverGPUcompletion→ACK/reuse. Changed/stale identity/resources rejected.
  Consumer.poll cannot ACK before submitted. No waits/fileIO/readback in reusable
  receiver;only standalone test pilot maps private verification staging.
- Source/session/resource guards tightened after developmentv1(416/112);old
  development evidence retained,not final qualification. Final56native checks
  on BOTHx64/x86;184Python PASS. Slow6s/disconnected child faults show published1,
  ACK0,accepted0,READY at abort:expected fault,no overwrite. Nominal host/child0.
- New ship_triplet_wire/consumer/fixture headers,thin x86consumer,isolated builder,
  tests. coverage_probe.h opt-in compile flag;run_coverage_probe.py --triplet uses
  separatetriplet-bin binary. Game addon/observer/runner and originalprobebinary
  unchanged. Full list/commands/pins in Run21;no game workflow prepared yet.
- Each<10s/~5.42MB under120s/32MiB;3shared256square surfaces786432B,one4KiBmap.
  Fouroutputallocations incl existing decoder;full1920sizes bounded NOT exercised.
  Archive2,009,064B/260entries/CRCverified;raw retained. SDK40warning persists;
  nominal process0 not warning-free cleanup. SFC54/67stillopen,not exercised.
- Remaining:actual addon adoption/state/UI-safe composition,device recreation/
  resize/hot-unload lifecycle,live frame latency and visibility/occlusion/effects,
  owner suppression/fallback. Fixture keys refer to captured states,not current
  live game requests. Do not assume30Hz stream or old pixels are synchronized.
- Both installations'all7critical hashes unchanged;calibration qualifier valid;
  no active host/game/controller/child. HEAD e96765a,indexempty,prior dirty work
  preserved,unstaged/untracked,no commit. Light-state values remain unknown.
- **Exact next action:**adopt reusable receiver default-off in copied-game
  presentation path,original ships ON;offline-test state/lifecycle and prepare a
  fresh-output availability test before requesting gameplay. No suppression yet.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 corrected native depth qualified through Remix

- [Run20](runs/2026-10-17-codex-native-depth-conversion.md),
  [curated evidence](reconnaissance/evidence/20261017-remix-native-depth-conversion.json).
  Actual pinned standalone host only,no game/Toolkit/renderer replacement or
  milestone PASS. Existing C++host/observer/addon/return wire unchanged.
- CONFIRMED3freshFCAposes120/420/720,replayed original model/XYcamera with only
  SDKnear=b/a≈1.99993349,samefar. MaskIoU1.0all3;depthmedianerrors1.65e-7,
  1.65e-7,4.32e-7 vs independent nativeZ projection. Sameframe120oldnear~1
  control preserves mask but reproduces.0123745Zerror (expected negativePARTIAL).
  FirsttwoFCAmodel/camera states identical,not3independent motion conditions.
- 72/72nativeGPUoutputcopies and24/24shaderIDbitdecodes exact across4runs.
  Each96frames/~3.6–3.9s/~5.42MB,under120s/32MiB. Archive1,098,542B/152entries/
  CRCverified,raw retained. SDK40-object teardown warning persists in all4;
  normal owned process exits do NOT resolve it. SFC54/67open,not exercised here.
- Standalone256square reference !=original1920x1080/8MSAA grid;Run19 supplies
  separate native-depth corroboration. No new full visibility/culling/alpha/UI/
  effect/suppression claim;Run19~2%residual and tiny KFF remain unqualified.
- Modified opt-in run_coverage_probe.py/tests,probe/contract/readiness/docs;
  181Python PASS. Default historical camera replay unchanged;new nativeZreference
  does NOT change to accommodate negative control. Sourcecapture/semantic/raw
  asset hashes preserved. Both installations'all7critical hashes unchanged.
  HEAD e96765a,indexempty,prior dirty work preserved,unstaged/untracked,no commit.
  No active game/host/controller or tool state needed. Light values still unknown.
- **Exact next action:**define and offline-test bounded color+owner-mask+corrected
  depth return contract into game-side consumer with owner/revision/camera/pose/
  frame validity. Keep original ship enabled;do not repeat camera gameplay or tune
  lights/appearance instead of integrating. No live replacement until qualified.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 calibration captured;native-depth conversion identified

- [Run19](runs/2026-10-17-codex-present-calibration-runtime-review.md),
  [curated evidence](reconnaissance/evidence/20261017-present-calibration-runtime.json).
  Actual20261018-025737-262069-in-game is localOct17. Sponsor reports no issues.
  No additional game launched during review,no original ship suppressed,no
  replacement or milestone/TRL PASS. Active approved return-path investigation.
- CONFIRMED3paired depth/color/semantic snapshots:engine120/420/720 vsPresent
  842/1142/1442,same thread19380/session,~5s apart,both owners,no ambiguity.
  Owner1KFF revision1/frame3asset,owner2FCA revision2/frame4asset. Camera M/V/P
  composition error<=.000173pixel. Worker984records/568796B,2fresh transfers,
  zero failures/drops/invalid/overflow/unsent. Geometry firehose remains OFF.
- CONFIRMED close FCA predicted outline aligns;~98%of2785/2785/2745interior
  samples within2e-5native8MSAA interval. Native screenZ matches,old SDKhalfZ+.5
  zero matches. KFF only4–6half-grid pixels/no interior;not depth-qualified.
  Remaining~2%not explained;no exact pixel/culling/alpha/occlusion/UI PASS.
- Derived standardD3Dcamera near=b/a≈1.99993349 (old~1.0),samefar~30013.91
  yields native-Z equation. This is numerical derivation,NOT yet actual Remix
  output confirmation or proof of native clipping policy. Do not silently use
  old halfZ+.5 depth for replacement or fit values to force correspondence.
- New offline analyze_present_calibration.py and7tests;180Python PASS. Raw packets
  unchanged,generated projectionJSON/3PNGs,curated comparison image/evidence,
  probe/readiness/run updated. No runtime/component/runner/config changed.
  Whole58.48MB<96MiB;images51.61MB<64MiB. Archive5,632,788B/41entries/CRCverified,
  raw retained;new projectionPNGs regenerable,one versionably curated.
- Normal gameexit0,controllerrestore/unload0,host0,proxy/config rollback/all7
  critical hashes in both installations unchanged. Existing5startup54warnings and
  final67persist (same asRun15);separate SDK40stillopen. No live process needed.
  HEAD e96765a,indexempty,all work unstaged/untracked,prior dirty work preserved.
  Light state NOT captured;static bank map in Run18 remains valid,values unknown.
- **Exact next action:**offline-qualify native-Z-equivalent camera conversion
  through actual pinned Remix depth/coverage outputs using these fresh poses/assets.
  Do not repeat gameplay,add appearance tuning or suppress original ships yet.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 light bank located;calibration still READY

- [Run18](runs/2026-10-17-codex-light-state-investigation.md),
  [light-state map](reconnaissance/2026-10-17-native-light-state-map.md).
  Sponsor-away static investigation only. No game/Remix/Toolkit launch,no rendering
  implementation or changes to prepared calibration component/runner/config.
- CONFIRMED static:64native64byte light records at manager+778,enable bytes+1778,
  setter006A9AB0/getter006A9BA0/enable006A9C40. Derived point/direction triples
  +17B8/+1AB8 via supplied object transform006AA550,consumed by006A9790.
  Native type0 directional-like,type1 positional-like;type5 special/unclassified.
  Actual live slots,main environmental source,color/strength/space remain UNKNOWN.
  Do not impose DirectX enums,interpret+28 as universal intensity or guess ambient.
- Important:first disabled slot terminates response loop006A97E4;transform loop
  merely skips disabled slots. Capture enables plus consumed prefix later,not
  capacity-as-active-count. No new probe yet;proposed few bounded snapshots only.
- New read-only verify_light_state_bytes.py confirms41exact PE anchors;173Python
  tests PASS. Map/run/verifier/tests added,HANDOFF updated;raw static JSON ignored.
  HEAD e96765a,indexempty,prior dirty work preserved,unstaged/untracked,no commit.
  No live sessions. Run17 prepared test and limits below remain authoritative.
- **Exact next action:**run prepared `start_return_image_session.ps1 -Calibration`
  when sponsor returns,using instructions below. Do not rebuild/change that
  qualified component to fold in lighting capture silently.

## HISTORICAL PREPARATION / STILL VALID — 2026-10-17 contemporaneous calibration READY

- [Run17](runs/2026-10-17-codex-present-calibration-preparation.md),
  [probe](reconnaissance/probes/REMIX-CALIBRATION-001.md),
  [curated evidence](reconnaissance/evidence/20261017-present-calibration-offline.json).
  Active approved in-game return-path work;no M1/aggregate TRL completion claim.
  No SFC/Remix/Toolkit launched,no original ship hidden or altered this run.
- Added opt-in current-engine-frame semantic table in reserved16MiB live-scene
  mapping;existing30Hz diagnostic stream is NOT treated as synchronized state.
  Snapshot uses fresh owner epoch/model/source/revision,raw native transforms,
  camera/viewport and thread. Native draws/Present must match engine frame and
  same render thread;reject stale,repeated or ambiguous observations. Three paired
  depth/color packets get37392bytes total semantic sidecars. Worker writes only.
- Full semantic observer replaces standalone gate DLL ONLY in -Calibration mode,
  never duplicate hooks. Named tactical gate arms20s measurement;controlled24s
  stop deactivates mailbox,drains/restores/unloads before normal-exit cue. Geometry
  006AB410 hook/private-copy/tint/shading OFF;fresh read-only wrapper capture ON.
  Calibration8asset revisions/32owners/16MiB mapping,64MiB images+32MiB ancillary,
  96MiB run/300s workflow. Original rendering remains authoritative.
- CONFIRMED offline22mailbox checks,170Python tests,strict native builds,paired
  GPU/provider frames2/43/84,producer pre-throttle/worker shutdown checks. Native
  positive/negative callback depth951/953frames and broad592/593frames clean,
  exact10_1 reader,state/resize/recreation intact. Current-source/binary qualifiers
  and read-only -Calibration preflight PASS. No live correspondence claim yet.
- Runtime scripts/helpers/tests/probe/run/curated JSON/readiness updated;exact
  files in Run17. New m1_present_calibration.h and present_calibration.py;
  fullDLL /Brepro;final semanticSHA BCC3BB19276A740E514D5CA4C0A1CF09ACF0169416251C1F552384AE069B8FE1.
  Archive20261017-present-calibration-offline.zip366584B/104entries/CRCverified;
  raw retained. All7critical files in accepted and copied installations unchanged.
- Unknown:actual same-thread/frame ordering and projected ship/native depth,
  retained scene occlusion/UI/effects,synchronized replacement contract. Warnings
  67native and40SDK remain open. Do NOT use nearest-time joins,old process IDs or
  historical camera as live evidence;do not rerun broad pulls or suppress ships.
- HEAD e96765a,indexempty,prior dirty work preserved;unstaged/untracked,no commit.
  No active game/controller/renderer/fixture or tool session needed after restart.
  Runner requires established elevated parent,uses prebuilt offline-qualified
  observer and refuses changed source/binary;no routine sponsor UAC.
- **Exact next action:**run `tools/remix_runtime/start_return_image_session.ps1
  -Calibration` from elevated parent;enter ordinary two-ship skirmish,hold still,
  make one SMALL camera movement at single cue,exit normally only at double cue.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 runtime depth/coverage + camera replay qualified

- [Run16](runs/2026-10-17-codex-remix-depth-coverage.md),
  [contract](reconnaissance/remix-depth-coverage-contract.md),
  [probe REMIX-COVERAGE-001](reconnaissance/probes/REMIX-COVERAGE-001.md).
  No game/Toolkit launched;no original ship hidden. Returned-image gate remains
  proven,one-ship replacement and formal milestone/TRL PASS remain unproven.
- CONFIRMED standalone SDK now directly renders captured FCA geometry:
  6370triangles/19110corners/58groups;opaque default diagnostic material only.
  Three native shared outputs colorBGRA8,depthR32F,pickingR32F.18/18GPU image
  transfers exact;6/6shaderasuint ID decodes exact on native10_1 consumer.
  Picking holds raw uint32 bits,NOT float-valued IDs. Depth matches ordinary
  normalizedD3D Z,not distance;explicit background-1234/ID0 qualified.
- Controlled object movement,retirement and new-ID reappearance passed.
  Historical frame5model/camera with same rigid revision2 asset captured frame4
  replayed without fit/rotation:ID29mask478pixels equals independent native
  composed-matrix raster478pixels,IoU1.0,medianZ error1.8007762153660067e-7.
  This is OFFLINE replay math,NOT same-frame Run15 SFC GPU-depth calibration.
- Final200529-953300-coverage,96frames/6triplets,3.593s,all6checks true,
  5,416,771B<32MiB.159→160Python tests PASS;native output contract30PASS.
  SDK warning40common objects persists despite process/API0,not clean teardown;
  separate SFC/ReShade warning67 remains open. No new driver crash observed.
- Added coverage_probe.h,run_coverage_probe.py,test_remix_coverage_probe.py;
  modified output_probe.cpp/build_output_probe.ps1 only for opt-in standalone
  mode. Probe/contract/Run16/curated evidence/readiness updated. Semantic hooks,
  game/addon/return host and original source assets unchanged. Archive
  20261017-200555-380640-coverage.zip1,470,629B/CRCverified,raw retained.
  HEAD e96765a,indexempty,prior dirty work preserved,unstaged/untracked,no commit.
  No live session/process required after restart. Details/provenance in Run16.
- **Exact next action:** prepare ONE selected-owner/model/camera/native-depth
  contemporaneous calibration capture with frame/session/revision provenance.
  Do not rerun broad capture or -DepthSnapshots unchanged (no semantic fields).
  Do not join Run15 depth with historical frame5 as if same frame,assume30Hz
  diagnostic stream synchronized,or suppress original ship before correspondence
  and coverage/UI/fallback are qualified. No sponsor gameplay requested yet.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 tactical depth contents demonstrated

- [Run15](runs/2026-10-17-codex-depth-content-runtime-review.md):actual
  190353-769314-in-game succeeded,3pairs/zero GPU or I/O errors,ps_4_1 on exact
  10_1,20s tactical/50.172s workflow. Sponsor reports no issues.
- CONFIRMED image content:visible ship silhouette and tactical grid correspond
  to paired color in all3snapshots,including camera change. One clear ship
  visually adjudicated,not all objects/owners.1920x1080,8samples,epoch1,
  Present724/1024/1324 (~5s apart),no invalid depth values. Four native depth
  states observed including enabled writes and LESS_EQUAL,not binding-only proof.
- Normal exit,gate restoration/unload,host exit0,proxy/config rollback,unchanged
  hashes/settings confirmed. Native reference-count warning67 remains unresolved.
  Warning32MiB was expected:images50,700,037B (~48.4MiB)<64MiB;whole55,682,889B
  <96MiB. Verified archive5,136,753B;small raw retained. No new game/code in review.
- Limits:only sample0/min/max/mean retained,not all8samples;PNG nearest-color
  derivative differs by one source pixel from depth sampling phase. Visual
  alignment CONFIRMED,not pixel-exact mask/projection/depth-distance calibration.
  No semantic owner attached,full coverage/UI/effect ordering unproven. No
  original ship suppression,Remix-scene replacement or milestone PASS justified.
- Evidence/docs-only updates:Run15,curated runtime JSON,probe/readiness and this
  checkpoint. HEAD e96765a,indexempty,all current work unstaged/untracked,
  prior dirty work preserved,no commit. Raw results/packets remain unchanged;
  curated sponsor confirmation supersedes raw pending field. No live sessions.
- **Exact next action:** offline-qualify selected-ship Remix coverage/depth and
  coordinate/projection relation against captured SFC evidence before suppression,
  with asset/camera/frame provenance. Do not repeat broad/depth-discovery runs
  unchanged or assume30Hz diagnostic stream is synchronized replacement.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 corrected10_1 depth retry ready

- [Run14](runs/2026-10-17-codex-depth-fl101-correction.md),
  [REMIX-DEPTH-001](reconnaissance/probes/REMIX-DEPTH-001.md).
  Replace probe-only SM5 compute stage withvs_4_1/ps_4_1 private-target sampling;
  original SFC device/translator/install unchanged. No game launched in correction.
- CONFIRMED offline at exact10_1:old SM5 rejected0x80070057;all8sample plus XY
  gradient verified;actual callback positive948frames/3pairs,negative947/0pairs,
  zero state/GPU/I/O errors,normal exits. Broad regressions588/583frames,zero
  drops/state errors including resize/recreation. Python152PASS,native37+13+14
  and controller212PASS,current-source/binary qualification/preflightPASS.
- Status now includes feature level,reader,stage/HRESULT and resource descriptors;
  partial terminal output explains failure,exit cue no longer implies test PASS.
  Qualification rejects newer-mode-only or old-reader evidence. Reproducible DLL
  SHA2565B32A337865F5D92BB7D00AF8E059597C1B48B125166585D8BB60B8663596F02.
- Same bounds:3pairs/20s,CPU<48MiB,GPU new<32MiB,images64MiB/logs32MiB,
  workflow300s,overall10GB. No geometry firehose,Remix renderer or suppression.
  SFC depth content/camera/coverage remain unproven;native reference warning67
  still open. Normal synthetic teardown does not settle SFC cleanup warning.
- Changed depth reader/analyzer/qualifier,fixture/game-runner,native+Python tests,
  probe/readiness,Run14,curated qualification and this checkpoint. Archive
  20261017-depth-fl101-offline.zip328919B CRCverified;raw retained. HEAD e96765a,
  indexempty,prior dirty work preserved,no staging/commit,no live test processes.
- **Exact next action:** sponsor's established elevated shell runs
  `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Project\SFC-Modernize Engine\tools\remix_runtime\start_return_image_session.ps1" -DepthSnapshots`.
  Usual two ships visible,hold camera at first beep,small rotation at next single
  beep then hold,two beeps exit normally. Analyze results before suppression.
  Do not force11_0,rerun broad tracing or reuse process-local resource pointers.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 depth probe needs compatibility correction

- [Run13](runs/2026-10-17-codex-depth-snapshot-runtime-review.md): actual
  185115-506823-in-game finished20s tactical/48.313s total;files0,issued0,
  gpu_failures1,io_errors0. No depth images saved. DO NOT rerun current build.
- CONFIRMED SFC device log feature level0xA100 (10_1);probe init requests cs_5_0,
  incompatible with that device. Offline GPU fixture used highest available
  feature mode,not explicit10_1. STRONG HYPOTHESIS shader creation failed at
  init;generic failure counter lacks stage/HRESULT,so exact API result unmeasured.
  No evidence here that previously found depth resource is absent/unreadable.
- CONFIRMED normal client exit,gate-byte restore/unload,host exit0,proxy/config
  rollback and unchanged critical hashes/settings. Native device-reference
  warning67 persists. Visible behavior not explicitly adjudicated for this run.
  No game launched during review,no implementation fix,new renderer or suppression.
- Documentation-only changes:Run13,curated runtime evidence,probe/readiness and
  this checkpoint. HEAD e96765a,indexempty,prior dirty work retained,no commit.
  No live session must survive restart;Run12 offline results remain historical
  evidence of higher-feature-mode behavior,not qualification of the SFC mode.
- **Exact next action:** offline-test an explicit10_1 device and qualify a
  compatible bounded depth reader with stage/HRESULT diagnostics before sponsor
  retry. Preserve original device/translator settings;do not force11_0 or repeat
  broad logging. No ship replacement/milestone PASS claimed.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 focused depth test ready

- [Run12](runs/2026-10-17-codex-depth-snapshot-preparation.md),
  [probe REMIX-DEPTH-001](reconnaissance/probes/REMIX-DEPTH-001.md).
  Approved in-game return-path investigation continues; returned Remix diagnostic
  image already proven,one-ship replacement NOT proven,no milestone PASS claim.
- Implemented default-off -DepthSnapshots on existing prepared runner. No new
  engine hook,Remix renderer,geometry logger,ship suppression or proxy forwarding
  architecture. Actual immediate-context DSV/state queries discover the current
  R32_TYPELESS/D32_FLOAT,8sample candidate;never reuse Run11 pointer labels.
  Reject multiple matching resources;require same-frame original draw evidence.
- Three paired depth/color packets at >=2/7/12s after automatic tactical gate.
  Private deferred GPU context preserves original state;read all8samples into
  sample0/min/max/mean at half width/height. Nonblocking event/readback;worker
  handles disk. Fixed CPU slots <48MiB,GPU allocations <32MiB,images64MiB,
  ancillary32MiB,20s tactical/300s prepared workflow. Captures ONLY game surface,
  not desktop. Resource changes/ambiguity/readback failure yield PARTIAL.
- CONFIRMED OFFLINE: actual full-support callback fixture3pairs/948frames with
  zero state errors;negative946frames/no depth images;known distinct8sample GPU
  values correct;existing broad positive588/negative580frames,zero drops/state
  errors including resize/recreation. Python149PASS,native37+13+14 and212PASS,
  runner parser/preflightPASS. DLL reproducible across rebuilds:
  SHA25698E7B202A035A03B1F951EF62B343B306289DC45A63DF19D4BF8F3469DB5FCC0.
- Actual SFC depth values/ship silhouettes/camera correspondence still UNPROVEN;
  this preparation is not runtime ship/occlusion evidence. Historical native
  device-reference warning67 remains unresolved despite warning-free synthetic
  snapshot fixture. No game running or launched in this execution.
- Updated tools/remix_runtime/{depth_snapshot.h,depth_snapshot_analysis.py,
  qualify_depth_snapshots.py,return_addon.cpp,return_fixture.cpp,run_return_game.py,
  run_return_fixture.py,start_return_image_session.ps1,build_return_probe.ps1,
  prepare_full_reshade.py,recover_broad_session.py,archive_broad_evidence.py};
  tests/depth_snapshot_gpu_tests.cpp,test_depth_snapshot_analysis.py plus existing
  CLI/archive tests;probe,run record,curated qualification/readiness docs.
  Existing dirty work preserved,HEAD e96765a,indexempty,no staging/commit.
- No live tool/session needs to survive restart. Generated dependency
  qualifications pin sources and DLL;runner rejects stale qualification.
  Archive20261017-depth-snapshot-offline.zip322642B/CRCverified;raw retained.
  Client/proxy hashes remain baseline. Do not rerun broad capture unchanged or
  promote depth binding into safe original-ship suppression.
- **Exact next action:** sponsor's established elevated shell runs
  `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Project\SFC-Modernize Engine\tools\remix_runtime\start_return_image_session.ps1" -DepthSnapshots`.
  Enter usual two-ship skirmish,keep both visible,hold camera at first beep,
  make a small rotation at next single beep then hold,two beeps request normal
  exit. Analyze paired contents before any suppression/replacement work.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 persistent depth candidate found

- [Run11/review](runs/2026-10-17-codex-broad-depth-runtime-review.md),
  [curated evidence](reconnaissance/evidence/20261017-broad-depth-runtime.json).
  Actual182017-086947-in-game succeeded mechanically:10.0002166s/600Present,
  141,285events/18,084,608B,no drops/errors. Normal exit,gate restore/unload,
  copied proxy/config restored,original hashes/settings unchanged. No Remix load.
- CONFIRMED native1920x1080,8sample,R32_TYPELESS resource with D32_FLOAT DSV
  and R32_FLOAT shader-readable view. Created seq909/912/911,respectively;kept
  alive throughout observed window. 67,290draws have it bound. All600Present
  notifications have DSV unbound;599complete frames show depth draws -> unbind
  ->two later non-depth draws ->color resolve/Present. Earlier getters missed
  bound state,NOT evidence of absent/deleted depth. Do not rerun narrow probes.
- Names/labels are process-local,NOT next-run pointers. Static depth test/write/
  compare state and actual depth values/silhouettes remain UNPROVEN. Two late
  draws not identified as HUD. No owner association/safe suppression established.
- New offline inspect_broad_depth.py/tests;Python141PASS,preflightPASS. Verified
  archive1,865,077B;18MBraw retained. No instrumentation/requirements changes,
  staging/commit;HEAD e96765a,indexempty. No new game/session launched in review.
- Full-support native device reference-count warning67 remains unresolved;
  normal exit is NOT warning-free internal cleanup. Sponsor explicitly confirmed
  normal game/HUD/targeting/controls,with no new stutter or visual problems for
  this bounded run (CONFIRMED sponsor observation,not instrumented equivalence).
- **Exact next action:** design/offline-validate one bounded read-only depth
  snapshot plus static depth-state observation using fresh lifecycle discovery
  and correct8sample handling. Verify ship-shaped depth/current camera before
  composition/suppression. No new runtime runner prepared by this review.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 broad startup repaired / retry ready

- Sponsor attempted3times;only first launched game. [Run10](runs/2026-10-17-codex-broad-startup-recovery.md).
  Actual181008-941125-in-game gate failed`Remote LoadLibraryW failed: 24` before
  graphics ready;128B header/0events/no tactical data. Later two refused full
  proxy left in place by safely deferred rollback,not independent GPU failures.
- Test copy restored from exact verified run backup AFTER native inventory found
  no SFC. recovery.json preserves audit;original result/logs unchanged. Original
  accepted install untouched. Full-support exit warning about inconsistent native
  device reference count58 remains unresolved;no clean-runtime PASS asserted.
- Controller now retries ONLY transient module snapshot ERROR_BAD_LENGTH,
  max100attempts/~990ms delays;never retries injection/remote calls. Native212
  checks PASS. Prepared runner builds controller,awaits verified graphics ready
  (<=60s within workflow cap) BEFORE gate injection;records gate binary hashes.
- Failed-run cleanup waits briefly for normal exit. Next executing broad attempt
  can recover one proven interrupted transaction automatically once SFC is absent;
  ambiguity/mismatch/inventory errors fail closed. Native process inventory avoids
  credential-dependent tasklist failure. No global security/UAC changes.
- Python135tests passed;collector unchanged,last native GPU fixtures remain
  applicable,current tool/controller qualification hashes refreshed. No new SFC
  launched in recovery execution. All work unstaged/indexempty,HEAD e96765a.
- **Exact next action:** established elevated parent runs
  tools/remix_runtime/start_return_image_session.ps1 -BroadCapture. Same usual
  two-ship skirmish,briefly both visible,exit normally at two beeps~10s. Keep
  2GB trace/10GB overall cap. Revised startup success still needs runtime evidence;
  do not treat repaired preparation as broad data or ship replacement success.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 broad event capture prepared

- Sponsor approved optional full-support ReShade ONLY offline/isolated test copy.
  [Run09](runs/2026-10-17-codex-full-support-broad-capture.md),
  [contract](reconnaissance/broad-capture-contract.md),
  [probe](reconnaissance/probes/REMIX-RETURN-001.md).
- Official6.7.1 full x86 file6.7.1.2131 pinned separately from old limited2133;
  API18/ImGui registration and formerly unavailable public callbacks verified.
  Installer never run. Accepted install/translator/launcher unchanged.
- Default-off -BroadCapture:all-device resource/view lifecycle,target bindings,
  original draw counts,clear/copy/resolve,viewport/state and Present metadata.
  Startup lifecycle/bindings retained;10s post-gate detail,2GB hard/1GB warning,
  16MiB ring,32MiB ancillary watchdog,10GB overall incl archive coexistence.
  Enumerated events only,NOT exhaustive GPU trace. No images/geometry dumps,
  engine search/geometry hooks,Remix renderer or original-ship suppression.
- Final positive180332-043697:582frames,12,785records/1,636,608B,zero drops/state
  errors,3creation-distinguished depth views caught before unbind atPresent.
  Negative180344-409639:579frames,zero drops/state errors,no depth candidates;
  both normal host/fixture exits and resize/recreate. Synthetic depth test OFF;
  candidate metadata is NOT qualified tactical depth. Failed iterations preserved
  in run09,including earlier synthetic device-hung failures;do not hide/repeat.
- Actual test-copy proxy swap/verified rollback175834-505185 PASS,no game launch.
  -BroadCapture requires current-source offline qualification. Temporarily swaps
  copied proxy,restores proxy/config ONLY after game exit. If game survives error,
  leave DLL resident,exit normally then exact guarded rollback;never hot-swap.
- Native37+13+14 checks/Python127/contract+forwarding regressions passed;final
  checks/archives in run09. Existing changes unstaged/untracked,indexempty,
  HEAD e96765a,no commit/helper. Client hashes unchanged. No actual broad SFC run.
- **Exact next action:** established elevated parent runs
  tools/remix_runtime/start_return_image_session.ps1 -BroadCapture. Usual two-ship
  skirmish,briefly both visible,play normally,exit at two beeps (~10s tactical).
  Report gameplay issues;then review broad.bin/analysis and archive useful data
  before deciding depth/ship replacement next step. No milestone PASS claim.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 broad capture access prerequisite

- Sponsor requests one broad pull retaining the cap. [Run record](runs/2026-10-17-codex-broad-capture-coverage-check.md).
- Pinned ReShade is limited-support: source blocks external resource/view
  lifecycle and target-binding callbacks; historical runtime log corroborates
  limited-build identity. More six-checkpoint logging cannot expose transient
  bindings between checkpoints. No broad capture executed.
- Need approval to qualify matching full-add-on-support ReShade first offline,
  then ONLY isolated test copy, preserving proxy/rollback. Do not patch event
  restrictions or silently change pinned dependencies. Accepted install and
  translator untouched; geometry diagnostic hook remains OFF.
- Proposed metadata detail10s/2GB hard/1GB warning; overall10GB includes
  derived/archive coexistence. Budget/queue/drop safeguards must be implemented
  and tested before use. This is NOT a prepared broad runner.
- This run docs only; original/copy hashes unchanged, index empty, no staging,
  commit, game launch or helper. Existing preparation preserved below but is not
  a substitute for broad resource/binding event coverage.
- **Exact next action:** approval to qualify full-add-on-support ReShade in
  offline fixture and isolated test copy. No gameplay needed yet.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 expanded six-phase search ready

- Sponsor explicitly requested expanding/modifying narrow search.
  [Run](runs/2026-10-17-codex-expanded-depth-search.md),
  [probe](reconnaissance/probes/REMIX-RETURN-001.md). Default-off -SearchDepth
  captures full90s at engine0069E300/0069E3D0/0069E41B/0069EB90 plus DXGIPresent
  and overlay. No8sample limit or ship/name/size/resource-ID filter.
- Six phase counters incl missing/skips/lastTick;32fixed resource/view descriptor
  rows,overflow explicit,2304B versioned extension within4KiB securemapping.
  Still selected nativecontext/creationthread,not GPU-memory inventory or
  transient bindings entirely inside translator calls. No readback/images.
- Four startup-only exact-byte main-image hooks; flags/GPR/DF/FPU/SIMD/stack
  preserved. Mid-callFF5128/85C0 replayed in residentDLL then resumesoriginal+5,
  so originalEndScene cannot return into freed trampoline during detach. Worker
  enrolled-thread detach verifies originalbytes/mask15; no hot unload on error.
- Positive/negative six-phase native fixturesPASS; all6seen,state_errors0,
  resize/recreation and restored15/normalexits. Slow in-flight detach162721-538839
  passed; finalnegative162729-548353 passed. Legacy narrow mode retained.
  37+13native checks,Python113tests(final),PSparse/preflight/diff checks.
- No SFC launched this execution. Observation-only host,no Remix or triangle.
  Original/copy hashes unchanged. HEAD e96765a,indexempty,allchangesunstaged/
  untracked,no commit/helper. Driverfault+40-object warning remain open.
- **Exact next action:** established elevated parent runs
  tools/remix_runtime/start_return_image_session.ps1 -SearchDepth;
  usual two-ship skirmish,play normally until two-beep exit,report any issues.
  Adjudicate full-window phase coverage and bounded resource table before any
  replacement work. No original ship suppressed; no aggregateTRL claim.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 both presentation getters negative; scene-end candidate

- [Latest review](runs/2026-10-17-codex-early-depth-runtime-review.md),raw
  150957-452095-in-game. Sponsor no issues. Eight scope2 pre-effects Present
  samples,0boundDSV. Previous overlay also0/8; DO NOT repeat either unchanged
  presentation probe or infer SFC has no depth. Both availability hypotheses
  resolved negatively for this fixture.
- Observation-only host did NOT load Remix;allimagecopy/draw/producer counters0.
  90s tactical/165.859s prepared,1079483B evidence. Game/controlhost/controller
  exit0,gate restored/unloaded,READY0/sharedHandle0,no surviving owned processes.
  Original+copy client hashes and original critical files/launcher paths unchanged.
- Existing M0 map+exact disassembly identify distinct candidate: scene-end
  0069E3D0 flushes at0069E40B,then Device3::EndScene call0069E41B(bytesFF5128),
  HRESULTtest0069E41E(bytes85C0). Sampling after final flush/before EndScene may
  expose depth before presentation. CANDIDATE ONLY,no depth there yet confirmed.
- **Exact next action:** design/offline-validate default-off eight-sample probe
  around that engine boundary,ABI/state preservation and safe same-process
  native-context getter connection first;no guessed pointers/blocked add-on
  events/proxy replacement/ship suppression. No next runner prepared this review.
- Return-path demo remains historicalCONFIRMED;one-ship replacement unproven.
  Driver617.42+0xF10CF4 crash and40-object warning remain unresolved (not tested
  by observation-only host). HEAD e96765a,indexempty,existing changes unstaged/
  untracked,no commit. Prior106Python/native37 checks remain baseline.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 earlier-depth test ready; renderer fault retained

- [Current preparation](runs/2026-10-17-codex-early-depth-preparation.md),
  [probe](reconnaissance/probes/REMIX-RETURN-001.md). Earlier public
  addon_event::present precedes ReShade effects; reshade_present does NOT.
  Allowed by existing limited proxy,no new hook/proxy/renderer architecture.
- Exact active-runtime device/window/backbuffer filter;8descriptor checks>=1s,
  after tacticalgate,no rebind/copies/readbacks/waits. Optionalscope2at176,
  depthViewFormat180;mandatory256B/v2prefixunchanged. Descriptor is NOT qualified
  tactical depth,pre-HUD ordering or replacement coverage.
- Offline positive8/8 and negative8/0; corrected harness distinguishes native
  resource44/bind72 from view45 via independently logged native descriptor.
  New READ-ONLY workflow -InspectEarlyDepth -ObservationOnly does NOT load Remix.
  Controls same secure channel,component image flag0; no triangle/ship changes.
- Verified renderer defect: default-mode offline143920-741724 host crashed in
  nvoglv64.dll617.42+0xF10CF4,even default material. Windows event corroborates;
  previous custom-material-only implication rejected. Original stand-in still
  drew1485frames/state_errors0. Do NOT claim default renderer regression passed,
  blindly rerun faults,update drivers or suppress ships on this evidence.
- Read-only fixture144223-961088 positive8/8,411frames;144236-165845 negative8/0,
  412frames. Both resize/recreate/state checksPASS,host+fixtureexit0,zeroimage
  copies/draws.106Python tests/native37wire checks/PSparse/preflight/diffPASS.
  Original/copy client hashes unchanged,no owned process/session survives.
- HEAD e96765a,indexempty; all existing/new changes unstaged/untracked,NOcommit.
  Return-path demo remains historicalCONFIRMED;one-ship replacement UNPROVEN.
  Runtime stability,40-object warning,depth/coverage/owner-frame matching open.
- **Exact next action:** sponsor from established elevated parent runs
  tools/remix_runtime/start_return_image_session.ps1 -InspectEarlyDepth -ObservationOnly;
  usual two-ship skirmish,briefly both visible,play normally,exit aftertwo beeps.
  No triangle expected. Adjudicate8early depth descriptors before another capture
  scope or original suppression. No manual timestamps/admin dialogs/RE needed.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 late visibility sampled; no bound DSV

- [Runtime review](runs/2026-10-17-codex-late-visibility-runtime-review.md), raw
 061033-016248-in-game. Sponsor reports no issues. Eight post-gate late-overlay
 descriptor checks,depthPresentSamples0,all descriptor fields0. CONFIRMED only
 no currently bound DSV at this insertion for sampled fixture,NOT no scene depth.
- Return path still functional:662images transferred/ACKed,2712draws,0stale/error;
 90s tactical/122.422s total,1079401B evidence. Game/host/controllerexit0,gate
 restored/unloaded,READY0/sharedHandle0,no surviving owned process/session.
 Original critical files/launcher paths unchanged; no ship suppression.
-40-common-objects warning persists despite retirement drain,unresolved risk.
 Previous read-only late-bound-depth hypothesis resolved negatively; do NOT
 repeat the same unmodified runtime test or claim replacement can safely proceed.
- HEAD e96765a,index empty; existing changes unstaged/untracked,no commit.
 This review docs only,source/assets/requirements unchanged. Return-path success
 remains CONFIRMED; one-ship replacement still additional bounded evidence needed.
- **Exact next action:** locate one earlier supported scope and establish its
 ordering relative to tactical depth and HUD,then prepare bounded observation.
 Do not assume earlier callback depth, use blocked add-on events,replace proxies
 silently,or suppress a ship without qualified matching coverage/visibility.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 cleanup investigated; ship-visibility check prepared

- Sponsor authorized investigation/edits/proceed to ship integration.
  [Current run](runs/2026-10-17-codex-return-cleanup-and-ship-readiness.md),
  [ship readiness](reconnaissance/ship-replacement-readiness.md),
  [probe](reconnaissance/probes/REMIX-RETURN-001.md). HEAD e96765a,index empty,
  all existing and new changes unstaged/untracked; no commit/helper/delegation.
- Existing in-SFC RETURN PATH DEMONSTRATED remains CONFIRMED. No ship suppression
  or formal milestone completion claim. Original/copy client hashes unchanged.
-40-common-objects warning reproduced standalone. Pinned source says counter at
  exit,not40ships or byte amount. Added5s bounded retirement fence; logs confirm
  drain but warning persists. Keep as unresolved runtime lifetime risk, not
  claimed harmless/fixed. Do NOT independently Release registered device, patch
  runtime, or rerun same fence hypothesis blindly.
- Next replacement gap is retained scene depth/coverage and matching frame/owner,
  not returning pixels. Existing asynchronous scene transport and late image UI
  callback do not already satisfy it. Limited ReShade blocks external application
  depth events; don't bypass/replace it silently. No new renderer architecture.
- Default-off -InspectVisibility samples bound DSV descriptor8times,at most1Hz
  AFTER tactical gate,without GPU copies/readback/waits/rebinding or persistent
  COM refs. Optional v2 reserved-byte extension; old workflow remains off/default.
  Descriptor presence is NOT qualified tactical depth. No original ship hidden.
- Final offline055648-235716:8samples/0DSV(expectedfixture),465frames,all5phases,
  state_errors0,host+fixtureexit0,READY0.102Python tests/native36wire checks/build,
  PS parsers/preflight/diff checksPASS. No owned game/probe/session survives.
- **Exact next action:** sponsor from established elevated parent runs
  tools/remix_runtime/start_return_image_session.ps1 -InspectVisibility;
  usual two-ship skirmish,briefly both visible,play normally,exit at two beeps.
  Same triangle sequence,no ship replacement expected. Adjudicate8observations
  before choosing any earlier capture point or implementing suppression.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 RETURN PATH DEMONSTRATED; cleanup warning open

- [Runtime adjudication](runs/2026-10-17-codex-remix-return-runtime-review.md):
  REMIX-RETURN-001 actual test20261017-053407-630582-in-game. Sponsor saw moving
  Remix triangle inside SFC, correct disappearance/reappearance, no game issues.
  CONFIRMED finite additive output return, NOT ship replacement or formalTRL PASS.
- 90s tactical/123.984s workflow;656produced=ACK=presented/copies,2706draws,
  zero stale/error. Disabled/disconnected phases stopped copying/drawing.
  1006500B evidence,524288B output resources. Normal game/host/controller exit0;
  gate hooks restored/DLL unloaded,READY0/sharedHandle0, no owned processes remain.
- Accepted installation critical hashes/global launcher paths unchanged; both
  original+copied clientSHA4D65761D7DD69EF1504070261B81E9C200C0AF18105033E1C4D2222C62320C29.
  Current HEAD e96765a; existing implementation and new review docs unstaged,
  index empty, no commits. Raw result remains unchanged; verdict in curated record.
- Open verified host shutdown warning AFTER SDKShutdown0:
  `[40] common device objects were not disposed of.` No cause adjudicated.
  Normal exit does NOT mean warning-free internal cleanup. Do not guess device
  Release semantics or claim a measured leak. Removed-state separate ordinary
  copied-client startup also remains untested. No suppress-original work yet.
- **Exact next action:** bounded host/SDK registered-device teardown ownership
  audit for warning, then cleanup/removed-state closeout before ship replacement.
  No new sponsor gameplay needed merely to inspect this warning. See superseded
  preparation checkpoint for pinned tools and launch safety; global GUI launcher
  still points at accepted install and MUST NOT be used for this test copy.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 returned-image runner prepared; SFC runtime test next

- Approved return-path work active, HEAD e96765a; NO staging/commit. No helper.
  [Execution record](runs/2026-10-17-codex-remix-output-qualification.md),
  [v2 integration contract](reconnaissance/remix-return-contract.md),
  [probe/runbook](reconnaissance/probes/REMIX-RETURN-001.md).
- CONFIRMED: real Remix runtime output crosses shared GPU surface to separate
  native x86/x64 D3D11 consumers; offline same-proxy frame fixture shows animated
  diagnostic image, disable/re-enable, resize/device recreation and crash-hide.
  Latest20261017-052545-410229-return-fixture:223frames,state_errors0,all5phases.
  Host exit1 is intentional crash simulation; fixture exit0. No SFC game run yet.
- Separate independent copy C:/Project/SFC-Remix-Return-Test prepared; original
  accepted game unchanged. Both client SHA256
  4D65761D7DD69EF1504070261B81E9C200C0AF18105033E1C4D2222C62320C29.
  Global GUI launcher STILL targets accepted install: DO NOT use/repoint it.
  Prepared runner directly starts copied StarFleetOP.exe and verifies suspended
  path/hash before resume. Actual copied-client startup still awaits gameplay.
- Existing copied ReShade is limited-build: automatic addon32 loading DOES NOT
  work. Public external registration/overlay callback works. Detours4.0.1 loads
  SFCRemixReturn.dll at startup only, restores memory headers; no on-disk patch,
  proxy replacement, restricted events or late registration. Default-off mapping,
  exact expected path, two256square surfaces; diagnostic geometry hook stays OFF.
- Runtime1.5.2 and associated SDK0.6.4 pinned. Native-D3D11-created shared BGRA
  ->Remix import->SDK output->GPU completion->private display copy->ACK works.
  Reverse direction failed. Explicit custom-material path hit617.42 driver crash;
  default material works. Do NOT repeat failed material/AI experiments blindly.
- New tools only under tools/remix_runtime; new tests and probe/contracts/run
  docs. Existing semantic implementation unchanged.97Python tests plus3launcher
  rejection tests pass; native return build/tests and latest GPU fixture pass.
  Reused M1 native regression rebuild PASS; final full Python100testsPASS.
  Useful run evidence archived139files/465540B; original small evidence retained.
- READY FOR SPONSOR RUNTIME TEST, NOT RETURN PATH DEMONSTRATED in SFC; no ship
  replacement/milestone PASS. Runner default preflight is read-only. Execution
  uses established elevated parent; no new UAC/security/registry changes.
  Enter usual two-ship skirmish; upper-right green animated triangle ON30s,
  OFF15s, ON15s, renderer stopped/OFF30s. Exit normally after two beeps.
- No surviving transport state should be reused after restart. Rebuild from
  scripts and generate fresh GUID; artifacts ignored. Run record contains exact
  pins, failed experiments and observed limits. No SFC process intentionally
  started during offline preparation. Unexpected timeout leaves SFC alive and
  responsible gate controller to clean itself; record/review their PIDs.
- **Exact next action:** sponsor runs
  tools/remix_runtime/start_return_image_session.ps1 from existing elevated
  parent, enters skirmish, observes image and normal HUD/controls, exits at cue;
  then adjudicate generated result and sponsor feedback before ship suppression.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-17 standalone GPU output prerequisite demonstrated; game integration not started

- Approved return-path implementation is ACTIVE. Sponsor explicitly says use
  available credits; Fuel Guard is advisory, not a stop condition. Continue
  authorized work until the actual gate/test/blocker boundary, not quota advice.
- [Current run](runs/2026-10-17-codex-remix-output-qualification.md) and
  [output contract](reconnaissance/remix-output-contract.md) record pinned SDK,
  runtime, implementation, failures, corrections and exact commands. HEAD
  e96765a; inherited documentation preserved, index empty; NO staging/commit.
- Actual Remix final-colour output crossed GPU-side into an owned SEPARATE
  native D3D11 consumer. Two controlled poses frame15/31, exact pixel-hash joins,
  7442green pixels each, centroidX97->158, same allocation reused. Initial proof
  artifacts/remix-runtime/runs/20261017-042903-415. Slow receiver and mid-transfer
  child exit rejected safely; fresh recovery proof20261017-043509-524. Native
  mapping/header/sequence/security30checks PASS under normal host account.
- This is NOT in-game RETURN PATH DEMONSTRATED or one-ship replacement. No game
  copy, game hook, compositor, original suppression or new gameplay run yet.
  Accepted game remains untouched, exact client SHA unchanged. No owned GPU
  probe/consumer/vendor sample/game process remained at last host-process check.
- Working route: native D3D11 creates BGRA8 shared texture, Remix imports via
  D3D9Ex CreateTexture, SDK CopyRenderingOutput writes it, explicit D3D9 EVENT
  completion precedes publication, child verifies/ACKs before reuse. Forward
  Remix-created handles failed native import in all3tested formats. Do NOT cast
  VkImage to a shared handle or use CPU readback as an output bridge.
- Official release1.5.2 + release-associated SDK0.6.4 pinned/hash-verified in
  ignored artifacts/remix-runtime/deps. Use tools/remix_runtime scripts. Keep
  startup diagnostic settings process-local; default material+green sphere light
  works. Explicit custom material path caused driver nvoglv64.dll617.42 crash;
  earlier material alphaTestType0 wrongly rejected fragments. Do not blindly
  rerun those failed experiments, claim all material registration unsupported,
  or enable AI features on this minimal output test.
- Existing ReShade6.7.1.2133 exports add-on APIs and logs addon32 discovery.
  Pinned official6.7.1 source has reshade_overlay callback even with menu closed,
  while built-in renderer preserves state/input. Candidate insertion only;
  compatibility still needs offline/native validation. Do not replace/bypass the
  existing game-local DXGI proxy. Diagnostic geometry006AB410 hook stays OFF.
- Launcher safety: existing GUI launcher's HKCU Paths/Client2Op and Server2Op
  point to accepted C:/Games installation. Simply copying that launcher DOES
  NOT prove it targets a test copy. Do not launch it or rewrite global settings
  blindly. Qualify a test-local launch method and verify actual executable path
  before any component activation; original client/assets/proxies untouched.
- **Exact next action:** complete isolated-copy launch qualification and prepare
  a default-off, bounded ReShade-supported in-frame image compositor, after
  reviewing standalone GPU proof/fault tests. No ship suppression until sponsor
  verifies genuine returned image inside SFC's frame with normal controls.

## HISTORICAL / SUPERSEDED CHECKPOINT — 2026-10-16 return-path implementation approved, not started

- Sponsor explicitly approved implementation of In-Game Remix Integration —
  Prove the Return Path. [Durable authorization / restart](runs/2026-10-16-codex-return-path-execution-checkpoint.md)
  records scope,gates,bounds and already-discovered API/dependency facts.
- Start from clean committed e96765a. FIRST prove pinned64bit Remix runtime output
  ->standalone D3D11 GPU consumer,then copied-install256square in-game image,
  then gated one-owner replacement. Existing observer32bit;Toolkit not production.
  No runtime/header version mixing,raw VkImage-as-shared-handle assumption,
  CPU screenshot fallback,accepted-install mutation or premature ship suppression.
- Fuel Guard reports approximately0% allowance:session checkpoint BEFORE any
  setup/code/download/game copy/host/hook work. NOT technical BLOCKED/FAIL and
  no attempted gate result. No active process/channel/session needs recovery.
- Only this HANDOFF and authorization run record changed;HEAD e96765a,index
  empty,uncommitted docs only. No staging/commit,new tests/runtime or client edits.
- **Exact next action:** read authorization checkpoint and perform read-only
  matching SDK/runtime/output-sharing capability qualification for standalone
  host->D3D11 gate;resume approved implementation without re-requesting approval.

## HISTORICAL COMMITTED CHECKPOINT — 2026-10-16 completed bridge commit checkpoint

- Sponsor explicitly authorized committing completed live bridge/camera/fresh
  multi-ship work. [Commit review](runs/2026-10-16-codex-live-bridge-checkpoint-commit.md).
  Commit containing this record is the checkpoint;use git log for exact ID.
  Related earlier M1/capture/texture prerequisites included,no raw/generated
  binaries/archives/original game assets. No new rendering implementation.
- Latest actual proof remains [fresh multi-ship run](runs/2026-10-16-codex-fresh-live-scene-runtime.md):
  kff/fca/kft fresh contents,2690 accepted viewer/camera updates,no template,
  original SFC normal,normal exit/hook removal/client hash unchanged. Unknown
  secondary/alpha/deformation/coverage and~25s fca preparation remain limitations.
  Not a full scene replacement or aggregate gate/fidelity PASS.
- Sponsor does NOT want major effort improving the separate Toolkit window.
  Prior recommendation to optimize that viewer's loading is superseded as the
  default next direction:keep the measured delay,but investigate actual runtime
  submission/output integration before choosing optimizations. No final renderer
  architecture or Remix SDK integration implementation approved by discussion.
-93project/52preview-IPC tests and PowerShell parsers PASS;native rebuild/exports
  verified before committing. Index/worktree checked after commit;exact outcome
  in commit record. Ignored raw evidence retained,no deletion/push. No running
  game/controller/owned preview/tool session needed to survive restart.
- **Exact next action:** prepare bounded Remix runtime/output-handoff feasibility
  proposal for sponsor approval. Do not polish Toolkit appearance,blindly rerun
  old capture tests,or begin suppression/composition/image-return implementation.

## HISTORICAL VERIFIED CHECKPOINT — 2026-10-16 fresh multi-ship delivery demonstrated

- [Actual runtime review](runs/2026-10-16-codex-fresh-live-scene-runtime.md),
  session965ba86ea9ad44098ba439e77857f3ce/native20261016-223535-enabled,
  component0.20/protocol3,replay=false. Fresh kff452tri,fca6370tri/58groups,
  kft336tri assets reached viewer;five captures/three unique contents/four
  displayed owner epochs. Sponsor reports worked,including fighters;SFC normal.
  kft corroborates extra model category,not exhaustive fighter/mission coverage.
-2690viewer/camera updates,zero rejects/asset failures,template_loaded=false,
  all native sequence/owner/revision joins and mesh/material readbacks PASS.
  Max actual USD/native camera projection discrepancy<.001pixel. Actual owner
  retirements and requalified same-pointer ships observed;no stale epoch revived.
  LOD0only,in-place deformation/secondary lighting/alpha/general categories still
  unqualified. Fresh geometry+primary-image proof,not aggregate gate/fidelity PASS.
- Viewer initial fca preparation~24.708s packet-write->manifest,first accepted
  fca sample25.110s tactical. Initial owner retired before asset ready,not displayed;
  fresh owner3 requalified. Native capture maximum1.0396ms;no game stall reported.
  Stage-specific read/decode/conversion/USD/GPU timing absent;do not guess sole
  culprit or call cached reappearance a newly rebuilt independent asset.
- Native4540records/2967232B +viewer988509B,images51686290B/95contents,logical
  assetmemory85042944B;all bounds met,8nonwaiting mailboxdrops,zero invalid/
  capturefail/overflow/unsent/iofailure. Native fullwindow5364frames,rejections0,
  finite00509843count5368,geometry hook OFF. Worker stopped,hooks restored,
  component removed,normalexit,unchangedclient;no active SFC/controller/ownedKit.
-344entry7357176B verified runtime ZIP in artifacts/remix-ingest/evidence,
  raw retained.95 original/PNG/DDS hash checks PASS. Docs only this review;
  HEAD fee152f/index empty,inherited dirty work retained,no staging/commit.
  No active sessions/server required to survive restart. No image returned to SFC.
- **Exact next action:** sponsor review/authorize bounded first-asset loading-stage
  profiling before optimizing the~25s fca delay. Do not rerun camera/mesh recovery,
  treat three models as any-enemy coverage,or begin lighting/image-return work.

## SUPERSEDED PREPARATION CHECKPOINT — 2026-10-16 fresh multi-ship bridge prepared

- Sponsor approved fresh geometry delivery for ALL visible mainline ships;first
  fixture two different classes. [Preparation](runs/2026-10-16-codex-fresh-live-scene-preparation.md),
  [probe](reconnaissance/probes/LIVE-SCENE-001.md),
  [protocol](reconnaissance/live-scene-contract.md). No requirements/gate change.
- Component0.20/protocol3:32owner latest-state slots,four acknowledged2MiB
  transfers in16MiB user-only mapping,64revisions. Same hooks/ABI,geometry hook
  OFF. Preallocated bounded capture once/frame,new model/source/list/count/LOD;
  worker owns files/channel. Old protocol2/single-ship entry preserved.
- New start_live_scene_session.ps1 starts EMPTY separate scene,no imported model/
  template lookup. Fresh packet arrays/groups/material bindings read back;
  registry filenames->original image hashes->pixel-exact DDS. Geometry/image
  content sharing,separate owner instances,common origin/game camera. Secondary
  contribution/alpha/damage deformation/non-mainline objects remain unqualified;
  no appearance tuning,lighting extraction or image return to SFC.
- Final native/regression/export checks,93 project/52 preview+IPC tests,PS policy/
  four parsers/diff PASS. Native synthetic8captures/transfers,cleanstop,zero
  failures;busy/disconnected/LOD/slot-reuse tests pass. Final actual-Kit SYNTHETIC
 196updates,3owners/2meshcontents/1hide,zero rejects,projectionerror<.000056pixel;
  DDS screenshot shows textured ships. No new actual SFC run yet;second shape is
  deliberately synthetic,not another newly captured ship class. Do NOT mistake
  early PNG/partial-material rehearsals for success;corrections in run record.
-90s tactical/300s prepared,2700records/owner,16+16MiB state logs,warn8+8;
  256images/4096square/128MiB image output,256MiB logical asset reserve. Existing
  Kit guards/NRC-off/elevation/cleanup retained. ClientSHA unchanged;no game/
  controller/owned Kit left active. Versionable screenshot+verified evidence
  archive recorded. No raw deletion/helper/staging/commit;HEAD fee152f/index empty,
  inherited dirty work retained. No active tool/server state required to resume.
- **Exact next action:** sponsor runs tools/m1_component/start_live_scene_session.ps1
  from existing elevated parent;two different classes,prefer non-Klingon enemy,
  keep both visible briefly/changecamera/move-turn/normalexit at cues. Then
  adjudicate actual fresh mesh+image provenance/gameplay/cleanup. Do not redo
  camera/texture archaeology,launch automatically or begin light/image return.

## HISTORICAL VERIFIED CHECKPOINT — 2026-10-16 camera-aligned live bridge demonstrated

- Sponsor reports "we did it! it worked!" and supplied side-by-side screenshot.
  Historical comparison image was subsequently removed during approved privacy
  sanitization because it included unrelated chat;do not restore or republish it.
  [Runtime adjudication](runs/2026-10-16-codex-live-camera-runtime.md).
- Actual SFC component0.19/protocol2 session009e8edf0d2340919622c3be0426dc6d,
  run20261016-215022-enabled:1858 accepted ship/camera updates from1859 native
  records over89.890s,zero camera/viewer/asset rejects. All viewer sequence/owner
  joins pass;1799 distinct view matrices,1839 object matrices. Independent native
  composition and actual USD projection errors both <.003 nativepixel. CONFIRMED
  live selected-ship camera wiring; not full framebuffer/pixel/lighting equivalence.
- Normal exit/worker stopped/hooks restored/component removed,client SHA unchanged,
  geometry hook OFF. Native+viewer logs1638267bytes,all bounds met. Kit exit0,
  zero remaining owned processes; no active game/controller found. Screenshot is
  visual corroboration, not a synchronized pixel comparison. Sponsor subsequently
  confirmed rendering/controls stayed normal: "yes, everything worked as expected."
-1280 main semantic rejections late72.703–78.078s:640 non-ship visual vtable,
  640 no matching model owner; selected bridge remains one qualified epoch with
  zero rejects. Three general owner retirements,selected epoch not retired.
  Do NOT call this zero general rejections or proven selected-owner lifetime.
  Known00509843 exception5386; no broad new RE warranted by this result alone.
- Prior launch sessionbe1c07d0961a498082e438f92a756bd3 failed game_runner_exit1;
  preserve as PARTIAL,not merged into successfulrun. Cause not retained in its
  supervisor record. Successful retry does not establish startup reproducibility.
-83-entry3024829byte verified runtime ZIP recorded;raw retained. Documentation/
  screenshot only this review; no implementation changes/staging/commit. HEAD
  fee152f unchanged,index empty,inherited dirty work retained. No live session to
  resume. No image returned to SFC,light extraction or gate advancement claimed.
- **Exact next action:** sponsor review this camera-bridge checkpoint and approve
  the next bounded round-trip investigation before implementing lights or image
  return. Gameplay feedback is complete. Do not repeat broad motion/texture
  recovery or tune viewport appearance merely because it is provisional.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 camera-aligned bridge prepared

- Sponsor authorized camera wiring. [Run](runs/2026-10-16-codex-live-camera-preparation.md),
  [probe](reconnaissance/probes/LIVE-CAMERA-001.md). Component0.19/protocol2
  reads/rechecks V+628/P+55C/viewport+75C..770 alongside M/C,96word atomic
  records. Old live mismatch refused,saved48logs remain supported. No new hook/ABI.
- Default live entry now game-camera aligned,selected Klingon ONLY,not HUD/
  background/others/exact lighting. View/Frame controls disabled. Camera/model
  share origin/importscale100; per-update directSPVM vs engineC AND effective
  USD hierarchy/camera projection checks<=.25pixel. Invalid camera hides/PARTIAL,
  no fixed fallback. Explicit --fixed-camera retains old diagnostic.
- Final actual-Kit SYNTHETIC118updates,zero camera rejects,twoepochs/onehide,
  maxprojection error.0000522pixel with viewport/projection offsets,cleanexit.
  NOT actual SFC camera/raster alignment proof. Native build/contracts/exports,
 93 project/44 preview-camera-IPC tests,PS policy/parsers,diff PASS.
- ClientSHA unchanged,no game launched,originals intact;40-entry70951byte
  verified offline archive recorded,no deletion/helper. HEAD unchanged/index
  empty,inherited dirty work retained,nothing committed. No active owned session.
- **Exact next action:** same start_live_bridge_session.ps1 from elevated parent;
  usual skirmish,keep selected Klingon visible while moving SFC camera/zoom,
  exit at two cues. Then adjudicate alignment/gameplay/cleanup/hashes. Do not
  claim synthetic proof real, tune appearance, or start lights/image return yet.

## HISTORICAL EVIDENCE CHECKPOINT — 2026-10-16 active camera state located/recovered

- Sponsor asked find camera data, not camera-mode reconstruction. [State map](reconnaissance/2026-10-16-active-camera-state-map.md),
  [run](runs/2026-10-16-codex-active-camera-investigation.md). Manager+628 view,
  +55C projection,+75C/+760 viewportorigin,+764/+768 size identified through
  setters/getters/composition.36 exact PE code/vtable/constant anchors PASS.
- +5E4=S*P*V;+6B0=S*P*V*M. Existing real1854-record live log permits removing
  objectM to recover combined B without new gameplay. Native17word metadata
  honored, homogeneous divide retained. Numeric recomposition error2.33e-10;
  pinhole factorization3.06e-8, zero exclusions. Lens approx1903.346pixels,principal
  point1060,540 stable; inferred camera position changes. CONFIRMED algebra/static
  relationships, STRONG HYPOTHESIS external camera mapping, NOT pixel-groundtruth.
- Current game config1920x1080 does NOT prove tacticalviewport equalswholebuffer;
  principalx1060 differs from960center. Do not recenter/guess viewportrectangle,
  FOV, near/far or depthinterval. Direct V/P/viewport not yet sampled; independent
  native projected-point alignment still unproven. Camera-control objects untouched.
- New offline analyzer/byte verifier/four tests,93 project tests PASS; initial
  full-suite TEMP omission caused sandboxpermission errors then corrected/pass.
  Native component/livebridge/preview unchanged, no game launched, clientSHA
  unchanged. New curated JSONs versionable; prior raw log already archived,
  no deletion/new bulk. HEAD unchanged/index empty/inherited work preserved,
  nothing staged/committed. No active tool/game/server session created.
- **Exact next action:** prepare camera-aligned live-bridge increment using found
  fields plus bounded same-frame viewport/native projected-point checks; don't
  rerun broad motion/appearance work, label recoveredcamera independently verified,
  or implement light/image-return integration merely because this state is found.

## HISTORICAL EVIDENCE CHECKPOINT — 2026-10-16 real live bridge demonstrated

- [Runtime review](runs/2026-10-16-codex-live-bridge-runtime.md): actual, NOT replay,
  session449e8b016d0f400689b832272e3f4721/M1run20261016-211253-enabled/0.18,
  preview UTCfolder20261017-011234Z-88279951. LocaldateOct16 EDT.
-1851 accepted/0 rejected viewer updates join1854 native records; one verified
  kff owner/model/image epoch, movement AND rotation varied over89.937s. Every
  displayed transform recomputed from native data: delta0. CONFIRMED live
  semantic-to-Remix connection, not only cached export/synthetic playback.
- Sponsor says worked, rough: ship repeatedly flew out of fixed view, view buttons
  do not match named directions. Explicitly nonblocking for feasibility; no viewer
  cosmetic/appearance fix requested. HUD/control comprehensive report not explicit.
  Camera independence and real retirement/reappearance NOT isolated; no full plan
  or formal TRL acceptance claimed. No automatic rerun to chase these now.
- Exit normal/worker stopped/hooks restored/owned game proxy+config removed,
  client SHA unchanged; no active game/controller/owned Kit. CSV342062bytes,
  bridge logs646336+525743bytes, below all limits; no firehose/geometry hook.
- Archive76verified files/1146506bytes under artifacts/remix-ingest/evidence/
  20261016-live-bridge-runtime.zip. No deletion. Only docs/run/probe updates,
  HEAD unchanged/index empty/inherited dirty work retained, nothing committed.
- **Exact next action:** sponsor review and choose next bounded wiring increment;
  do not turn this into appearance/view-button tuning or claim live camera/lifetime
  coverage from offline replay. No running session/tool state survives to manage.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 live bridge ready, NOT runtime proven

- Sponsor rejected premature appearance tuning and explicitly approved Live Bridge
  implementation. [Preparation run](runs/2026-10-16-codex-live-bridge-preparation.md),
  [probe](reconnaissance/probes/LIVE-BRIDGE-001.md),
  [wire/lifecycle contract](reconnaissance/live-bridge-contract.md).
- Component0.18 default-off LiveChannel: existing semantic hook -> nonwaiting fixed
  mailbox -> worker/user-only2MiB shared mapping -> separate Remix session transform.
  Fresh kff452poly/five image-pair content qualification, <=30Hz/2700updates,
  two fresh asset epochs, stale/retire/invalid hide; existing geometry hook OFF.
  No SFC image replacement, normal/winding/UV/material tuning or gate advancement.
- Supplied+6F4 ship-specific setter/caller corroborated with48 exact PE anchors.
  Native row math explicitly transposed for USD, parent op below existing import
  scale100. Ship/world and camera independence require runtime corroboration;
  composed+6B0 NOT treated as world pose. No new hook/ABI assumption.
- Full native build/tests/exports,89 project/41 preview+IPC tests, PS policy/parsers,
  diff check PASS. Final real-Kit SYNTHETIC replay119updates/zero rejects/two
  requalified epochs/one hide, matrix readbacks match, exit0/zero owned processes.
  Replay16.968s, peak scratch2481786bytes, console24544bytes. No SFC launched.
- Useful42-file/65437-byte verified archive under artifacts/remix-ingest/evidence/
  20261016-live-bridge-offline.zip. Initial guard180-vs300 mismatch and sandbox ACL
  restriction documented/corrected without weakening user-only DACL; no deletion.
- Client SHA unchanged; no active game/controller/Kit/session/server. HEAD unchanged,
  inherited dirty work preserved, index empty, nothing staged/committed. New/changed
  files and prepared binary hashes in run record. Toolkit/client originals unchanged.
- **Exact next action:** sponsor runs tools/m1_component/start_live_bridge_session.ps1
  from existing elevated parent, enters usual skirmish, observes selected live kff
  (possibly enemy), briefly changes game camera, exits at two cues. Then analyze
  fresh evidence/cleanup/hashes. Do not rerun texture-branch or appearance-tuning
  tests, claim replay is live proof, or automatically restart on failure.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 material mapping reviewed

- [Review](reconnaissance/2026-10-16-preview-material-mapping-review.md),
  [run](runs/2026-10-16-codex-preview-material-mapping-review.md). Fresh captured
  eligibility supports modes2→1 requests; existing preview input matches all ten
  original hashes and4542 OBJ semantic records. Five product images/primary-group
  session assignments are correct; no source/default-preview correction necessary.
- Important limit: P*clamp(S+L) != modern diffuse + product emission when legacy
  intermediate saturation occurs; modern synthetic light is not legacy vertex L.
  Numeric actual-image sweep documents this distinction, not a measured GPU error.
  Preview remains provisional/fidelity PARTIAL, no brightness or normal repair.
- 36 preview tests PASS, source hashes preserved, diff check PASS; only new review/
  run record and handoff/secondary-role documentation changed. No runtime/Kit job,
  tool session/server/helper; HEAD unchanged/index empty, nothing staged/committed.
- **Exact next action:** when gameplay is convenient, compare a matched SFC and
  preview view at similar angle/scale before any calibration change. No immediate
  sponsor action or new game build needed. Do not repeat branch-settings capture,
  mip/pixel audit, assume physical emission equivalence or alter UV/winding/normals.

## HISTORICAL EVIDENCE CHECKPOINT — 2026-10-16 fallback eligibility captured

- [Runtime record](runs/2026-10-16-codex-texture-eligibility-runtime.md):
  sponsor run20261016-171830-enabled/component0.17 captured mask3/previous
  alpha-test0; textures1,+3D58=511,+8009=0. Fresh same-epoch associations valid.
  CONFIRMED inputs/static branch request mode2 then1. Missing eligibility gap
  CLOSED; actual GPU passes/physical emission/color-space fidelity not claimed.
- 5395frames/338289-byte CSV, image bytes1177434, zero rejected semantics,
  no cap warnings; geometry hook/visual alterations OFF. Normal exit, hooks restored,
  owned proxy/config absent, client SHA unchanged. No active game/controller.
- Six analyzer tests PASS; verified43-file/863557-byte archive, no raw deletion.
  New curated JSON/run record, result/HANDOFF updates only. HEAD unchanged/index
  empty; inherited work preserved, nothing staged/committed. No tool session remains.
- **Exact next action:** offline review existing provisional preview mapping against
  captured fallback algebra; no repeat gameplay for these settings. Texture/fidelity
  still PARTIAL; do not silently change normals/UV/winding/brightness or promote
  eligibility prediction to directly observed GPU passes. Older missing-input claims
  below are historical, superseded by this capture.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 eligibility test ready

- [Preflight record](runs/2026-10-16-codex-texture-eligibility-preflight.md):
  prepared0.17 hash and existing runner routing verified; no further code change
  needed. Earlier runtime result below remains authoritative evidence, not superseded
  by a new runtime claim. Eligibility still unresolved; no new game run yet.
- Existing texture-export entry rebuilds/tests and captures once using automatic
  tactical gate/90s limits. Normal two-ship play, both visible initially; no camera
  routine or expected visual change. Exit normally on two beeps/console request.
- No active game/controller, source/assets unchanged this preflight; index empty,
  inherited work preserved, nothing staged/committed. No persistent test session.
- **Exact next action:** sponsor runs existing start_texture_export_session.ps1
  from elevated parent as documented in preflight; then review new same-epoch
  fallback eligibility values, cleanup and client hashes. Do not repeat0.16 or
  assume predicted fallback requests prove GPU passes/physical lighting fidelity.

## HISTORICAL EVIDENCE CHECKPOINT — 2026-10-16 runtime selects fallback family

- [Runtime result](reconnaissance/2026-10-16-texture-path-runtime-result.md),
  [run record](runs/2026-10-16-codex-texture-path-runtime-review.md). Sponsor run
  20261016-165955-enabled/component0.16 completed normally; new same-epoch kff
  association valid, status1, textures1,+3D58=511,+8009=0. **Fallback family**, NOT
  multi-texture mode0, selected from confirmed inputs/static branch. Exact passes
  UNOBSERVED: fallback validation mask/previous-state were missing. Do not claim
  secondary unused or two-pass confirmed from +8009=0 alone.
- Static eligible fallback mode2→mode1 uses secondary+vertex color, then primary
  framebuffer multiplication (engine blend1,4 ->ZERO/SRCCOLOR). Consistent with
  provisional product, not confirmation of active emission or physical fidelity.
  Current texture result PARTIAL; preview/defaults/requirements/gates unchanged.
- 4792frames/1180detailed events/339458-byte CSV; no rejections/overflow/mismatches.
  Snapshot452triangles/5groups; OBJ position/UV/normal/group records and all ten
  asset hashes identical to accepted capture. New IDs174–183 MUST NOT be confused
  with old170–179. Normal exit/hooks restored/client hashes unchanged, game-owned
  proxy/config absent/no active process. Earlier165819 startup OpenThread87 aborted;
  successful retry authoritative, failure preserved (possible transient race).
- Prepared0.17 (NOT RUN) adds +800C mask/+3F54 prior alpha-test state read/recheck to same
  one-shot collector, no new hook/ABI/native calls/writes. Analyzer preserves
  unknown older fields and predicts only conditional requests, not GPU execution.
  Full native build/tests/exports,89 project/36 preview tests PASS; diff/paths PASS.
- Archive53 verified entries/870797bytes:
  artifacts/remix-ingest/evidence/20261016-texture-path-runtime.zip,
  SHA16a201328f1b5fee0bc397db0ab276378fbb167263c141b624da514b71a1971d.
  No deletion/shared-cache change. HEADfee152f/index empty/inherited work retained,
  nothing staged/committed. No helper/session/server. Runtime0.16 != prepared0.17.
- Sponsor's model-viewer brightness experience recorded as supporting context,
  not calibration proof. Surface/normal convention diagnosis remains separate;
  no silent normal flip/face/brightness correction.
- **Exact next action:** when another normal game fixture is convenient, run
  prepared0.17 texture-export entry and adjudicate remaining fallback eligibility.
  Do not repeat0.16 unchanged, pixel/mip tests or sponsor recognition. No new
  gameplay launched by Codex; no currently running test to supervise.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 offline brightness / surface diagnosis

- [Results/comparison images](reconnaissance/2026-10-16-preview-surface-investigation.md),
  [run record](runs/2026-10-16-codex-preview-surface-investigation.md). Sponsor
  "Looks right from here" accepts provisional appearance, NOT runtime role/fidelity.
- CONFIRMED: quarter synthetic light reduces washed-out appearance; whole-primary
  emission makes formerly black wing/body patches show texture (surface present
  there, not simply missing triangles). Both are diagnostic, not adopted fixes.
 449/452 geometric face/corner-normal directions strongly opposed,2 near-perpendicular,
  1 aligned; convention/lighting interpretation STRONG HYPOTHESIS, not permission
  to reverse normals/winding.40 boundary edges do not prove capture loss.
- LeftHanded/two-sided anonymous USD requests had no useful visual effect despite
  authored readback; GPU facing effect unproven. Do not repeat/adopt them blindly.
  Four bounded jobs16.1–16.4s each/exit0/zero owned processes, <1.4MB scratch each.
  Source geometry/UV/normal arrays/USD/DDS/client unchanged. No SFC/runtime changes.
- New read-only surface auditor + smoke-only diagnostic modes;36 preview/83 project
  Python tests PASS, diff/path checks PASS. Four exact matched above-view PNGs
  deliberately curated/versionable under docs/reconnaissance/images (602648bytes).
  Useful177-entry archive3128354bytes, all entries verified:
  artifacts/remix-ingest/evidence/20261016-preview-surface-investigation.zip,
  SHA2e7dded0cd5be5409a5e2fa51e3e2733eaee0bab13c4d7efb840f2cb006964c3.
- No processes/sessions/helper active, no deletion/shared-cache changes. HEADfee152f/
  index empty; inherited dirty work retained, nothing staged/committed. Milestones
  unchanged; texture/convention/fidelity still PARTIAL. Normal launchers unchanged.
- **Exact next action when sponsor returns:** run prepared texture-export session
  for +3D58 AND +8009, adjudicate fresh selected mesh's branch. No camera phases,
  timestamps or repeat pixel/mip/recognition tests. Do not silently "repair" the
  captured normals. No current sponsor action; bounded offline investigation done.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 provisional lighting preview prepared

- Sponsor authorized "Do what the code suggests. We can verify later" while away.
  [Run/evidence](runs/2026-10-16-codex-provisional-lighting-preview.md). This permits
  a labelled hypothesis preview, NOT confirmation of the missing runtime branch,
  original glow/fidelity, requirement waiver or milestone advancement.
- New separate `tools/remix_ingest/start_provisional_lighting_preview.cmd` uses
  saved accepted capture/import only; default-off `--provisional-lighting` with
  textures/residency. Five proven group pairs -> encoded primary*secondary products,
  lossless separate PNG/uncompressed DDS; five session-only emission assignments,
  intensity1 assumed. UI/manifest explicitly PROVISIONAL / RUNTIME UNVERIFIED.
  No SFC/client/runtime-component/original/import/UV/geometry changes. Normal
  textured and grey launchers remain controls. No source glow claim from suffix.
- Headless enabled16.390s/control16.297s: READY452triangles/11prims, clean exit/
  zero owned processes. Analyst sees localized bright markings/lights and some
  preview indirect spill; original physical lighting/clamping/color space not
  reproduced/proven. Product output1422112bytes, peak scratch<2.8MB;34 preview/
  83 project tests PASS; diff/path checks PASS. Client/image/import hashes unchanged.
- Useful verified97-entry archive1531564bytes:
  `artifacts/remix-ingest/evidence/20261016-provisional-lighting-preview.zip`,
  SHAfca90e38bc7acb462edfe3fc9228a5924a45f896f863a09896956033ae01b707.
  No deletion/cache cleanup. HEADfee152f/index empty/inherited dirty work retained;
  nothing staged/committed. No active game/Kit/controller/session/server.
- Overall texture recovery PARTIAL, gates unchanged. Original runtime active
  predicates +3D58/+8009 still absent from old capture; prepared collector0.16
  remains available and unexecuted. No need to ask sponsor to return now.
- **Exact next action when sponsor is available:** run prepared texture-export
  fixture to capture both predicates, then compare the provisional preview against
  SFC. No repeat pixel audit/mip investigation or assumption of confirmed fidelity.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 secondary role / runtime flag needed

- [Run/preparation](runs/2026-10-16-codex-secondary-role-preparation.md) and
  [role adjudication](reconnaissance/2026-10-16-secondary-texture-role.md).
  Static multi-texture path adds secondary to vertex lighting, then multiplies
  by primary; NOT raw secondary directly added as glow. Exact15 PE anchors/SDK
  corroboration PASS. Active branch in old capture UNOBSERVED: neither +3D58
  nor +8009 was captured. File suffix/ModelBrowser toggle do not close that gap.
- Component0.16 prepared: same one-shot read-only reference snapshot now reads/
  rechecks manager+8009 and +3D58, JSON manager_multitexture_flag and
  manager_secondary_path_word; BOTH nonzero required for mode0 inference.
  No new hook/ABI/COM/native
  write/image dump. Old missing value remains unknown; zero retained. Exporter
  preserves provenance, never auto-enables emission. No game run/glow derivative.
- Full x86 native build/regression/export suites PASS;83 project/29 preview Python
  tests PASS; texture PS policy/parser checks and diff check PASS. Client hashes
  unchanged. No SFC/controller active; no server/session to assume survives restart.
  HEADfee152f/index empty/inherited dirty work preserved; no stage/commit.
- Previous offline softness fix remains valid; sharper residency launcher/grey
  control untouched. Overall texture result PARTIAL, milestones unchanged. Do not
  redo pixel recovery/mip testing, infer +8009 retroactively or reuse old resource
  pointers in a new process. No helper, architecture choice or live replacement.
- **Exact next action:** sponsor runs existing start_texture_export_session.ps1
  from elevated parent, usual two-ship skirmish/play until two exit cues (~90s),
  exits normally. Then inspect fresh same-epoch flag/resources and adjudicate
  branch before any glow preview. This actual gameplay dependency is the stop;
  no visual/timestamp/camera task or administrative-dialog supervision required.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 preview softness resolved

- [Resolution/run evidence](runs/2026-10-16-codex-texture-residency-resolution.md).
  Full original nine-mip DDS chains now show sharp panels in **two fresh previews**
  with child-only `rtx.texturemanager.neverDowngradeTextures=True`. Effective native
  option confirmed in both logs; originals/geometry/UV/lights/camera unchanged.
  Operational fix CONFIRMED; low-detail streaming residency explanation STRONG
  HYPOTHESIS, not exact GPU readback or universal renderer policy. Nearest filtering
  gave coarse/blocky output and was rejected. Minus1 test/history remains valid.
- New `tools/remix_ingest/start_textured_preview.cmd` opens accepted saved ship
  with full-detail residency; old grey launcher untouched. Explicit mode only,
  no SFC/vendor/global config or client edits. All three tests16.1–16.3s/exit0,
  <1.3MiB scratch/<25KiB console/zero remaining owned processes. Client hashes
  unchanged.29 preview tests and81 project tests PASS; diff check PASS.
- Archive128 SHA256-verified entries/2057430bytes:
  `artifacts/remix-ingest/evidence/20261016-texture-residency-resolution.zip`,
  SHA8608c268ee453ae2179f456221ba83d5d4d22bd5349aaaed6496b272452edea9.
  Raw originals/older archives retained; no cache cleanup. HEADfee152f/index
  empty, inherited dirty work preserved; nothing staged/committed. No process
  active or sponsor action required. Source edits/files/reproduction in run record.
- Milestone/gates unchanged. Overall texture fidelity remains PARTIAL: secondary
  image/glow role unproven; brightness/open-looking faces separate. Do not claim
  full texture-recovery PASS, formal TRL4 or start live renderer work.
- **Exact next action:** in the next texture task, inspect only the captured
  secondary-resource render binding/operation to prove its role before glow.
  Do NOT repeat pixel audit/capture, startup loading checks, sponsor recognition,
  nearest/bias escalation or softness investigation. No new task started.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 mip request accepted at startup

- [Read-only config verification](runs/2026-10-16-codex-mip-config-verification.md)
  resolved prior uncertainty without another render. Existing policy-test
  `preview-20261016-120308Z-98f73eb7/job-console.log` lines109–115 confirm exact
  child file parsed;137–143 **effective native RtxOptions after layers/migrations**
  includes nativeMipBias=-1. Earlier inspection missed this block. Do not repeat
  config-loading investigation or call the request simply ignored at startup.
- Actual sampled mip/filter/material-path response remains unproven. The -1
  preview still looked soft; base-only diagnostic was sharper and sponsor agreed.
  No final policy adopted; texture status PARTIAL, other visual issues separate.
- Docs only; no game/viewer/code/settings/asset changes, cache clearing or new
  processes. Existing verified minus1 archive already contains log/config. Diff/
  link check PASS; HEADfee152f/index empty, inherited dirty work retained; no
  staging/commit. Safe restart checkpoint; no further work started.
- **Exact next action:** design one discriminating preview mip-response/sampling-
  path test, using confirmed startup acceptance—not another loading check or
  blind bias escalation. No SFC capture/sponsor recognition repeat needed.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 conservative policy not effective visually

- Sponsor authorized one next preview-only policy test. [Record](runs/2026-10-16-codex-mip-policy-candidate.md).
  Explicit `--textures --smoke --sharper-mip` requests nativeMipBias=-1 only
  in a NEW scratch child config, retaining full original DDS mip chains. Exclusive
  with base-only mode; no defaults/game/assets/UV/geometry/lights/camera changes.
- Job`C:/Project/RemixJobs/preview-20261016-120308Z-98f73eb7`:18.703s/exit0,
  no owned process remains/source USD unchanged. All five DDS hashes equal baseline.
  Visually still soft, close to baseline, NOT the sharper base-only diagnostic.
  Requested value is recorded but **native application/readback unproven**. Do not
  infer -1 merely insufficient or escalate bias blindly; no policy adopted.
- Base-only diagnostic was visibly sharper and sponsor confirmed closer to
  ModelBrowser. Preserve that finding and exact original/PNG pixel audit. Overall
  texture result remains PARTIAL; brightness/surface/glow issues separate.
- 25 relevant tests/diff check PASS. Archive43files597021bytes:
  `artifacts/remix-ingest/evidence/20261016-mip-policy-minus1.zip`,
  SHA5e51c5b7da7dc8f9073184ad5f545e2141aa289dc79a91e53336451c9b6f1b1b.
  No evidence deleted. HEADfee152f/index empty, inherited dirty work unstaged;
  no staging/commit or active process. Quota-safe checkpoint: stop expansion here.
- **Exact next action:** verify whether the native preview loads/honors the child
  mip-bias request before another policy test. No new game capture or repeat
  sponsor-recognition question needed. No further investigation started.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 base-mip A/B sharper

- Sponsor approved scratch-only full-detail A/B. [Run record](runs/2026-10-16-codex-base-mip-comparison.md).
  Sponsor subsequently confirmed **“Yes”**, the sharper result looks closer to
  ModelBrowser. Perceived improvement confirmed, not exact fidelity/full PASS.
  Baseline `preview-20261016-051922Z-c8fef267`; test
  `C:/Project/RemixJobs/preview-20261016-052216Z-f60dc2ed`. `above.png` visibly
  sharper wing panels. Mip availability contributes STRONG HYPOTHESIS; actual
  sampled mip/filter algorithm and sole cause NOT proven. Brightness/dark/open
  surfaces/glow remain separate; overall texture recovery still PARTIAL.
- New explicit `run_mesh_preview.py --textures --smoke --base-mip-only` changes
  only five DDS in freshly owned scratch. Base compressed payload and decoded RGBA
  exact,256² retained; nine mips ->one. No recompression/UV/geometry/lights/camera
  changes. Defaults, original BMP/PNG/imported DDS/USD and grey preview unchanged.
  Helper/test files `base_mip_diagnostic.py`, `test_base_mip.py`;25 tests PASS.
- Test16.313s/exit0/source unchanged/no owned process remains, all original import
  dependency hashes rechecked. Same NRC-off180s/256MiB/8MiB guards; archived44files
  `artifacts/remix-ingest/evidence/20261016-base-mip-comparison.zip`,549225bytes,
  SHAc7a101be37c561ae91fb6865dd53bf8279bbaff8ec9e6706148438093c5916e6.
  No raw evidence deleted, no game/controller/viewer running. HEADfee152f unchanged,
  index empty; inherited dirty work retained, nothing staged/committed.
- Quota checkpoint: stop expanding work here. Do not rerun capture/extraction or
  globally disable mipmaps; this is a diagnostic, not final filtering policy.
- **Exact next action:** review one bounded preview mip/filtering-policy test,
  separately from brightness/surface/glow work. Sponsor comparison is complete;
  do not ask for it again. No further implementation started.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 sampling inspection inconclusive

- [Read-only sampling inspection](runs/2026-10-16-codex-preview-sampling-inspection.md)
  completed; no causal blur diagnosis. Existing texture recovery remains PARTIAL.
  Source/PNG exactness, DDS256² and nine mips remain confirmed; no game changes.
- One bounded unchanged NRC-off smoke job
  `C:/Project/RemixJobs/preview-20261016-051922Z-c8fef267`:16.688s/exit0,
  source USD unchanged/no remaining owned processes. New settings snapshot read
  238 published nodes, no truncation/writes. No published low-detail override;
  **actual native sampled mip/filtering still unavailable**, not zero/default.
  Anisotropy support in logs is not active filtering. Do not claim mip cause.
- Added `preview_sampling_audit.py`/two tests, runner copying/hash and Kit JSON
  snapshot;23 relevant tests PASS. Same180s/256MiB/8MiB guards, three PNG limit;
  no setters or original texture/USD/geometry edits, no new wrappers. No active
  renderer/game/session to assume survives restart. HEADfee152f unchanged/index
  empty; inherited dirty work preserved, nothing staged or committed.
- **Exact next action:** propose one approved scratch-only A/B preview with only
  full-detail texture levels versus the existing mip chain; preserve originals,
  UVs/geometry/lights/camera. No A/B rendering change implemented yet.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 original pixels compared

- Sponsor recognizes captured textured ship but reports softness. Supplied two
  reference screenshots are ModelBrowser1.0.7.2/kff.mod/LOD1, Fix issues OFF,
  diffuse ON, emissive ON then OFF; not in-game SFC screenshots. Panel detail is
  sharper even with emissive OFF. Do not label exact placement/fidelity PASS.
- [Pixel audit](runs/2026-10-16-codex-texture-pixel-comparison.md): all ten BMP
  copies byte-identical and all ten PNG/staged PNG pixels identical to originals.
  Five primary DDS remain256²; BC7/nine mip levels, small nonzero compression
  errors (mean0.819–1.386/255/channel, max38). Preview DDS are exact staging copies;
  no global file-image flip detected. UV placement/sampling/lighting not proven.
- Added read-only `tools/m1_component/compare_recovered_textures.py` and focused
  tests; per-image report at latest run's `TEXTURE-EXPORT-001-pixel-comparison.json`.
  No game/renderer launches, source image/DDS/USD edits or settings changes.
  Original runtime/preview evidence and grey baseline preserved. Same PARTIAL
  texture status; glow role still unproven. HEADfee152f unchanged/index empty;
  inherited dirty work retained, no staging/commit. No active tool process.
- 81 project Python tests/diff check PASS. Direct audit plus unchanged sponsor
  reference PNGs archived separately in `artifacts/remix-ingest/evidence/20261016-texture-pixel-comparison.zip`
  (282995bytes; SHA79daf1b0a9d175b5d20df85429be79a67b33b4131742b2d05d4539ab5c6c2260).
- **Exact next action:** inspect effective preview mip/filtering state read-only
  to distinguish sampling from file conversion before proposing a renderer change.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 real primary textures visible

- TEXTURE-EXPORT-001 fresh capture and primary textured preview succeeded;
  **overall PARTIAL** pending sponsor placement comparison and secondary-image
  role. No TRL/gate change. Sponsor reported gameplay “done no issues.”
  [Result](reconnaissance/2026-10-16-texture-recovery-result.md),
  [run record](runs/2026-10-16-codex-texture-recovery-runtime.md).
- Run`artifacts/m1/runs/20261016-010112-enabled`: same-epoch frame3/79ms,
  owner1/Model00x17ACC518/source0x04AB365C; directly observed
  `assets/models/kff/kff.mod`. Five primary/secondary pairs resolved from fresh
  registry, all ten256² paletted BMPs hash-verified. Group order is2,1,4,3,5,
  NOT filename numerical order. Never reuse the run's resource IDs/pointers.
- 90s normal exit, hooks restored, geometry hot hook OFF, unchanged client hash;
  no proxy/config/game/controller left.5361frames,339469byte CSV. Late bounded
  exclusions retained in result; not zero-rejection/universal path evidence.
- `textured/association-manifest.json` preserves original hashes/assignments;
  original+PNG1177434bytes. No decoded alpha; no assumed colour-key or glow.
  Secondary images retained but not applied as emission. Existing dark/open-face,
  shading and coordinate/world-contract issues remain separate; no silent repair.
- Actual import`C:/Project/RemixJobs/20261016-050350Z-6dffd5be`: vendor validation,
 452triangles and numeric UV/normal/source-group comparison PASS. Separate NRC-off
  smoke`C:/Project/RemixJobs/preview-20261016-050403Z-9003afa9` rendered green hull
  panels/markings; `above.png`, `angled.png`, `front.png` retained. Both jobs exit0,
  no owned process remains/source USD unchanged. Grey preview/default untouched.
- Verified archive`artifacts/remix-ingest/evidence/20261016-texture-recovery.zip`
  (~2.44MB,122files), SHA98215728799ad370beaf542e79ea32ef9ac9b7cdf5dc0eff7ab6c3867abc9e45.
  All-stage images2.83MB, below cap. No raw evidence deleted; caches excluded.
- Current changes: result/run/probe/HANDOFF docs and truthful textured console
  label;21 relevant tests/diff check PASS. HEADfee152f unchanged, index empty,
  inherited dirty work preserved; nothing staged/committed. No active GUI session
  or binding survives to assume. Do not repeat capture just to view saved assets.
- **Exact next action:** sponsor compares saved textured preview hull markings/
  panel placement with SFC; preserve PARTIAL until that and secondary role resolve.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 texture capture prepared

- Approved texture recovery implementation is **prepared/offline validated**;
  not a claim that real textures/glow/placement are proven. M1 amended semantic
  gate sponsor closure still pending; no formal aggregate TRL4/M2 advancement.
  [Run record](runs/2026-10-16-codex-texture-recovery-preparation.md),
  [probe/checkpoint](reconnaissance/probes/TEXTURE-EXPORT-001.md).
- Component0.15 adds default-off `EnableTextureReferences` to the existing
  read-only mesh collector, not a new hook. Native loader0x0042F617–0x0042F68B
  connects source+14/1C IDs to source+18/20 STRS offsets at visual+154. Registry
  0x008CC620/vtable795C54,20-byte entries, resource+8 filename; manager
  +3F60 table corroborates texture identity. Manager+1ED0 enables texture use.
  These are confirmed STATIC relationships; fresh runtime readability/assignments
  remain a hypothesis. IDs are not pointers and must never be reused after exit.
- One same-epoch association, ten unique images maximum; bounded strings/identity
  rechecks; no new rendering-thread disk/image/COM work. Secondary images retained
  but **not labelled/bound as glow**; that role remains unproven. No guessed images,
  face/normal/winding/UV/axis fixes. Geometry hot hook remains OFF.
- New `start_texture_export_session.ps1` uses accepted90s automatic gate/two-ship
  fixture and existing elevated-parent policy. Normal game appearance, no maneuvers
  or timestamps required; two exit cues then exit normally. Offline recovery runs
  after normal exit, creates separate `textured/` originals/PNGs/OBJ/association
  manifest; strict10-image/4096²/64MiB-warning/128MiB-stop envelope.
- Explicit Remix ingestion/preview `--textures` route added; unchanged geometry,
  UV/normal/group comparison gates preview. Existing grey CMD/asset and child-only
  NRC-off120s/180s limits preserved. Real textured ingestion/preview and comparison
  images **not yet run**. Partial manifests name unresolved roles/paths/limits.
- Changes/tests/exact file list are in run record: native full build/tests,
  78 project Python +21 Remix/preview tests, workflow policies, harmless PS5->PS7
  shim and synthetic textured job preparation PASS; diff check PASS. Both client
  hashes unchanged. No installed game changes, SFC process, capture controller,
  new renderer session or owned game-directory proxy/config leftovers observed.
- HEADfee152f unchanged; inherited151-entry dirty baseline preserved plus this
  task's unstaged edits. Nothing staged/committed. Generated builds ignored;
  no real texture captures to archive yet. Previous evidence archives untouched.
  Do not blindly rerun broad RE, the noisy geometry hook, default-NRC GPU-crash
  baseline, or recapture old IDs. Do not overwrite grey evidence or asset originals.
- **Exact next action:** sponsor runs the prepared texture entry from the existing
  elevated shell and completes one normal90-second two-ship skirmish, exiting
  when prompted; Codex then reviews the fresh associations before textured preview.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-16 visible saved-mesh preview

- One-click separate diagnostic viewer now prepared/tested using installed Kit/
  Remix Hydra renderer. **Actual saved mesh visibly rendered; sponsor recognized
  the ship.** Not live SFC integration, recovered textures or faithful surface/
  world contract; no TRL/gate change. [Run record](runs/2026-10-16-codex-mesh-preview-launcher.md),
  [preview definition](reconnaissance/probes/MESH-PREVIEW-001.md).
- Double-click `tools/remix_ingest/start_mesh_preview.cmd` (bundled Python, no
  PowerShell/UAC). Fresh scratch copy of accepted452triangle USD; cameras/lights
  only in anonymous session, no Save/normal/winding/asset changes. Four buttons,
 120s view/180s total; original256MiB scratch/8MiB log ownership guard retained.
- Sponsor corrected90degree **camera label convention**, not the asset: Front+X,
  Side+Z, Above+Y with up+X. Final no-window check rendered corrected views. Camera
  mapping qualified for this capture only, not all engine assets. Above PNG now
  nose-up. Open/dark surface regions remain unqualified; no silent face repair.
- Initial default-NRC viewer produced black output; one visible run logged GPU
  loss. Stop repeating that baseline. Final child-only environment Custom4/
  ImportanceSampled0 disables NRC; local bloom-off config, original low synthetic
  lights. Visible127.625s run exited0 with no owned processes left; corrected
 16.641s smoke also clean. Original/native assets and SFC client hashes unchanged.
  Vendor can write shared caches/config and automatically sent crash telemetry;
  not whole-machine isolation or Codex-requested global settings changes.
- New files: six preview sources/config/entry/tests under `tools/remix_ingest`,
  preview definition/run record; README/current evidence docs updated. Inherited
  dirty work at fee152f preserved, no staging/commit.20tool/native+73existing
  Python tests PASS. Eight owned renderer jobs ended; one prepare-only directory
  has no active process. Sky/window bindings now stale; reobserve desktop state.
- Evidence archive`artifacts/remix-ingest/evidence/20261016-preview.zip` ~5.1MB;
  nine job dirs ~8.9MB retained small, no deletions or global cache clearing.
- **Exact next action:** sponsor may reopen the CMD to inspect corrected views.
  Next engineering question is the separately adjudicated face/normal/handedness
  and units contract; do not recapture/reconvert just to preview or advance into
  live rendering implementation without an approved bounded next task.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-15 real mesh reached Remix

- **Capture/OBJ PASS; actual Remix geometry accepted, viewport preview pending.**
  Sponsor completed MESH-EXPORT-001 and reported no issues. No live Remix route
  into SFC, original texture/material recovery or TRL advancement. Read
  [curated evidence](reconnaissance/2026-10-15-mesh-export-remix-result.md) and
  [run record](runs/2026-10-15-codex-mesh-export-remix-runtime.md).
- Capture`artifacts/m1/runs/20261015-190310-enabled`: owner1/selectedchild0,
  ship0x1065AD88/visual0x0EC8ACD0/Model00x17B0C518/source0x04A9365C. Primary
  wrapper0x006AC5A0/caller0x0042E55D, one accepted57744byte packet,254positions,
 452triangles/1356corners/5source groups. Capture0.0859ms QPC is not frame latency.
  Owner later retired; no retarget. Two observed owners, other mesh6370polygons
  outside512cap. No scope/cap expansion. Hooks restored, normal exit, hashes
  unchanged, owned game proxy/config leftovers absent. Geometry hook still OFF.
- Actual Toolkit job`C:\Project\RemixJobs\20261015-231057Z-19b131ce` completed
 11.781s, exit0/no remaining owned process. Vendor metadata affirmative,11USD mesh
  prims splitting source runs, all452triangles/local coordinates/winding preserved.
  Source-neutral binding, UV and derived unit direction match all corners within
 1e-6; largest normal difference2.98e-8. New offline comparator/tests preserve
  initial decimal-bin false mismatch report and numeric adjudication; no repair.
- Known caveats: native vectors nonunit/opposed geometric winding; OBJ only
  normalizes derivative. Toolkit100x parent scale/Y-up/metersPerUnit1 remains
  unqualified as game/world alignment. Not all ship passes/LODs or actual materials.
  No viewport image or recognizable-ship observation yet; do not call Stage B PASS.
- Evidence zipped251983bytes, raw small data retained, no deletions. Run record
  pins hash/paths/tools/limits.14new-tool/native+73existing Python tests PASS.
  No native/ABI/capture changes, helper, new game launch or user GUI manipulation.
  HEADfee152f inherited dirty work retained;150status paths, nothing staged/committed.
  All owned jobs ended; desktop/admin/user GUI state may not survive restart.
- **Exact next action:** open the existing job's `output/ship.usda` in Remix for
  recognizable mesh/face-visibility/orientation/scale inspection. No repeat game
  capture merely to preview; do not blindly fix normals/axes or build old shim.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-15 bounded Remix preflight

- Sponsor authorized offline preparation while asleep. **Synthetic Toolkit
  ingestion PASS**, not actual ship capture/preview, live integration or gate
  advancement. Driver now617.42 via nvidia-smi; newest GUI log confirms HdRemix
  loading, superseding596.36 rejection only for the new launch. No driver/security
  change, game launch, GUI manipulation or SFC/vendor edit in this execution.
- [Run record](runs/2026-10-15-codex-remix-ingestion-preflight.md) and
  [Stage B runbook](reconnaissance/probes/MESH-EXPORT-001-remix-ingestion.md)
  pin tools/config/limits/jobs/evidence. New `tools/remix_ingest/` owns headless
  process tree with atomic Windows Job Object assignment;180s total/120s conversion,
 8MiB console,128MiB warning/256MiB polled scratch stop, no unrelated Kit killing.
  Shared driver caches not wholly isolated. Tests/build PASS; real source/clients
  unchanged. Prepared component0.14/capture ABI and hot geometry hook off unchanged.
- Restricted sandbox job stalled at async-engine startup, safely terminated at
  deadline; outside-sandbox retry reached a diagnosed missing-plugin registration.
  Explicit vendor plugin activation corrected our command, no installed file edit.
  One corrected run completed4.047s, one mesh/triangle, native local coordinates/
  winding match and affirmative vendor metadata; zero owned processes remained.
- **Known caveat CONFIRMED:** vendor ingestion adds100x uniform parent transform
  for the synthetic OBJ (metersPerUnit1,Y-up). Raw/local mesh unchanged. Normals,
  UVs, transforms and binding recorded, not fully source-qualified. Do not silently
  rescale/reverse faces or claim real-ship preview/consumer PASS from this fixture.
- Changed this execution: seven files under `tools/remix_ingest/`, Stage B runbook,
  this checkpoint and new run record. Inherited dirty work at fee152f preserved;
  no staging/commit. M0 PASS; amended M1 closure recommendation awaits sponsor;
  no aggregate TRL4 claim. No helper/agents or persistent new server/process.
- User's previously open Toolkit may remain; do not assume GUI/admin/sandbox state
  survives restart. All three owned jobs ended; useful evidence ZIP retained
  ignored. Original job directories retained small, no deletions performed.
- **Exact next action:** when sponsor is available, run the already prepared
  MESH-EXPORT-001 two-ship capture once; validate/ingest that saved packet with the
  bounded runner, then adjudicate actual mesh attributes/scale and preview.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 Toolkit renderer rejects driver

- Sponsor launched standalone Toolkit; GUI startup confirmed by current local
  log, but **HdRemix renderer rejects installed596.36**. nvidia-smi independently
  confirms RTX4070Ti/596.36. No exact minimum reported. App startup is not a
  working-renderer or ingestion PASS. [Driver diagnosis](runs/2026-10-14-codex-remix-driver-check.md)
  pins exact log/module lines and distinguishes static error handling/runtime.
- Current log `.../logs/Kit/RTX Remix/1.6/kit_20261014_230017.log`,6032 onward,
  6124/6128: incompatible-driver error and latest-driver guidance. NVIDIA-app
  installer failure sharing this cause remains SPECULATIVE. No driver change,
  restart, cache deletion, compatibility bypass or vendor/game edits performed.
- Standalone package1.6.0-dev remains at `C:\Project\RTXRemix`; capture/OBJ still
  prepared, real ship capture and Toolkit ingestion NOT EXECUTED. No new render
  architecture, gate advancement or helper work. Inherited dirty work preserved,
  nothing staged/committed. User-started Toolkit process/session may still exist;
  reobserve rather than assuming it survived or that renderer is available.
- **Exact next action:** sponsor decides/undertakes driver update, then verify
  installed version and successful Remix renderer initialization before ingestion.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 standalone Toolkit acquired

- Sponsor requested standalone after app installation failure. NVIDIA's official
  GitHub package **1.6.0-dev+main.3f23f80a**, Windows x86_64, downloaded and
  extracted to **`C:\Project\RTXRemix`**. Development build, not stable channel.
  GUI launcher `lightspeed.app.trex.bat`; CLI and model-ingestion schema present.
- ZIP SHA256 verified against published digest; included Kit Authenticode Valid
  NVIDIA Corporation. [Acquisition/provenance record](runs/2026-10-14-codex-remix-standalone-package.md)
  pins official run/artifact, hashes, commands/bounds and payload. ZIP retained
  separately under `C:\Project\RTXRemix-Standalone\download`. ~6.99GB total
  compressed+expanded. All archive paths confined to new destination; no merge.
- No vendor scripts, GUI, warm-up or ingestion launched; portable package
  readiness is not app/consumer PASS. No registry/system install, driver/security
  changes, SFC DLLs, game launch or new capture. Client hashes unchanged.
- Existing GitHub keyring login works with approved network access; earlier
  sandbox login/network error was not evidence of invalid host credentials.
  No login/token changes or authentication UI used. No active download/extract
  job remains; don't assume desktop/admin/session access survives restart.
- Stage A capture/OBJ still prepared; Stage B now has pinned package location but
  needs first-launch validation and bounded CLI runner. [Procedure](reconnaissance/probes/MESH-EXPORT-001-remix-ingestion.md).
  Only docs changed here; inherited work retained at fee152f, no staging/commit.
- **Exact next action:** validate standalone first launch, then prepare bounded
  ingestion for this pinned package; do not deploy Remix into SFC.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 Toolkit installation blocked

- Sponsor authorized standalone RTX Remix Toolkit installation. Official NVIDIA
  app route checked, existing app executable found; Toolkit not located by narrow
  directory/uninstall-entry checks (not proof of absence). **Not installed yet.**
- Computer-use skill launch failed verbatim:
  `GetCursorPos failed: Access is denied. (0x80070005)`.
  Recovery found no NVIDIA app window/process. Cause unknown; do not assert
  desktop-lock/UAC/sandbox cause or weaken Windows security. No install UI reached,
  download, driver change, game DLL deployment or code/runtime work performed.
- [Install-attempt run](runs/2026-10-14-codex-remix-toolkit-install-attempt.md)
  preserves tools/actions/error. Native clients hash unchanged. Prior prepared
  capture/OBJ tests below remain valid; real capture/Toolkit ingestion unexecuted.
- Only this checkpoint/new run record changed. Inherited dirty work at fee152f
  preserved, no staging/commit. Sky initialized in node_repl without selected
  window; don't assume session/desktop/admin state survives restart. Follow
  computer-use skill re-observation and action-time install confirmation rules.
- **Exact next action:** resume official Toolkit installation when the desktop
  and NVIDIA app are accessible; do not add Remix files to SFC.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 first mesh test includes Remix ingestion

- Sponsor approved capture -> validated OBJ -> Remix Toolkit ingestion as the
  first test, not live Remix in SFC. Capture/automatic conversion prepared;
  actual Toolkit stage pending install location/version and bounded job runner.
  [Stage A](reconnaissance/probes/MESH-EXPORT-001.md) /
  [Stage B](reconnaissance/probes/MESH-EXPORT-001-remix-ingestion.md) /
  [run](runs/2026-10-14-codex-remix-first-test-preparation.md).
- `export_mesh_obj.py` added; runner automatically derives one OBJ/neutral-grey
  MTL/provenance manifest after packet/cleanup validation. Preserve positions/UVs/
  ordered corners/source labels, normalize vectors in derived copy only. No
  recovered textures, world/camera alignment, shader integration or face repair.
- OBJ <=2 MiB; sidecars <=64 KiB each; no native capture/ABI/component changes.
  Component 0.14 remains ready; existing capture/log bounds and geometry-off
  unchanged. No game/Toolkit launched or installed. Synthetic conversion tests
  do not prove actual Remix consumption. No hidden auto-Toolkit processing.
- Toolkit not located in narrow common NVIDIA/local ov roots; sponsor asked for
  location. This is not proof it is absent. Do not rebuild old shim/install DLLs
  into SFC or edit vendor schemas to complete a standalone asset ingestion test.
- Exact source/tests/docs and validation in run record. Dirty inherited work at
  fee152f retained, no staging/commit or cleanup. No active tool/admin session
  assumed; CDD/gates and M1 closure disposition unchanged.
- **Exact next action:** capture the real mesh once, then feed the resulting OBJ
  through isolated Toolkit after locating/version-checking it and bounding its job.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 read-only mesh exporter prepared

- **READY FOR SPONSOR RUNTIME TEST; no gameplay executed.** Component 0.14 has
  default-off owner-scoped full selected-primary-mesh export, original rendering
  unchanged by design; live correctness still unproven. [Probe/runbook](reconnaissance/probes/MESH-EXPORT-001.md),
  [run record](runs/2026-10-14-codex-mesh-export-preparation.md).
- New header/serializer/analyzer saves all admitted positions/polygons/corners,
  per-corner UV/vector bits, sparse source groups, raw transforms and semantic/
  actual-child identity. Existing wrapper only; no geometry hook, native writes,
  tint/shading intervention, module pin or inferred texture/camera contract.
- One target epoch/one accepted packet/two attempts on different frames/90s;
  512 polygons/eight corners/65,536 positions. Packet storage 930,052 bytes;
  2 MiB file hard cap; receipts/analysis <=64 KiB; existing event-log caps unchanged.
  Serialize after recorder drain/hook restoration. QPC timing retained for hitch
  diagnosis; not a live frame-time claim. Unknown/oversized/changed data fail open.
- Full x86 build/native regressions, 67 Python tests, workflow and PS5->PS7 shim
  checks, plus independent native-packet Python readback PASS. Reference/installed
  client hashes unchanged. This is offline proof, not runtime mesh export PASS.
- Entry `tools/m1_component/start_mesh_export_session.ps1` is opt-in only and
  must inherit elevated parent. Expect normal appearance; enter ordinary two-ship
  skirmish, both visible initially, play normally until two exit beeps/console
  request. No special maneuvers, timestamps or administrative prompt requested.
- Exact changed paths/commands/limits are in run record. Inherited dirty work
  retained at fee152f; nothing staged/committed or cleaned. Generated outputs
  ignored; no game launch/runtime/admin session created. Do not repeat passed
  M1 diagnostics or interpret source groups/raw matrices as qualified materials/
  world-camera state. M1 closure acceptance and aggregate TRL remain unchanged.
- **Exact next action:** on sponsor readiness, run MESH-EXPORT-001 once and
  adjudicate its complete selected-primary-mesh packet and cleanup receipt.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 selected mesh export contract

- Sponsor authorized inspection/definition, not implementation. [Export contract](reconnaissance/2026-10-14-single-ship-export-contract.md)
  defines complete selected primary mesh for one owner/LOD, not all physical-ship
  passes/attachments. Read existing graph/sampler/component and narrow static path.
- CONFIRMED static: position/list/source accesses, per-corner UV words +10/+14,
  selected child and 36-byte source addressing. 42 existing plus eight focused
  PE checks PASS; installed/reference client SHA256 unchanged. No new runtime.
- Existing whole-small-graph intervention is not an independent mesh export.
  Proposed wrapper-scoped owned packet retains all primary positions/corners/UVs,
  source groups, raw transforms and identity. Do not weld by position, guess
  texture pointers, silently triangulate n-gons or label raw matrices as world/view.
- Proposed limits: one accepted packet/two attempts/90s; 512 polygons, eight
  corners, 65,536 positions, <=1 MiB storage, 2 MiB file hard cap. Calculated raw
  reservation 943,240 bytes. Not implemented/armed; existing geometry hook off.
- Changed only this handoff, new contract and [run record](runs/2026-10-14-codex-single-ship-export-analysis.md).
  Inherited dirty work retained at fee152f, nothing staged/committed. M1 closure
  acceptance pending; no aggregate TRL promotion or renderer choice. No active
  runtime/admin/session created; native client/config/Community Edition untouched.
- **Exact next action:** implement and offline-test the bounded read-only packet
  collector/serializer/analyzer with its probe definition before requesting gameplay.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 enhancement input research complete

- Sponsor authorized research, not implementation. [Input/gap assessment](reconnaissance/2026-10-14-render-enhancement-input-gap-assessment.md)
  maps Remix automatic/explicit submission and distinct DLSS SR/RR/FG contracts
  against actual seam data. No renderer/API chosen; no new probe/build/gameplay.
- Key documented candidate: Remix explicit SDK scene API, not solely translated
  D3D9 capture. SFC compatibility unproven. x86-to64-bit bridge/version and output
  composition remain explicit gaps; macro/header presence is not working ABI.
- Existing snapshot is64-polygons/no UV values, despite static UV layout and full
  small private-graph proof. Need complete mesh export qualification, camera/
  coordinate contract and material associations. Modern depth/motion/albedo/
  roughness buffers generally require generation/qualification, not relabeling
  source fields. Keep normals/sign/magnitude and identity confidence distinctions.
- Primary sources/versions/access date in report: current Remix header0.6.5 and
  Streamline2.14.1 guides, not validated runtime selection or old1.3.6 support.
  DirectAPI vs translator choice remains open. Individual-material utility
  observation retained as sponsor attestation; original shim/logs still missing.
- M1 technical PASS recommendation awaits acceptance; research does not advance
  aggregate TRL or start M2 implementation. Accepted CE installation/add-ons left
  intact. Dirty work atfee152f, nothing staged/committed. [Run record](runs/2026-10-14-codex-enhancement-input-research.md).
- **Exact next action:** review bounded single-small-ship input qualification and
  consumer/bitness feasibility proposal before authorizing a probe; do not blindly
  rebuild old shim, force backbuffer routing or repeat cosmetic tests.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 external Remix lead received

- M1 closure recommendation below remains technical PASS awaiting sponsor review;
  no M2 implementation or final architecture selection. Community Edition setup
  remains accepted and untouched.
- [Historical Remix intake](reconnaissance/2026-10-14-external-remix-handoff-intake.md)
  records sponsor handoff and **firsthand individual-material visibility** in the
  utility; do not reduce it to only loading-screen textures. Usable captured3D
  geometry/ship-material linkage not demonstrated. No original source/log audit.
- Reported dxwrapper -> customD3D9shim -> Remix1.3.6 chain differs from installed
  CE dgVoodoo/ReShade baseline. Do not mix DLLs, adopt old shutdown workaround,
  redirect render targets or replay old phases as current authority.
- Scoped filename/identifier search found no shim/solution files in workspace,
  including ignored filenames. Sponsor may locate them at home. Intake captures
  settings/hypotheses and preserves distinction between report and verified data.
- Docs-only edits in [run record](runs/2026-10-14-codex-remix-handoff-intake.md);
  no code/runtime/config/capture/stage/commit. No persistent session state assumed.
- **Exact next action:** locate historical source/log/capture bundle when available,
  then perform read-only audit before proposing any Remix integration experiment.
  No gameplay requested; M1 sponsor closure acceptance separately pending.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 M1 closure ready for review

- [M1 closure report](m1/m1-component-integration-closure-report.md) recommends
  **M1 PASS — semantic component integration validated**, sponsor acceptance
  pending. All amended exit clauses mapped to evidence/confidence/limits. No
  additional gameplay/test identified as necessary; no aggregate TRL4 claim.
- Authority: CDD v1.0 plus SFC-GATE-20261014. Existing Community Edition shipping
  setup/add-ons accepted, leave untouched. No final renderer choice or M2 plan/
  implementation. No capability Threshold/Objective/ID changed by closure review.
- Reused completed semantic/lifetime sub-gate, RT-010 controllability, disabled
  measurement and1830s neutral endurance.109,688 gated frames,107,951 presentation
  rows/1800s,1800memory samples, same-session/no-issues sponsor attestation,
  clean restoration/unload/normal exit/unchanged client. Archived evidence retained.
- Limits explicit: no controlled causal overhead, no historical disabled dependency
  hashes/full-duration owner transcript, finite unclassified non-mainline paths,
  no general intervention epoch recovery/early-free/all-model coverage. Geometry
  hook remains disabled. Do not reopen passed tests or erase generated review flags.
- Changed this run: closure report, plan status, checklist, risk review, this
  handoff and [run record](runs/2026-10-14-codex-m1-closure-review.md). Docs only;
  no code/runtime/config/capture changes. Inherited dirty work retained atfee152f,
  all unstaged/uncommitted. No active debug/admin/session state assumed.
- **Exact next action:** sponsor reviews closure recommendation and limitations.
  Do not mark sponsor acceptance, stage/commit or begin M2 until authorized.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 Community Edition baseline accepted

- Sponsor defines baseline as existing Community Edition shipping setup, including
  installed graphics add-ons, and directs leaving it intact until necessary.
  [Manifest](m1/m1-a-development-manifest.md) corrected; M1-CLOSE-DEF-001 scope
  discrepancy resolved, not a reason to remove wrappers or repeat endurance.
- Endurance/measurement PASS remains valid on that accepted stack. Historical
  disabled-run dependency hashes absent: retain limitation, no wrapper-free or
  controlled causal-overhead claim. Sponsor packaging attestation is not independent
  source-archive provenance. Exact supported client/build unchanged.
- No capability waiver, final architecture choice, M2 implementation or overall
  TRL4 promotion. M1 final closure review next using existing passed evidence.
  [Run](runs/2026-10-14-codex-community-baseline-disposition.md) records docs edits.
- No code/game/config changed, no runtime/session created, no staging/commit;
  inherited dirty work retained. Previous successful endurance and archived raw
  references remain below; do not redo passed probes or assume admin state.
- **Exact next action:** assemble scoped M1 closure decision from existing
  evidence under approved gate amendment; request no further gameplay unless a
  specific unresolved exit criterion actually requires it.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 endurance passed; dependency discrepancy

- Endurance/measurement PASS on actual tested configuration; **M1 CONTINUES**
  pending dependency-baseline reconciliation, not another30-minute test.
  [Evidence](m1/evidence/M1-CLOSE-ENDURE-001-20261014.md) /
  [run](runs/2026-10-14-codex-m1-endurance-runtime.md).
- Run005117-enabled/component0.13: controller1830s duration after automaticgate,
 109,688 gated frames,107,951 presentation rows/1800s,1800/1800memory samples.
  Mean16.67375ms,p9518.4722,max64.4624; stable five-minute windows. GPU memory
  grows then plateaus~675MiB, not a leak-freedom/causal-overhead claim. Sponsor
  same session/no pauses/no issues; enemy destroyed near end, exact event timing
  not measured. All hooks restored/unloaded,normalexit/clientunchanged,0active
  game/controller/PresentMon processes at analysis. Geometry hook remains off.
- Finite known exception signatures reconcile;00413B2D category still unknown.
  Full30min owner history not retained; summary9retirements, initial2chains
  coherent, no capacity overflow. Generic geometry-dependent analyzer partial
  and rejection lead-review flags retained; no blanket exoneration/new RE.
- **Material discrepancy:** loaded-modules/current product metadata show game-
  local dgVoodoo2.8.6.5/ReShade6.7.1, contradict historical manifest. We installed/
  changed/removed neither. Current hashes/paths in manifest addendum; postexit
  configs snapshotted before future launch. Disabled10s baseline lacks equivalent
  dependency/config inventory. Do not claim wrapper-free or matched causal cost.
- Archived main27,345,757B raw into4,036,052B verified ZIP; config snapshot34,398B
  into12,872B ZIP. Exact hashes/paths in run/evidence; raw retainedignored, no
  deletion. No saturation, event log342,073B. Narrow rejection-probe-ID metadata
  fix/regression only;60Python tests pass. No component/ABI/game changes.
- Dirty work preserved atfee152f, all unstaged/uncommitted. No persistent game/
  debug/admin/session state assumed. Approved gate amendment remains authoritative;
  no M2/enhancement/overallTRL4 declaration. No further gameplay requested now.
- **Exact next action:** reconcile existing launcher graphics settings and current
  dependency baseline, then give scoped M1 closure disposition. Do not remove
  wrappers, rerun endurance or restart cosmetic microtests without a specific need.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 neutral endurance ready

- READY FOR SPONSOR RUNTIME TEST; M1 CONTINUES. Authority unchanged: approved
  [gate amendment](decisions/2026-10-14-m1-m2-gate-allocation-amendment.md).
  [M1-CLOSE-ENDURE-001](m1/probes/M1-CLOSE-ENDURE-001.md) uses component0.13,
  no new C++/ABI/hooks. Neutral five-hook path only; geometry and visual flags off.
- New `tools/m1_component/start_m1_endurance_session.ps1` PS5->7 entry requires
  existing elevated parent, builds/tests, launches verified SFC Launcher.1830s
  component duration starts at automatic tactical gate; gate-triggered measurement
 1800s,120epochs/10k detail then summaries. No camera choreography/timestamps;
  sponsor plays one tactical mission, exits at console request/two long beeps.
- Prior10s disabled baseline reused; matched-window/workload limitations must be
  disclosed, not causal overhead inferred from whole battle vs short baseline.
  Mission continuity still needs sponsor attestation; process uptime alone does
  not prove30 continuous tactical minutes. Early end is partial, not concatenated.
- Added bounded shared stop signal to both collectors for early exit/failure,
  unique PresentMon session cleanup only, no forced SFC stop/UAC/security change.
  Measurement saturation/failure remains distinct from gameplay stability.
- 59Python tests, seven PS parses, production gate/policy tests (no pre-gate or
  duplicate capture), cancellation tests, prior corner cues and real PS5shim pass.
  Native rebuild/test result and exact files in
  [run](runs/2026-10-14-codex-m1-endurance-preparation.md). Client/reference/
  launcher SHA256 unchanged. No gameplay executed or new raw capture this run.
- Existing dirty changes preserved atfee152f, all unstaged/uncommitted. No active
  SFC/controller/collector or elevated parent assumed to survive restart. Do not
  repeat passed tint/lighting/measurement tests. M2/final renderer not begun.
- **Exact next action:** sponsor runs the prepared endurance entry from existing
  Administrator PowerShell, keeps same tactical session active for~30min30s,
  exits normally when requested; analyze evidence before claiming M1 completion.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 measurement qualified

- M1-CLOSE-MEASURE-001 PASS after offline parser correction; M1 CONTINUES.
  [Evidence](m1/evidence/M1-CLOSE-MEASURE-001-20261014.md) /
  [run](runs/2026-10-14-codex-m1-measurement-runtime.md).
- Run002725-disabled-auto-gate: automatic gate removed/unloaded before10s capture,
 596rows allSFC/PID22376/onechain; mean16.6713ms,p9518.479ms,max38.4703ms.
  PresentMon reportsDXGI/independentflip; do not reinterpret engine API or claim
  raw nativeD3D7/draw/display equivalence. GPU/systemmemory10/10available.
- Original parser rejected `msBetweenPresents` capitalization; raw intact.
  Casefold lookup + collision regression,58Python tests pass. New analyze-only
  mode produced separate `frames.reanalysis.json`; original failure metadata and
  capture remain preserved. No sponsor rerun needed for this software defect.
- Normal exit/hook restoration/unload/client unchanged; no active game/controller/
  PresentMon process observed. Raw156,970bytes/19files, verifiedZIP29,025bytes,
  exact hash in evidence. Raw retained ignored, nothing deleted. No new runtime
  or component hooks here; geometry hook still disabled. Sponsor subsequently
  confirmed rendering/HUD/cursor/controls normal: "Yes, no issues noticed".
  Short-run attestation only, not sustained reliability or overhead proof.
- Changed parser/tests, checklist/probe, evidence/run and this handoff. Existing
  dirty work preserved atfee152f; no stage/commit/admin or persistent tool state.
- **Exact next action:** prepare neutral enabled>=30-minute endurance with
  automatic tactical start, qualified measurements and paired disabled comparison.
  Do not repeat passed visual/measurement microtests. M2 enhancement not begun.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 M1 measurement qualification ready

- M1 CONTINUES under [approved gate amendment](decisions/2026-10-14-m1-m2-gate-allocation-amendment.md).
  [Closure checklist](m1/m1-closure-evidence-checklist.md) reuses passed semantic
  and diagnostic evidence. No new tint/normal reversal or M2 implementation.
- Prepared [M1-CLOSE-MEASURE-001](m1/probes/M1-CLOSE-MEASURE-001.md): unchanged
  automatic disabled gate removes/unloads before10s PresentMon PID capture and
  per-PID memory collection. New entry
  `tools/m1_component/start_m1_measurement_qualification.ps1` reexecutes PS5 in7,
  requires existing elevated parent, never prompts UAC. Launcher/client checks,
  normal-exit wait and no game-directory writes reused. No game launched here.
- Native SFC frame coverage UNPROVEN. Non-admin analyst PresentMon ETW preflight
  failed access denied (exit6); not a native-API failure. GPU provider outside
  sandbox returned3/3 available samples. Prepared gameplay test must adjudicate
  actual data before any30-minute mission; no fake zero metrics or wrapper install.
- 57Python tests, GPU aggregation/error tests, six PS parses, actual PS5->7 shim,
  full native build/test groups pass. Initial sandbox TEMP write failures handled
  with existing process-local artifacts temp convention; shim fixture mismatch
  corrected and retested. Client/reference/launcher SHA256 unchanged.
- Bounded collectors:64MiB frame CSV/64KiB stderr,2MiB memory,10s qualification;
  unique owned ETW session and timed/size cleanup, missing GPU !=zero. Geometry
  hook stays off; no component ABI change. Formal endurance wiring not yet ready:
  neutral runner's automatic controller gate timeout must be explicitly enabled.
- Changed files, exact tests/tool pins and smoke archive in
  [run record](runs/2026-10-14-codex-m1-closure-measurement-preparation.md).
  Inherited dirty work preserved atfee152f, all unstaged/uncommitted. No active
  SFC/controller/PresentMon session assumed; no persistent elevation created.
- **Exact next action:** run prepared10s measurement qualification in existing
  elevated parent; sponsor enters ordinary two-ship skirmish and exits only when
  runner requests. No camera choreography, color changes or timestamp reporting.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-14 approved gate reallocation

- Sponsor approved M1 integration/reliability and M2 enhancement/visual-benefit
  allocation. Governing authority is original CDD v1.0 plus versionable
  [SFC-GATE-20261014](decisions/2026-10-14-m1-m2-gate-allocation-amendment.md).
  Original external CDD preserved/hash unchanged; capability IDs/KPP/KSA intact.
- M1 CONTINUES: semantic sub-gate/RT-010 control proven, sustained 30-minute
  component reliability, proper frame-time/memory and reproducibility evidence
  still require adjudication. No M1 PASS or aggregate TRL 4 declared.
- M2 takes actual enhancement integration and the combined CTE-1/2/3/three-class
  TRL 4 checkpoint, then unchanged TRL 5 criteria. Least-mature-CTE rule retained.
  No detailed M2 plan, technology selection, new code or runtime test authorized.
- [Readiness assessment](decisions/2026-10-14-integration-readiness-assessment.md):
  enough evidence for a bounded independent mesh/transform consumer experiment,
  not a complete replacement. Camera/material/resource/composition contracts and
  intervention recovery remain unproven; do not repeat cosmetic microtests.
- Changed this run: amendment/readiness assessment/run record; approved M1 plan,
  Increment C status, risk register and this handoff. All prior evidence retained.
  See [run record](runs/2026-10-14-codex-m1-m2-gate-reallocation.md) for exact paths,
  validations and repository state. No source changes, staging or commit.
- Runtime/debug state: none launched here; no surviving elevated/session state
  assumed. Preserve disabled hot geometry hook and existing fail-open policy.
  RT-010 immutable data remains a process-lifetime contract, not safe recycling.
- **Exact next action:** prepare the bounded M1 closure evidence/test checklist
  from existing records, identifying only missing reliability/telemetry checks.

## SUPERSEDED HISTORICAL CHECKPOINT —2026-10-13 sustained lighting control PASS

- **RT-010 diagnostic PASS; M1 CONTINUES, NOT formalTRL4.**
  [Evidence](m1/evidence/M1-C01-RT-010-20261013-surface-lighting.md) /
  [run](runs/2026-10-13-codex-m1-sustained-lighting-runtime.md).
  Run235127-enabled, component0.13:1200 marker applications/restorations over20s,
  299 neutral mesh calls/598receipts/299parents,899 altered/1798receipts/899parents,
  1721 original observations afterward. Failure0,pairintact, no retarget.
- Sponsor saw marked enemy, moved camera to it, observed lighting change/return
  and no other issues. Same owner1/452polygons/1356reversed vectors;332,336byte
  immutable pair, current-original comparison every publication. Existing wrapper
 006AC5A0/prep006ABFC0, generic hotgeometry off. No new ABI/renderer or quality claim.
- Selected owner18/18 windows through85s; spare owner12/18, analyzer warning kept
  as auxiliary coverage limit.3 retirements affect spare IDs2->3->4->5, selected
  never retired. New-epoch intervention recovery remains unproven, no ID merge.
- All hooks restored/normal exit/client hashes unchanged, no game/controller/proxy
  observed. Capture985,934bytes/18files, verified ZIP93,108bytes; exact hash/path in
  evidence, small raw retained ignored, nothing deleted. No saturation/overflow.
  Module/immutable graphs pinned until process exit; no earlyfree/recycling proof.
- Docs/evidence adjudication only this execution; all dirty work unstaged and
  uncommittedfee152f. No active admin/tool session assumed. Prior source/probes/
  archives/requirements preserved; no helper/C-02/final renderer or broad RE.
- **Exact next action:** sponsor review of this passed diagnostic checkpoint,
  then disposition on a bounded beneficial-shading proposal before any new code.
  Do not repeat this passed test for counts or claim formalTRL4/quality improvement.

## SUPERSEDED HISTORICAL CHECKPOINT —2026-10-13 sustained lighting diagnostic ready

- **READY FOR SPONSOR RUNTIME TEST; RT-010 not executed, M1 CONTINUES.**
  Sponsor approved larger diagnostic with20s magenta to find/camera the right ship.
  [Contract](m1/m1-c01-sustained-lighting-test-contract.md) /
  [probe](m1/probes/M1-C01-RT-010.md) /
  [run](runs/2026-10-13-codex-m1-sustained-lighting-preparation.md).
- Component0.13:20s magenta from actual application,5s normal neutral private mesh,
 15s corner-vector reversal then original path. Same selected owner/model; abort
  on retirement or changed tuple/input, no silent switch. No repeated-epoch mode.
  Normal source/RGB/flags during lighting; face/culling vectors/positions/UV/indices
  untouched. Existing wrapper006AC5A0/prep006ABFC0 and semantic thunks, no new ABI.
- Full <=512polygon immutable neutral/altered graph pair332,336bytes (452fixture
  coversall1356vectors). Every handoff compares entire current-original payload
  to neutral baseline; never overwrite/recycle/free either version, pin until
  normal process exit. Original legacy bank resident but unused. Generichotgeometry
  off. Prior RT-009 selected-epoch recovery remains unproven, not prerequisite
  silently declared fixed. No quality/C-02 enhancement or fullTRL4 claim.
- Full native build/exports/eight groups,51Python tests, source lease/continuous
  phase/receiver/parent/stop/changed-input fallback pass offline. Event-driven
  cue/PS5shim/unload/elevation/exit checks,18PS parses/42byte anchors pass. Client
  hashes unchanged; exact prepared hashes in run. No game/controller active.
- New entry tools/m1_component/start_m1_surface_lighting_session.ps1, existing
  elevated parent. One beep:20s setup; two:marked ship magenta20s,find/followit;
  then5s normal,three:15s altered lighting,four:original restored. Keep marked
  ship visible, DO NOT look away. Exit only when runner requests. Live lighting
  strength remains hypothesis; no change must be reported, not forced to PASS.
- No runtime launched/stage/commit; fee152f dirty baseline and history preserved.
  No new gameplay raw/archive/deletion; small ignored fixtures retained. Builder
  test paths now absolute/System32-safe; no active tool/admin state assumed.
- **Exact next action:** give ready sponsor RT-010 entry command and adjudicate
  marked-ship lighting/restore behavior plus bounded logs before any next code.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-13 RT-009 adjudicated / larger-step request

- **M1 CONTINUES; RT-009 additional bounded evidence**: [evidence](m1/evidence/M1-C01-RT-009-20261013-copy-epoch.md)
  / [run](runs/2026-10-13-codex-m1-copy-epoch-runtime.md).32 fresh neutral handoffs,
  64receipts/32parents/allintact confirmed across31.031s/1,859frame intervals.
  Sponsor reports instructed actions/normal gameplay. No copy failure/mismatch.
- Selected epoch1 never retired. The other filter retired44.313/51.750s and
  reobserved49.188/58.297s as new3/4. Thus requalification unexercised, not failed;
  analyzer correctly flags missing new selected epoch. Don't rerun same look-away
  fixture or claim visible disappearance guarantees an upstream render gap.
- All hooks restored/normal exit/client unchanged, no game/controller/proxy.
  90s/5,392frames/36corner records; raw1,191,356bytes/18files, verified ZIP132,973bytes
  (path/hash in evidence), small raw retained ignored, nothing deleted. Old archives
  and RT-00830/32 outcome preserved. Genericgeometry/tint/shading remain off.
- Sponsor asks to consider a larger leap. Recommend a separately approved short
  sustained selected-owner surface-lighting diagnostic (original -> altered ->
  original), not another neutral run. Need explicit fixed fresh-copy memory/time
  budget and visible copied-surface coverage; current1Hz/64polygons is insufficient
  for a sustained whole-ship effect. No reuse/earlyfree or epoch-safety claim.
  No implementation/renderer/CTE-2 enhancement chosen; C-02 approval boundary stands.
- Assessment/docs only this execution; all dirty work unstaged/uncommittedfee152f.
  No helper or active admin/tool session assumed. Detailed exact ABI/math/addresses
  remain in existing contract/probe; don't reopen them or enable hotgeometry blindly.
- **Exact next action:** obtain sponsor disposition on the bounded sustained
  visual-intervention recommendation before preparing new implementation.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-13 fresh-epoch test ready

- **READY FOR SPONSOR RUNTIME TEST, RT-009 not executed; M1 CONTINUES.**
  Sponsor authorized continuation. [Contract](m1/m1-c01-fresh-epoch-copy-contract.md)
  was recorded before implementation; [probe](m1/probes/M1-C01-RT-009.md) /
  [run](runs/2026-10-13-codex-m1-copy-epoch-preparation.md).
- Component0.12 adds opt-in independent qualification after explicit retirement:
  old owner inactive, current tuple/vtables/ship+88 link validated, >=3 distinct
  frames over>=250ms. Same first raw filter is not an identity-continuity claim.
  Each slot has its own owner/provenance, receipt and parent accounting. Prior
  slots never relabeled/reused/freed; pinned until process exit. No new hooks/ABI.
- Max2 requalifications /32 total fresh slots at>=1second, fixed657,872byte bank
  <=700KiB. Existing RT-007/008 default behavior preserved; geometry/tint/shading
  remain disabled. Archived RT-008 still correctly reports30/32 incomplete; no
  retrospective relaxation, destruction/lifetime, C-02 or formalTRL4 claim.
- Full native build/exports/six groups pass; production synthetic retirement /
  two new IDs /32 slots /actual stop report has empty analyzer issues.47Python
  tests, cue+metadata0/20/40, PS5shim/unload/elevation/exit checks pass;17PS parses,
  42 byte anchors. Client reference+installed hashes unchanged; exact prepared
  hashes/results in run. Live requalification remains STRONG HYPOTHESIS.
- New entry tools/m1_component/start_m1_copy_epoch_session.ps1; same elevated
  parent /two-ship fixture. One beep:20s setup/rest/camera still/both ships visible.
  Two:gentle motion/small camera moves. Three at40s:use free camera, target tracking
  off, look away from BOTH ships for~5s, then bring both back. Continue normal
  play until runner requests exit at~90s. Normal appearance throughout.
- Metadata copy-mode cue array corrected prospectively; old archives unchanged.
  No game/controller active, no live tool/admin session assumed. Existing dirty
  tree preserved, all unstaged/uncommitted atfee152f. No raw gameplay/new archive
  or deletion this preparation. No helper/new renderer/hot geometry/broader RE.
- **Exact next action:** give the ready sponsor the RT-009 entry command and
  collect/adjudicate the documented look-away/return test before further code.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-13 repeated-copy runtime adjudicated

- **M1 CONTINUES — additional bounded evidence required** under RT-008's strict
  32-record criterion. [Evidence](m1/evidence/M1-C01-RT-008-20261013-repeated-copy.md)
  / [run](runs/2026-10-13-codex-m1-repeated-private-copy-runtime.md).
  Run225853-enabled confirms30 fresh handoffs,60 receipts,30 parent completions,
  all intact, zero copy failure/mismatch, normal sponsor-reported gameplay.
  29.016s /1,740-frame span; 5,392 total frames /90s,36 valid corner windows.
- Epoch1 retired51.000s, fresh4 observed51.110s at same raw visual address;
  same sampled model/source later. No ID merge/lease migration; safety guard
  correctly stopped new copies. This is observation-based retirement, not proof
  of destruction/visible disappearance or sponsor error. Do not blindly rerun for
  two extra records or loosen retirement/count criteria to manufacture a PASS.
- Hooks restored, normal exit, client hashes unchanged, no game/controller/proxy
  observed. Module/bank intentionally pinned until exit; all30 copies retained
  unchanged at stop. No reusable lifetime/full-rate/all-path/TRL4 completion claim.
- Raw1,166,084bytes /18files; verified ZIP131,826bytes, exact hash/path in evidence;
  small raw retained ignored, nothing deleted. Secondary0, finite excluded paths
  inventoried,00413B2D still unclassified. Generic hotgeometry/tint/shading off.
- Metadata legacy corner cue array0/15/30 is stale in copy mode: actual cue log and
  gate document20s setup/start. Record this deficiency; don't infer extra actions.
  No implementation changes this adjudication; pending work unstaged/uncommitted,
  HEAD fee152f. No active admin/tool session assumed. No helper/C-02/renderer choice.
- **Exact next action:** review a bounded fresh-epoch requalification contract
  that treats reobserved IDs as new, preserves old pinned data and requires full
  validation before further handoffs; do not implement or rerun blindly.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-13 repeated fresh-copy ready

- **READY FOR SPONSOR RUNTIME TEST; RT-008 not executed. M1 CONTINUES.**
  Sponsor authorized continuation after RT-007. [Definition](m1/probes/M1-C01-RT-008.md)
  / [preparation run](runs/2026-10-13-codex-m1-repeated-private-copy-preparation.md).
  Component 0.11 prepares 32 fresh immutable copies, <=1/second, same selected
  owner epoch/thread/ship/visual/model/source/manager/original-list/count. Each
  previous slot needs a scoped preparation receipt and parent completion.
- No new hook sites: existing wrapper006AC5A0/prep006ABFC0; pending slot token
  scopes receipt/return. Static 657,004-byte bank includes metadata; never reuse,
  free or overwrite published slots at retirement/stop. Pinned until game exit.
  Defaults and RT-007 entry remain one-use; new repeated entry opts in explicitly.
  Generic geometry/tint/shading remain off. Unknown excluded caller00413B2D stays
  unclassified; no broad RE. No full-rate/recycling/destruction-lifetime claim.
- Final build/exports/six native groups pass; 43 Python tests; actual synthetic
  M1Stop writes both one-use and 32-slot reports with empty analyzer issue lists.
  Separate malformed-copy fixture fails open and is correctly rejected by analyzer.
  Cue ordering/PS5 shim/unload/elevation/process-exit checks pass; 16 PS parses,
  42 byte anchors, reference+installed client hashes unchanged. This is offline,
  not live repeat-use evidence. Detailed hashes/output sizes in run record.
- New entry: tools/m1_component/start_m1_repeated_private_copy_session.ps1.
  Existing elevated parent; same two-ship skirmish. One beep: 20-second setup,
  both ships visible/rest/camera still. Two beeps: gently move/turn and small
  camera movements, keep both visible. Expect normal appearance; exit only when
  runner requests. Same90s/capture caps; no game/controller currently observed.
- HEAD fee152f; prior dirty tree preserved; all pending work unstaged/uncommitted.
  No new raw gameplay data or deletion; useful RT-007 archive retained unchanged.
  No tool/admin session assumed to survive restart. No helper/C-02/renderer choice
  or formal TRL4 claim. Do not blindly rerun old experiments or turn on hot geometry.
- **Exact next action:** give the ready sponsor the RT-008 entry command and run
  the documented two-ship fixture; adjudicate results before further implementation.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-13 private-copy runtime confirmed

- **M1 CONTINUES; one-use private-input handoff CONFIRMED.**
  [Evidence](m1/evidence/M1-C01-RT-007-20261013-private-copy.md) /
  [run record](runs/2026-10-13-codex-m1-private-copy-runtime.md).
  RT-007 run 20261013-223631-enabled applied one private polygon-list handoff;
  preparation received it twice, parent returned, payload intact at stop.
  Sponsor reports normal gameplay. This is not a replacement renderer or proof
  of safe repeated buffer reuse. Only 64 of 452 polygon payloads were copied.
- Hooks restored, normal exit, client hashes unchanged. Module intentionally
  pinned until process exit; do not free/recycle the used slot on hook stop.
  Generic geometry hook, tint and shading interventions remain disabled.
- 90-second bounded capture; 5,390 frames observed; 36 corner snapshots;
  raw 1,136,545 bytes, verified ZIP 134,641 bytes (locations/hashes in evidence).
  Secondary calls bypassed; finite unowned calls remain outside selected owner.
  New excluded caller 00413B2D is unclassified, not evidence of a failed copy.
- Starting HEAD fee152f; prior dirty work preserved, nothing staged/committed.
  No active game/controller or elevated session assumed to survive restart.
- **Exact next action:** sponsor review of RT-007, then authorize a bounded
  repeat-use/lifetime proof before implementing repeated substitution or changing
  copied data. Do not blindly rerun tests, reopen settled math, enable the hot
  geometry hook, choose a renderer, invoke helper, or claim formal TRL 4 PASS.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-13 private-copy preparation

- **READY FOR SPONSOR RUNTIME TEST, notexecuted.** Finalnativebuild/sixgroups,
 40Python/cue-startordering/forcedunload/shim/elevation/exit tests pass;42anchors.
  Actualsyntheticstop retains20512byteslot; oneapply/receipt/parentreturn matches,
  notliveevidence. Finalhashes/results inrunrecord;clientunchanged.

- **M1 CONTINUES, RT-007 preparation; no runtime yet.**
  [Definition](m1/probes/M1-C01-RT-007.md)/
  [run](runs/2026-10-13-codex-m1-private-copy-preparation.md):sponsor authorized
  one-useneutralcopy. Component0.10 copiesonlyselectedgraph/onecallstackpointer,
  originalsuntouched; newoptionalprepentry confirmsreceipt. No visualchange.
- Singlefixed20,512byteslot/payload<=20,224bytes; Windowsmodulepin holdsuntil
  gameexit,controllerforcedunloadrefused. Canaries/pointers/bytechecks/fingerprint,
  no retarget/recycle/Model0clone. Stoprestoreshooks butneverclearsusedcopy.
- Setup20s/startcue before eventrelease; newstart_m1_private_copy_session.ps1,
  two-shipfixture/normalappearance,playnormallyaftertwotones,exitwhenrequested.
  Oldentries copydisabled; geometry/tint/shadingoff. Same90s/36/3MiB bounds.
- Finalvalidation/hashes inrunrecord; no game/adminsession assumed. Allpending
  workunstaged/uncommittedfee152f, priorhistorypreserved. Exactnextaction:after
  offlinevalidation, offerpreparedRT-007 sponsor test, not automaticlaunch.
- Plain-language sponsor explanations; exacttechnicaldetails inrecords.
  No C-02/fullTRL4PASS/rendererchoice/helper orbufferlifetimegeneralization.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-13 copy lifetime reviewed

- **M1 CONTINUES; review only.** [Lifetime proposal](m1/m1-c01-copy-lifetime-review.md)/
  [run](runs/2026-10-13-codex-m1-copy-lifetime-review.md):inspectedprep/batch
  converts inputs to numericoutput, but no comprehensivepointer-nonretentionproof.
  Avoid earlyfree:proposeone successfulneutralcopy/<=20,224bytefixedslot,pinned
  untilnormalprocess exit, no reuse/retarget/perframegrowth. Notimplemented/proven.
- Controllerdefaultno-unload supports pinning; futurecopy mode mustexplicitly
  refuseforcedunload. Payloadsameexceptrelocatedpointers, originalsuntouched;
  smaller452mesh initiallyeligible, larger/secondary/unknown bypassed.
-41staticanchors/Python38tests pass; no game/runtimecomponentchanges, no new
  capture or nativebuild. PriorRT-006 evidence preserved. Pendingworkunstaged/
  uncommittedfee152f; no activeadmin/session assumed.
- Sponsorcommunication preference:plainlanguage, explain visibleactions/purpose/
  limitations without assumingcoding/graphicsbackground. Exactaddresses/math
  belong indurableevidence. Futurephase tests separate setup/settle/capture cues.
- **Exact next action:** obtainauthorization for one-shot pinnedprivatecopy
  harness/offlinefixtures; no copyimplementation or runtime wasauthorized in this
  review. No helper/hotgeometry/C-02/finalrenderer or earlyreleasegeneralization.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-13 RT-006 corroborated

- **M1 CONTINUES.** [Evidence](m1/evidence/M1-C01-RT-006-20261013-wrapper.md)/
  [run](runs/2026-10-13-codex-m1-wrapper-runtime.md):004145-enabled90s,
  10,669primaryentries/currentmodel-count-list-manager exact/allparentclosures,
  zeroacceptedmismatches;6,433unscoped,secondarynotobserved. No data substitution.
- 36validcornerwindows through85s,epoch1retired16.609s/fresh3reobserved18.469s,
  noIDmerge. Sponsortargetcameraoff/freecamera sweeps/cameraheld/movedturned,
  noissues. Currenttestunchanged;futurewindows require setup/settle/capture cues.
-2,072exclusions attributed thisrun:1,036visualcalls return004EFC49 withEBXmanager
  (vtable007B8D4C),then1,036Model0missingowner samevisual1C244D10. Staticcaller
  corroboratesnon-shipclassification;preserveunscopedbypass,don'tbroadenRTTI.
  Old2,658 likelysamepattern butnotconfirmedretrospectively. Don'tguesscategory.
- Allhooksrestored/normalexit/clientunchanged/no game-controller/proxyobserved;
  raw1,128,464/verifiedZIP133,303bytes,smallrawretained/ignored. AnalysisprobeID
  metadatafix only;pendingworkunstaged/uncommittedfee152f. Noactiveadminassumed.
- **Exact next action:** boundedinput-pointerconsumption/return-lifetime review
  beforeproposingprivatebit-identicalcopy proof. Parentclosureisn't directwrapper
  return/nonretention/nestingproof. No blindrepeat,helper,geometryfirehose/C-02.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 wrapper observer prepared

- Sponsor phase-timing guidance,2026-10-12:future phase-window tests must allow
  setup time after requested camera/movement actions before the measurement window
  starts. Use distinct setup/capture-start cues and a documented settling interval;
  don't infer completed actions from instruction emission. Current RT-006 remains
  unchanged; no timing implementation or runtime authorized by this preference.

- **M1 CONTINUES; RT-006 preparation only, no runtime.** Sponsorgoingtobed;
  do not launchgame/unattendedtest. [Definition](m1/probes/M1-C01-RT-006.md)/
  [run](runs/2026-10-12-codex-m1-wrapper-observer-preparation.md):component0.9,
  explicitoptional006AC5A0 entryonly, same5semantic hooks/geometryoff, no substitution.
- Counts/scopedprimary/secondary/mismatch provenance with64first-last examples;
  existingparentreturn closure not directwrapperreturn/nonretention/nestingproof.
  Oldcornerentry leavesnewhookdisabled. New opt-in entry
  tools/m1_component/start_m1_wrapper_observation_session.ps1;90s/cues/trackingoff.
- Build/parser/tests and finalhashes in preparationrecord. Prior math/RT-005
  evidence preserved. Allpendingwork unstaged/uncommitted fee152f; no activegame/
  elevatedsession assumed. No shareddatawrites/helper/newrenderer/enhancement.
- **Exact next action:** once sponsorreturns, provideRT-006 opt-in launch command
  for same boundedtwo-ship fixture; normalappearance/normalexit. Review results
  before anycopy-pass-through. Do not silentlyrun or broadenarchitecture.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 corner-copy feasibility

- **M1 CONTINUES.** [Feasibility](m1/m1-c01-isolated-corner-handoff-feasibility.md)/
  [run](runs/2026-10-12-codex-m1-corner-handoff-feasibility.md):shallowModel0clone
  rejected, conditional0042EB52 allocates/writes secondary+18. Primarylist passes
  manager+140 ->006AC5A0 wrapper ->+180 preparation, not directlyABFC0.
- Candidateargument-only isolatedlist/header/fullcorner copies leavesmodeloriginal;
  proposed20,224-byte scope/smallmodel guard, not implemented/adopted limits.
  Wrapper stackreturn/count/list/mode/ret0Ch staticconfirmed; liveprovenance/
  pointerretention/lifetime not proven. No addedhook/renderchange/game launched.
- Extendedread-only verifier37anchors,Python34tests pass; prior math/runtime
  evidence unchanged. Allpendingwork unstaged/uncommitted fee152f. No activeadmin
  session assumed. Avoidsharedpointerwrites/shallowclone/free-before-return.
- **Exact next action:** prepare bounded neutral wrapperobserver/ABI fixtures
  and versionedprobe before runtime; no substitution or C-02 implementation.
  Geometryoff/helperparked/monitorparked, no sponsor gameplay currentlyneeded.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 retained math adjudicated

- **M1 CONTINUES.** [Math evidence](m1/evidence/M1-C01-MATH-001-20261012.md)/
  [run](runs/2026-10-12-codex-m1-corner-math.md):70 retainedsnapshots/two meshes,
  facevectors oppositeorderedtrianglecross, corners alignwithfaces, suppliedR
  nearproperrotation(maxGram1.21e-7). Scalarreverse isR^T, pointsubtractst first.
  Model-local normal frame stronghypothesis; full lighting/override contract open.
- New offlineanalyzer/math tests,34Python/29byteanchors pass. No game/component
  edits/launch, derivedJSON ignored, originalarchives unchanged. Preserve non-unit
  magnitudes/signs; no normalization/materialaverage/windingflip/generalizedscale.
  Offline roundtrip is constructed algebra, not native outputcapture.
- PriorRT-005 zeroexclusions/freshepoch/normalbehavior/cleanexit/hash evidence
  unchanged; old2,658 causeunknown. Allprior/newwork unstaged/uncommitted fee152f.
- **Exact next action:** bounded feasibility review of isolated per-invocation
  corner-data copy at currentModel0 call, only needed pointerspans/restoration.
  Do not implement override/C-02 or choose renderer. No gameplaycurrentlyneeded,
  no activeadmin/toolstate assumed acrossrestart; monitor issueparked.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 RT-005 completed

- **M1 CONTINUES — additional bounded contract adjudication required.**
  [Evidence](m1/evidence/M1-C01-RT-005-20261012-attribution.md)/
  [run](runs/2026-10-12-codex-m1-rejection-runtime.md):010503-enabled90s,
  34 valid snapshots through85s,zero rejections/pre-gate/tactical. Prior2,658 not
  reproduced, cause unresolved, don't call fixed or blame tracking mode.
- Epoch2 retired6.094s, same rawfilter reobserved20.687s asfreshID3; late sampling
  resumes without identitymerge/staleID. Two absent10–20s windows explicit,
  not capture readfailure. Sponsor trackingoff/brief slew forenemy/movedturned,
  no issues. No exact physicaldisappearance or player-ID mapping asserted.
- Corners bitwise fixed within epochs; suppliedangular basis changes/nearunit
  basis, non-unit corner magnitudes preserved. Model-local interpretation strong,
  mathematical normal/light contract not yet adjudicated. Geometry/tint/shadingoff.
- Hooks restored/removed/normalexit/client unchanged, proxy/config absent, no
  game/controller observed. Raw879,094/verifiedZIP109,867bytes, smallraw ignored
  retained. All prior/new work unstaged/uncommitted atfee152f; noactiveadmin assumed.
- **Exact next action:** adjudicate retained RT-004/005 corner-vector/transform
  data against existing scalartransform/light byte anchors. No repeat just for
  two absentwindows or unreproduced counter, nohelper/hotgeometry/C-02 work.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 RT-005 ready

- **M1 CONTINUES; READY FOR SPONSOR RUNTIME TEST.**
  [RT-005](m1/probes/M1-C01-RT-005.md)/
  [preparation](runs/2026-10-12-codex-m1-rejection-diagnostic-preparation.md):
  component0.8/corners.v3/rejection.v1, same hooks/ABI/acceptance, original renderer
  unchanged;geometry/tint/shadingoff. No runtime this preparation/newPASS claim.
- Fixedphase/kind/reason counters32 signatures/64 first-last examples/64KiB section;
  diagnostics continue after CSV saturation. No extra target reads/hook I/O/heap
  growth/identity merge/classification relaxation. Trackingoff requested, not
  autoverified; sponsor will disable before tactical entry if practical.
- Sixnativegroups/30Python/cue/shim/elevation/exit tests/9PS parses pass;10k-hit
  fixture reconciles,8,532-byte summary. Client hash unchanged. Cause unresolved.
- All prior/new work unstaged/uncommitted atfee152f; no game/controller launched
  or activeadmin session assumed. Runner rebuild freezes actual hashes.
- **Exact next action:** run existing start_m1_corner_snapshot_session.ps1 from
  elevated parent forRT-005;trackingoff,bothvisible,rest/camera/turn cues,normalexit.
  Report remainingcamera limits/setup phase/behavior. No blindRT-004 repeat,
  exclusion suppression,helper,hotgeometry or enhancement. Monitor issue parked.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 rejection investigation

- **M1 CONTINUES.** [Investigation](m1/evidence/M1-C01-RT-004-rejection-investigation.md)/
  [run](runs/2026-10-12-codex-m1-rejection-investigation.md):2,658 are observer
  classification exclusions, not native rejected draws. Counts include pre-gate;
  normal CSV ends2047ms/frame119 and omits failed ship/visual checks altogether.
  Do not assume all exclusions occurred late or empty mismatch list exonerates them.
- Paired1,329 visual plus1,329 Model0 failures fits totals, **SPECULATIVE** only.
  Exact reason/timing/object unknown. RT-00436 coherent samples/motion evidence,
  chase-camera limitation, normal controls/cleanup/client hashes remain unchanged.
- Proposed bounded per-kind/reason/phase counters32 signatures/64 examples/64KiB
  output uses existing hooks/guarded checks; not implemented or runtime-ready.
  No code changed/game launched/helper invoked; pending work unstaged/uncommitted
  atfee152f. No active tool/admin session assumed. Historical evidence preserved.
- **Exact next action:** implement bounded rejection attribution if authorized,
  then offline-validate and define next runtime; no blind repeat or broad RE.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 RT-004 temporal evidence

- **M1 CONTINUES — additional bounded evidence required.**
  [Evidence](m1/evidence/M1-C01-RT-004-20261012-epoch-observation.md)/
  [run record](runs/2026-10-12-codex-m1-c01-epoch-runtime.md):003542-enabled,
  90s/5,390 epochs; both owners18 valid snapshots through85s. Corners fixed,
  owner2 supplied angular basis changes; temporal coverage CONFIRMED, model-local
  vector interpretation STRONG HYPOTHESIS, full normal-space unresolved.
- Sponsor chase camera constrained up/down, not free orbit; ship moved/turned,
  all rendering/HUD/controls normal. Do not assume player/enemy ID mapping.
  No retirements/fresh IDs: epoch handling not exercised; prior gap cause hypothesis.
  Geometry/tint/shadingoff; no fresh downstream proof.
-2,658 aggregate semantic rejections need kind/reason attribution; selected
  filters no failures. Early CSV only mainline/known00509843 Model0 callers,
  late rejections unexplained. Do not declare harmless exception/whole-run clean.
- Hooks restored/removed/normal exit, client unchanged, proxy/config absent;
  no game/controller observed. Raw1,042,422/verifiedZIP128,112 bytes; small raw
  retained/ignored. Pending work all unstaged/uncommitted atfee152f.
- **Exact next action:** review existing semantic rejection branches and define
  bounded kind/reason attribution before another runtime. No blind repeat, epoch
  merging, helper, hot geometry or enhancement. No active tool/admin session
  assumed across restart; monitor issue parked.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 epoch-aware repeat ready

- **M1 CONTINUES; READY FOR SPONSOR RUNTIME TEST.** Read-only C-01 only,
  not enhancement or formal TRL4 PASS. No gameplay launched this preparation.
- [RT-004 definition](m1/probes/M1-C01-RT-004.md) and
  [preparation record](runs/2026-10-12-codex-m1-c01-epoch-preparation.md):
  component0.7/corners.v3 tracks two fixed raw ship/visual interest filters,
  records fresh literal owner epochs without asserting identity continuity.
  Retirement policy and hook ABI unchanged; no visual intervention retargeting.
- Same90s/36 snapshots/64 polygons x8 corners/3MiB cap. Bounded64-transition
  ledger, missing-window masks and thread/visual rejection counters explain gaps.
  Geometry/tint/shading disabled. No model/source/corner/manager writes.
- Startup/stop suspension failures now preserve exact API/TID/Win32 error and
  rollback failure count in M1-thread-transaction-failure.log. OpenThread failure
  aborts rather than silently skipping. No safety bypass or automatic retry;
  original startup cause remains unknown pending actual diagnostic evidence.
- Full native build/six test groups,25 Python tests, cue/shim/elevation/process
  tests,9 PS parses and Git whitespace checks pass. Synthetic36-record packet
  770,143 bytes/analysis28,847 bytes; not live movement/normal-space proof.
  Reference and installed client SHA256 unchanged. All changes unstaged and
  uncommitted atfee152f; prior pending work/history preserved.
- No active game/controller/elevated shell assumed across restart. Monitor issue
  parked. Do not repeat RT-003 unchanged, merge epochs, infer physical disappearance
  from retirement, or claim motion qualification from commanded actions alone.
- **Exact next action:** from the existing elevated parent invoke
  tools/m1_component/start_m1_corner_snapshot_session.ps1 for RT-004; keep both
  ships visible, follow rest/camera/turn cues, exit normally when requested.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 RT-003 repeat partial

- **M1 CONTINUES — additional bounded evidence required.** Sponsor retried:
  001021-enabled activated/90s/normal exit/restored hooks/unchanged client.
  Both models status0, including6,370 polygons; count correction corroborated.
- [Evidence](m1/evidence/M1-C01-RT-003-20261012-repeat.md)/
  [run record](runs/2026-10-12-codex-m1-c01-repeat-adjudication.md): onlyeight
  records, both original epochs0–15s; no post-camera/turn proof. Three retirements;
  epoch rollover blocking fixed-ID filter STRONG HYPOTHESIS, no per-ID late log.
  Sponsor kept ships visible, moved/turned, switched camera views/up-down, then
  fixed target-keeping view. No sponsor blame or assumed visibility loss.
- Two corner prefixes bitwise stable, sharing/non-unit vector evidence retained;
  model-local/rotation contract not fully qualified. Geometryoff, no fresh
  downstream proof. No source changed in adjudication or new test launched.
- Startup abort000603 remains preserved/unresolved; later success not a Windows
  error diagnosis. Raw516,617 bytes, verified44,796-byte ZIP/15 files, small raw
  retained/ignored. No game/controller observed, no admin/session assumed.
- All pending source/tests/evidence/docs unstaged/uncommitted atfee152f.
- **Exact next action:** prepare bounded epoch-aware read-only sampling plus
  transition diagnostics, preserving fresh IDs/lifetime rules/no intervention
  retarget; do not request an unchanged blind repeat.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 RT-003 startup abort

- **M1 CONTINUES**; RT-003 attempt000603-enabled aborted before activation:
  controller7, stderr M1StartW5. Native source maps5 to failed thread-suspension
  transaction before hook installation. No gate/corner/semantic evidence.
- [Diagnosis record](runs/2026-10-12-codex-m1-c01-start-abort.md): underlying
  Windows API/TID/error not logged; startup race is SPECULATIVE. Already-suspended
  handles resumed on failure. Do not bypass safety checks or blindly retry.
- Installed client hash unchanged. Outside-sandbox read query confirms PID32508
  gone; no forced stop by Codex, no classified normal-exit result (runner exception
  omitted run-result). Inert loaded DLL discarded with game exit.
- Failed seven-file10,684-byte output archived4,003 bytes/all entry hashes match;
  small raw retained/ignored. No implementation edits or new launch this diagnosis.
  Previous26+ pending files remain unstaged/uncommitted atfee152f; record/status
  updates added, exact Git count may change as documentation grows.
- **Exact next action:** add bounded thread-transaction diagnostics and offline-
  validate startup failure/rollback before retry; no relaxed safety or new renderer.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-12 expanded repeat ready

- **M1 CONTINUES**, [M1-C01-RT-003](m1/probes/M1-C01-RT-003.md) prepared, not
  executed. Sponsor authorized instructions/count-guard correction and increased
  budget. Explicit omission in our sponsor-facing visibility directions acknowledged;
  do not assign missing prior samples to sponsor error. Monitor issue parked.
- Component0.6/schema v2:90s,18 windows per owner/36 attempts,3MiB packet,
  same64×8 per-snapshot read budget; read-only model count sanity limit65,536,
  tint guard remains4,096. Semantics120 epochs/10k events/16–32MiB unchanged;
  geometry/tint/shadingoff. No new ABI or visual effect.
- Instructions: keep both ships visible; one tone rest/observe, two (~15s) small
  camera rotations, three (~30s) hold angle/low speed/gentle turn; zoom out if
  needed, observe through exit request90s. Actual actions/motion still adjudicated
  from sponsor+data, not inferred from cue labels. Samples continue to85s.
- Six native groups/23 Python tests/17 PS parses/cue/shim pass;36-record synthetic
  packet772,016 bytes parsed cleanly, not runtime evidence. Source/client hashes/
  exact files in [run record](runs/2026-10-12-codex-m1-c01-expanded-budget.md).
  All prior pending source/tests/evidence preserved, unstaged/uncommitted atfee152f.
  No active game/controller/elevated session assumed; historical RT-002 kept.
- **Exact next action:** invoke the revised corner entry from the established
  elevated parent for the two-ship RT-003 run, following corrected visibility cues.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-11 corner runtime partial

- **M1 CONTINUES — additional bounded evidence required.** Sponsor completed
  M1-C01-RT-002, heard cues/performed actions, no issues. Monitor refresh issue
  sponsor-confirmed/parked, no component/display-setting change inferred.
- [Evidence](m1/evidence/M1-C01-RT-002-20261011-corner-inputs.md) and
  [run record](runs/2026-10-11-codex-m1-c01-corner-runtime.md): run234849-enabled,
  component0.5/45s,10 records. Owner1 hasfour successful64-polygon/192-corner
  windows, unchanged corners under translation/composed matrix changes; vectors
  finite/non-unit and shared source groups contain differing vector patterns.
  Model-local meaning STRONG HYPOTHESIS, no angular rotation captured.
- Owner2 allsix status2: actual6,370 polygons exceeds reused4,096 tint guard
  before corners sampled. This is a read-only probe limitation, not bad geometry.
  Owner1 lasttwo windows absent; visibility/lifetime cause unconfirmed. Do not
  label commanded turn as captured rotation or this packet as full qualification.
- Original flow/clean restored hooks/normal exit/client hashes confirmed, no
  semantic rejection/overflows or interventions. Geometryoff; no fresh downstream
  proof. Raw444,700 bytes, verified24,571-byte ZIP/15 files; rawsmall retained.
- This run updated documentation only, no probe source correction or new gameplay.
  All current prior source/tests/evidence and these records unstaged/uncommitted
  atfee152f; no game/controller observed or admin/tool session assumed.
- **Exact next action:** prepare bounded read-only count-guard/snapshot-schedule
  revision, preserving tint guard and64×8/12-record/1MiB bounds; no enhancement.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-11 read-only corner probe ready

- **M1 CONTINUES**; C-01 read-only probe [M1-C01-RT-002](m1/probes/M1-C01-RT-002.md)
  prepared/offline-validated, **not executed**. Component0.5, existing Model0
  hook/ABI unchanged, geometry/tint/shadingoff disabled in this mode. Normal
  appearance expected; no enhancement or normal-space PASS.
- Fixed two owner epochs/six5s windows/12 attempts,64 polygons/eight corners,
  raw corner vector/indexed position/matrix/dispatch snapshots,1MiB hard packet
  cap; detail120 epochs/10,000 events/eight owners independent of snapshot time.
  Requested0–10s observe/10–20s camera/20–30s ship turn via1/2/3 tones;45s total.
  Labels are requested actions, not proof of actual camera/movement conditions.
- Six native groups,22 Python tests,17 PS parses, synthetic production cue gate/
  phases and PS5→PS7 shim, elevation/image-exit tests pass.12 full-capacity
  synthetic records serialize/parse within257,368 bytes. Raw scene-space facts
  remain to be adjudicated from gameplay. [Run record](runs/2026-10-11-codex-m1-c01-corner-probe-preparation.md)
  records exact changed files, commands, hashes, failed first compile/fix and limits.
- Sponsor explicitly asked to kill manual game: StarFleetOP PID36084 terminated,
  absence verified. Forced manual exit, **not probe normal-exit evidence**. No
  new game/controller launched, no admin/tool session assumed. Client/launcher
  hashes unchanged; no monitor/security/configuration edits. Prior artifact parked.
- All current tooling/evidence/docs unstaged/uncommitted atfee152f; older
  checkpoints preserved. Do not enable hotgeometry, modify shared corner data,
  retarget retired owners, assume normals from labels, or start C-02 enhancement.
- **Exact next action:** obtain sponsor runtime readiness, then invoke the prepared
  corner snapshot entry from the established elevated parent for the two-ship test.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-11 C-01 corner/transform narrowed

- **M1 CONTINUES**. Sponsor parks monitor/display issue and authorizes continuing
  C-01. Hardware cause remains unconfirmed, not a requirements waiver. Successful
  shading-off/return evidence unchanged; no new game launch/effect/runtime here.
- [Qualification](m1/m1-c01-corner-transform-qualification.md): polygon+18 points
  to28-byte corner records, WORD index/+4 lighting vector, indexed positions
  separate. Manager+6F4 copies supplied68-byte transform; +6B0 feeds positions;
  light directions/positions reverse-mapped through supplied transform. Static
  arithmetic CONFIRMED, model-local/normal-space interpretation STRONG HYPOTHESIS.
  Live dispatch/orthonormality/source-to-vector sharing remain unqualified.
- Same source group is not guaranteed one normal; do not code a source-RGB
  directional term or mutate shared corner/model data on that assumption.
  Geometry hook remains off. Existing semantic seam need not be rediscovered.
- Byte verifier extended to29 matched PE anchors;16 Python tests pass. Exact
  client hash unchanged. [Run record](runs/2026-10-11-codex-m1-c01-corner-transform.md)
  contains exact ranges/commands/files. No new bulk output, native changes or
  runtime sessions; previous captures preserved. HEADfee152f, all pending
  evidence/documentation/helper edits unstaged/uncommitted.
- Read-only snapshot proposal has finite polygons/corners/owners/packets, but
  **not implemented or armed**. C-02 enhancement remains sponsor-gated.
- **Exact next action:** prepare/offline-validate the bounded read-only corner/
  transform snapshot probe at existing Model0 entry before requesting gameplay.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-11 manual loading baseline reproduced

- **M1 CONTINUES**; owner-specific shading-off/return proof stands. Sponsor
  manually launched and reproduced transient grid-like/noisy loading edges.
  Component not necessary is STRONG HYPOTHESIS; resolution/refresh cause is
  SPECULATIVE. No matched severity/presentation/module capture; monitor baseline
  behavior rather than treat sole occurrence as a component-specific blocker.
- [Check record](runs/2026-10-11-codex-m1-manual-loading-baseline.md): installed/
  reference client and launcher hashes unchanged; no game-directory proxy/config.
  Reviewed diagnostic writes only project evidence, uses temporary memory hooks,
  does not set display configuration. Not a full assets/save/settings audit.
- No game/settings/source changed this run. Updated HANDOFF, risk register,
  curated evidence; new check record, prior runtime/preflight docs preserved.
  All documentation remains unstaged/uncommitted atfee152f; no session assumed.
- Do not call refresh mismatch diagnosed, claim formal TRL4, or discard possible
  enabled-only worsening. Earlier mandatory paired-glitch recommendation is
  superseded by this baseline report, not deleted from historical records.
- **Exact next action:** adjudicate remaining C-01 numeric normal/transform input
  gaps before selecting a beneficial enhancement; no new implementation yet.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-11 lighting-off runtime corroborated

- **M1 CONTINUES**; bounded lighting-control proof CONFIRMED, not CTE2/TRL4 PASS.
  Sponsor ran prepared workflow: enemy magenta, shading-off, shading returned;
  no other skirmish issues reported. Mild loading-screen glitch resolved entering
  session; cause SPECULATIVE/open M1C-DEF-001, not waived.
- [Evidence](m1/evidence/M1-C-RT-001-20261011-shading-off.md) and
  [run record](runs/2026-10-11-codex-m1-shading-off-runtime.md): actual run
  20261011-180531-enabled,75s,76 stable owner1 samples, flags0x23→0x21,
  6,649 off substitutions/releases and428 cue/releases, zero safety failures/
  live copies; hooks restored, normal exit, client/launcher hashes unchanged.
  General analyzer PARTIAL because geometry hookoff; no fresh downstream proof.
- Raw13 files415,692 bytes, verified19,954-byte ZIP under ignored archives;
  small raw retained. No new source implementation or runtime processes left.
  Hooks before gate make loading attribution unresolved, not proven causal.
- Changed docs: this HANDOFF, probe disposition, risk register; new curated
  evidence/runtime record. Prior preflight record preserved. HEADfee152f,
  all documentation unstaged/uncommitted. No admin/tool session assumed.
- Do not redo seam discovery, confuse vertex selector proof with all-lighting/
  polygon-bit coverage, enable geometry firehose, or discard loading defect.
- **Exact next action:** prepare a bounded disabled/enabled loading-screen
  comparison for sponsor review before advancing the enhancement.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-11 runtime approved; launch precondition held

- Sponsor authorized beginning M1-C-RT-001. Starting clean `fee152f`; prepared
  build/design unchanged. **M1 CONTINUES; no gameplay evidence yet.**
- Both sandbox and outside-sandbox analyst execution tokens are non-admin.
  No reusable scoped elevated runner/channel established; no new UAC, scheduled
  task or security change attempted. Game/controller not launched, injected or
  armed. Existing elevated sponsor parent can invoke the reviewed entry directly.
- [Preflight record](runs/2026-10-11-codex-m1-shading-off-runtime-preflight.md)
  records checks, authority, limits and exact state. This HANDOFF and that new
  record are unstaged/uncommitted; no other changes. Preparation tests/hashes
  below remain evidence; no new runtime/hash claim from this setup check.
- Do not enable geometry tracing, retarget retired owners, or report lighting
  success from setup/synthetic tests. No admin/session survives by assumption.
- **Exact next action:** invoke the documented shading-off entry from the already-
  elevated parent, enter the two-ship fixture, and await automatic capture/exit.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-11 shading-off diagnostic prepared

- **M1 CONTINUES**; semantic integration sub-gate PASS remains accepted. Formal
  TRL4/CTE2/CTE3 are not complete. Sponsor approved diagnostic build preparation
  and commit; **no game launch, injection or gameplay test in this run**.
- Prepared component0.4 and [M1-C-RT-001](m1/probes/M1-C-RT-001.md): first validated
  mainline owner epoch/thread, copied-source flags & ~0x06, never shared mode or
  originals. Fixed gate schedule: 0–5s normal, 5–8s magenta identification cue,
  8–13s normal, 13–58s inspected lighting off, 58–75s normal. May target enemy.
  Entry `tools/m1_component/start_m1_shading_off_session.ps1` rebuilds/tests,
  inherits elevated parent, refuses UAC, automatically gates; normal exit prompt.
- Original flags, read-only manager mode+1ECC, referenced-lit entry counts and
  owner/model/source/release samples survive semantic-log saturation in a fixed
  96-slot array. Geometry hook **disabled**: previous high-call-count stutter
  attribution remains STRONG HYPOTHESIS; semantic-only no-stutter evidence stands.
  Source bits already clear or mode3 => no-op. Baked textures/secondary effects
  remain; all-shading removal and benefit are not promised.
- Existing five hook sites/ABI and source-lease restoration unchanged. Model0
  `0042E4B2`, return `0042FDD5`, source argument2, manager+558; shader selector
  branches `006AC18C`, `006AC2F8`; `00509843` untouched. No force-unload; storage
  remains mapped until process exit. Retired owner never silently retargeted.
- Offline **CONFIRMED**: x86 `/W4 /WX` build, five native test groups, sixteen
  Python tests, 15 PowerShell parses, both PS5→PS7 shim fixtures, elevation and
  process-discovery/exit tests. Production synthetic JSON→analyzer has no issues,
  eight samples/3,847-byte summary; explicitly not runtime/visual evidence.
  Runtime flag participation/appearance remain STRONG HYPOTHESIS; numeric normals/
  transform space still unqualified. No useful raw evidence deleted.
- Exact changed files, reproduction, hashes and validation caveat in
  [run record](runs/2026-10-11-codex-m1-shading-off-preparation.md). All reviewed
  pending CDD/C01 documents/harness and diagnostic code/tests are included in
  authorized commit `Prepare bounded owner-specific shading-off diagnostic`,
  parent `1dca452`; use Git log for the commit containing this checkpoint.
  Generated binaries/captures stay ignored; final tracked/untracked tree clean.
- Reference/installed client SHA256 and restored launcher unchanged; approved
  CDD unchanged. No game/controller/launcher or persistent admin/server session
  assumed. No helper invoked. Earlier "not implemented" checkpoints are history.
- Do not redo seam discovery, enable the hot geometry hook, mutate global mode,
  call an ineligible target success, or infer a modernization/TRL4 PASS from this
  diagnostic. Approved C-02 enhancement remains separately gated.
- **Exact next action:** obtain sponsor runtime readiness/authorization, then use
  the prepared M1-C-RT-001 workflow for one two-ship normal/cue/off/normal test.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-11 existing shading mapped

- **M1 CONTINUES**. Sponsor resumed C-01 digging and suggested shading-off.
  Offline packet/tests executed; no game launch/injection/visual intervention.
- [Analysis](m1/m1-c01-existing-shading-analysis.md) identifies source-entry DWORD
  flags bit0x04/0x02 selecting polygon/vertex lighting response in 006ABFC0;
  clearing both in the proven owner-local copy bypasses inspected contributions
  without RGB/global manager mutation. Static branches CONFIRMED; live participation
  and flatter visible hull STRONG HYPOTHESIS. Not all shading/texture detail removed.
- Five harness tests passed; 49,473-byte packet generated with pending qualification
  status. New verify_m1_c01_shading_bytes.py matched 15 PE byte anchors. No guessed
  float layout, full normal/transform qualification or enhancement quality claim.
- Next diagnostic proposal: identify target before effect, 45-second normal/off/
  normal comparison, original/masked lighting-bit counts, source release evidence.
  Existing live flags may already be clear; no-op must not be called success.
  No implementation/test build or runner prepared for this intervention yet.
- [Run record](runs/2026-10-11-codex-m1-c01-existing-shading.md) preserves exact
  commands, ranges, files/hashes and bounds; offline runbook updated. Packet ZIP
  8,860 bytes verified; small raw retained, both ignored. Client/reference unchanged.
- HEAD `1dca452`, HANDOFF modified plus ten untracked curated files; no staging/
  commit. No persistent runtime/server/admin session assumed; geometry hook off.
- Do not redo seam discovery, mutate shared mode, claim a color tweak as modernization,
  or equate shading-off with CTE2/TRL4 PASS. Other passes/numeric spaces remain unknown.
- **Exact next action:** obtain approval for bounded owner-specific shading-off
  diagnostic contract/build preparation; no runtime execution from this checkpoint.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-11 C-01 harness parked

- **M1 CONTINUES**. Sponsor approved C-01 but explicitly ordered harness
  development without execution. No SFC launch, injection, harness/test run,
  enhancement implementation or new runtime evidence tonight.
- Prepared `tools/m1_component/prepare_m1_c01_packet.py` and
  `tests/test_prepare_m1_c01_packet.py`; [runbook](m1/probes/M1-C01-OFFLINE-001.md)
  contains exact CLI/tool/limits/expected output/cleanup. Offline-only: exact-build
  static windows and historical owner CSV; no game memory access or guessed
  normal/transform fields. Output must stay INPUT_QUALIFICATION_PENDING.
- [Run record](runs/2026-10-11-codex-m1-c01-harness-preparation.md) records files,
  baseline/commands and limitations. Increment C now records limited approval;
  C-02 still requires qualified contract and separate sponsor approval.
- Validation only syntax AST, doc links/whitespace and Git status; functional
  regression suite authored but intentionally unexecuted. Do not report runtime-
  ready or infer normals/space/lighting from the existence of a packet harness.
- No persistent tool/server/session. No client/reference modification; diagnostic
  geometry hook remains off. Previous visual proof and CDD source/hash unchanged.
- Tree: HANDOFF modified plus seven untracked planning/harness/test/runbook/records,
  unstaged/uncommitted, HEAD `1dca452`. Earlier work/history preserved.
- **Exact next action:** after sponsor allows execution, run the prepared offline
  tests/harness and adjudicate the selected instructions; no gameplay needed yet.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-10 CDD reconciliation

- **M1 CONTINUES**; proofs at `1dca452` unchanged. Planning only; no code/runtime.
- Approved CDD v1.0 accessible at sponsor's OneDrive/Obsidian path; exact path and
  hash in [revised draft](m1/m1-c-cte23-increment-plan.md) and
  [run record](runs/2026-10-10-codex-m1-cdd-reconciliation.md). Source untouched.
- RGB-only enhancement candidate rejected by CDD cosmetic-uplift exclusion;
  magenta still valid control proof. Next proposal C-01: qualify geometry-aware
  hull shading inputs in known Model0/prep/transform path. Normals/space,
  transform numeric layout, source sharing/legacy lighting unknown; benefit
  **SPECULATIVE**. No final renderer or broad material investigation selected.
- Draft for sponsor review; C-01 analysis approval first, implementation only
  after qualified contract and separate C-02 approval. Three actual proposed
  CDD classes: close ship, multiple ships, camera movement. Do not confuse TRL4
  gates with full KPP thresholds/KSA1 missions or complete KPP4 coverage.
- Files changed: draft and HANDOFF, new reconciliation record; prior planning
  record and superseded draft reasoning preserved. Doc links/whitespace/status,
  original CDD hash checked; no tool/server/runtime session to preserve.
- HEAD `1dca452`, HANDOFF modified and three planning/run docs untracked,
  unstaged/uncommitted. Governing approved M1 plan and requirements unchanged.
- **Exact next action:** sponsor adjudicates C-01 bounded input qualification;
  do not begin visual implementation from the draft.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-10 next-increment planning

- **M1 CONTINUES**; committed semantic/visual-control evidence at `1dca452`
  unchanged. This run authorized planning only; no new rendering code/runtime.
- Created [conditional CTE-2/CTE-3 draft](m1/m1-c-cte23-increment-plan.md) and
  [run record](runs/2026-10-10-codex-m1-cte23-planning.md). Approved M1 plan
  remains unchanged. Files changed: those two new docs and this HANDOFF only.
- **CONFIRMED availability gap:** exact approved CDD v1.0 is not present in
  repository; external source path unavailable, as already noted historically.
  Requested sponsor copy/path. Do not infer VMES classes or visual thresholds.
- Provisional cheapest candidate: owner-local copied-source RGB response mapping;
  beneficial enhancement is **SPECULATIVE**, not another magenta success claim.
  Existing white source sample may make tonal remapping useless. CDD eligibility
  and visible benefit must qualify it; otherwise reject without broadening scope.
- Remaining formal evidence: actual CTE-2/CTE-3 outcome, three prescribed VMES
  classes, continuous/repeated mission, actual frame-time and memory telemetry.
  No measurement tool adopted; no hidden administrative/runtime session needed.
- Validation: local doc links/whitespace and Git status/diff; no code test/run
  needed. Three documentation changes only, unstaged/uncommitted, HEAD `1dca452`.
- Do not blindly redo seam/tint discovery, start candidate implementation,
  name arbitrary VMES classes, or reinterpret current proof as formal TRL4.
- **Exact next action:** read sponsor-supplied approved CDD v1.0 and resolve
  draft gate C-00; finalize for sponsor approval before implementation.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-10 visual tint runtime

- **M1 CONTINUES**; semantic sub-gate remains PASS, not formal TRL 4 completion.
  Bounded reversible visual-control proof demonstrated: sponsor saw Klingon
  enemy magenta then normal and reported functional gameplay.
- Two coherent owners, 1,179 target-only substitutions/restores, zero failures
  or live scopes, hooks restored, normal exit, unchanged client hashes.
  [Evidence](m1/evidence/M1-B-RT-001-20261010-visual-tint.md) and
  [run record](runs/2026-10-10-codex-m1-visual-tint-runtime.md) preserve exact
  identities/configuration/files/validation and limitations. Preparation tests
  remain relevant; earlier runtime-unexecuted statements are historical.
- Diagnostic geometry hook still disabled; no new downstream capture,
  retirement/reappearance, performance or comprehensive other-surface proof.
  Known 0x00509843 path remains unmodified. No source assets/client modified.
- Runtime stopped: no SFC/controller observed; hooks restored and source leases
  drained. DLL storage persists safely until normal process exit. Sponsor's
  elevated parent is not assumed to survive restart; entry automatically uses
  installed PowerShell 7 when launched through Windows PowerShell 5.1.
- CSV 8.31 MiB, verified archive 210,587 bytes, both ignored/local and retained.
  Sponsor authorized committing this checkpoint on 2026-10-10. The visual
  proof, tooling/tests, handoff and historical records are included together
  under `Prove bounded owner-specific visual control in M1`; resolve its exact
  hash through Git history. Ignored captures/binaries are not included.
- Do not blindly repeat RGB discovery, enable geometry firehose, infer player
  from owner ordering, or claim formal TRL 4 from the diagnostic tint.
- **Exact next action:** obtain sponsor direction for the next bounded M1
  increment; do not begin broader implementation or claim formal TRL 4 PASS.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-10-10 visual tint preparation

Readiness recheck: sponsor is ready, but analyst token still reports
`parent_is_admin=False`. Prepared DLL/controller hashes match; no runtime was
started. No matching SFC/Codex scheduled task was returned by a narrow read-only
query. See the preparation run record's readiness addendum. Establish a scoped
elevated parent once; do not silently substitute a new per-run UAC prompt.

Latest launch correction: sponsor's Windows PowerShell 5.1 attempt failed at
runner line 175 (`ArgumentList.Add` on null), before controller startup.
Visual entry now automatically re-executes in bundled PowerShell 7, inheriting
the elevated parent token. Harmless production-shim regression passed under
Windows PowerShell; no analyst runtime launch occurred. Ask sponsor to close
any previous game normally and retry the same documented command. Do not
interpret the aborted attempt as visual or integration evidence.

- Gate: **M1 CONTINUES**, semantic integration sub-gate PASS. Formal TRL 4
  remains incomplete. Sponsor authorized continuation of the bounded visual
  diagnostic; no requirements or final renderer choice changed.
- Completed: resolved the narrow static color path and prepared component 0.3
  with one-owner copied-source magenta tint. **Build/offline validation READY;
  runtime unexecuted and not armed.** [Probe/runbook](m1/probes/M1-B-RT-001.md)
  and [run record](runs/2026-10-10-codex-m1-visual-tint-preparation.md) contain
  exact limits, files, commands, hashes and adjudication. The older mode-state
  question is superseded by the copy-only RGB approach, not by a proved mode
  override; preserve the [analysis history](m1/m1-b-visual-control-analysis.md).
- Static discoveries: Model0 argument 2 is stored by `0x006ABFB0` in manager
  `+0x558`; primary list/count at Model0 `+0x14/+0x10` feeds `0x006ABFC0`.
  Polygon `+4` selects a 36-byte source entry; RGB bytes `+4/+5/+6` become
  prepared vertex color and are packed/copied by `0x006AB535..0x006AB5EC`.
  These instruction relationships are established. Visible magenta strength
  and coverage are **STRONG HYPOTHESIS**, not live proof.
- Component substitutes only the first validated mainline owner epoch's
  source argument with a fixed copy. It logs logical/effective identity,
  applies for five-second delay/ten-second window, restores only its own
  manager pointer, and drains live scopes before removal. New epochs are not
  retargeted. `0x00509843` is unmodified; the geometry hook stays disabled.
  No source/model/texture asset or on-disk client is changed.
- Validation: final x86 build and four C++ test groups passed, including the
  production recorder/stop synthetic fixture and strict file cap; four Python
  tests, PS parsing, image/exit and elevation policy tests, bundled Git
  whitespace/ignore checks passed. No actual SFC injection/gameplay occurred.
- Tree: baseline `b115260`; five tracked files modified and eleven untracked,
  including preserved prior documentation. Exact paths are in the run record.
  Nothing staged or committed. Built DLL/controller hashes are recorded;
  binaries and test outputs remain ignored/local, not portable evidence.
- Runtime state: no game/controller/launcher observed; no proxy/config left
  in the game directory. Client hashes and restored launcher hash matched.
  Current and outside-sandbox shells are **not elevated**. Prepared runner
  refuses a new UAC request; an appropriately scoped elevated parent is still
  needed to start it. No administrative session is assumed to survive restart.
- Do not redo blindly: do not replace this with a shared mode/asset mutation,
  enable the hot geometry hook, label the first owner as the player, report
  visual success from synthetic tests, or launch the game before the runner is
  ready. The analyst handles startup; sponsor actions are gameplay/observation.
- **Exact next action:** provide a verified scoped elevated parent and run
  `tools/m1_component/start_m1_visual_tint_session.ps1`, then ask the sponsor
  to enter the two-ship fixture and observe normal → one magenta ship → normal.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-09-19 visual-control analysis

- Active gate: **M1 CONTINUES**. Semantic integration sub-gate is **PASS**;
  formal TRL 4 is not. The sponsor authorized this bounded first visual-control
  investigation, not a renderer choice or general modernization.
- This run inspected the existing semantic component, contract, M0 ownership
  evidence, exact-build disassembly, and manager vtable. Result:
  **ADDITIONAL BOUNDED ANALYSIS REQUIRED**. No visual hook or runtime test was
  prepared. See [analysis](m1/m1-b-visual-control-analysis.md) and
  [run record](runs/2026-09-19-codex-m1-visual-control-analysis.md).
- **CONFIRMED:** validated ship/visual/Model0 identities remain available for
  per-owner targeting. Exact-build manager slot `+0x50` is `0x006A96E0`;
  `tModel0` calls it with a mode derived from `+0x1C` or default `5`; accepted
  values `3..5` are cached at manager `+0x1ECC`, later read during polygon
  processing. **STRONG HYPOTHESIS:** overriding the mode would visibly change
  an object. Its exact effect and owner-local lifetime are *not* proven.
- The current component is neutral; the diagnostic `0x006AB410` geometry hook
  must remain disabled in routine operation because its previous 32.4-million-
  call run coincided with a sponsor-observed stutter. No source, executable,
  asset, or hook was altered in this run. No SFC/controller/launcher process or
  temporary game-directory loader/config was observed. Original client SHA-256
  matched `4D65761D7DD69EF1504070261B81E9C200C0AF18105033E1C4D2222C62320C29`.
- Files changed here: this handoff, the new analysis, and the new run record.
  The prior untracked handoff was preserved; nothing is staged or committed.
  No build or gameplay validation occurred because no code changed. See the
  run record for final status checks. The Fuel Guard attach is session state
  and must not be assumed to survive restart.
- **Do not redo blindly:** do not treat manager `+0x1ECC` as an isolated tint
  control, modify shared model fields, enable the hot geometry hook, or claim an
  on-screen effect before a bounded state-lifetime proof.
- **Exact next smallest action:** trace the manager `+0x1ECC` read/overwrite
  lifetime across one validated `tModel0` owner scope, then define a read-only
  sampled runtime probe only if static evidence cannot settle cross-owner
  isolation.

## SUPERSEDED HISTORICAL CHECKPOINT — 2026-09-19 handoff bootstrap

This section is the resume point. Append a newer authoritative section above it at
the next handoff; keep this one as history and label it superseded then. The
approved CDD v1.0 and [active M1 plan](m1/m1-trl4-integrated-component-validation-plan.md)
remain governing authority; this checkpoint does not change either.

### State and decision

- Git baseline before this handoff: `b115260` (`Complete M1 semantic integration
  sub-gate proof`), clean working tree. This handoff task adds only this file;
  it is not staged or committed.
- Active milestone: **M1 / TRL 4 Integrated Component Validation, CONTINUES**.
  M0 / TRL 3 passed. M1 Increment A's **semantic integration sub-gate passed**;
  formal TRL 4 has **not** passed. CTE-2/CTE-3 and the CDD's three-VMES evidence
  remain outside the completed neutral pass-through proof and require separate
  sponsor-approved planning before implementation.
- Completed in this run: inspected the clean committed baseline, current M1 plan,
  semantic contract/map, latest probes/run records, and risk register; created
  this durable handoff convention and checkpoint. **No rendering implementation,
  runtime probe, or requirements edit occurred.**
- Partially complete: M1 itself. The neutral semantic component is an
  experimental, reversible proof, not a production renderer/API. A numeric
  transform snapshot and exact non-ship exception taxonomy were not established;
  do not claim them. The CDD text is cited by the repository but no local file
  named `*Capability Requirements*` was found in this workspace during this
  checkpoint; do not infer or rewrite its contents from this handoff.

### Evidence needed to resume

- Mainline: `tEntityShip::render` `0x004162B9` → `t3DVisual_Model`
  `0x0042FD3F` (selected-child call `0x0042FDD2`, mainline return
  `0x0042FDD5`) → `tModel0` `0x0042E4B2` → manager source
  `0x006ABF80/0x006ABFB0` → polygon preparation `0x006ABFC0` → generic
  accumulation `0x006AB410` → batch flush `0x006AB380` → native draw
  `0x006AB3C0`. Exact hook bytes, ABI reasoning, lifetime rules, and rollback
  are in the [integration contract](m1/m1-a-integration-contract.md); the
  [M0 ownership map](m0/m0-semantic-ownership-map.md) records information loss.
- **CONFIRMED:** [M1-A-RT-001](m1/probes/M1-A-RT-001.md) observed two distinct
  owner/visual/Model0/source chains correlated to `0x006AB410` with original
  rendering and controls intact, bounded output, restored hooks, normal exit,
  and unchanged client hashes.
- **CONFIRMED:** [M1-A-RT-002](m1/probes/M1-A-RT-002.md) observed 6,000 scene
  epochs, four coherent opaque owner epochs from two ship pointers, three
  retirements, and fresh IDs on reappearance. It counted 32,409,660 downstream
  calls while retaining sampled geometry. Its run had one sponsor-reported
  3–5-second initial microstutter.
- **CONFIRMED:** [M1-A-RT-003](m1/probes/M1-A-RT-003.md) kept five semantic/
  lifetime hooks active but did **not** install the `0x006AB410` hook. Across
  3,000 scene epochs, two owner chains stayed coherent; the sponsor reported no
  stutter or other visible issue. Original bytes, normal exit, and unchanged
  client hashes were verified. The practical semantic component can operate
  without the diagnostic geometry hook. The [latest run record](runs/2026-09-06-codex-m1-stutter-attribution.md)
  and [risk register](m1/m1-a-risk-deficiency-register.md) are the newest
  adjudication.
- **STRONG HYPOTHESIS, not confirmed causation:** high-frequency interception at
  `0x006AB410` caused the initial stutter. The contrast between RT-002 and
  RT-003 supports this, but no frame-time/activation-timestamp trace measured
  its exact cause or magnitude. Keep the geometry hook **off for routine
  semantic operation**; use it only for narrowly bounded diagnostics. The
  current code/configuration has an `EnableGeometryHook` option and runner
  `-DisableGeometryHook` switch; verify the switch is supplied rather than
  assuming the code default disables it.
- **CONFIRMED exception, semantic class unresolved:** Model0 return path
  `0x00509843` occurred about once per scene epoch in RT-002/003, remained
  finite, and was deliberately not assigned to a ship. Do not broaden its
  reverse engineering without a failed M1 criterion.
- **CONFIRMED reporting defect, corrected after RT-002:** synthetic retirement
  events appeared in the CSV but the summary per-kind count was zero. Source
  now increments that count; verify in the next relevant run rather than
  retroactively changing the captured summary.

### Exact worktree, checks, and runtime state

- Files changed in this handoff run: `docs/HANDOFF.md` (new). No other file was
  edited; prior evidence and milestone documents were preserved.
- Latest committed M1 code and tests: `tools/m1_component/`,
  `tests/m1_contract_tests.cpp`, `tests/test_analyze_m1_log.py`, and
  `tests/test_m1_process_image_path.ps1`. The approved capture/run procedure is
  [the component runbook](m1/probes/m1-a-component-runbook.md).
- Previous substantive run validation: x86 component/controller build, C++
  contract and WINMM forwarding tests, three Python analyzer tests, process
  image/exit test, PowerShell parser checks, and `git diff --check` passed;
  see the latest run record. **This handoff run performs only the fast checks
  recorded below; do not treat it as a fresh gameplay/build validation.**
- At inspection, no `StarFleetOP`, `SFCLauncher`, or `m1_controller` process was
  returned by the process check. No tactical arm signal or game-directory
  `winmm.dll`/`m1-component.ini` was present. Installed client SHA-256 matched
  `4D65761D7DD69EF1504070261B81E9C200C0AF18105033E1C4D2222C62320C29`.
  Raw RT-002/003 runs were compressed to ignored local archives under
  `artifacts/m1/archives/`; these are **local, non-versioned** evidence and may
  not exist in another checkout. Curated probe and run records are versioned.
- Fuel Guard attach returned `health=ready`, `mode=hook`, attached to this
  task's provided thread identity. It is a session service, **not** project
  state. No helper-model delegation, debugger, capture controller, or active
  game process is running for this handoff; do not assume this tool/session
  state survives a restart.
- Checkpoint validation: all 12 local Markdown links in this file resolved;
  `python -m unittest tests.test_analyze_m1_log tests.test_analyze_probe_log -v`
  passed all three tests; `git diff --check` passed. Final Git status showed
  only `?? docs/HANDOFF.md`; nothing staged or committed. No build or runtime
  probe was performed in this documentation-only run.

### Historical wording and exact next action

- The [initial contract](m1/m1-a-integration-contract.md) describes the
  original 120-frame/10,000-event envelope and preferred temporary WINMM proxy;
  those are historical/default design descriptions. The later RT-002/003 probe
  definitions document their reviewed larger, still-bounded envelopes and
  scoped elevated direct-injection workflow. Do not silently substitute an
  older run configuration for a later probe.
- The [README](../README.md) describes the initial reconnaissance workspace;
  it is historical context, not current milestone status. The dated run records
  describe then-current unstaged states; commit `b115260` superseded them.
- **Exact next smallest action:** present the committed M1 semantic-sub-gate
  evidence and [risk register](m1/m1-a-risk-deficiency-register.md) for sponsor
  review; obtain explicit direction before planning any CTE-2/CTE-3 increment.
  Do not begin visual modernization or claim formal TRL 4 PASS from this handoff.

## Handoff operating convention

1. Before handing off, make the repository self-sufficient for a new model:
   record current gate, exact files/commit/worktree, evidence and confidence,
   runtime state, blockers, and one next action. Do not rely on chat or hidden
   reasoning.
2. Stop starting new work before quota exhaustion. Finish or safely park the
   current smallest unit; if a probe is live, restore/remove it and record the
   outcome before leaving.
3. Run the fastest relevant validation, note commands/results honestly, and
   update a **new NEWEST / AUTHORITATIVE CHECKPOINT** above older checkpoints.
4. Keep older checkpoints and linked evidence. Mark superseded historical
   conclusions/configurations explicitly; do not overwrite or delete them to
   make the newest state look cleaner.
5. End the newest checkpoint with exactly one actionable next step and any
   action that the next model must not redo blindly.
6. Update `docs/STATUS.md` when work is parked, resumed, resolved or materially
   changes status. Keep stable item IDs, reasons for deferral and restart actions.
   Refresh the sponsor's Obsidian snapshot when accessible; preserve user edits,
   and explicitly report if it was not refreshed. The copy is not automatically
   synchronized. Do not substitute the readable tracker for execution authority.

## Historical checkpoints

No earlier `docs/HANDOFF.md` existed when this convention was bootstrapped.
Earlier durable execution history remains in `docs/runs/` and the M0/M1 probe
records. The 2026-09-19 checkpoint above supersedes historical statements that
M1 semantic integration had not yet been proven or that the M1-05 worktree was
still awaiting its `b115260` commit.
