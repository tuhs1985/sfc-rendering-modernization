# UE retained source consumer

Current qualification (December7): intact-ship multi-ship insertion is complete
on reconciled CPU/GPU and copied-game evidence, including shared/late owners,
mission transitions, dynamic viewport and exact native suppression. See the
[acceptance map](../runs/2026-12-07-codex-ue-multi-ship-closeout.md). Dated pending
statements below are historical; this is not full UE feature parity or SDK release.
Normal early game exit uses process-exit reclamation; live in-process unload is
a distinct outcome and is not claimed from controller exit8.

Experimental backend adapter upstream of D3D9. The source DLL now offers the
opt-in asset capability below; original assets and legacy Remix submission remain
unchanged. This is not a stable public SDK or native
insertion authorization. See the [interface control document](../D3D9_INTERFACE_CONTROL.md)
and [GPU export contract](UE_EXPORT.md).

## Existing source boundary

### Budgeted assets (AST1; December7 implementation)

Retained image and source caches grow on demand without a fixed aggregate ceiling
by default. `image_session_bytes = 0` and `source_session_bytes = 0` disable only
those aggregate admission limits; positive values opt into a restricted setup.
Per-image, packet, scratch and hardware validation remain separate. No cache space
is preallocated, and this does not guarantee unlimited RAM or VRAM. The saved
159MiB mixed fleet exposed the former128MiB aggregate image limit.

The UE session creator reads asset-preparation.toml once and passes frozen byte
budgets to Receiver/SourceReader and UE. Capability at base160 is eight uint32:
magic0x31545341,version1,bytes32,combined asset budget,slot bytes2097152,flags1,
zero,zero. Mapping version4, frame/catalogue/target and GPU layouts stay unchanged.
Absent capability selects legacy descriptors. Both active endpoints must support
the extension; pinned preflight verifies their qualification. Passive frame-only
readers do not ACK assets.

With AST1, each64-byte descriptor is sixteen uint32: generation,ACK,chunk bytes,
total mesh bytes,owner epoch,revision,total refs bytes,chunk offset,total combined
bytes,transfer revision,final marker,version1,four zeros. Payload starts at
65536+slot*2097152. One contiguous immutable stream per slot; identities, offset,
length and generation must match. Intermediate ACK follows private chunk copy;
final ACK follows validated complete consumption. Neither ACK grants replacement
authority. Catalogue/UE readiness and exact image commit remain separate. Survey
anchor selection additionally requires the final descriptor.

Capture storage is preallocated at startup; worker encoding/I/O remains outside
callbacks. Supervisor owns reassembly/ACK, and close discards partial buffers.
Byte budgets bound source resources and estimates, not total engine/process RAM.
Original image dimensions/pixels remain; UE uses byte limits plus actual RHI extent.
[Qualification and explicit coverage limits](../runs/2026-12-07-codex-budgeted-source-assets.md).

`source_scene_view.h` and `source_scene_channel.h` open the existing protocol4
16 MiB mapping with FILE_MAP_READ, holding the source process through a
SYNCHRONIZE-only handle. The version3 frame store, immutable asset catalog and
512-byte owner-state slots keep their existing layouts. Native tests compare
the consumer types and offsets against the actual writer. No UObject or GPU
type enters those shared records, and game addresses are opaque labels.

Common protocol4 word 3 is worker status (0 passive, 1 running, 2 stopped,
3 failed), **not the game PID**. Exact process identity comes from the scene
store's PID and the held process handle. See the
[live-startup correction](../runs/2026-11-23-codex-ue-worker-status.md).

A coherent frame supplies source frame/sequence, original model/view/projection
and viewport. Preserve native units and column-vector matrices. UE's documented
basis/transposition conversion runs only in the world adapter. Neither Remix's
UV conversion nor generated materials enter this reader.

