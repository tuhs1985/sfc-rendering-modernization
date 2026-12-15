# UE model-load CPU and scheduling — December 11

Sponsor approved implementation after read-only Astra6.3review. Primary checkout
C:/Project/SFC-Modernize Engine, codex/damage-texture-followup, dirty above30e40c0.
Keep all existing damage work, README/private files and saved settings intact.
OpenSpec evaluate-damage-projection9.1–9.3 governs; no Git actions or game launch.

## Baseline evidence
Read-only saved FCA808892B decode:101.635msPython checksum vs31.727ms existing
native FNV32, identical arrays/identities. Representative scene FNV64 on103456B:
6.1209msPython vs.0785msnative, exact parity. Helper cold verification35.437ms.
Warm in-memory58image roughness94.792ms and baseJSON2,985,873B serialization44.475ms.
These exclude disk, gameplay, GPU and contention; not end-to-end load promises.
Normal calibration inherits5ms poll sleep, not coordinator's unused50ms default.
Frame checksum occurs before duplicate rejection and can contend after anchor;
it cannot explain the empty unanchored first-receipt wait by itself.

## Assignments
Lead owns SourceService scheduling, queue tests, OpenSpec, docs and serial fixtures.
Existing independent startup_perf_audit Astra6.3Medium is reassigned implementation
of SourceReader native checksum integration and frame_snapshot optional callback,
plus focused tests; exclusive src/rendering/ue/source_reader.py,
src/transport/multi_scene.py and tests/test_ue_native_checksums.py. Lead integrates
SourceService opt-in. No overlapping edits, nested agents, GPU/build/game/profiles,
receipt or Git mutation. Back up before changes to
artifacts/ue-foundation/Shipping/surface-deferred-20261211/load-backup.
Latest weekly3%, defaultdailybaseline34/stop19 preserved; related scoped sponsor
clearance through23:11ET applies. Lead owns shared ledger, no task-cost attribution.

## State
Implementation/testing pending. Existing Shipping package remains installed.

## Timing harness assignment
Existing startup_perf_audit Astra6.3Medium may now write only the development tool
tools/ue_wrapper/compare_model_load.py. Reuse qualify_native_gate, current/backup
SourceService polling and optional verified checksum initialization. Lead owns
production edits and serial GPU execution. Measure first transfer, catalogue,
parent-observed native commits and full-fleet completion on the same prewarmed
binary/scene/profile with5ms polling; no new production flags or engine changes.
No game/build/receipts/profile edits by helper. Exact task cost unavailable.

## Implementation and CPU verification

Normal UE Service now enables verified native checksums at passive construction.
Other SourceReader users retain their explicit Python default. Exact FNV32 is
used for supported packets, full sealed-frame FNV64 for snapshots; all existing
source/guard/corruption checks remain. No speculative duplicate-frame peek was
added. No new engine/DLL build or shader/material change was needed.

Definition requests are retained across unchanged frames, prioritized against
the sealed frame's validated anchor rather than the next selected anchor, and
pruned against retirement, session/PID, source binding and packet identity.
The single writer is unchanged. In-flight work is not preempted. Living offscreen
requests progress without requiring another draw. Surface fitting remains separate.

An existing compatibility flaw was confirmed: break observation routed intact
models through decode_runtime_mesh's implicit2MiB default. SourceReader now forwards
the configured intact budget through that route. Dedicated indexed-piece bounds
remain unchanged. A valid synthetic2,160,332-byte intact mesh passes with break
observation and negotiated budget; the legacy default correctly rejects it.
The legacy-limited accelerator is never called on that larger packet.

159focused UE Python tests pass, including7checksum/large-model tests and4queue
cases. The saved old scheduler fails the new anchor-priority regression (it starts
revision7 instead of the actual anchor8); the current code passes and drains all
pending requests with no additional source frame. Other tests cover live/offscreen
and changing anchors, retired in-flight results and changed pending identities.

Existing Shipping C++/material source and package remain unchanged; comparison
and fresh native qualification pending. No SFC gameplay or profile changes.

## Matched replay results

