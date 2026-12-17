# Deferred damage layout — December 11

Sponsor requested review of latest density/size, debris returning to old mapping,
and no damage-preparation wait before first model. Latest calibration recording
was OFF, so exact gameplay pixels/timing did not survive normal cleanup.
Saved v3 layout comparison is documented in the area/spacing record.

## Established causes
DefinitionPublisher fits Surface layout before writing/publishing base geometry.
This serializes about .52 s FCA fitting with first admission. Multiple identical
parent revisions are treated as ambiguous, and transient missing-parent failure
is cached. Retirement alone is not the reproduced failure. Fixed-heavy debris
also changes appearance deliberately; the latest actual trigger is unproven.

## Approved implementation
Publish original base geometry/images first, prepare optional Surface mapping
on separate workers, deliver a binding-qualified atomic sidecar using the same
catalogue slot's generation and immutable descriptor. UE consumes a metadata-only
update and binds a float4 corner-map texture without rebuilding mesh or assets.
Retain source UVs, source identity, native fallback and saved appearance values.
Deduplicate identical parent geometry and retry transient missing dependencies.

## Assignments and resource ownership
Primary checkout C:/Project/SFC-Modernize Engine, codex/damage-texture-followup,
base30e40c0, dirty feature patch and unrelated README/private files preserved.
Lead owns transport reader/queue/parser, OpenSpec, integration and serial build/GPU.
Existing Astra6.3Medium break_surface_regression owns Python deferred publication,
parent qualification and focused tests; 81 focused CPU tests passed.
Existing Astra6.3Medium surface_map_material completed late-map material graph;
now assigned runtime Session/World map resource and binding only (Public/Private
SFCSessionSubsystem, SFCWorldSubsystem, SFCWorldDamage plus focused automation).
No nested agents, game, build, cook, profile writes or Git actions by helpers.
Backups under artifacts/ue-foundation/Shipping/surface-20261211/streaming-backup.

## Verification status
Python CPU tests pass; C++/cook/GPU and final launcher readiness pending.
No claim of live acceptance or measured startup speed yet.

## First cooked diagnostic finding
The first delayed GPU attempt rejected base admission in diagnostic array
verification. Installed UE5.8 StaticMeshVertexBuffer::Init(TArray,...,InNumTexCoords)
uses MakeConstMeshBuildVertexView and the backing UV array size rather than that
argument. The new test incorrectly required exactly6channels. It now requires
at least6 and still verifies every source address/barycentric and source array.
This check and detailed failure text run only with Diagnostics. No appearance
or source geometry was changed. First unsuccessful output retained in
surface-deferred-20261211/deferred-gpu; corrected build/qualification pending.

CPU matched trials in surface-20261211/deferred-cpu-timing.json prove base
publication before fit completion in all three cold deferred cases, but show no
consistent speedup (inline median4.88s vs deferred5.05s under uncontrolled load).
Repeated unchanged-frame Python checksums and concurrent workload compete for
GIL/CPU. These are not gameplay timings and not comparable to isolated .52s fit.
No performance improvement or sub-second first-view claim follows from them.

## Final verification and installed candidate

Shipping editor/content/cook/build passed. Candidate is installed in the normal
Shipping/package path; all27 distributed files were copied and SHA256 verified,
excluding runtime Saved data. The previous stage's 27 files match the prior active
package and remain available as rollback; no new game copy/ZIP was created.
All five saved profile hashes are unchanged (surface-rim-proof a7eef0b7…).

- Lead179 focused Python tests passed:148 UE,10 deferred and21 surface-family tests.
  Agent additionally ran81 related CPU regressions; these overlap and are not
  added to the179 total. Native ABI and actual read-only Windows channel tests pass.
- Five Unreal preparation automation tests passed, including blocked optional
  worker versus base completion, cancellation and metadata-only reading without
  referenced base/image files. Automation runs NullRHI and is not GPU evidence.
- Delayed and immediate actual SourceService→Shipping renderer→GPU readbacks pass
  for saved FCA and four qualified pieces. Initial guard4 is accepted. The delayed
  parent is published at .907s and visibly admitted at2.741s while its fitter is
  blocked; release occurs3.187s and mapped material is observed4.657s. These are
  cold diagnostic-fixture times, not prewarmed live gameplay latency. Map arrival
  changes 2,398 parent/2,370 piece pixels with no change to mesh/material/image build
  counts or actual mesh count. All pieces retain fixed-heavy family0 and exact
  parent-root mapping after retirement. Immediate mode also passes.
- Live tint/restoration and launch-locked layout controls pass. Isolated roughness
  comparison changes 237 heavy pixels and zero clean pixels. No source/profile edits.
- Native player additive/replacement and cohort baselines pass. Installed required
  six-owner additive/replacement cases make60commits each; Surface six-owner makes
 120 commits, 6 notifications and 6 mapped owners, zero invalid/partial outputs and zero misses after first.
- Calibration, cohort replacement and destruction read-only preflights pass after
  refreshing their actual native-worker/IPC and six-owner package qualification.

The initial native cohort attempt used the close damage-preview camera, which
provided independent pixels for only one synthetic owner. Returning to the
established baseline camera passed; no camera/appearance runtime change followed.
Stage tests initially referenced the prior active package receipt; installed
baseline receipts were regenerated with the proper six-owner unprofiled cases.
The existing native-light receipt also pins the changed multi_scene.py, so its
bounded scene/shared/play-worker qualification was rerun; component DLL unchanged.
These were qualification setup corrections, not reasons to weaken preflight.

## Checks and diagnostics

Identity/session/packet/raw-geometry/owner lifetime and allocation checks are
functional admission safeguards. Optional rejection keeps the base ship. Array
readback, detailed mismatch strings, applied-damage rows, registry receipts,
controlled gates and GPU pixel comparisons are diagnostic-only. Normal untimed
calibration still has recordingOFF and no exit timer. No diagnostic harness is
imported by normal play. Source callbacks receive no new waits or file access.

1,133 byte-identical generated working BGRA files (444,753,920logical duplicate
bytes) were consolidated as verified NTFS hard links. All evidence paths/bytes
remain readable; no proprietary source data or old capture was removed. Physical
space recovered may differ because NTFS allocation/compression differs.
Manifest: surface-deferred-20261211/working-image-deduplication.json.

## Remaining limitations and next test

Latest sponsor-run density/scar sizes cannot be compared from pixels: recording
wasOFF and no screenshot survives. The v3 distribution is unchanged by this fix;
refer to prior area/spacing comparison for its measured changes. Artistic density,
repetition, fighter undercoverage and broad fleet cost remain open. CPU/GIL
contention exists; no absolute subsecond or controlled live speedup is claimed.

A parent's first intact transfer arriving only after retirement is still dropped
by the existing source-reader lifetime guard. No proven parent then exists for
those fragments; native-style damage fallback remains. This guard was not changed.
The latest gameplay fallback's exact trigger remains unproven without recording.

Next use the existing appearance launcher and surface-rim-proof-20261211.json.
Check initial arrival, top/underside/rim/nacelles, damage/repair and destruction
while another friendly ship survives. Same settings, untimed calibration, normal
exit. Saved-data qualification is complete; sponsor visual acceptance stays open.
No commit, push, merge or game launch by the agents.
