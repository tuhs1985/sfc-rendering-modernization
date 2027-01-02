# UE retained source consumer

## Independent world replay

[The exclusive UE proof](../runs/2027-01-02-exclusive-world.md) is a private offline consumer of recorded views, primary submissions, sealed model packets and separate calibrated inputs. It never takes native world colour, depth or silhouette as a render input. The v74 sample adds bounded screen-space commands to the native observer for later replay only. A shape's projected depth and an attempted bitmap write cannot certify its final colour. Preserve the original surface and native pass until all consumers are proved. No new player fields, inspector behavior or timing exceptions.

## Offline OP producer evidence

[3.1d.3 records](../runs/2027-01-02-exclusive-source-observer.md#remaining-producer-gap) belong only to the offline diagnostic. Do not feed them into retained frames, infer omitted geometry from a draw count or substitute fixture labels for real device results. A complete record must link each accepted range to the correct producer, generation, effective state and successful execution, and preserve all later texture and surface users. Destination-dependent text needs the original ordered edits over the new background. The game does not yet supply that chain. The scene protocol and renderer settings are unchanged.

## Exclusive scene observation v1

This [developer experiment](../../openspec/changes/evaluate-exclusive-ue-tactical-rendering/tasks.md) has an independent little-endian SXS1 record. It transports **camera and visible owner observations only**. It carries no native pixels, handles, world depth or executable addresses. The existing source reader stays unchanged.

- The coordinator supplies a fresh session (four 32-bit words), producer PID, expected mission and device generations, monotonic frequency, sequence and source frame. A matching major version, fixed byte length and exact supported capability mask are mandatory. Match the outer source identity before inspecting owners. Advance only on an observed scene. Compare begin, installed camera and close in the same source interval. Use recorded source time for replay. Duplicate displays, pauses and resizes grant no time. Apply the original 50,000 µs allowance during the first second from the mission's first eligible offer, then 33,333 µs from frame start. Explicitly label unavailable simulation time and pause state. A device reset invalidates outstanding work and does not restart the mission allowance.
- Store the two native 16-float matrices with their existing affine flags and six viewport words once in the header, using the current column-vector convention and native units. Require finite, nondegenerate view and projection and a viewport inside the target. No owner is needed. A sealed zero count is a current empty view only when the **entire** visibility traversal is known. Concealed and retired owners never enter the visible list. Missing data cannot erase an owner or manufacture a clear screen.
- The visible list has at most 256 unique owners. Each identifies a lifetime generation, immutable asset slot and revision, a model transform including scale, intact or fragment kind and optional damage. Reject duplicate identity, stale resource bindings, missing resources and unknown visibility. A ready observation is a snapshot, not an instruction to retire retained assets. Preserve prior resource versions until every referring consumer finishes. On overflow reject the interval and count the loss. A retry or a late revision belongs to a later frame.
- Separate measured, inferred and synthetic provenance. Report missing environment, transient events, UI operations, simulation state and damage explicitly. Future operation streams must share the session, mission, device, frame, ordered span, resource versions and completion seal described in the [DLL contract](../D3D9_INTERFACE_CONTROL.md#optional-tactical-scene-observation-december-31). Unavailable families cannot be treated as empty streams. None of these observation records can authorize suppression.
- Finish an immutable record only after close, with counts, completion flags, source issues and checksum. A reader owns its copy until completion. In offline replay the file and its resources remain immutable through reader exit. For live capture use a bounded nonblocking producer. Never overwrite a record being read. Reject partial, out-of-order, late, incompatible or wrong-session input. Report missing input, rejected input and a valid empty view separately. Discard stale history at mission or device changes. Keep the original image path available for the whole diagnostic session.

The [fleet experiment](../runs/2026-12-31-exclusive-scene.md#23b-formation-replay) also has an explicitly selected **SXI1** reader. The offline supervisor supplies an 88-byte request with the expected SXS1 key, primary and wrapper counts and an independent ordered-tuple hash. A separate 1,024-slot synthetic catalog maps revision numbers to captured owners. The 44,376-byte envelope contains a unique SXS1 owner table, a primary-only marker and up to 256 positions with owner slot, wrapper ordinal and native matrix. The first pose for each owner matches its definition. Ordinals may have gaps for unrelated calls and must increase. Reject extra or missing positions, equal locations for the same owner, inconsistent revisions, unknown references, stale state, incomplete seals, late packets and nonzero tails. Discard the previous result on rejection.

The [diagnostic conversion](../../tools/ue_wrapper/exclusive/PassiveReplay.cpp) emits one instance per accepted submission, with the original owner, revision and ordinal. A position is local to one scene. It cannot identify a fighter across scenes. No new owner epoch, extra damage state, renderer anchor, completeness claim or live presentation follows. This mode requires the isolated replay host and explicit instance switch. The existing reader still rejects a second definition for an owner.

The [two-mission SXI1 replay](../runs/2026-12-31-exclusive-scene.md#23d-two-missions-in-one-session) keeps the original game frame and sequence numbers across menu gaps. Its supervisor has to establish roster retirement independently. The first sealed publication anchors each offline mission clock. Unknown assets stay unresolved. No menu frame masquerades as an empty tactical scene.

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

The December11 producer correction supports the existing indexed break variant
on AST1 as well as legacy transfer. SceneAsset payload selection uses the captured
fixed indexed mesh when piece metadata is present; normal capture still uses its
negotiated budget scratch. Both paths share the same original mesh/reference JSON
serializer with sfc.break.piece.v1 appended, preserving parent/child/partition and
resource identities. Descriptor owner comes from that selected mesh. Encoded
storage and ready ownership are held through final ACK. No source schema, wire
version, callback allocation, scene cap or timing-policy change. Existing indexed
capture/decoder limits remain, not a claim of arbitrary future break-file support.
[Saved native-stream and downstream UE qualification](../runs/2026-12-11-codex-break-streaming-fix.md).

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
basis/transposition and FCA-calibrated metric conversion run only in the UE
adapter. One source unit maps to1918.5137730147753cm: sponsor's full FCA reference
length15.897722721099854 maps to305m. This is a rendering convention, not a
new physical-unit claim in the source interface. Source arrays, transforms and
identity remain unchanged; all other ships retain their source-relative sizes.
Neither Remix's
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

The editor and standalone inspection views center the tactical target with
uniform aspect-fit scaling. Both the lit LDR target and the reference path
already contain display RGB. Only the ship brush uses Slate `NoGamma` and
`IgnoreTextureAlpha` to preserve those values and display the ship as opaque.
The black backing, Exit control, captured inverse-opacity alpha, camera,
viewport offsets and native GPU export keep their existing behaviour.
`SFCInspectionCheck` reads the widget and target only during diagnostics.
See the [inspection record](../runs/2026-11-23-codex-ue-inspection-display.md)
and the [colour comparison](../runs/2026-12-19-preview-brightness.md).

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

## Appearance is renderer interpretation — December8

Original source arrays/images and owner/resource/frame identities remain unmodified.
UE appearance profiles are separate validated startup data, frozen before child
activation. They may select native light/material/image settings but do not claim
those are recovered SFC values. Current key/fill lights are manual; no source light
capture/discovery or weapon-event relationship was added. GUI numeric fields are
not shared neutral-source payloads. [Guide](../UE_APPEARANCE.md).

UE submission also reverses each triangle0,2,1 to account for the determinant-1
basis conversion. This adapter index mapping leaves retained source indices and
corner normals intact; verification compares against the mapped source corners.
Static and procedural paths share the same mapping. Two-sided visibility must not
be mistaken for correctly oriented lighting. See [facing investigation](../runs/2026-12-08-codex-ue-light-facing.md).

The optional Sky Light profile extension adds five native adapter controls with
disabled/white defaults. Existing57-field profiles normalize in memory only; saved
files and neutral scene/source data stay unchanged. The uniform cube is an internal
renderer resource, not a recovered SFC sky asset or a new source-interface family.

December8 optional UE roughness derivatives use ue_roughness associations in local
backend definitions, not neutral source images/identity or AST1. Shared local asset
references inherit the derivative associations. Maps preserve source dimensions,
original-image association and orientation; native upload treats them as linear
roughness data and keeps their texture cache keys separate from sRGB colour views.
Missing map fields in previous appearance profiles default disabled without file
mutation. Source geometry/image bytes and content remain original. See
[roughness integration](../runs/2026-12-08-codex-ue-roughness-maps.md).


## Backend control separation

[UE live appearance](UE_APPEARANCE_LIVE.md) changes only UE interpretation; original source data and transport stay unchanged.


## Optional UE original-map emission (December9)

Local definitions may carry `ue_emission_policy: active-secondary-original.v1`,
`ue_emission` image descriptors, and per-group `ue_emission_image`. A binding
requires flag0x20, exact secondary filename and original hash association. Images
use the existing original BGRA descriptors and payload files, with their own
extents. This is a UE material interpretation, not a new neutral source role: all
original secondary evidence, including UNPROVEN, remains unchanged. Reference
shading/no appearance profile publishes no extra emission. Cached asset_reference
definitions inherit these optional fields from the same-session/content base.

Missing/inactive/unresolved/invalid optional bindings omit emission while admitting
valid required geometry/primary textures. Required-source/identity errors remain
errors. Resident image content shares the existing texture cache and row-origin
conversion; group association is never keyed by primary alone. Geometry/source
packets and original image files are unchanged. No output or scene-wire version
change. See the illumination run record for qualification.

These are session-owned immutable publisher files, not arbitrary external plugin
input. The existing performance path validates associations and byte extents; it
does not rehash every native image payload. SourceReader computes decoded IDs
before publication. The diagnostic association-mismatch case changes the original
secondary hash relation, not image bytes; corrupted on-disk payload integrity is
not claimed. No extra production texture-comparison pass was introduced.

## Game-driven transient lights

The existing session-owned native bank at 15 MiB + 384 KiB supplies four
frame-keyed cells. `source_effect_light_view.h` and `effect_light_source.py`
are independent, read-only consumers. They preserve the 4184-byte original
frame, manager/thread/QPC, gate, enable bytes and all 64 original 16-word records.
No new wire version, asset conversion or renderer dependency is introduced.
`SourceReader.snapshot(include_lights=True)` exposes the companion data to an
independent Python consumer; normal UE play reads it directly in C++ once per
accepted source frame, avoiding duplicate Python decoding.

Session, PID, source frame and stable publication must match. Native activation
is the global gate plus the enabled prefix starting at slot 0. Transient slots
2–63 of supported native types 1/5 expose position, contribution RGB and native
range. Invalid used values omit only that light; a missing/stale bank clears
transient lighting for the corresponding output without rejecting geometry.
Unused direction/tail words remain opaque, including nonfinite unused values.
Slots are reusable scene-light slots, not weapon or ship identities. The bank
alone does not prove a specific weapon class, hardpoint owner or physical shape.

`light_transport.initialize_native` seeds the native headers without Remix
configuration imports. The UE output environments enable the established
native producer before hook attachment; read-only inspection keeps it disabled.
The current producer bootstrap still requires the native raw-light header and
output-enabled owner epochs. This is compatibility plumbing, not a claim that
UE has adopted the native scene-light calibration. Manual key/fill/Sky controls
continue unchanged; native scene slots 0/1 are deliberately excluded.

UE creates retained Point Light components per active slot, converts original
world positions with the existing metric adapter and updates immediately before
that source frame's color capture. Comparison displacement is adapter-only and
moves lights with the comparison ships. Native off/stale data hides a component;
reuse updates it, while world/session teardown destroys it. Native weapon
sprites/beams/projectiles remain on SFC's ordinary draw path.

UE uses inverse-square Point Lights with native Nits and Source Radius. Original
RGB supplies color and relative contribution; the explicit Intensity control
scales its peak. The physical SFC-to-Nits conversion is unknown. Attenuation
Radius is an explicit UE override, not an interpretation of native range.
Source Radius 2 carries prior Remix artistic tuning, not measured weapon size.
No inferred cone, beam tube, automatic source offset or new timing cap exists.
See [qualification and limitations](../runs/2026-12-10-codex-ue-weapon-lights.md).

## Reversible original damage

The existing version3 sealed scene already includes five words per source row:
owner epoch, asset revision, scalar bits, family and qualification. Independent
`source_damage.py`/`source_damage_view.h` consumers preserve those words and
interpret native severity in either direction. Python instance snapshots expose
optional `damage`; UE copies the same row's state before applying its pose and
materials. Source session/PID/frame/sequence/checksum remain authoritative.
Bad optional damage is omitted locally, without invalidating sealed base geometry.

An optional native-equivalent `damage_uv` corner array uses the captured model
bounds (mesh header27–29) and original polygon normals. It never replaces original
UV0 or changes positions/normals. Its identity participates in shared geometry
when supplied; a different projection cannot reuse the wrong UV buffer. No legacy
polygon/corner cap was added; actual packet/array and native index bounds apply.
The local UE definition uses damage_mapping_policy sfc.polygon-normal-projection.v1;
this is an optional existing proof facade extension, not a new native wire version.

The separate original-resource manifest sfc.damage-originals.v1 lists the known
nine primary/SI pairs by native family/tier and verified game-copy texture root.
UE's public image decoder loads them on an independent CPU worker, preserving
source RGB. Its adapter-only primary alpha is clear at exact black, smoothsteps to solid at
a launch-selected encoded RGB brightness (maximum channel), default 5%, and stays solid above that. Zero feather uses a hard black key. Only
damage-layer coverage changes; source RGB, original files, companion emission
RGB and the opaque hull are preserved.
Decoded cache keys name their blake3 algorithm; they are not encoded-file SHA256
claims. No normal material/pixel regeneration, source reload or validation pass
occurs at each damage transition. Missing optional maps keep the usable base.
Native SI physical/blend arithmetic remains unknown beyond the captured evidence.

UE SourceLit layers these maps inside the same opaque hull. Per-owner MIDs share
geometry/textures but apply independent current damage; repair removes the layer.
No duplicate hull, opacity/depth modification, offset or presentation timing change.
Live appearance updates retain the current owner's damage. The new path is
explicitly enabled for the diagnostic checkout pending sponsor gameplay acceptance.
Reference/unlit inspection keeps its prior base behavior. See the
[run record](../runs/2026-12-10-codex-ue-damage-repair.md).

### Damage presentation transitions

UE-only per-owner presentation crossfades over150ms, including repair, using
three cached tier weights and the undamaged complement. Retarget starts from
the current mixture; source tiers/scalars/session/frame identities remain raw
and authoritative. No queued obsolete damage changes or loading delay. The
opaque hull, geometry and original image files are unchanged. Only active fades
update the component through runtime Custom Primitive Data; adapter-private
indices0..3 hold RGB tier weights. Numeric owner/depth passes do not consume
those fields. Live appearance rebind restores the current weights; retirement
clears the instance. No new public wire field or backend-neutral SDK dependency.

## Live break-piece bridge — December10

Explicit destruction checkout enables existing SFC_BREAK_SCENE and the existing
Receiver break decoder. Neutral SourceReader origins/one-time definitions retain
fragment from qualified sfc.break.piece.v1: child owner_epoch, parent_owner_epoch,
index, piece_count, partition first/count/total/primary_base and captured child
identity. Additional visual_identity is the original opaque header word9;
visual_epoch is null because production v1 does not carry the probe's independent
visual-lifetime token. Never substitute a pointer or shared asset's provenance.
This is a disclosed source gap, not permission to merge unrelated lifetimes.

Live instance lifetime is session+unique high-bit child owner epoch, with the
existing immutable revision/model/source association. Existing coherent source
rows supply current simulation model matrices, camera and retirement independently
of visibility. Native parent retirement does not retire its children. UE's generic
retained registry consumes those rows and independent retirements; no new output
wire, timing policy or native hook. Asset content remains geometry/material data,
so repeated same-class breaks share meshes/images while retaining separate bindings.
Qualified break pieces now carry optional native fixed-heavy damage selection
and original whole-model projection bounds (December11 correction below).
Their original images/emission and current UE appearance settings are retained. Unsupported/unready owners remain
native through existing matching-output membership; surrounding SFC effects stay native.

Development only: run_break_session.py emits bounded source-breaks.jsonl first-source
and retirement records (2MiB), moving-pose counts and per-binding summary. It reuses
bounded damage/weapon/native diagnostics. Normal calibration does not import or
activate this optional orchestration. GPU fixtures replay real captured arrays but
synthetic source placement; live factory/destructor timing still needs gameplay.

Damage-tuning source follow-up: damage_feather_percent is a UE-only launch setting
(default5), not original SFC state. Its scalar is captured on the game thread
before the CPU damage-image worker runs; no thread-global appearance read in that
worker. Source RGB/SI remain original. Optional live damage gain/duration are UE
presentation only; qualified after the stream and active in the current package.
Normal untimed calibration enables accepted damage while retaining recording OFF.
See UE_APPEARANCE_LIVE and the December10 tuning run.

The launch feather now has transparent start (damage_feather_start_percent=0)
and opaque stop (existing damage_feather_percent=5). Both scalars are captured
before the independent CPU worker; RGB/SI and source state remain unchanged.
The adapter smoothsteps only between the ordered endpoints; equal endpoints use
a hard cutoff. This is renderer-owned preparation, not recovered SFC blend state.

### Damage roughness derivative (adapter-only)

The December10 damage colour/roughness heuristic is downstream appearance work.
Five optional launch controls and read-only preview add no source material claim,
image identity, geometry, damage state or wire field. Original primary/SI inputs
remain unchanged. The derived linear map and cache belong to UE; future consumers
receive original resources. [Evidence](../runs/2026-12-10-codex-damage-roughness.md).

## Indexed break damage correction — December11

When damage capture is enabled, the indexed capture reads finite original break
model +0x24/+0x28 projection bounds into existing optional header words27..29.
The existing raw-polygon-normal/model-position mapping supplies separate damage
UVs; source UV0/geometry/images remain unchanged. Child +0x15c supplies family0..2.
The byte-verified indexed renderer selects heavy primary/SI directly, independent
of parent health. Additive reference metadata is:
`break_damage: {schema: "sfc.break.damage.v1", owner_epoch: <child>, family: 0..2, level: 2}`.
It is optional, bound to the exact child owner and immutable asset revision by
its existing transfer. Invalid/absent optional metadata or unusable projection
keeps the base fragment usable; old packets remain readable without damage.
No scalar health is invented, nor is the five-word frame damage record changed.

The neutral reader retains selection in per-binding fragment provenance; damage
UVs participate in geometry content, family does not. UE copies fixed family from
the active binding and applies heavy weights immediately at fragment birth and
after live material rebinding. Existing damage feather, roughness and damage SI
settings apply; ordinary intact damage/repair transitions remain unchanged.
Native capture adds bounded reads at one-time asset capture, not per-frame file
or JSON work. Missing optional texture resources do not reject base geometry.

Verification: actual native-memory capture, two different families sharing geometry,
eight historical packets/two parents through native streaming, four shared shapes
through UE/native insertion, plus heavy/clean and damage-only SI pixel comparisons.
Historical packets lacked bounds: private diagnostic annotations are explicitly
labelled, original packet bodies/assets unchanged. Real native-bound appearance
still requires the targeted gameplay checkout. See
[correction record](../runs/2026-12-11-codex-break-damage-fix.md).

## Supported simultaneous destruction accepted — December11

Run20261211-062508-249919-in-game plus sponsor visual confirmation establishes two
FCA parents with8independent high-bit childepochs,each4pieceindices,4shared content
assets,current simulation poses,independentretirement and fixed-heavy damage/SI
on all8. Native matching output commits and original-hull retirement are observed;
no unavailable asset or invalid/partialcommit. This is acceptance for qualified
FCA opaque break path,not universal_brkcoverage. Nativev1independentvisual_epoch
remains null;childepoch/session lifetime and perbinding visual_identity stay exact.
[Evidence and remaining gates](../runs/2026-12-11-codex-ship-closeout.md).

## December11 normal-entry activation finding

Qualified indexed break data is live in the explicit BreakSession/performance
checkout. Current CalibrationSession leaves source flag and receiver break mode
OFF; damage remains ON. No payload/identity defect is inferred. Normal untimed
activation must be wired separately using the same qualified source/decoder,
without importing diagnostic checkout classes. Visualepoch remains absent/null;
source child/session lifetime is qualified. [Closeout review](../runs/2026-12-11-codex-ship-closeout.md).

## Normal untimed break activation — December11 resolution

CalibrationSession now opts into the existing indexed source capture and Receiver
break decoder, matching the accepted dedicated path. args.break_modelsTrue,
sourceflag1 and receiverTrue are set together; native diagnostics0/PLAY_SESSION1
remain. No payload/lifetime/renderer contract change; normal service has no test
imports. Actual normal receiver accepts a native-streamed saved heavy piece and
ACKs it. The preceding normal-entry activation finding is resolved. Existing
independentvisual_epoch=null limitation is unchanged.
[Verification](../runs/2026-12-11-codex-normal-break-activation.md).

## Optional UE damage-rest interpretation — December 11

The neutral source packets, model positions, UV0/UV1, images, damage state and
fragment lifetime remain unchanged. An opt-in UE definition may carry
`ue_damage_projection` (`sfc.ue.damage-rest.v1`). This is backend-local metadata,
not an extension of the native DLL or D3D9 wire. The definition validates its
session, owner epoch, asset revision and root/parent owner before accepting a
positive finite uniform `scale`, finite source-unit `offset[3]` and uint32 `seed`.
Missing, false, invalid or cross-associated metadata retains SFC-derived damage
for that binding without rejecting its ship or stopping the scene. Metadata is
never inherited from a shared `asset_reference`.

Intact bindings use their source-local rest coordinates. A fragment may use a
fixed geometry-qualified rest transform into its parent's field: full unique
position bijection and oriented triangle subset, not equal bounds, index order
or a later world pose. The FCA complete partition is separately verified. This
defines an artistic rest field; it does not prove exact world-space continuity
at the instant of destruction. Unknown or differently authored BRK shapes use
the existing mapping. No per-piece normalization or inferred impact location.

The existing preparation worker caches geometry-pair proofs once; binding state
carries the result and deterministic session/root-owner seed after retirement.
Optional mesh variants add four adapter UV channels for source rest position and
flat geometric normal. Source geometry and lighting normals stay untouched; the
default material/build keeps its existing two channels. Live coordinate changes
update owner MIDs, not source buffers or textures.

Volumetric reuses this rest metadata and reads only position for coverage.
The same mesh layout permits comparison with the earlier variants. Original
image detail varies by tier, while field coverage expands monotonically at
fixed settings. There is no new source field or inferred impact location.

### Optional surface stamp interpretation — December 11
ue_surface_damage, schema sfc.ue.surface-damage.v1, contains per-corner atlas UV,
per-corner region -1/0/1/2 and a derived geometry_key. The hash includes original
geometry identity and mapping data; it cannot alias different source meshes.
The owning adapter prepares these attributes once, caches them per geometry and
settings and copies corresponding parent corners to qualified fragments.
The normal source positions, UV0, UV1, images and packets are unchanged.
UE keeps SurfaceUV/SurfaceRegions in an optional local sidecar. Stable UV2
triangle addresses and UV3 barycentrics are installed with the base mesh. The
late linear float4 corner-map texture supplies atlas coordinates and region to
SourceLitSurface without geometry reconstruction. Unknown mappings retain
SourceLit damage behavior.
This is a backend interpretation, not a new public/native wire payload.

Adaptive surface layout version2 retries complete source scars at nine
deterministic scales from nominal size to1/16. Only footprint size changes;
the original art, alpha and companion association remain intact. The local
solver also checks open chart boundaries against the full source support.
Stats include nominal_tile_m, fit_scales and retries. Layout keys
include resulting UVs and statistics; raw asset/geometry identities remain
independent of layout, so updating a map does not rebuild source geometry. Cached mapping and parent-corner transfer remain unchanged.

Surface layout version 3 adds estimated_heavy_m2, target_m2 and
largest_estimated_heavy_m2 statistics. These are original-art paint estimates,
not source simulation fields. Existing UV/region geometry keys invalidate
old layout caches automatically. No native packet or render-target change.

## Deferred Surface delivery

The application publishes the canonical base definition independently of Surface
fitting. A separate single optional worker owns mapper/proof caches; immutable
reader snapshots isolate fitting from live admission. Only the source poller
publishes catalogue notifications after checking current binding and parent
candidate generation. No worker writes native IPC. A late/retired/session-stale
result cannot advance a notification. Transient qualification failures are
revisited when admitted parent dependencies change; genuine ambiguity remains
fallback. Identical retained parent geometry revisions are one candidate.

The UE reader checks sealed guard generations and immutable descriptor bytes.
An initial guard4 enqueues base first and then optional metadata. Late metadata
waits for its retained base, permits at most one optional reader worker and never
uses all four slots. Session admission checks packet identity, raw geometry,
corner count/order/regions, map key reuse, hardware extent and configured byte
budgets. No extra ship-count cap. The GPU map is retained per layout key until
session release; binding retirement cannot redirect it to a reused owner.

Surface metadata does not replace source content or geometry identity. Applying
it binds a map and material to the existing mesh; no geometry or BLAS rebuild.
Native insertion still requires the established matching completed colour/depth
output and keeps its normal fallback. Mapping readiness never authorizes native
suppression. Failure/stop/drain behavior is unchanged.

## Existing checksum acceleration and definition scheduling — December 11
The UE service verifies/preloads the existing application-local checksum helper
once during passive construction. Supported source meshes use the same FNV32;
scene snapshots use the same FNV64 with the full sealed-buffer checks intact.
The native library releases the Python GIL. Offline readers keep their previous
Python default, and other frame_snapshot callers keep their default return data.
The UE reader omits a tuple it never consumed and exposes the validated sealed
anchor/revision as additive snapshot fields. No native/D3D9 wire changes.

A single definition writer now retains one pending request per source revision,
prioritizes the anchor of the actual sealed frame (not a future selection), and
continues pending current work on polls without a new frame. Living offscreen
owners remain queued; stale source bindings and retired owners are discarded.
Requests retain their source identity and initial metadata; rendering still uses
current live poses. No additional ship cap, blocking wait or process worker.

The legacy FNV32 accelerator supports up to2MiB. Larger negotiated intact meshes
keep the exact Python checksum. Enabling break observation now forwards the same
configured intact mesh budget rather than falling back to the2MiB decoder default.
Dedicated indexed-piece partition admission and its existing bounds stay unchanged.
[Evidence](../runs/2026-12-11-codex-ue-model-load-cpu.md).

## Preparation observations and retained-image reuse — December 11
A sealed observation may precede source asset admission. The reader retains its
validated preparation metadata per living owner until decode completes or the
owner retires. The definition writer can consume it without another source frame,
but it never advances output sequence or supplies a new render pose. Unknown or
malformed unprepared poses remain native; established camera/admitted checks stay.

UE base bindings take priority over queued optional mapping jobs. Cached-content
metadata can use existing worker capacity independently; uncached geometry remains
single-flight. Optional dispatch requires its exact admitted owner/revision.
Retained texture descriptors are immutable worker hints, keyed by exact original
and decoded image identities, dimensions, canonical filename and linear/source
role. The existing file extent and resource limits remain. Omitted pixels require
game-thread resource revalidation; a stale hint retries full reading once. Workers
do not access UObjects or retain another pixel cache. Session release discards
the descriptor view. No source ACK, native wire or insertion matching changes.
[Qualified evidence and limits](../runs/2026-12-11-codex-ue-loading-path-followup.md).

## Artwork-aware optional surface preparation — December 11
The existing names-only damage manifest is attached before polling. For nondefault
Surface coverage/size, the existing optional worker derives immutable support
from all nine original primary BMPs. Decode and hash the same bounded bytes;
cache identity includes source hashes and launch feather settings. Invalid
artwork fails only optional mapping with a diagnostic reason, preserving base
admission. Defaults1/1 skip this work and retain previous arrays. No source wire,
geometry ownership, ACK, frame identity or rendering callback changes.
[Qualification and current limits](../runs/2026-12-11-codex-damage-density-correction.md).

The optional Surface packer may rigidly relocate/rotate complete scars only
when requested coverage remains unmet after the original pass. It retains their
motif/physical size and rolls back an unproductive extra pass. Temporary qualified
patch reuse is scoped to one layout; it does not retain source lifetimes or
change the wire, frame matching, per-corner UV format or base-first publication.
See [packing qualification](../runs/2026-12-12-codex-damage-packing.md).

## UE 5.8 runtime startup delivery

Base preparation retains validated owner requests across polls, including
owners temporarily offscreen. A retained request can prepare an asset only.
It cannot authorize drawing an old pose. The sealed frame anchor goes first.
The optional enrichment worker can finish work while ships arrive, but may
start a new task only after decode and base publication queues drain. No
additional worker is created by default.

A package with a matching build receipt and image_pack_version 1 receives
one session-local <content>.sfcimg file per distinct captured asset. The JSON
ue_image_pack index records version, total bytes and byte offsets keyed by the
existing file names. Each slice is width × height × 4 BGRA bytes. Close and
rename the file before publishing JSON. UE checks size, bounds and SHA-256.
Existing loose captures and older packages retain their original file path.
Distinct assets may duplicate shared pixels. No source IPC or user profile change.

December 12 standalone check on 5.8.4 CL58902052 with a saved FCA, two
owners and a 3000 ms passive lead. First commit from fixture start was
5281 ms loose and 4031 ms packed. Six owners sharing the packed FCA took
4656 ms. Each trial produced 60 commits with no invalid, partial or post-first
misses. Single trials with a fixed lead do not establish live load time.

### Prepared asset selection — December 19

The [enhancement reader](UE_ENHANCEMENTS.md) can supply verified arrays,
materials, images and damage data before upload. Live packet validation and
owner admission remain mandatory. The [local prepared damage descriptor](../D3D9_INTERFACE_CONTROL.md#optional-prepared-ue-inputs--december-19)
is optional. An older consumer can still decode the original files.
[Standalone comparisons](../runs/2026-12-19-enhancement-preparation.md#53e-prepared-consumption)
separate reuse from measured readiness.