`tools/ue_wrapper/compare_model_load.py` reuses the actual native receiver/gate,
unchanged Shipping binary, same saved scenes and unchanged Surface profile.
Three configurations isolate legacy scheduling/Python checksums, legacy scheduling
with native checksums, and current scheduling/native checksums. Baseline poll code
is SHA-pinned to the retained source backup; both readers otherwise use current
validated snapshot data. Each run uses normal5ms parent polling and3s passive
warmup before preparation. Only the parent scheduling view is reordered; raw
source data, camera and returned output remain unchanged. Shared uses one asset;
mixed alternates two saved assets, not six distinct models.

Two trials reverse configuration order in the second trial. These24cases are a
controlled diagnostic comparison on this PC, not statistically broad gameplay.
GPU readbacks are included; prewarming does not remove every first-use GPU cost.
Complete data in Shipping/surface-deferred-20261211/model-load-compare/summary.json
and comparison-table.json; per-case model-load.json records bounded stage events.

Median time from first parent service poll to first native commit observed (ms):

| Fixture | Python/old scheduling | Native checksum only | Native + anchor queue |
| --- | ---: | ---: | ---: |
| Shared, anchor first | 2597 | 1574 | 1668 |
| Shared, anchor last | 2461 | 1803 | 1583 |
| Mixed, anchor first | 863 | 543 | 554 |
| Mixed, anchor last | 822 | 555 | 548 |

This is a33–36% reduction across matched groups, mainly from exact native checksum
reuse. Anchor priority helps the shared anchor-last condition, but does not win
all conditions beyond checksum-only; small differences need repeated/live context.
Actual first snapshots and catalogue revision order are retained so an unavailable
model cannot silently count as a scheduling comparison. Mixed first snapshots
contain a subset of prepared owners, preserving progressive admission.

First catalogue medians fall from1.27–1.59s to.59–.63s(shared) and.47–.50s to
.19–.20s(mixed). Full-six-owner completion measured on the separate native fixture
clock improves by.64–.92s; its absolute time includes startup and3s passive delay.
Do not subtract parent-clock measurements from that independent clock. First UE
admission timestamps are unavailable; existing registry worker/admission aggregates
are durations, not a fabricated end-to-end waterfall. Faster first output in the
mixed fixture reflects its early smaller asset, not proof every model is ready.

All24cases made60commits each (1440total), invalid0/partial0. Four isolated
one-frame post-first misses occurred across the comparison: two optimized, one
checksum-only and one legacy. No consecutive chains. These are not a zero-fallback
claim or full-fleet live-frame performance qualification.

## Final integration

Actual deferred map/piece GPU tests repeated with new scheduling and native
checksums: delayed and immediate parent plus all4pieces pass, normal exit and
5notifications each, no optional failure. Existing native worker/shared/play
qualification refreshed via its real bounded IPC tests; component DLL unchanged.
Normal player additive/replacement each60commits/0misses. Required6owner baselines
additive/replacement each60commits,0invalid/partial; respective3/4single-frame misses
(longest1) at the qualifier's faster1ms diagnostic polling. Normal calibration uses
5ms. Retain these observations rather than attributing their cause from counters.
Calibration, cohort replacement and destruction read-only preflights all PASS.
Five saved profiles remain byte/hash-identical. No UE rebuild, shader change,
settings migration, game run, Git staging/commit/push or merge.

## Next action and limits

Ready for the same familiar appearance launcher and surface-rim-proof profile.
Repeat a larger fleet and judge initial/late replacements, camera changes and
breakup. Normal calibration remains untimed/recordingOFF. Live timing benefit is
unverified, so no guaranteed sub2second gameplay claim. Layout/artistic acceptance
remains open. Roughness generation and JSON/BGRA publication still gate their base
definition; they were not changed in this increment. Large packets retain the
slower Python checksum; this avoids a new accelerator-driven size rejection.


## Working-data storage
3,951 byte-identical generated BGRA copies from these comparisons and integration
checks were consolidated as verified hard links (1,582,075,904 logical duplicate
bytes). Every evidence path and byte remains usable; actual NTFS allocation
savings may differ. No game copy or ZIP was created. Manifest is
Shipping/surface-deferred-20261211/model-load-working-image-deduplication.json.
Source and helper implementation backups remain under load-backup.
