# UE damage textures and repair

Approved ship-plan4.1–4.2. Preserve current sponsor settings and original assets.
Reuse native captured per-owner damage words, original nine damage/SI pairs,
qualified polygon-normal UV projection and exact-black key. No new discovery
unless a named source relationship is missing. Base hull remains opaque.

## Execution outline

1. Preserve neutral damage identity/raw scalar/family/qualification in readers;
   derive a separate optional damage UV channel using original captured bounds
   and polygon normals. Missing optional state/maps must not reject the ship.
2. Prepare original shared images off the live callback, publish optional library
   independently of base readiness, and reuse uploads. UE uses its native opaque
   material graph with damage color/emission layered inside the existing surface;
   no duplicate coplanar hull, transparency, depth offset or source UV rewrite.
3. Retain per-owner material instances while sharing geometry/textures; use source
   severity in both directions, including repair to no layer. Preserve live tuning.
4. Qualify source, CPU/pixel key/projection, actual GPU and native color/depth/owner
   output, shared owners with differing damage and clean optional failures.
5. Prepare a diagnostic-only combat launcher with bounded retained telemetry for
   source damage/family/tier transitions, readiness, native insertion/fallback and
   cleanup; no screenshots or unbounded samples. Normal calibration stays off.
6. Update contracts/ICD/OpenSpec/run/handoff/Obsidian; no Git actions.

## Helper reservation

One interface specialist: gpt-6.1-sol medium, no children. Checkout
C:/Project/SFC-Modernize Engine, codex/ue-native-insertion at c96f892 with existing
large dirty appearance/weapon integration. Read .agents/roles/interface-specialist.md.
Exclusive writable files: src/transport/source_damage.py,
src/transport/source_damage_view.h, tests/test_source_damage.py,
tests/source_damage_view_tests.cpp. No existing-file edits, shared source/GPU/game/
UE build/cook/receipt/recovery/Git. Own CPU evidence only in
artifacts/ue-foundation/damage-source-tests. Lead owns integration and docs.

Agreed Python state(words,owner,revision) returns None if absent/unqualified/bad
association/family/nonfinite scalar, otherwise dict owner_epoch,revision,
scalar_bits,scalar,family,severity,qualified,raw_words. Native source arithmetic:
severity=-1 below.125; 2 at/above.625; else int(4*float_scalar+.5)-1. Preserve
negative finite scalar as native no-damage; no clamping or repair monotonicity.
Python projected_uv(mesh,packet) returns tuple of optional source UV pairs or()
for missing/unqualified bounds/break input; original data untouched. Reuse
src/assets/damage_mapping.py projection/strict span7.5 logic and raw polygon
normals from packet, never corner normals. Validate optional bad mapping locally.
C++ namespace sfc_source_damage, struct State{uint32_t owner,revision,scalar,
family,qualified;}; bool interpret(const State&,uint32_t owner,uint32_t revision,
int& severity) no allocation/backend. Keep portable5word contract, no wire move.

## GPU-stall review reservation

One temporary UE specialist, gpt-6.1-sol medium, read-only review of damage fixture/material readiness. Lead owns all source edits and GPU/builds. No helper writes, execution, children or Git. Current dirty snapshot includes damage reader, opaque UV1 graph, per-owner MIDs and async original-image loader. Inspect actual owned local stack and isolation evidence; report a concrete fault or missing relationship. Shared latest42%, baseline43%/stop28%.


## Implemented

Original per-owner five-word damage state now reaches independent Python and C++
consumers and UE's source snapshot. Session/PID/frame/checksum remain mandatory;
optional invalid damage is omitted locally instead of rejecting good geometry.
State preserves original scalar bits/family/qualification. Native thresholds are
no layer below0.125, light below0.375, medium below0.625, then heavy; finite negative
values mean no layer. Repair follows the current state directly, never a maximum.