**Sponsor observation, November 23:** UE's first textured live view has exactly
the same flipped appearance as the initial Remix integration. This is evidence
for a shared SFC UV/image-origin convention at the source-to-renderer boundary.
The precise cause (UV convention, decoded image row origin, or their interaction)
is not established. The historical description "Remix-specific" records where
the original correction was applied; it does not establish that Remix alone
requires normalization. Qualify each adapter against native appearance and keep
original UVs/images unchanged in the neutral interface.

Sponsor clarification: the conversion is already available from the accepted
Remix work: U unchanged, V = 1 - V, or equivalent vertical image-row reversal.
Reuse that known conversion once inside the UE adapter and verify its output;
another conversion-discovery pass is unnecessary. Do not apply both UV and
image-row reversal or alter the neutral source data.

Implemented policy: `ue_texture_origin.h` performs the once-only row reversal
into UE's transient texture upload buffer. Source UV arrays and original image
bytes/files stay unchanged; there is no additional shader or UV correction.
The existing Remix adapter is unaffected. See the
[native and packaged GPU qualification](../runs/2026-11-23-codex-ue-texture-origin.md).

Catalog slot guards publish assets. **Header `asset_ready` is a downstream
admission receipt, not a producer notice.** Waiting for it bootstraps the consumer
from its own acknowledgement. The reader scans unseen immutable slot guards at
source-consumer rate and validates each published descriptor once. It never
writes an acknowledgement or waits for SFC. The selected backend owns the
meaning of its prepared resource fingerprint; ordinary D3D9 and UE are not
simultaneous catalog consumers in the intended live parent.

Camera visibility never ends object lifetime. State=2 retires the source epoch.
The pinned producer also reassigns a state slot only after its prior owner
retires (`m1_live_scene.h`, owner-table allocation). A changed epoch in that
same slot therefore retires the previous epoch even if the intermediate state=2
was coalesced away. Source identity remains session plus owner epoch; reused
model/source labels do not inherit an old actor or pending work.

## One-time asset admission

The neutral Python facade preserves original arrays and image associations.
`scene_definition.py` publishes the existing local UE definition schema,
atomically, after base images exist. The first definition contains original
geometry and decoded BGRA images. Further owners of that same content publish
only their owner/revision, source binding, initial frame and a sibling
`asset_reference`. No geometry or image payload is rewritten per frame.

References are one level, within the same directory and source session/content.
A cold consumer resolves the referenced definition. A consumer that already
owns the content loads only binding metadata, without geometry decoding or
image I/O. This is private backend working data, not a changed source wire or a
saved ship template. Original image identities and primary/secondary associations
remain available; only primary colour is rendered in this UE increment.

The native descriptor and local definition must agree on session, source PID,
owner epoch, revision, opaque model/source identities and content. Admission
does not depend on assertions. A rejected asset leaves previously admitted
objects intact and does not terminate the source game.

## Session and world ownership

`USFCSessionSubsystem` owns the live reader, retired epochs, bindings and
GC-tracked geometry/texture/material resources. Geometry identity is independent
of material content. Decoded texture identity includes hash, width, height and
format. Material revisions bind original group IDs to the retained mesh's
section slots; enumeration order is not a material-slot identity.

`USFCWorldSubsystem` owns actors and the source camera. Each living owner keeps
its own pose and requested/applied revision while sharing cached resources.
An unavailable revision or explicitly unqualified source pose is ineligible
until its exact binding or qualified pose arrives; it does
not destroy the owner or block unrelated eligible actors. Readiness checks only
eligible actors. Later material arrival updates bindings without rebuilding
geometry. World recreation disposes actors and reuses session resources and
retirement knowledge. Retiring one owner preserves assets shared by others.

The public `USceneCaptureComponent2D::CaptureScene()` in the pinned UE 5.8.4 calls
`World->SendAllEndOfFrameUpdates()` before submitting its capture. The adapter
uses that established path instead of an added flush, guessed warm-up count or
source refresh cap. Resource admission remains on the game thread; CPU source
receipt does not access UObjects.

## Qualification scope

