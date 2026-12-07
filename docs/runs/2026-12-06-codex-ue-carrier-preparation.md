# Saved carrier preparation — December 6, 2026

## Scope and method

Sponsor authorizes investigation/measurement and practical improvement of fallback
asset production. Preconverted UE mod resources remain the intended long-term path;
this increment does not build that content pipeline. Approved follow-up3.6 in
ue-multi-ship-insertion; current dirty codex/ue-native-insertion above c9e85ca.
Lead works inline; no helper, new game copy, game launch, engine change or commit.

Inputs are saved Run20261207-042635-946003-in-game packets/references and original
images from the verified test copy. tools/ue_wrapper/profile_asset_preparation.py
runs actual SourceReader._prepare_transfer/_install_prepared and DefinitionPublisher
with explicit development-only wrappers around actual geometry/path/read/texture/
cache/publication calls. Four bounded preparation jobs and one writer are preserved.
No timing probes or logs were added to production callbacks or normal services.
Each selected packet is available at fixture t0; queued-to-start time includes
bounded supervisor admission. This is not a reconstructed historical IPC-arrival
queue. OS file cache is not flushed and concurrent SFC/UE is absent. Durations
are wall times; overlapping stage/job durations must not be summed as CPU time.

## Root cause

The carrier uses59image files,8,442,162original bytes. SourceReader asked Python's
BufferedReader to read128MiB+1 for each file. cProfile locates1.226s of1.638s in
BufferedReader reads, versus0.173s geometry and0.105s image decode. A direct
counterbalanced three-pair test reads/hash-verifies the same59files: large reads
1.313/1.308/1.278s versus file-sized reads0.01375/0.01293/0.01387s. Process CPU
tracks the large-read wall cost (about1.25..1.31s), demonstrating avoidable large-
read buffer overhead rather than physical storage throughput as the main cause.
The source files and bytes are identical in every pair. No Defender setting changed.

Runtime change is narrowly SourceReader._load_image: obtain size with fstat on the
opened file, keep the existing128MiB read cap (resolve_image still limits source
paths/files to16MiB), request size+1, and reject changed/truncated/oversized input
before image admission. Existing image hashes, decoded byte/memory budgets, source
bounds and neutral coordinates remain. No dimension adjustment, appearance change,
queue-depth increase or lowered validation. Four actual-file regressions RED on
old reader, GREEN on new: exact read size/pixels/hashes/single-flight; growth;
truncation; oversized opened-file rejection before allocation.

## Measured preparation/publication

Evidence under artifacts/ue-foundation; each named folder contains timing.json,
immutable generated definitions/images and checksums. Baseline reader hash is bound
back to retained pre-change native qualification; optimized captures to new reader.

| Fixture | Baseline | Sized read | Equivalence |
| --- | --- | --- | --- |
| preparation-*-carrier-20261206, revision10 | 1663.432ms | 340.241ms | All definition/image bytes identical |
| preparation-*-mixed-20261206, revisions1..12, four workers | 2278.041ms | 647.972ms | All definition/image bytes identical |
| preparation-sized-full-20261206, revisions1..70 | Not rerun | 1058.961ms | 18assets/167decoded images;92published images match saved live originals |

Single carrier stage breakdown (ms):

| Stage | Before | After |
| --- | ---: | ---: |
| Available-to-worker queue | 0.542 | 0.598 |
| Geometry decode/validation | 113.988 | 115.409 |
| Texture path resolution | 68.856 | 54.477 |
| Original image file reads | 1285.797 | 4.556 |
| Image decoding | 84.666 | 81.940 |
| Shared-image cache wait | 1.190 | 0.740 |
| Preparation total, including hashing/associations | 1604.087 | 280.859 |
| Publication queue | 0.204 | 0.169 |
| Publication, including image writes/JSON/atomic rename | 56.164 | 55.565 |
| Published at fixture time | 1661.043 | 338.373 |

In the initial12-transfer fixture, carrier queue0.46..0.63s falls to0.12..0.15s;
shared-carrier cache waits1.38s fall to0.14s. Geometry calls measure0.29..0.32s with
four workers versus0.115s isolated: Python execution contention and overlapping
wall time, not a newly slower geometry format. Serialized first full carrier
publication is~56ms; same-content owner references are~1ms. No claim of parallel
Python CPU decoding. The file-read fix reduces both direct work and downstream
queue/cache waiting.

### Worker-count question

On the same saved70-transfer fixture (one observed run per count, not a statistical
machine-independent optimum):

| Workers | First FCV published | All70published |
| --- | ---: | ---: |
| 1 | 689.198ms | 1275.480ms |
| 2 | 772.172ms | 1174.686ms |
| 4 | 888.468ms | 1058.961ms |

Three FCV definitions are ready by897.936ms in the four-worker full workload.
One worker favors that early carrier but finishes the entire set later. Keep four
runtime workers. SourceReader admits one job per each of four native input slots;
merely increasing executor workers cannot create more live transfers. No transport
ownership/ACK/queue change was introduced. Approaching the isolated340ms during a
busy fleet would require reducing contention/repeated work or changing priorities,
not an unsupported claim that more threads solve it. Preconverted resources can
bypass much of this production work later.

## Integration verification