The existing captured model bounds and raw polygon normals generate a separate
native-equivalent UV channel. Original positions, normals and UV0 are unchanged.
Its data participates in geometry/content identity when present, so differently
projected assets cannot share the wrong buffer. No old8192-polygon/32768-corner
cap was retained: a10923-triangle/32769-corner case passes; native16-bit position
index and validated packet/array extents remain the actual format constraints.
Missing/bad bounds or a break-piece source omit optional mapping, not the hull.

The neutral damage-resource manifest lists the original nine primary/SI pairs
for standard, starbase and organic families, matching the captured/Remix table.
It contains names and the verified game-copy texture root, not generated images.
UE's standard ImageWrapper/ImageCore/FImageUtils loader reads those optional
originals on a value-only worker independently of base-ship admission. No file
watcher, material-ready handshake, asset wait or per-hit texture regeneration.
ImageWrapper is loaded on the game thread first; shutdown drains owned work.
Original RGB is preserved; only the adapter's primary alpha becomes0 for exact
RGB black and255 otherwise. Companion RGB stays original. Library texture/cache
identities explicitly use blake3 decoded-content keys; these are not represented
as encoded-file SHA256 identities. Existing hardware/byte budgets apply.

Native UE SourceLit remains opaque: UV1 samples the damage pair and its derived
alpha weights a base-color/emission layer. Alpha never enters hull opacity or a
new depth surface. No second coplanar hull, decal offset or shield replay. Original
SI follows the existing explicit UE emissive controls/policy; a native physical
SI/blend equation is not newly claimed. Original scalars0.3/1 in the native material
remain source evidence, not invented physical conversions. This is the accepted
Remix image/key association translated into a native UE opaque material approach.

Retained per-owner MIDs copy the shared asset's calibrated overrides and retain
one static material parent. UE rejects another MID as a parent; CopyInterpParameters
uses ordinary parameter setters. Geometry and texture objects stay shared; only
damage parameters differ per owner. Source tier/family/library generation changes
update those parameters. Repair disables the layer, live appearance refresh copies
new calibration then restores that owner's damage, and owner retirement destroys
its actor/material references. No source mesh, original file or saved setting changed.
Reference/unlit inspection retains its base appearance; this damage implementation
is the calibrated Lit path.

## Verification

- Seven neutral Python tests, five existing mapping tests and205 native C++
  checks pass, including source identity, thresholds, reversal and bad optional
  data. The native scene-view suite passes its new bad-damage/good-base case.
-110UE Python tests pass, covering separate UV publication, original resource
  inventory, diagnostic scope, log limits and repair-event retention.
-Shipping editor/content/build/cook pass. The output-boundary x86/x64 suites and
  source-matched receiver/native fixture build pass. Nine changed package files
  activated with damage-repair-rollback and damage-repair-activation.json retained.
-Actual GPU fixture damage-repair-05 applies[-1,0,1,2,1,0,-1] with one geometry
  build. Light/medium/heavy change9/203/1729hull pixels above5RGB in this camera;
  light scars are sparse, not evidence of a minimum100-pixel scar requirement.
  Repair restores all differences above5RGB; remaining mean delta0.69 is within
  the existing dither envelope. Missing optional originals preserve the base and
  geometry. Images were visually inspected: discrete scars over a solid hull.
  Numeric depth/owner passes run alongside color. The fixture derives face
  projection bounds explicitly where its saved input predates native bounds;
  it is not a new live capture or cross-session pose association claim.
-Actual native damage-native-01 makes120commits, zero invalid/partial outcomes,
  zero native pixel/state mismatches and correct native depth/text. Two same-asset
  owners share one geometry/material asset: owner3 traverses damage and repair,
  while owner4 remains undamaged.15applied events occupy2757bytes; library worker
  time is about9.3ms. This is worker time, not total gameplay startup latency.
-Five unchanged baseline native cases each pass60commits: player additive and
  replacement, six-owner additive and replacement, plus calibrated six-owner
  replacement. No gameplay or camera checkout is implied by those fixtures.