Development and Shipping replay verify independent shared owners and camera/pose motion,
offscreen return, delayed material revisions, retirement, stale work, pointer
reuse, source-session rejection, state-slot reassignment and world recreation.
Actual pixels are compared against an independent source-space rasterizer;
matching receipts alone do not qualify output. Synthetic texture-view and group
order cases test cache identity without editing original images. Fourteen stages
also cover binding-only admission and an actual captured break-piece geometry
revision. That derived revision has no invented parent relationship across captures.

The [November 23 record](../runs/2026-11-23-codex-ue-retained-scene.md) separates
verified lifecycle results from representative-count timing and live-parent work.
GPU return to the native game pool remains a later boundary.

## Explicit read-only live parent

The separate inspection window displays the tactical target as opaque RGB using
public Slate `IgnoreTextureAlpha`, centered with uniform aspect-fit scaling.
Its black panel masks the unrelated default UE viewport. This is presentation
only: capture inverse-opacity alpha, source viewport offsets, camera and native
GPU output semantics remain unchanged. `SFCInspectionCheck` is an explicit
diagnostic actual-widget pixel test; it adds no readback to normal inspection.
See the [inspection record](../runs/2026-11-23-codex-ue-inspection-display.md).

`source_service.py` is selected only by the development UE observation launcher.
It reuses the ordinary session's startup, verified copied-game process, native
component/configuration, transactional proxy restoration and recovery. The
existing neutral Receiver consumes/acknowledges transfers; the service prepares
one original base definition per binding, then publishes its immutable catalogue
entry. UE itself remains FILE_MAP_READ. There is no active D3D9/Remix renderer,
game-pool output, native insertion authorization or suppression in this mode.

The existing cohort producer needs an explicit scheduling anchor before it can
publish frames. The parent selects one admitted, live owner/revision through
the existing aligned selection cell. This is a scheduling anchor, **not** player
identification or replacement authorization. It changes only when that binding
no longer has a live row. The UE-selected catalogue's replay fingerprint is the
original packet SHA-256 prefix; the image fingerprint hashes original decoded
SHA identities. Ordinary D3D9 prepared-file fingerprints are not substituted.
The definition is fully published before its catalogue guard becomes ready.

`-SFCParentPID` holds an additional public UE process handle. Supervisor exit,
source exit or source stop ends inspection without waiting for an asset. Exit
and Escape remain available. The source parent treats unexpected UE exit as
unavailable even when the OS exit status is zero; it never enables native output
or suppression. Normal shutdown requests source stop before releasing the view.

The read-only preflight and actual transfer-to-Shipping fixture pass. Three
fresh process sessions cover passive cancellation, supervisor death and immediate
relaunch. Actual live source/camera continuity still needs sponsor checkout;
task 3.5 stayed open until that result was recorded. The final sponsor checkout,
UTC-named `20261124-011346-171859-in-game`, now passes aligned textures and
centered viewer presentation, with 3042 source observations and verified normal
cleanup/restoration. Task 3.5 is complete; native game-pool return remains next.

## Native return preparation — November 23

The read-only source facade now exposes the existing native target notice
independently of assets. Its layout is compared against the native writer;
reads use bounded sequence/checksum/PID/session checks and never mutate the
mapping. Live snapshots preserve complete source-frame seals, selected anchor/
revision and original camera/pose hashes for the output adapter. A row-state hash
is not interchangeable with the sealed-frame checksum required by native gate
tickets. Original poses remain unchanged by diagnostic world translation.

SFCGameOutput and the owner-only world capture helper are compiled foundations
for task 4.2, not yet connected to the live inspection loop or qualified as
in-game insertion. The parent must select the unique configured player fixture,
not infer player identity from the existing first-live scheduling anchor.

## Cancellation before native attachment — November 23

