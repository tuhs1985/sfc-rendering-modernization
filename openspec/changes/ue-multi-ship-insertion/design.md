# Design

## December7 approved capacity follow-up

Replace the inherited8192-triangle/32768-corner and4096-image-axis acceptance
assumptions with byte-budgeted preparation. The native16-bit position index and
source material index representation remain actual format constraints. Preserve
source arrays/images and hardware texture limits; no simplification or resizing.

Use asset-preparation.toml in the existing settings directory, read once before
native/UE startup. Defaults:16MiB per combined mesh/reference transfer,128MiB
encoded/decoded per image, demand-grown retained image/source caches with no default aggregate cap,
512MiB concurrent image preparation and128MiB definition JSON. Values are explicit
per-file/scratch admission budgets, not process/GPU peak-memory guarantees.
Sponsor clarification: both session limits default to zero (no aggregate ceiling);
positive values retain optional restricted admission, not a shipping default. Four native
capture buffers plus reassembly storage are bounded and reported separately.

Negotiate an asset-stream v1 capability in previously reserved base-header bytes
160..191 while keeping mapping version4 and legacy descriptors unchanged when
absent. Its version/size/combined-byte-budget/slot-size must be validated before
enabling. Use the same four2MiB slots and64-byte descriptor cells. Extended
descriptors bind generation,owner,revision,total mesh/ref lengths,chunk offset and
final marker. Each slot carries one immutable asset stream at a time. The receiver
ACKs copied intermediate chunks to release the slot; final ACK remains after
validated complete-asset consumption. Partial chunks cannot publish bindings.
Stop/parent death discards incomplete assemblies. Wrong identity/offset/generation
is a protocol error, never a completed asset. No deadline, queue-depth or GPU change.

Native capture arrays are allocated/pre-touched during startup from the accepted
budget, with checked sizing. No allocation/file access/wait enters a capture or
graphics callback. Encoding/chunk publication stays on its existing worker.
Python reassembles only bounded pending streams and keeps reader/ACK ownership on
the supervisor. Texture scratch is reserved before decode only on preparation
workers, with cancellation-aware wakeup; original image dimensions/pixels stay
unchanged. UE receives the same immutable numeric byte limits via startup flags.
Retain legacy player/Remix launch behavior unless this capability is selected.

Execution: first add failing byte-count/chunk/identity/reuse tests, implement native
capture plus transport and Python decode, then coherent image/UE limits, then real
native-to-Python larger-than-slot fixtures, packaged NCL GPU/native output and
player/fleet regressions. Confirm over-budget owner remains native and good owners
continue. Update ICD/contracts and prepare sponsor NCL checkout. Do not mark
gameplay acceptance complete from standalone fixtures or commit without request.

## Context

See proposal.md for scope and verified inputs. Current retained UE scene code
already maintains multiple owners and shared content. FSFCGameOutput then uses
PrepareDiagnosticOwner to select just one component for paired capture.
The UE export Packet version1 carries anchor identity but no rendered subset.
The x64 Writer disallows all-owner replacement, while the existing native
cohort receiver and GameOutputWriter can already validate a version2 membership
manifest and hold one output lease across member submissions.

Current native source frames have at most scene_capacity::Owners rows from the
preallocated source budget. This declared transport bound is not permission to
add an arbitrary smaller gameplay/model cap. UE output remains the qualified
Windows/RHI GPU path; preferred Texture Share discovery is not repeated.

## Goals / Non-Goals

**Goals:** extend the proven seam to ready supported intact ships, including
shared-model owners and independently captured fighter instances, with explicit
membership and native fallback for omitted owners.

**Non-goals:** reconstruct fighter formations, add new source hooks, capture
effects/UI/sky, qualify cloak or damage/break parity, alter materials/lights,
optimize cold startup, remove dgVoodoo/ReShade or produce a public package.
The complete exclusions remain in proposal.md.

## Decisions

### One captured cohort, existing native membership proof

Use one paired colour/depth capture and the existing two-slot transfer/pool.
Apply a common source camera and one coherent source-frame set; qualified
instances keep their own poses. Reuse native_cohort::Manifest and native
Acquire/Commit/Cancel, including capture-first suppression and same-frame
immutable frame retention. Preserve native depth/text ordering without replay.

Per-ship image pools/transfers would multiply memory, copying and timing
coordination. Rendering all effects/background/UI would require unrelated
source families. Neither alternative fits this increment.

### Source truth and actual draw readiness stay distinct

Use a dedicated default-off cohort service/mode, reusing SourceService's
generic scheduling-anchor mechanism. The anchor schedules a coherent frame;
it is not a guessed player or permission to suppress every source owner.
The current unique-player service/mode remains unchanged.

On the UE game thread, select source-bound instances that pass the existing
geometry/image/pose/visibility eligibility plus actual component render-state
and PSO readiness. Configure the existing show-only capture list from that
exact set. Do not infer readiness from catalogue membership alone or reuse a
previous capture list when source state changed. Return membership alongside
capture preparation and freeze it with that output. Do not postpone the entire
set until every ship finishes.