### Test-harness defects corrected during qualification

The first standalone command used a relative source path after UE changed working
directory; it was rejected, not rendered. Corrected to an absolute input path.
The next fixture stalled its own progress: SetDamageFixture created FInstance
records but left Eligible=false, making RenderReady permanently false and resetting
warmup to0. A local non-invasive stack showed rendering activity/waits, not a proved
GPU deadlock. Baseline and new UV-enabled runs without the damage probe completed
in about3seconds; even the missing-image probe stalled before the eligibility fix.
The focused UE review identified that exact lifecycle error. Existing standalone
owners now get identity/eligibility before capture. No driver/renderer workaround
or appearance change was introduced. The parser also now accounts for CreateBitmap's
five-digit filename suffix; a scar-area assertion was replaced with measured
nonzero/increasing original-pattern coverage rather than a guessed minimum area.

## Bounded checkout telemetry and launcher

The explicit DamageSession uses the existing copied-game cohort diagnostic parent,
ExtraFrame policy,90-second tactical window and recovery/cleanup. It enables the
existing native damage capture and original-resource manifest. It preserves the
saved calibration (SHA256 at entry and after checks:
bf33cf28dc276af0416bbe6561e9847e20a87687681fafa5eada859c5ea5db66).
Normal untimed calibration/play remains recording-off and this damage checkout is
opt-in until sponsor acceptance. No new appearance control or preset is forced.

Source damage transitions, source weapon-light changes and UE applied damage
transitions are each bounded to2MiB, with omission counters rather than stopping
play at the detail limit. Existing native gate detail is bounded separately to8MiB.
Library preparation, original/native fallback, frame/tail/queue and normal teardown
use existing diagnostic counters/results. No continuous screenshots or native
weapon replay. Runtime geometry/texture working files remain distinct from logs.
The native diagnostic scope is enabled only in this launcher; no normal callback
loads this development test service or writes its files.

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_damage_session.cmd"
```

Take hull damage through several levels, allow repair if possible, change cameras,
show shields/pause text, then exit normally at the cue or earlier. First-application
transparency, visible mapping, gameplay and actual run timing still require this
sponsor checkout. Live repair may need a suitable scenario; deterministic reversal
already passes. Do not mark task4.2 or all ship integration complete prematurely.

## Evidence allowance maintenance

Preflight found aggregate retained evidence plus the diagnostic reservation over
20GB. Instead of discarding parked findings,838 closed generated raw output files
were losslessly archived, freeing2800884118bytes (2.61GiB). Each gzip was decompressed
and byte-verified before its raw file was removed; BMPs also have pixel-verified PNG
previews. The audit includes original/archive paths, sizes and raw SHA256. Current
damage/weapon evidence, inputs, read-only fixtures, packages/rollback and settings
were excluded. A read-only receiver output denied removal; it was left intact.
The few files completed between progress checkpoints were recovered into the audit.
Historical raw paths need restoration from their adjacent.gz before raw replay;
normal startup and current qualification inputs do not. No game copies were made.

Evidence roots: artifacts/ue-foundation/damage-source-tests,
appearance/damage-repair-05, appearance/damage-native-01 and
appearance/damage-baseline-native-01. Compaction audit is
artifacts/ue-foundation/damage-source-tests/evidence-compaction.json.

## Documentation sources

Epic's native material/UV and image interfaces, checked against pinned UE5.8.4
CL58902052 installed source:
- https://dev.epicgames.com/documentation/unreal-engine/using-uv-channels-with-static-meshes-in-unreal-engine?application_version=5.8
- https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic?application_version=5.8
- https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/Materials/UMaterialInstanceDynamic/CopyInterpParameters?application_version=5.5
The last page is general API documentation; the pinned MaterialInstanceDynamic.cpp
implementation was the version-specific authority. No slow hierarchical runtime
material copy, engine patch or custom decal-rendering pipeline was added.