The existing session-owned stopped flag is honoured while the worker is still
passive or its native PID remains unclaimed. A passive stop requires the existing
valid same-session header and zero-or-matching PID. Running wrong-PID or wrong-
session input remains rejected. No new layout, flag or ownership is introduced.
This prevents a failed controller startup from leaving the UE reader waiting
until the parent forcibly terminates it. Actual packaged additive lifetime tests
cover both pre-attachment states, ordinary passive cancel, parent death and
fresh-session relaunch with no source assets.

## Retirement independent of sealed frames — November 24

The parent samples guarded owner states before anchor selection. Explicit
retirement and epoch reuse of an observed native slot retire the old owner
without waiting for a new frame. Absence/offscreen visibility does not.
Retirement receipts survive unavailable/old frames; a frame anchored on an
already retired owner is not returned as an empty current scene. Replacement
can select the next unique player only after retirement; a same-owner revision
preserves identity. [Qualification](../runs/2026-11-24-codex-ue-session-reactivation.md).

### Live repeated mission qualification

November24 run20261124-212521-650876-in-game and sponsor report confirm three
mission epochs in one SFC process. Six bindings reuse three content assets;
FCA epochs2,5,6 reference the same retained geometry/images. Fresh identity is
preserved for each owner/revision; no offscreen retirement rule is introduced.
Source capture follows enabled controller/session lifetime, not an optional
90-second recording window. [Evidence](../runs/2026-11-24-codex-ue-session-reactivation.md#three-live-missions-passed--november-24).

## November27 packaged cohort evidence

Mixed captured FCA/KFF inputs now qualify in one synthetic session/common
camera at6and128independent owner poses;128bindings share2geometry/material
assets. A delayed different-model transfer follows20existing insertion commits,
then joins without postponing ready output. Fourteen common registry/reference
stages verify offscreen retention, pending revisions, retirement and world
recreation. These are standalone evidence, not integrated native-cohort
lifecycle acceptance. See November27 cohort run record for scope/gaps.

## December4 integrated cohort lifetime qualification

Explicit standalone five-stage fixture holds two active source slots across
same-owner revision reuse, same-owner changed model/content, then recycled
anchor/non-anchor epochs. Both packages complete12full frames per asserted
immutable phase,10native pixel comparisons,six definitions/two shared geometry
and material builds, unchanged output generation1; old epochs retire. The
Development independent source oracle additionally verifies changed-content
colour98.99% (initial99.53%), depth/owner100%, and rejects substituted old pixels.
Registry world-recreation/late-completion fixtures remain separate evidence;
live multi-ship mission transitions are still the sponsor checkout task.

Draw readiness means exact binding/revision, representable pose, eligible
instance, existing render state/SceneProxy and completed PSO precaching. Missing
readiness omits that member while its native mesh remains. A source scheduling
anchor alone does not authorize suppression of other members. See December4
cohort run record; current128mixed complete-frame timing remains unqualified.

## December6 retained render-state readiness

Cached CPU geometry/bindings are not themselves proof of a UE scene proxy. Native
output preparation first flushes deferred end-of-frame render-state updates via
the existing public UWorld API, then checks eligibility, applied revision, proxy
and PSO readiness. Exact frame/epoch/content membership remains unchanged.
No source coordinates, assets, neutral packets or lifetime policy changed.

### December6 startup follow-up

The separate zero-admission block was observed before definition loading: game
frame sync waits on rendering, RHI is inside NVIDIA driver and PSO precompile
workers contend. Public UE pool maximum4 now applies via SystemSettings before
startup. Eight bounded overrides and ten config-only cases pass; PSO readiness
and exact image proofs remain. This is a local mitigation, not a universal driver
fix. No source/native ABI, render/asset-worker count, queue depth or refresh cap
changed. Final current128mixed output age14.54ms median; cold full-set setup and
live cohort performance remain separately reported. See December6 run record.

### December 6 — owner-table slot publication

Word 45 in each 96-word source row identifies its persistent owner-table slot;
it is not the compacted cohort row index. Stamp it before preparing the direct
anchor or sealing any cohort, including intact, fallback and debris rows. Slot
reuse still requires the current owner epoch. The receiver retains its existing
slot/epoch/resource checks; a completed UE export is not proof of game-pool admission.

The real producer previously stamped this field only in a by-value diagnostic
copy. Multi-ship functional rows therefore all named slot zero. The actual
producer-to-receiver regression now covers nonzero anchors, retirement,
compaction and recycled slots. See the December 6 live-gate admission run record.

### December6 background preparation and live ownership

SourceService enables bounded background preparation at construction, so normal
and standalone starts use the same path. Four jobs match the existing transfer
slots; copied raw bytes are decoded/prepared off the poller. Shared image loading
is single-flight. Only the parent revalidates source session/PID/stopped state,
installs bindings and acknowledges the generation. One bounded background writer
publishes complete immutable definition files; only the parent publishes their
catalogue entries, discarding retired owner completions. Live pose/camera data
stays on the existing shared-memory path. No source/native/export ABI changed.

UE uses the public Async ThreadPool/TFuture APIs for LoadSFCScene, with up to four
distinct-content preparations, retained pending descriptors and ready-only,
out-of-order result collection. Identical-content jobs reuse existing cached
assets after first admission. Workers own values only. The game thread rechecks
session/PID/owner/revision/content/model/source and retirement before existing
Admit, UObject/resource creation, component and PSO/GPU readiness. Preparation
completion is not permission to insert or suppress anything.

Retirement cancels pending/active UE preparations; EndPlay stops output then
cancels/drains preparation before reader/world/module lifetime ends. Parent closes
its preparation/writer pools before releasing IPC. No frame poll or render
callback waits on these futures. Cooperative cancellation does not interrupt an
already-running synchronous OS file read. Temporary decoded job memory is bounded
by concurrency and per-file limits, separately from retained source/output limits;
retired-only images may remain in the bounded session cache for reuse. Pure Python
work remains subject to the GIL; no process-worker or CPU scaling promise is made.

Qualification: seven Python controlled-job cases, three actual UE NullRHI task/
file cases, packaged player/shared/mixed/late-member/replacement/lifecycle paths.
Live improvement remains a sponsor checkout. See the December6 background
preparation run record; resource creation can still occupy the UE game thread.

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
recorded in [dynamic viewport evidence](../runs/2026-12-06-codex-ue-dynamic-viewport.md).
These are standalone GPU/native insertion results; live SFC menu/HUD acceptance
remains open. Earlier dated version2 observations above are historical.

## Bounded original-image read implementation

Original image preparation binds its read size to the opened file using fstat,
reads that size plus one byte, and rejects changed/truncated/oversized input.
Path restrictions, image byte/dimension budgets, source hashes, neutral arrays
and resource associations are unchanged. This is an implementation optimization,
not a source protocol extension or preconverted-asset mode. Timing instrumentation
lives only in the explicit saved-data development profiler.

## December 7 — Effective secondary bindings and isolated base-resource admission

Secondary words are effective texture references only when source group flag 0x20
is set. Preserve raw nonzero inactive values as evidence; do not require a resource
entry or dereference them. Geometry and valid primary/base images remain usable.
An active but unresolved optional secondary is reported explicitly; it is not
silently invented or claimed as applied emission.

The private neutral-source definition JSON may include secondary_evidence entries:
group, resource_id, name_offset, filename, status (inactive/unresolved), reason.
Evidence is per owner/revision origin, including shared asset references. Native
IDs remain outside portable content identity. No C/source/native/D3D9 wire change
or private GPU export version change. Existing source units/UVs and adapter rules
are unchanged.

A validated transfer with unavailable required base resources is consumed and ACKed
only under its matching session/generation/identity. Its revision receives no live
asset binding/catalogue membership; original drawing stays native. Other ready
members and later slot generations continue. Invalid packet/checksum, stale identity
or session, unexpected code, publication and device failures remain distinct errors.
Budgets and source-before-suppression/GPU lease rules are preserved.

[Implementation and qualification](../runs/2026-12-07-codex-ue-asset-isolation.md).