### Compact membership in the existing private export

The smallest missing relationship is which sealed source rows were actually
included. Add a fixed bit set keyed by row index in that immutable source frame,
bounded by scene_capacity::Owners, rather than duplicate every member's resource
record or create a side channel. Bind the set to the packet/output seal and
completion receipt. Reject bits outside frame.count, zero/duplicate/ineligible
membership and retired epochs. For player-only mode require the corresponding
single-owner semantics; do not allow a mask to broaden its authorization.

Version the UE-private export packet/channel as a paired endpoint extension;
old/mixed endpoints reject before GPU import. No neutral source or D3D9/Remix
layout changes. Keep the two existing slots; account explicitly for metadata
size and validate layout at compile time.

The receiver independently recovers the sealed source frame and immutable
catalogue entries for every selected row, verifies the anchor/session/camera/
target and member asset bindings, and constructs the existing native manifest.
Publish its matching upstream/slot proof through the existing game-output
writer path. Native READY must still follow actual normalization/GPU completion.
The pool's anchor asset field remains an anchor identity, not an invented
fingerprint for all assets; full member identities live in the cohort proof.

### Per-pixel ownership uses UE stencil indices, not the anchor ID

Implementation inspection confirms the native compositor selects pixels by
full source owner ID for each member submission. The existing single-owner
normalizer labels all covered pixels with one constant ID; that cannot be
used for a cohort. Membership metadata alone is not sufficient.

Qualify Epic's Custom Depth-Stencil/SceneTexture path with a third GPU plane
containing the source-row stencil index. The installed UE exposes stencil
values0..255, exactly the existing256-row source budget. Index0 is valid for a
ship; paired physical depth distinguishes no-hit background, so no extra
255-owner gameplay cap is introduced. A source-frame-specific lookup maps
indices to full32-bit owner epochs in the receiver; omitted indices map to0.
The native owner plane, manifest and consumer formats remain unchanged.

The UE-private packet therefore also carries an optional third raw image
handle, required only in explicit cohort mode. Count its source/export surfaces
and custom depth working surface before allocation; preserve the128MiB budget
and two slots. Single-owner output retains its two raw planes and zero extra
handle. Metadata and ownership-image receipt must share the same output seal.

First prove exact owner pixels and near/far overlap in a packaged fixture.
Do not assume post-process gamma/tone, filtering, timing or stencil background
behavior from documentation; test it with different owners/poses and depth.
No original image/material is changed: any ownership post-process material is
an internal generated capture utility. If the built-in path fails its exactness
gate, report the demonstrated gap before introducing another renderer method.

Ruling (November24): this is a required UE-private ownership extension within
the approved exact-membership goal, identified before cohort rendering. It
adds a bounded owner-index pass/lookup but avoids changing native suppression
or pretending one constant owner ID describes several ships. References:
Epic's post-process materials guide, UPrimitiveComponent CustomDepthStencilValue
documentation, and installed UE5.8 EngineTypes.h/BlendableInterface.h.

### Reuse resources and separate lifetimes

Membership changes normally advance output/source identity without recreating
GPU images or resetting the whole scene. Reuse content-keyed geometry/images
and owner-specific instances. A cohort anchor change does not retire a living
object or inherit player-only reactivation assumptions. Actual owner retirement,
target changes, device failure and shutdown keep their qualified distinct
lifetime rules. A busy export/native slot skips work; no extra deadline, waiting
for all assets, prediction or refresh cap.

### Qualification and rollout

First extend CPU packet/membership tests and native subset/lease fixtures.
Then verify actual packaged multi-owner pixels through the current GPU path,
including distinct poses/images that expose stale content, near/far native
effects and text, and a delayed/missing owner while others keep rendering.
Use both Shipping and Development functional paths without diagnostic readbacks.

Prepare a default-off additive offset checkout so originals remain available
for comparison. Only after additive evidence passes enable a separate zero-
offset cohort replacement checkout. No automatic all-owner activation in the
current player-only launcher, and no changes to the public Remix ZIP.

Use one existing copied game, serial GPU/game runs and bounded evidence.
Compare 1/6/shared-model/100+ owner synthetic cases within existing transport
and resource budgets, then sponsor two-/six-ship gameplay with a late newcomer
and mission transitions. Do not require dozens of manual timestamps or another
discovery campaign. Record cold asset preparation separately from warm reuse,
source age, output occupancy, misses and fallback streaks.

## Risks / Trade-offs

- A source member is absent from the rendered image -> freeze membership from
  actual capture selection/readiness and verify distinct per-owner pixels.
- Old pixels gain a new membership mask -> seal membership with output identity
  and completion receipt; test visibly different consecutive frames.
- Overlap causes partial cohort lease release -> retain the existing native
  frame/manifest and game GPU read lease across all member submissions.
- Shared geometry gets confused with owner identity -> share assets by content,
  retain session/epoch/revision instance keys and reject stale completion.
- A newcomer stalls ready ships -> omit it until ready, keep its native mesh
  and test continued completed output for the existing cohort.