44UE Python tests including4new file regressions;10native-gate and16startup/recovery
checks pass. Existing component offline qualification refreshed through its normal
tool. No engine or native binary source change/rebuild was required.

Fresh actual packaged Shipping GPU/native fixtures under native-insertion/:

| Folder | Commits | Suppressed mesh lists | Post-first misses | Invalid / partial |
| --- | ---: | ---: | ---: | --- |
| sized-read-20261206-player | 60 | 0 | 0 | 0 / 0 |
| sized-read-20261206-player-replacement | 60 | 60 | 0 | 0 / 0 |
| sized-read-20261206-cohort | 60 | 0 | 0 | 0 / 0 |
| sized-read-20261206-cohort-replacement | 60 | 443 | 0 | 0 / 0 |

Cohort tests use6owners/two mixed captured asset sets. Actual receiver Acquire/
Commit/GPU transfer/foreground fixtures pass; these are not SFC gameplay timings.
All current mode receipts regenerated by those real checks, not hash-only updates.
Multi-ship replacement/additive/player replacement read-only preflights all PASS.
No owned game/UE/receiver helper remains. Existing evidence allowance preserved.

## Next checkout and limits

Sponsor repeats the larger mixed-fleet replacement with the same launcher. Compare
own-carrier swap time (~4s previously), later arrivals, cameras/menu/UI and native
foreground effects. Under-one-second preparation is now demonstrated for isolated
carrier and first12transfers; full70 completes~1.06s and its carriers~0.90s. Actual
visible swap still includes capture arrival, UE loading/resources and frame admission;
no end-to-end under-one-second gameplay guarantee is claimed before this check.

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_replacement_session.cmd"
```

No new discovery trace, manual timestamps or mod creation required. All work remains
unstaged/uncommitted; broader4.1..4.3 acceptance remains open. Approved preparation
follow-up3.6complete after recorded verification;11/14 includes this added task.

## Live recheck fails on a different model — run20261207-045126-291816-in-game

Sponsor reports rapid apparent loading followed by failure. This run is PARTIAL:
parent error "Unresolved fresh image association"; UE exit0 and no rejected.txt
because the parent stops its service after the preparation exception. Do not
classify it as UE renderer crash, sized-read error, budget rejection or successful
complete mixed-fleet acceptance.

Saved asset16, owner epoch12, assets/models/fbch/fbch.mod contains69resource
references. Groups0/2/1/3 have valid primary IDs109/111/110/112 but all reference
secondary ID7582116, absent from that resource table. Secondary name-offset field
403273640 accompanies them. Their meaning/capture relationship is not yet qualified;
do not guess a texture or silently change original associations. Other saved assets
show no missing association in this scan; FBCH was absent from the preceding
accepted larger workload's model list.

Exact SourceReader._prepare_decoded condition is already in committed HEAD.
Offline replay of the current saved packet through real decoder reproduces the
same exception with _image substituted by metadata-only lookups (59lookups, no
actual texture-file I/O). The structural association failure therefore does not
depend on the newly sized image reads. An initial probe deliberately raising on
any image lookup stopped earlier; it did not establish failure before all image
work and was replaced with this metadata-only reproduction. No production changes.

PreparationPool.ready calls future.result without asset-specific recovery. That
ValueError propagates through SourceReader.admit/SourceService.poll and the parent
coordinator performs service shutdown. This stops ready supported ships too. Existing
unsupported-member native behavior is not sufficient if a preparation exception ends
the entire service. Next fix should qualify one-asset failure isolation while
preserving capture/ACK/session/revision/lease rules and continuing other ready owners;
resolve FBCH secondary interpretation separately. Do not swallow arbitrary protocol,
session, storage or device errors, or promote an unqualified asset into membership.
Saved packet is sufficient for focused regression; no discovery gameplay required.

Recorded14completed definition/admissions,11assetsets,273original images and
116,968,656decoded bytes;14completed parent jobs sum1.438s/max356.789ms. Definition
sum483.410ms/max149.202ms. UE jobs max458.369ms, admission max17.402ms. These timings
are consistent with the preparation improvement but the failed FBCH job is excluded
from completed-job totals and complete carrier/mixed visible timing is unqualified.
No FCV definition was admitted before shutdown. Do not advertise a successful full
fleet under-one-second swap from this partial run.

Native frame commits765, suppressed mesh lists2,008, invalid0/partial0/dropped0,
terminal recovery0. Raw phases: native-only1..32, inserted33..746, native-only747..
5059, timeout5060, inserted5061..5111, disconnected5112, native-only5113..5138.
First any-owner insertion0.524364s from first recorded Present. Do not infer the
long middle native-only interval's gameplay meaning without sponsor context.
Parent stop leaves a final diagnostic header snapshot stop0/read one behind;
all5138raw records are present, so no dropped-record claim. Game CHILD_EXIT0,
UE exit0, proxy restored, accepted/copied critical hashes exactly match and launcher
settings unchanged. Controller8 means process exit before controlled hook removal,
not an in-process unload claim. No owned SFC/UE/receiver helpers remain.

No renderer edits, guard removals, retry gameplay, stage/commit/push/merge this review.
Current read optimization retained. Task3.6's saved-data qualification stands; live
fleet acceptance and the newly demonstrated asset-isolation defect remain open.
