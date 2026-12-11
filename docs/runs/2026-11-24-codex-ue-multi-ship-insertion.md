# UE multi-ship insertion — November24

Sponsor approved the scoped change; current branch codex/ue-native-insertion,
backup c9e85ca, all implementation unstaged/uncommitted. Public Remix alpha
and player launcher defaults unchanged. No new live discovery needed.

## Verified components

- Initial failing tests were observed before adding membership/manifest APIs.
- Final private packet320bytes/checksum312/state1280bytes, two slots in4096.
  Both x86/x64 membership and actual child-process channel tests pass: masks,
  bounds, mixed version rejection, seal-bound receipts, retirement and reuse.
- Independent native manifest tests pass x86/x64: sparse subset with omitted
  anchor, missing catalogue, foreign content, retired/recycled epochs, stale
  frame/sequence and shared-content separate instances.
- Receiver and native fixture compile /W4 /WX after cohort routing changes.
- Normalizer regression passes17,974,164 actual GPU pixel checks including
  opaque black, viewport margins, odd11x7,1280x360 and target recreation.
- New actual GPU owner lookup passes: row0 plus paired depth, row255,
  full32-bit owners, excluded/fractional/invalid indices. No CPU pixels in
  production transport.
- New CohortSourceService is explicit; player selection remains unchanged.
  Functional source rows/frames/native payloads are not versioned by this work.

## Current implementation and pending gate

UE cohort preparation freezes draw-ready source-row membership with the common
camera. An internal cooked post-process material reads CustomStencil into a
third R32_FLOAT raw plane. Receiver duplicates/imports it with the same export
lease/fence, then maps row index to the independently sampled owner epoch and
uses existing native cohort proofs. Two player source planes remain unchanged.

Built-in CustomDepthStencilValue0..255 covers the existing256-row budget;
no255-owner cap. Index0 background ambiguity is resolved by paired physical
depth. Exact actual UE stencil values and pixel provenance still require
packaged qualification; do not infer them from metadata tests.

First editor attempt failed because FEngineShowFlags has no CustomDepth field
in pinned5.8. Removed the nonexistent show-flag calls (r.CustomDepth=3 and
primitive setters are the available engine controls). Rebuild in progress.
A prior sandbox attempt could not open Epic's temp lock; only its own identified
build processes were stopped, then restarted in desktop context. No engine
source or system graphics changes.

Next: paired Shipping/Development build; actual multi-owner UE capture into
native GPU gate, then preserve player qualification. No gameplay launcher until
these gates pass. Lifecycle/subset/100+ synthetic coverage and sponsor additive
then replacement checks remain open.

## Upstream references

- [Epic post-process materials](https://dev.epicgames.com/documentation/en-us/unreal-engine/post-process-materials-in-unreal-engine):
  SceneTexture/CustomStencil and post-process placement.
- [Epic primitive component](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/Components/UPrimitiveComponent):
  custom stencil values and primitive render flags.
- Installed UE5.8.4 EngineTypes.h, Material.h, BlendableInterface.h and
  SceneCaptureComponent.cpp: capture source, pre-exposure field, material
  placement and pending primitive update flush. No renderer modification.

## Packaged ownership diagnosis

Shipping built successfully after the API correction. First cohort fixture
rejected a just-created owner target before its render resource existed;
matched existing depth's nonblocking first-allocation contract and rebuilt.

Next fixture reached genuine native commits with zero colour/depth/text
mismatches, but did not prove two independently owned ships. A separately
compiled SFC_OWNER_DIAGNOSTIC receiver collected only four raw ownership
histograms (production receiver has no compiled readback). The raw R32 plane
contained many fractional background/halo values and central values around2,
not discrete0/1 despite mask3. Thus metadata success was not image success.

Ruling: move the internal stencil material from AfterDOF to
SceneColorAfterTonemapping, the documented final material chain. Installed
PostProcessing.cpp shows AfterDOF precedes later image processing, while the
final chain is independently enabled when its material exists. Ownership is
data, so it must not receive bloom/exposure/colour transformations afterward.
No source image or ordinary colour capture changes. Rebuild and requalify exact
pixels; if still inexact, keep this an explicit blocker rather than broadening
normalizer acceptance or rounding arbitrary image values into owner IDs.

## Verified packaged checkpoint and restart

Final-stage ownership capture passes in Shipping and Development:
cohort-final-pass-01 and cohort-development-01,60committed frames each,
two independently positioned shared-model owners, zero post-start misses,
invalid or partial. Actual owner pixel counts8880/6806 then8874/6814,
zero colour/depth/native-effect/text comparison mismatches.

cohort-replacement-standalone-01 passes60frames/120suppressions and six
pixel comparisons. cohort-omitted-first-01 passes with a third unready owner
first in native draw order: only the two qualified owners replace; shared
output lease remains valid for later members. cohort-disconnect-01 confirms
receiver death cannot authorize a new insertion/suppression. No SFC launched.

Both player-v2-additive-01 and player-v2-replacement-01 pass60frames/zero
post-start misses; player replacement60suppressions. Normal player preflight
passes. modes-v2-01 rejects four invalid combinations before assets.
lifetime-v2-01 passes five passive cancel/parent-death/relaunch cases with
distinct sessions. UE Python suite24tests passes. Both packages rebuilt.

cohort-six-01 stalled at four definitions because the new fixture producer
mistakenly waited for generation0 instead of generation==ack. Fixed the
fixture to increment acknowledged generations. cohort-six-02 passes60fully
populated frames, six owners/definitions, one geometry/material set, zero
post-start misses/invalid/partial. Four source transfer slots reused.
Fixture-only old16/32 row/pixel tracking follows the existing256-row budget.
The opt-in100+ case is implemented but NOT run. These are shared-FCA synthetic
tests, not six distinct captured model families. Early partial frames are
not counted as fully populated timing frames.

Standalone timing_ms includes startup/no-request and explicit GPU readbacks;
it is not live source-to-display latency or UE rendering time. Two-owner
Shipping median0.534ms,p956.688ms,max200.993ms includes startup/readback;
do not compare it to live15.333ms source age.

Stop at requested weekly3% (5h14% observed).3/11tasks complete. Remaining:
mixed captured geometry, newcomer/retirement/target changes,100+, independent
current-source pixel provenance and complete memory/performance qualification,
then additive sponsor checkout and replacement after acceptance. Existing
player launcher remains qualified; public Remix alpha unchanged.
All work unstaged/uncommitted above c9e85ca. No new game copy. Final process
inventory found no UE fixture/receiver helpers running.

Raw ownership histogram compiles only with SFC_OWNER_DIAGNOSTIC into separate
ue_owner_probe_receiver.exe; explicit SFC_UE_OWNER_DIAG path is forwarded only
by development cohort qualifier. At most four raw ownership images are read
into histograms. Production receiver compiles that block out.