- Cloak/transparent or unsupported submissions are overclaimed -> preserve
  current eligibility and native path; report any missing predicate.
- Optional diagnostics become functional prerequisites -> keep them outside
  normal admission, including no elapsed capture cutoffs.
- Current successful player behavior regresses -> retain its launcher and
  qualification, run the focused mode/activation/cleanup regressions.

## Migration Plan

Implementation requires approval of this proposal. Reuse the current isolated
branch only if the sponsor wants to keep the unmerged work together; otherwise
checkpoint it when requested before creating the next branch. Do not commit,
merge, archive or publish as a side effect. Update paired source/build receipts
and ICD/UE contracts in the implementation change. Revert/disable only the new
explicit mode to return to the existing player-only path.

No additional dependency or engine change is proposed. If native cohort proof
cannot uphold exact subset/suppression/lease obligations, stop with the specific
missing relationship before modifying its contract.

### December6 approved background preparation follow-up

Move raw-transfer decoding/original-image loading and immutable definition-file
publication off the parent's frame polling path. Bound native transfer jobs by
its existing four slots; main thread owns acknowledgements, catalogue/epoch
admission and shared-memory writes. Share decoded images using single-flight
cache loading. Keep publication ordered through one bounded background writer,
without waiting for all jobs or blocking polling on a slow job. Cached live
instances continue on the original shared-frame path. Python threads overlap
I/O and interleave Python decoding; this is not a claim of GIL-free CPU scaling.

Use pinned UE Async(ThreadPool) for immutable LoadSFCScene JSON/image parsing.
Persist incoming descriptors; scan all ready futures without head-of-line wait.
Dispatch duplicate content only after the current same-content job is collected,
then use existing metadata-only loading/cache reuse. Object creation, resource
updates, scene/registry mutation and actual draw/GPU readiness stay game-thread
owned. Async completion revalidates live session/owner/revision; teardown cancels
pending publication and cannot callback into destroyed mode/scene state. Worker
completion is not draw admission. Existing byte budgets and exact matching apply.

Measure background preparation separately from unavoidable game-thread admission;
use delayed/failed jobs and actual file/GPU tests. Resource creation can still
stall and must be reported rather than treating a worker count as a timing fix.

## December6 - Independent capture layout and native target lifetime

Current UE-private transport version3 keeps packet320/state1280 sizes but changes
the resource-epoch meaning; update producer and receiver together. Version1/2 peers
reject. Packet.resource_epoch identifies a monotonic raw capture allocation/layout;
Packet.identity.target remains the independently observed native target generation.
The converted native output packet uses identity.target as its resource epoch.
Viewport shrink/expansion/origin changes can advance the former without the latter.

Raw lease retirement uses the existing fences/receipts. Preserve native READY/READING
resources only when a fresh, valid source-target notice matches the allocated pool's
session/PID/native extent/device/generation snapshot; torn notices retry. Real native
target changes, stop and error retain full drain behavior. Immutable allocation
snapshots and latest-layout coalescing prevent asynchronous description races.
Exact source-frame/camera/viewport/member coverage matching still gates insertion.
Geometry and texture identity do not change on UI layout changes. No queue-depth,
ExtraFrame deadline, source/native wire or Remix behavior changes.

Shipping/Development menu/UI fixtures and combined native-resize qualification are
recorded in docs/runs/2026-12-06-codex-ue-dynamic-viewport.md.
These are standalone GPU/native insertion results; live SFC menu/HUD acceptance
remains open. Earlier dated version2 observations above are historical.

### December6 sponsor-approved preparation timing follow-up

Use saved mixed-fleet carrier transfers and actual original images to separate
bounded worker queue/geometry/path/read/image decode/cache wait and publication.
Instrumentation lives in explicit development tools, not normal runtime callbacks.
Baseline current code first; compare exact generated geometry/material/image bytes
and reject malformed/changing inputs. Optimize only measured overhead, keeping
existing budgets, original texture dimensions, identity checks and scheduling.
Actual preconverted UE mod resources are the sponsor's intended long-term route;
this follow-up establishes fallback production cost without building that asset
pipeline now. No live discovery trace or new engine protocol is needed by default.

### December7 approved asset-specific preparation resilience

Attempt validated primary geometry/images even when optional secondary references
are unresolved. Preserve unresolved group/resource/name-offset and reason as explicit
neutral definition metadata; do not invent a filename or claim secondary application.
Qualified source packet/owner/revision associations remain mandatory. Primary image
failure makes only that asset unavailable; its mesh stays native and ready owners
continue. Acknowledge a consumed unsupported transfer only after its identity and
session are revalidated; preserve retired/recycled ownership rules. Unexpected
protocol/session/revision/programming faults still propagate. Record bounded status
per revision/content, not per-frame logs. Definition/storage/device failures are not
silently treated as successful material admission. Preserve source/output budgets,
material settings, queue depth and timing. Verify saved FBCH with its original primary
files, delayed/good/bad/shared transfers, retirement and current GPU/native paths.
