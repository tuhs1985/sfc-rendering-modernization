# UE multi-ship replacement launcher — December 6, 2026

## Scope and implementation

Sponsor explicitly authorizes the dedicated multi-ship replacement checkout after
accepting aligned, visible ships through fleet-menu/UI changes. Continue approved
ue-multi-ship-insertion task4.2; broader late-newcomer/mission acceptance remains open.
Worktree C:/Project/SFC-Modernize Engine, codex/ue-native-insertion above c9e85ca.
Preserve the pre-existing dirty baseline; no stage/commit/push/merge.

Added tools/ue_wrapper/run_cohort_replacement_session.py and its CMD entry point.
Reuse AdditiveSession's capture, ExtraFrame,90-second tactical cue,285-second total
ceiling, bounded recording, cleanup and copied-game transaction. Request existing
cohort_environment(replacement=True), zero XYZ offset and AdmissionCheckoutService
with -SFCNativeCohort/-SFCNativeReplacement. No player-identity restriction is used.
Native meshes are suppressed only for actual members of a matching completed and
committed image; unready/unsupported/unmatched members remain native. No renderer,
material, engine, native suppression rule, output format, queue or timing changes.
Preserve existing player-only and offset launchers and public Remix alpha.

Manifest distinguishes replacement intent from actual results. Result reports
primary+secondary suppressed submissions and whether suppression really occurred.
No claim that all source models were replaced follows merely from mode selection.

Standalone qualifier now publishes a separate clean Shipping six-or-more-owner
cohort-replacement-qualification.json. Launcher checks exact mode, packaged build,
paired source/binary hashes, all requested owners seen, successful commits and
suppression, zero invalid/partial results. Additive receipts cannot stand in for
replacement proof. Other experimental fixture variants do not publish this receipt.

Registered exact UE-COHORT-REPLACEMENT-001 transaction in existing recovery allowlist.
Qualification, game-absence, rollback provenance/hash and protected-setting checks
remain. No wildcard new-probe authorization. Component receipt required refreshing
because it pins runtime source; refreshed through existing light_discovery.py,
not by weakening a check or unnecessarily rebuilding unchanged native binaries.

## Verification

New six launcher tests: missing launcher import RED; implementation GREEN. Verify
preflight receipt selection, actual cohort/zero-offset service arguments, native
replacement environment, saved manifest/result suppression counts, additive/stale/
invalid/unsuppressed receipt refusal, qualified recovery registration and actual
file restoration through the shared fixture. File fixture refuses recovery while
SFC is declared running, rejects changed protected settings, preserves player
preferences, restores proxy/config and supports immediate repeat recovery checks.
No SFC process involved.

Fresh Python results:40UE tests;16startup/recovery tests;3runtime-support tests;
10native-gate tests. Existing actual-controller argument/invalid-PID test retained.

Actual packaged Shipping GPU/native test:
artifacts/ue-foundation/native-insertion/cohort-replacement-launcher-20261206/
qualified.json. Six owners share two captured geometry/material sets (F-CA/KFF),
60frame commits,835suppressed mesh submissions, all6owners seen,0post-first misses,
0invalid/partial commits, output generation1, slot occupancy max1. Native fixture
checks motion/camera/foreground pixels. This exercises actual receiver Acquire/
Commit and GPU transfer without SFC hooks or gameplay. Diagnostic readback/fixture
work influences its timing (gate median6.06ms/p95260.06ms); do not quote those as
live frame time or a startup improvement. Runtime/appearance packages unchanged.

Existing component offline qualification passes. New cohort replacement, preserved
cohort additive and player-only replacement read-only preflights all PASS. No game
or renderer started by preflights; standalone helper processes exited. Existing
20GB allowance and544MiB next-run reservation remain; no new game copies or ZIPs.

## Sponsor checkout

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_replacement_session.cmd"
```

First use a familiar two-ship skirmish. Expect one ship at each original position,
no offset copy. Move/turn, change cameras, open/close fleet menu, hide/show UI,
expose shields and pause text. Launch a shuttle/fighter if available. Exit normally
at cue or earlier. If successful, repeat with six mixed ships/shared models; live
late-arrival and mission-transition coverage remain separate acceptance gaps.
This remains a development UE base-material checkout, not Remix feature parity.
No manual timestamps, repeated on/off procedure or appearance tuning required.

No gameplay result is inferred from standalone proof. Task4.2 remains unchecked;
OpenSpec10/13 unchanged. Updated ICD/UE_OUTPUT describe launcher activation only,
not a new interface or completed multi-ship gameplay milestone.

## Live replacement across two missions — run20261207-041707-249413-in-game

Sponsor confirms two missions and correct ships, shields and pause text. Parent
error=null, game CHILD_EXIT0/normal_game_exit=true, UE exit0, no rejected.txt.
Both are live zero-offset cohort replacement, not an offset preview: recorded
primary suppression6,898, secondary0 (secondary need is model/source dependent).
Source service admits5owner/revision bindings sharing3geometry/material sets:
KFF, F-CA and KDD. Five binding admissions,0rejects. F-CA content is reused for
new owner epochs across missions. No broader all-model coverage claim.

Raw binary analysis (4,222records, no omissions):

| Segment | Frames | Outcome |
| --- | --- | --- |
| Initial preparation | 3..50 | 48native-only frames |
| First mission active replacement | 51..2690 | 2,640 consecutive inserted frames |
| Mission transition/next preparation | 2691..3094 | 404native-only frames |
| Second mission first request | 3095 | One timeout before resumed insertion |
| Second mission active replacement | 3096..4223 | 1,128 consecutive inserted frames |
| Final exit | 4224 | One native-only frame |

Sponsor confirms the mid-run gap is a mission change. Do not label all454native-
only records as active-gameplay misses, or claim unbroken replacement across
mission loading. There is exactly1requested miss, adjacent to mission2readiness,
not an ordinary-camera fallback streak. Overall3,768inserted frames/3,769requests;
invalid0, partial0, dropped0, terminal recovery0. Slot occupancy<=2, pending gate
requests<=1. Existing source/recovery checks remain enabled.

First insertion0.7875697s after first recorded Present (not launch click/scenario
start). First active segment cadence60.0054FPS, inter-Present median16.6667ms,
p9517.4324ms/max22.6324ms; second60.0296FPS, median16.6668ms,p9517.5158ms/max18.8585ms.
Source-to-Present median15.3743ms,p9516.3313ms,p9916.8484ms,max42.7019ms (includes
that initial timeout). Gate median4.264ms/p955.2998ms, pool readiness median4.5329ms;
continuation median10.5412ms. Stages overlap; no summed-latency/scanout claim.
The approximately10second gaps at mission transition/final exit are not inserted
frame periods and are excluded from each mission's active FPS. No causal startup
speedup claim relative to the preceding3.318s run with different state/workload.

Parent preparation5overlapping jobs sum5.169s/max3.749s; definition publication
sum153.762ms/max107.896ms. UE background loading sum625.114ms/max507.757ms;
game-thread admission sum21.635ms/max18.032ms. No job failures or asset rejects.

Cleanup: normal game/UE exit, broad proxy restored; accepted and copied critical
before/after hashes match exactly, launcher settings unchanged. Controller exit8
means process exit preceded controlled hook removal; no in-process unload claim.
No SFC/UE/receiver helpers remain. Historical result.json is unchanged. No renderer
edit, diagnostic expansion or commit. Live two-mission visual/correctness pass
recorded; six-ship/shared/newcomer acceptance remains to complete task4.2.

## Requested evidence cleanup after live replacement

The evidence reservation, not32MiB text logs, was approaching its20,000,000,000byte
allowance. Inventory identified repeated generated BGRA image inputs in superseded
standalone native-insertion experiments. Removed8,446files/3,057,709,056logical bytes
(2.8477GiB) across143superseded folders. Each target was resolved beneath the exact
native-insertion root, restricted to prepared input/definitions BGRA, SHA256 checked
against a retained equivalent, then removed with literal-path operations.61distinct
current equivalents remain. Current receipt-selected fixtures, viewport/background/
config/oracle inputs, all unique images, reports and live runs are preserved.
No archive, source, binary, settings, original game file or game copy was removed.

Exact deleted-to-retained mapping/hashes:
artifacts/ue-foundation/prepared-image-cleanup-20261206.json;
completion receipt: prepared-image-cleanup-20261206-result.json. Verified every
deleted path absent and every retained equivalent present. Historical experiment
summaries remain; deleted prepared image paths can be reconstructed from exact
retained bytes if required. No claim those old experiment directories are intact
self-contained bundles after cleanup. No cleanup promise applies to unique data.

Measured current evidence16,386,932,446bytes against20,000,000,000 allowance;
544MiB next-run reservation leaves3,042,642,210bytes headroom. These are logical
inventory sizes, not physical allocation savings on compressed NTFS. Current
multi-ship replacement/additive/player replacement read-only preflights all PASS.
No new game or GPU qualification run was needed after duplicate-only deletion.

## Larger mixed fleet — run20261207-042635-946003-in-game

Sponsor reports approximately4seconds for own ships to swap. Live zero-offset
replacement runs265.453s total; original result preserved. No runtime error,
UE rejection, invalid/partial commit, dropped record or terminal recovery.
70instance definitions admitted/reusing18geometry/material sets,167original
images/61,825,232bytes, asset payload12,994,064bytes. Includes carrier/ship/fighter
models from multiple races. These are session totals, not70simultaneously visible
rendered ships. Asset admissions70/rejections0.

Raw native data:11,530records.24startup native-only frames4..27, then11,505
consecutive frame commits28..11532, one final native-only frame11533. Requested
misses0, no post-readiness gap.360,042mesh submissions suppressed (357,062primary,
2,980secondary). Header234,598per-member commits differs from frame commits and
polygon-list suppression counts; do not label these as234,598rendered frames.
No queue increase: output slots<=2, pending gate requests<=1.

First any-ship insertion0.3842114s after first recorded Present. Active interval
191.9119003s averages59.94417FPS. Source-to-Present median13.4032ms,p9514.9615ms,
p9916.0015ms,max28.0682ms. Gate wait median7.8176ms/p9510.1329ms, pool readiness
median5.863ms/p958.3821ms, continuation median4.094ms. Overlapping stages, not
additive durations or scanout/input latency. Final10.0316s shutdown spacing is
excluded from active FPS. Stable late source age/occupancy does not indicate an
accumulating image queue.

### Why sponsor sees4seconds despite early any-ship insertion

Small LDD definitions publish first; first output can render those while other
owners stay native. FCV carrier definitions for owner epochs7/6/8 publish3.171,
3.183and3.212s after the first LDD definition (filesystem modification times,
not an exact GPU-visibility timestamp). In the saved source packet for owner7,
capture frame19 already contains FCV geometry/resource references. Its prepared
UE definition's snapshot is source frame202. Saved packet file timestamp to
prepared definition timestamp is~2.82s. Other carrier packet/definition pairs
show the same broad delay. This is evidence of significant delay upstream of
UE admission, not evidence that the first image waits4seconds in Present.

Parent preparation70overlapping jobs sum18.016s/max2.697s; definition publication
sum1.463s/max423.699ms. UE background parse/load sum1.474s/max419.534ms; owning-thread
admission sum38.304ms/max18.473ms. These aggregate maxima do not identify one
specific carrier job or split queue/CPU decoding/image I/O/publication wait.
The observed timestamps demonstrate a pre-UE preparation interval but do not
establish its precise internal cause. First recorded Present, first definition,
first any-owner output and sponsor-visible own-ship swap are distinct origins.

Next targeted performance work should use this saved input and the existing
preparation boundary to separate carrier queue wait, geometry/image preparation
and publication, including shared-content work; do not optimize drawing or
repeat runtime discovery without a demonstrated missing relationship. No code
or timing policy changed during this log review.

### Cleanup and acceptance

Normal game CHILD_EXIT0, UE exit0, proxy restored, accepted/copied critical
before/after hashes exactly equal and launcher settings unchanged. Controller8
still means game exit before controlled DLL removal, not in-process unload.
No game/UE/receiver helpers remain. Prior3.06GB duplicate cleanup retained this
new live run. No additional deletion requested/performed this review.
Sponsor broader visual feedback pending; initial4second swap is confirmed by
sponsor but all-model/late-arrival visual acceptance is not inferred from counters.
Task4.2/4.3 remain open; no stage/commit/push/merge.
