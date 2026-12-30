# SFC renderer interface control document

**UE cohort startup, December 30.** [Mission timing](runs/2026-12-30-mission-startup.md) is installed for UE cohort replacement, pending two-mission gameplay. Native gate mode 2 uses the existing adaptive field. In that mode deliveryUs holds 50000 for the startup allowance or zero for the fixed two-frame budget. The record's upper 16 flag bits indicate the effective microseconds. Only actual requests count. Mode 1 retains the previous estimator for legacy callers. All owners on a frame share the same absolute deadline. No mapping offsets, ticket size, shared textures or suppression rules changed.

**UE damage updates, December 29.** The existing owner, revision and damage payload remain unchanged. UE keeps all three damage levels bound for each owner's current materials, family and library generation. A level change or repair changes that owner's blend in the same request. New or refreshed materials invalidate the binding. When damage recording is enabled, `materials_updated` in `applied-damage.jsonl` counts owned material slots visited by the full damage binding loop. Zero means no slot was rebound for that event. Older records omit the field. The counter does not measure changed GPU resources.

**Standalone fleet measurements, December 29.** The [simulator](DIAGNOSTICS.md#fleet-cost-controls) can measure insertion GPU spans and supply controlled synthetic damage before source publication. Both hooks are confined to generated diagnostic fixture copies. The existing cohort identity, lease, normalization, owner/depth checks, player timing policy and shared layouts are unchanged. The inherited synthetic damage clock counts individual owner draws. Never use that clock to drive in-game damage.

**UE presentation, December 28.** Native additive and replacement services pass
`-RenderOffscreen` by default for single and multiple ships. SFC presents the result.
The optional diagnostic window omits that flag for one checkout. The service summary
records `ue_presentation` as `offscreen` or `window`. Both modes use the same
shared textures, synchronization, depth and owner checks, deadline and fallback.
The standalone inspector and source-only viewers retain their own presentation.

**Baseline:** merged alpha `e450c30`, reviewed November 14, 2026. This document is the entry point for renderer integration. The linked code defines the exact layouts and accepted behavior of the pinned build. The current interfaces are experimental and versioned in the repository. A third-party renderer currently needs a source-level adapter.

## Optional UE damage selection

Explicit preparation writes versioned [spatial BRK transfer records](runs/2026-12-29-spatial-break.md). Deferred staging resolves intact atlas corners and same-face subdivision weights for the selected layout. The existing fragment packet, admission checks and material interface remain unchanged. This affects gameplay breakup preparation only. [BRK-exclusive material warming](runs/2026-12-29-brk-materials.md) uses existing image and pack references on the deferred worker. No packet fields changed.

**UE damage material lifetime, December 29.** The renderer binds the three levels to the owner's material instances together. A change in level or repair updates the same primitive blend weights without walking the material slots again. The owner keeps its own transition clock. Material creation, asset or surface replacement and live material refresh invalidate the family. A family change or new library generation also requires binding. Unqualified inputs still clear toward the undamaged state. A qualified fragment starts at fixed heavy damage. No wire, draw order, AA or deadline changes. The standalone inspection fixture and live renderer share this code.

With damage diagnostics enabled, `applied-damage.jsonl` includes `materials_updated`, the number of owned material slots visited for damage texture and scalar assignment in that event. Zero can mean a level-only update or an invalid family. A missing field in an older recording is unknown. This count excludes primitive weights, asset material creation, hull power and other rendering work. The log remains capped at 2 MiB. Check the dropped count before using event totals.

The v2 selection may specify 1–4 ship variants, default 1. The adapter reserves a layout by session, normalized model path and owner epoch. The existing surface key includes the lookup payload. Preserve distinct keys even when geometry is shared. Retiring an owner releases its reservation while qualified fragments use the exact parent revision. [Procedure and limits](runs/2026-12-16-layout-variants.md).

## UE editor damage preview (development only)

The [editor launcher](UE_MCP.md#damage-inspection-and-orbit) reuses the
inspector selection reader and the production surface definition. A single
captured intact MOD can bind a prepared layout at startup. The launch record
identifies the selection, model hash, sheet and lookup hashes, one-based
layout and surface key. Each `SetDamageLevel` reply identifies the applied
source and severity. The existing tier range −1 to 2 maps to stage 0 to 3.
An unbound surface uses the original damage maps. A mismatched bound key or
partial sheet set fails the check. Restart the editor for new layout inputs.
This adds no game packet fields, dependencies or changes to owner assignment.

The editor and standalone preview share a [display-only brush](runs/2026-12-19-preview-brightness.md).
It displays the target's existing RGB encoding once and ignores inverse
opacity. Native colour, depth, ownership and alpha retain their wire semantics.

## Standalone inspector only

The staged inspector uses a private 140-byte little-endian file request containing sequence and generation (two uint32 values), view (16 doubles) and damage stage (uint32, 0–3). Only camera changes may use the existing 136-byte shared pose path. The inspector applies the stage before capture and reports the matching sequence. Reload the scene for changed assets. Deploy the Python worker and staged UE runtime together. This diagnostic path does not change the game bridge or D3D9 payload.

## Connection points

December7 branch extension: source mapping additionally negotiates AST1 budgeted
asset chunks for UE checkouts. Frames/owners, D3D9 submission and GPU insertion
contracts are unchanged. Active asset consumers must inspect that capability and
use its intermediate/final ACK semantics; mapping version4 alone does not identify
the extension. Absence preserves legacy transfers. Budgets freeze at startup and
source pixels stay original. [Descriptor and ownership](contracts/UE_SOURCE.md#budgeted-assets-ast1-december7-implementation).
Standalone implementation and actual NCL/FCA/fighter replacement are qualified.
The UE intact-ship multi-ship increment is16/16 complete; see the
[acceptance map and scope](runs/2026-12-07-codex-ue-multi-ship-closeout.md).
This does not establish feature parity or a stable public DLL SDK.

The project will deliver this interface as a reusable DLL and its necessary
supporting components, with documentation and a consumer example. The second
deliverable is a UE5 wrapper built on that interface. The current experimental
contracts and existing source-level adapters are the implementation baseline.
[Sponsor-confirmed deliverables](decisions/2026-11-17-project-deliverables.md).

```text
SFC 2.5.6.4 (x86)
  semantic capture → session IPC → scene receipt and asset preparation
      → retained scene/frame input → D3D9Ex submission host (x64) → RTX Remix
      → completed GPU output → x86 receiver → game-side D3D11 insertion
  SFC continues drawing the remaining scene and tactical UI
```

| Contributor goal | Connect here | What to expect |
| --- | --- | --- |
| Read captured SFC data independently | Decoded geometry, image associations and scene state upstream of backend preparation | Best starting point for UE5, D3D12 or an inspection tool. See the [scene view](reconnaissance/scene-contract-v1.md) and [offline reader](../tools/asset_diagnostics/inspect_scene.py). |
| Consume ordinary D3D9 draws | The host's fixed-function draw stream | Geometry, primary texture and transform state are visible here. Enhanced materials, source damage and light semantics use other paths. See [D3D9 submission](#d3d9-submission). |
| Return a new renderer's pixels to SFC | A backend-specific GPU producer feeding the current receiver and insertion contract | Requires matching colour, depth, owner coverage and frame membership, plus a qualified GPU handoff. See [GPU return and native insertion](#gpu-return-and-native-insertion). |

## Scene input upstream of D3D9

### UE retained consumer — November 23

The [source contract](contracts/UE_SOURCE.md) now defines read-only native frame,
catalogue and lifetime receipt; one-time original-asset preparation; shared UE
resources; and explicit read-only parent selection. Development/Shipping pass
14 pixel-backed lifecycle stages. A 128-owner Shipping replay retains one mesh
and measures 0.334 ms median CPU scene updates and 4.324 ms median observed GPU
completion, excluding game return. See the [timing limits](runs/2026-11-23-codex-ue-retained-scene.md).
The default-off observation launcher preserves SFC drawing. It is not an
insertion path or a claim of UE lighting/effect parity.

### UE additive native return — November 23

The read-only native scene reader now honours the session owner's existing stop
flag before the producer attaches, with valid session/header and unclaimed-or-
matching PID required. Running wrong-PID input still rejects. This is a lifecycle
qualification, not a new source wire. Actual packaged cancellation tests pass.


The [output contract](contracts/UE_OUTPUT.md#native-target-pixel-layout-and-additive-gate--november-23)
now connects the opt-in retained UE component through the existing GPU pool and
native Acquire/Commit boundary. It uses unique configured-player selection,
original source/frame/pose identity, early target receipt and a fixed diagnostic
world offset. Original mesh drawing remains enabled. No neutral source geometry,
UVs or images are changed.

Native pool version 3 retains legacy Remix camera-surface mapping. Version 4
requires NativePixelsFlag for already-positioned full native-target images;
unknown/mismarked layouts reject. Pool size/slots/metadata remain unchanged.
UE normalization, output-copy completion and native GPU read completion retain
separate ownership. Older receivers reject version 4. Both endpoints must be
rebuilt together; this remains an experimental source-level interface.

Standalone Shipping/Development each pass 60 actual native coordinator commits,
zero post-start misses, changing-image pixel/depth checks and later native
effects/text. The default-off additive launcher passes read-only preflight.
The subsequent sponsor checkout confirms live additive insertion and correct
native depth: 2,270 commits with zero requested timeouts. No-request intervals
remain documented; seamless suppression and UE feature parity are unqualified.
[Evidence and checkout](runs/2026-11-23-codex-ue-additive-insertion.md).

### UE output adapter — standalone qualification, November 22

The [persistent raw-pair adapter](contracts/UE_EXPORT.md) now transfers actual
UE colour/depth through one receiver and two reused slots, then normalizes to
the native triplet. Changing-pose pixels, slow/crashed receivers and bounded
cancellation pass standalone checks. A 600-frame no-readback test measures
6.278 ms median and 8.577 ms p99 from capture submission to normalized output;
these exclude game-pool copy, SFC contention and native presentation.
Target retirement/recreation and injected device failure are qualified in the
persistent adapter. Shipping no-readback timing is 4.594 ms median, 6.305 ms p99,
15.547 ms maximum across 600 outputs. This excludes final game-pool insertion.
An actual driver reset and live publication remain open.

The [retained UE source contract](contracts/UE_SOURCE.md) documents session/world
ownership, one-time asset/binding admission and the existing catalog/retirement
relationships. This backend remains under standalone qualification.

The [read-only native scene view](../src/transport/source_scene_view.h) and
[Windows reader](../src/transport/source_scene_channel.h) consume the unchanged
protocol4 mapping/version3 frame store. They preserve native units, source
matrices, viewport and opaque owner/model/source labels; only the UE world
adapter changes basis. Passive source startup does not require assets. A
packaged one-owner replay admits one late original-image definition and updates
its retained mesh from IPC without rebuilding geometry. It is not yet normal
parent admission or live UE insertion. The source DLL and D3D9 adapter are unchanged.

The packaged Development/Shipping checks transferred actual UE colour and
linear depth into a D3D11 consumer. Explicit Windows shared resources wrapped
through public RHI passed. Development and Shipping checks use shared producer
and consumer GPU fences. Native-depth conversion and exact single-owner bits
passed source-geometry comparisons, including opaque black markings.
See the [experiment and limits](runs/2026-11-22-codex-ue-actual-gpu-output.md).

The [candidate output contract](contracts/UE_OUTPUT.md) defines full source
identity, 64-bit NT handle ownership, peer/LUID identity and a two-slot lease.
Its 280-byte descriptor, explicit target/viewport and state-machine tests pass
x86/x64. A Windows two-slot GPU test passes repeated reuse; persistent UE
publication remains pending. The native-format normalizer writes directly into
caller-owned targets, with separate GPU qualification. The UE source reader consumes the existing source
channel upstream of D3D9 with original geometry, UVs and image bytes.
The reader's decoded-buffer ownership is explicit. Normal existing receiver
callers retain their previous default ownership.
Ninety-one retained frames and four original assets pass actual source IPC;
its generated F-CA input also passes packaged UE/GPU export. This is replay
through the current transport, not a new live SFC checkout.

### UE adapter foundation — offline qualification only

`src/ue_wrapper/Plugins/SFCBridge` is an independent consumer of the existing
checked offline source scene facade. It preserves original local positions,
corner normals/UVs, group/image associations, content/revision and available
fragment relationships. Session-owned assets are separate from world-owned
instances and camera state. UE basis/row-matrix conversion belongs in this
adapter; neither neutral packets nor Remix's UV/material rules are changed.

This is not a new live ABI, trusted submission ticket or native suppression
authorization. The upstream inspector establishes packet/image provenance;
the offline loader checks structural admission and frame owner/revision.
No UE GPU resource or type enters the source DLL wire. GPU sharing and live
receipt remain separately gated. Normal mode omits readback/array comparisons;
the `SFCDiagnostics` fixture explicitly enables them. See the
[foundation implementation record](runs/2026-11-18-codex-ue-worldspace-foundation.md)
for demonstrated capabilities and pending qualifications.

The x86 component captures the supported mesh and game state. Workers receive and acknowledge asset transfers, prepare resources and maintain the catalog. The x64 host consumes one frame snapshot for a set of retained owners. Each owner has its own pose and lifetime even when several owners share geometry. Asset readiness can change independently of frame availability.

| Input | What the consumer receives | Control reference |
| --- | --- | --- |
| Geometry and source images | Native-unit positions, triangle indices, corner normals and UVs, rendering groups, and original image associations. Reuse by content and revision. Native pointers and IDs are meaningful within the qualified capture session. | [Mesh capture](../tools/m1_component/m1_mesh_export.h), [receiver](../src/transport/scene_receiver.py), [scene preparation](../src/assets/scene_bundle.py) |
| Instance and camera | Session, owner epoch, asset revision, source frame and sequence, owner pose, view, projection and tactical viewport. Decode SFC transforms through the existing arithmetic, where the effective column-vector operation is `p_out = R × p_in + t`. Preserve native units and viewport offsets. | [Persistent owners](../tools/scene_bridge/persistent_scene.h), [pose decoder](../tools/d3d9_proof/live_owner_decode.h) |
| Retained frame and catalog | Version 3 `multi_scene::Frame` and `Asset`. The frame carries qualified owner rows with a coherent camera and optional damage. The reader checks the expected frame and sequence, publication guard, and checksum. The catalog binds owner/revision to model/source identity and content. Current capacity is 256 owner rows, 1,024 catalog slots and eight frame slots. | [Native wire](../tools/d3d9_proof/multi_scene_wire.h), [Python wire](../src/transport/multi_scene.py), [capacity](../src/transport/scene_capacity.py), [consumer](../tools/d3d9_proof/multi_scene_runtime.h) |
| Damage and debris | Optional reversible per-owner damage scalar and family. Supported destruction fragments have their own pose and lifecycle and reuse qualified geometry. Preserve the distinction between an intact instance and fragment instances. | [Damage state](../tools/scene_bridge/damage_state.h), [fragment preparation](../src/assets/break_scene.py) |
| Lighting | Source observations of scene and effect lights, including activation and known position/direction, colour and range fields. Consume the frame-keyed native effect-light bank in addition to the retained mesh stream. Backend light shape, intensity conversion and appearance controls are adapter decisions. | [Native light bank](../tools/scene_bridge/effect_lights.h), [light transport](../src/transport/light_transport.py) |

Read the qualified data at receipt and decoding when building a new backend. The existing live relay and prepared assets include Remix-specific UV handling, generated materials and resource scheduling. Treat that processing as a reference implementation for Remix. Keep original coordinates and image associations available to other adapters.

## Transient draw frame evidence

The opt-in [batch observer](../tools/effect_probe/effect_native.h) tags the selected indexed batch and engine Present with the same observer-local scene ordinal. The ordinal comes from the engine scene-begin boundary used by M1 to advance its own frame counter. A failed begin, intervening begin, or different manager/thread cannot establish a match. The [offline reader](../tools/effect_probe/capture.py) reports this as `native_scene_ordinal`. Older captures return null for that field.

Treat the standalone batch observer's scene ordinal, Present ordinal and D3D9 adapter source frame as separate identifiers. Live publication needs an explicit association to the retained frame's same-session frame, sequence and checksum. The standalone `-Batch` mode omits the retained-frame key. The retained cohort is published before some native effects draw, so eventual transient consumers need a separately qualified delivery phase. [Frame publication](../tools/m1_component/m1_live_scene.h) · [Offline companion contract](../src/transport/transient_draw.h)

Copied-game evidence confirms one main drone quad joined through native scene 2269 to successful engine Present 2270. These are separate run-local counters. [Live scene-marker checkout](runs/2026-11-13-codex-sfc07-scene-consumer.md#live-scene-marker-checkout)

The diagnostic [retained-frame verifier](../tools/effect_probe/retained_frame_join.h) defines the same-run join. The publisher, native flush and engine Present each supply a stamp with session, process, render thread, manager, source frame, sequence, checksum and scene-start tick. The verifier also checks timestamp order and reads the retained packet through the production reader. A different frame, failed Present or unavailable retained slot leaves the association unqualified.

The opt-in `-Join` launcher connects the diagnostic producer and observer in one process. M1 owns scene begin. Its diagnostic worker selects an anchor after a validated asset acknowledgement. M1 publishes a stamp only after the retained frame and its notification are committed. The observer stays passive until the first frame is readable, then checks the current source-frame identity at submission, flush and Present. A worker verifies and saves one matching retained packet and receipt. The single stamp slot uses spare space after the existing multi-scene store in the private scene mapping. The payload and offsets of the existing production frame protocol are unchanged. The synthetic process passed. The first copied-game attempt failed before capture and reported a game freeze. [Join checkout and failure](runs/2026-11-13-codex-sfc07-scene-consumer.md#first-live-join-failure)

`-JoinProducerOnly` isolates the retained-frame publication and shutdown path for diagnosis. The copied-game check passed with the transient observer passive. The revised combined `-Join` run then verified one exact retained-frame association and clean teardown. The captured surface lacks a verified same-run filename. [Combined checkout](runs/2026-11-13-codex-sfc07-scene-consumer.md#live-join-checkout--frame-verified-texture-name-missing)

The diagnostic worker resolves queued resource snapshots after detachment and before trace closure. The frame receipt is checked independently of texture completeness. A missing or ambiguous texture binding still leaves the full draw partial. The final copied-game run verified the named binding, indexed draw and exact retained frame together. [Live checkout](runs/2026-11-13-codex-sfc07-scene-consumer.md#final-live-drone-checkout)

November 17 x86 and x64 fixtures verified the optional companion with a saved
live draw carrying Present ordinal 782. The diagnostic test accepts the
expected ordinal as an argument and rejected the wrong one. The fixture
still attaches the saved draw to a synthetic frame to exercise the same
retained reader. The live join has its separate retained frame receipt.
Verified offline payload and live producer evidence are available. Live
transient publication to a renderer and matched native pixels remain open.
[Verification](runs/2026-11-13-codex-sfc07-scene-consumer.md#november-17-interface-verification-and-ue5-reference).

The [UE5 consumer investigation](reconnaissance/2026-11-17-ue5-consumer-investigation.md)
uses the renderer-independent geometry and camera inputs. It records screen
landmarks and a topology constraint for captured break models. It adds no
wire format or renderer connection.

### Packaged offline UE consumer — verified November 18

`src/ue5_proof` consumes a checked local scene view produced by
`tools/ue5_proof/prepare.py` from the independent reader. This adds no live wire
format or DLL export. The view carries original source positions, per-corner
normals/UVs, triangle groups, image identities, instance/session and captured
model/view/projection/viewport. Prepared BGRA files retain original top-row
orientation and hashes. The UE adapter applies its own camera-space axis and
reversed-depth conversion. It never imports Remix's texture correction.

The Win64 package builds procedural mesh sections and original-colour unlit
materials. `-SFCScene`, `-SFCOutput` and optional `-SFCFrame` explicitly select
checked input, bounded output and captured sample. It does not accept live
updates, join sessions or return shared GPU surfaces. Inputs must be prepared
by the checked development reader; this proof is not an untrusted public
scene-file parser or stable SDK. Source arrays, texture sampling and camera
projection were checked through the actual packaged renderer.
[Contract, evidence and limitations](runs/2026-11-18-codex-ue5-packaged-proof.md).

The subsequent [UE integration review](reconnaissance/2026-11-18-ue-integration-review.md)
defines recommended pre-live qualification. It proposes a UE-owned runtime
adapter with session/world lifetimes and local-space asset reuse. No new live
connection, wire layout or exported ABI is implemented by that review. The
current proof's camera-baked mesh must not become the live transform path.
Separately, Remix-prepared images must not replace original image semantics
in the neutral live interface.

The proposed [UE insertion plan](../openspec/changes/ue-native-insertion/design.md)
adds a separately qualified UE GPU producer/import front end while retaining
the current native game-pool, leases and insertion gate. Original scene input
stays upstream of D3D9. The plan evaluates Epic Texture Share before new
transfer code and explicitly checks cross-API/bitness/handle compatibility.
These connection points were proposed at that checkpoint. The later retained
input and standalone native-return qualifications are recorded above; live
additive gameplay and a stable public GPU-return ABI remain unqualified.

## D3D9 submission

The separate x64 host creates a D3D9Ex device through the pinned Remix 1.6.1 runtime with API headers at version 0.6.5. It submits fixed-function `XYZ | NORMAL | TEX1` vertex buffers, indexed triangle lists per rendering group and primary texture bindings. It applies the D3D9 row-vector matrix convention to the decoded world/view/projection transforms and uses the captured viewport. The baseline draw sets fixed-function lighting off. Remix intercepts these ordinary draws. Its material library, light API and runtime controls supply the enhanced appearance separately. An observer of `DrawIndexedPrimitive` alone will therefore receive only part of the rendering input.

The plain system-D3D9 replay is the starting example for consuming a captured scene without Remix. The combined production host also owns private startup, material readiness, output extraction and adapter-specific configuration. Reuse its behavior as needed when implementing a source-level backend adapter. [D3D9 geometry and replay](../tools/d3d9_proof/d3d9_replay.cpp) · [Production host](../tools/d3d9_proof/d3d9_direct_host.cpp) · [Runtime pin and startup](../src/rendering/renderer_backend.py)

## GPU return and native insertion

1. **Prepare and activate.** The host and output receiver can start passively before the first ship is ready. Bind the live session and late asset identity through the startup ticket before accepting output. Use the session lifetime, target extent and resource generation when opening or retiring shared resources. [Startup ticket](../tools/d3d9_proof/startup_ticket.h) · [Passive receiver](reconnaissance/early-output-receiver-contract.md)
2. **Publish one coherent result.** Carry the session, source frame/sequence, cohort hash, output sequence, resource generation and exact member identities. The current two-slot D3D11 game pool uses `B8G8R8A8_UNORM` colour and two `R32_FLOAT` surfaces for depth and coverage. The physical hull pass supplies first-hit depth and owner coverage for supported geometry. Keep all surfaces spatially and temporally aligned. The current Remix backend keeps the rendered image accessible at backbuffer 0 for its post-`PresentEx` colour copy. [Game output wire](../tools/d3d9_proof/game_output_wire.h) · [Receiver](../tools/d3d9_proof/game_output_writer.h) · [Hull pass](../tools/d3d9_proof/physical_hull_depth.h) · [Membership contract](../tools/native_insertion/cohort_contract.h) · [Colour provenance](runs/2026-11-12-codex-frame-provenance-audit.md)
3. **Hand ownership over explicitly.** Match the Windows graphics adapter, resource descriptors and generation. Publish game-side readiness after the GPU copy completes. Hold the lease through every queued game GPU read. Retire the old generation on a target change and drain before releasing or reusing resources. A backend on another graphics API needs a qualified transfer implementation. [Game-side import](../tools/remix_runtime/d3d9_game_receiver.h) · [GPU read lease](../tools/remix_runtime/game_gpu_read_lease.h)
4. **Insert before suppression.** The game-side, same-process `native_gate::Dispatch` uses Acquire, Commit and Cancel. Capture occurs first. A matching output lease and successful insertion authorize suppression for the qualified owner's original draw lists. Missing, stale or ineligible output keeps original drawing active. ReShade provides game-side target access. Native shields, effects and text continue at their original points relative to insertion. The normal coordinator uses ExtraFrame with an absolute deadline and a 60 Hz reference period. Same-process ticket fields such as manager and list addresses stay within the game process. [Gate ABI](../tools/native_insertion/gate_contract.h) · [Return add-on](../tools/remix_runtime/return_addon.cpp) · [Normal coordinator](../src/session/coordinator.py)

On shutdown or failure, stop new work, wake pending coordination, then drain callback and GPU ownership before releasing resources. Keep the renderer worker off the game capture callback and preserve original rendering whenever admission fails before commit.

## Capability and compatibility status

- Supported rigid ship and fighter assets, damage, qualified break fragments, and scene/weapon lighting have gameplay evidence on the current backend. Coverage depends on the captured model and path. Cloak/transparency, fighter formation counts, and remaining background, projectile, grid and UI families have open ownership or rendering questions. [Coverage map](reconnaissance/rendering-family-map.md)
- SFC-07's sampled main drone quad is verified at native indexed-batch capture with same-run texture binding, draw state, presentation order and an exact retained-frame match. The offline companion can encode the captured draw. Standalone D3D9 replay verified sampling, placement, blend and depth under controlled conditions, using `1−V` only in the diagnostic adapter. Native pixel parity, production transient publication and Remix submission remain open. [Standalone replay](runs/2026-11-13-codex-sfc07-scene-consumer.md#standalone-d3d9-drone-replay)
- Version numbers describe the repository's wire layouts. Maintain the paired producer/consumer build and use the pinned dependency set. A stable public ABI, backend discovery and D3D12/UE5 GPU return are future work. [Dependency closure](releases/DEPENDENCY_CLOSURE.md)

## Contributor bring-up

1. Start from a matching checkout and inspect a qualified `scene.bin` and `scene.json` pair with the [offline scene reader](../tools/asset_diagnostics/inspect_scene.py). Check indices, UVs, original image associations, transforms and viewport before allocating backend resources.
2. Bring up one scene offline. Compare decoded bytes and projected positions, then exercise asset sharing, retirement and a new asset revision. Treat unqualified families as native fallback. The [D3D9 proof instructions](../tools/d3d9_proof/README.md) describe existing replay and fixture entry points.
3. For live input, exercise the actual versioned reader with explicit source identity. Verify rejection of stale or wrong-session data and behavior with delayed consumption, missing assets and source shutdown. Keep the source callback bounded.
4. Add GPU return only when needed. First qualify a standalone producer/receiver pair with changing frame content and exact colour/depth/coverage provenance. Include device/target generation changes, slot lifetime and disconnect. Verify native insertion and fallback in the copied game before enabling suppression for additional families.

When changing an interface, update the owning producer and consumer together, document field and lifecycle changes here or in the linked wire contract, and record supported versions and fallback behavior. Use focused malformed-input, frame-matching and teardown fixtures before gameplay checkout.

## Explicit one-player UE replacement — November 24

The default-off SFCNativeReplacement mode uses zero offset and must agree with
session environment. The receiver permits only live single-player native-gate
replacement, rejecting replay/additive/all-owner authorization. It reuses the
existing source identity, GPU pool, lease and capture-first insertion contract;
only after commit may the existing native hook suppress original lists. No new
wire layout or renderer rate cap. Diagnostics report requested policy separately
from observed primary/secondary suppression receipts. The qualified recovery
probe is UE-REPLACEMENT-001. Additive mode remains available and unchanged.

Standalone and actual hook checks pass; live replacement still needs sponsor
checkout. See the November 24 player-replacement run record in docs/runs.

### Live one-player result — November 24

The sponsor reports successful zero-offset replacement. Native evidence confirms
2,202 insertion commits paired with 2,202 primary mesh suppressions, no unmatched
suppression, requested timeout, invalid or partial result. No interior no-request
gaps appear after first insertion. Native cleanup/restoration passes. Secondary
submissions were not observed in this live sample; separate actual hook tests
cover them. This proves one-player UE replacement only; broader scene coverage,
feature parity and repeated mission/owner activation remain unqualified.

### UE retained-source activation — November 24

Owner epoch/revision remains source truth across camera changes. The UE parent
observes retirement independently of frame availability. The UE adapter derives
its private activation tag (owner_epoch<<32)|revision; neutral source layouts
are unchanged. New player selection requires old-owner retirement; same-owner
revisions retain identity. Raw-export/native GPU leases drain before rebinding
matching target resources. This is paired UE endpoint behavior, not a D3D9/
Remix source conversion or public ABI. Synthetic transitions passed first; the live mission qualification is recorded
below. [Record](runs/2026-11-24-codex-ue-session-reactivation.md).

### Live UE mission reuse qualification

November24 three-mission checkout verifies new source owner epochs with shared
asset content through the same native insertion seam: 6,315 matched commits/
primary suppressions, no unmatched suppression/requested misses/in-mission gaps.
The prior source observation time cutoff is removed; controller lifetime and
optional recording limits remain independent. This extends lifetime evidence
for the current UE consumer, not full-scene support or a stable public ABI.
[Evidence](runs/2026-11-24-codex-ue-session-reactivation.md#three-live-missions-passed--november-24).


### UE cohort work in progress — November24

Sponsor approved openspec/changes/ue-multi-ship-insertion. The upstream neutral
source ABI, D3D9/Remix path and native cohort v2 format are unchanged. Only the
private UE export becomes v2 (320bytes, source-row bitset plus optional owner-
index GPU plane, receipt bound to the full packet seal). A receiver independently
derives native membership from source/session/frame/catalogue and maps row
indices to full owner epochs. The player-only path requires empty membership.

CPU x86/x64 packet, process/receipt and independent manifest tests pass;
the actual GPU lookup rejects omitted/invalid indices and supports row0 and
full32-bit IDs. These are component results. Packaged common-camera ownership
capture, cohort native insertion and sponsor additive/replacement checkout
are not yet qualified. Do not advertise full UE scene support.

### Cohort component evidence update - November24

Private UE v2 now passes packaged two-owner GPU/native insertion in both
configurations; Shipping member replacement, omitted-first and dead receiver
also pass. Six synthetic shared-FCA owners pass. Native/source ABI unchanged.
This is component evidence; live mixed-model qualification remains open.
See current HANDOFF and November24 multi-ship run record.

### November27 UE consumer qualification update

No ABI or renderer connection change. Existing UE private cohort output now
has standalone mixed FCA/KFF and128owner evidence, with retained shared
geometry and delayed newcomer admission. Public D3D9/source formats remain
unchanged. Integrated cohort lifecycle/provenance/performance and sponsor
checkout remain open; see November27 cohort run record and current HANDOFF.

### December3 cohort provenance and lifecycle findings

No source/native ABI change. The completed native cohort triplet now passes
an independent source-space CPU reference, including changed poses and stale
image rejection. Exact frozen ticket membership remains required even when
newer mutable observations arrive. Actual native target-notice recreation
advances device+target; UE restart/retirement compatibility there remains open.
See December3 lifecycle/provenance run record; no live resize claim.

### December4 native consumer recreation

Actual native receiver recreation advances device+target together and now
qualifies standalone through UE's existing retirement exchange at1600x900.
The device label here describes the game-side consumer generation. Same-session
forward-only labels, complete GPU/native lease drain and exact extent/slot epoch
checks remain required; physical UE GPU loss remains terminal. Native/source ABI
unchanged. No claim of live resize. See December4 UE cohort run record.

### December6 UE cohort additive mode

The existing native gate permits explicit additive+cohort mode with the gate on
and replacement off. M1StartW no longer rejects that combination; conflicting
additive/replacement or gate-off combinations still reject. Capture/coordinator
ordering is unchanged; a commit in additive mode never zeroes original polygon
counts. Actual component startup-boundary and two-owner primary/secondary tests
pass, but live hook installation remains sponsor checkout. UE capture readiness
uses public deferred updates independently of the preview viewport. No ABI change.

### December6 diagnostic admission extension (not an authorization interface)

Explicit development checkout may enable SFC_NATIVE_GATE_DIAGNOSTICS. NGD1
metadata occupies the existing56reserved recovery bytes in the native gate
Header, offsets200..255. Native gate version1, sizes, tickets, callbacks and
renderer-neutral source data are unchanged. Old consumers ignore these bytes.
Counters distinguish hook eligibility, exported Acquire dispatch and receiver
prefilters from the later wait-request counter. They are guarded/best-effort,
can drop on contention, and never authorize image insertion or suppression.
Normal production mode leaves this extension inactive. See live gate admission
run record and DIAGNOSTICS for exact fields/masks and missing live evidence.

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
Geometry and texture identity do not change on UI layout changes. The queue depth and Remix policy remain unchanged.

UE cohort replacement sets `SFC_NATIVE_UE_ADAPTIVE=1` with ExtraFrame. The two previously reserved header words at offsets 104 and 108 hold the enable flag and a delivery estimate in microseconds. Ticket validation uses the same absolute deadline for every owner, between 33.33 and 40 ms. A wake never renews it. The upper 16 record flag bits report the budget in microseconds when enabled. Strict, additive and other consumers retain fixed timing. The shared sizes are unchanged. Rebuild the capture and return components together. [Timing and diagnostics](runs/2026-12-26-player-timing.md)

On a consecutive frame of the same generation, a timeout without a ready timestamp preserves the last delivery estimate. A missing measurement cannot establish that delivery was fast. Frame gaps, generation changes and invalid samples still reset the estimate. This affects only selection of the next budget within the existing bounds.

If the UE source reader cannot sample a previously active owner coherently, it retries that slot once immediately. The cached identity only qualifies the retry. A second failed read contributes no row. A coherent replacement or retirement is processed normally. Native membership, frame identity, deadlines and fallback rules remain unchanged. [Timed offscreen diagnostic](DIAGNOSTICS.md#ue-gameplay-window).

Shipping/Development menu/UI fixtures and combined native-resize qualification are
recorded in [dynamic viewport evidence](runs/2026-12-06-codex-ue-dynamic-viewport.md).
These are standalone GPU/native insertion results; live SFC menu/HUD acceptance
remains open. Earlier dated version2 observations above are historical.

## December6 - Explicit multi-ship UE replacement checkout

`tools/ue_wrapper/start_cohort_replacement_session.cmd` explicitly selects the
existing zero-offset cohort path. The player-only replacement and offset additive
commands remain separate. Completed rendered membership alone authorizes member
mesh suppression after native commit; unsupported/unready members stay native.
The development launcher requires a separate hash/build-bound clean cohort
replacement receipt and registers its exact qualified recovery transaction.

This adds no source/native/D3D9 wire field, submission API, renderer conversion,
appearance change, timing policy or output pool. Standalone Shipping six-owner
GPU/native qualification passes; sponsor live replacement acceptance remains open.
[Implementation, tests and command](runs/2026-12-06-codex-ue-cohort-replacement-launcher.md).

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

[Implementation and qualification](runs/2026-12-07-codex-ue-asset-isolation.md).

### UE source retention policy (December7 clarification)

UE source consumers retain shared assets/images on demand with no default aggregate
cache byte ceiling. Startup fields image_session_bytes/source_session_bytes use
zero for unrestricted aggregate retention; positive values explicitly opt into a
restricted deployment. These fields are local consumer policy, not an AST1 wire
change or an allocation promise. Per-transfer, scratch and hardware constraints
remain separate. See [UE source contract](contracts/UE_SOURCE.md).

### Optional UE appearance profile — December8

UE-only launch configuration is independent of the neutral source and D3D9/Remix
wire. The frontend uses SFC_UE_APPEARANCE_PROFILE plus explicit --appearance-profile
at the development launcher; SourceService validates/freezes the profile and passes
-SFCAppearance to the existing UE child. Version1 has57strict typed fields. Profiles
are immutable per session and never parsed from native capture/render callbacks.

Lit mode interprets original diffuse images as sRGB and emits display-encoded SDR
final colour in the existing BGRA8 UNORM output; no-profile/Reference preserves
original-colour byte fidelity. Depth and numeric owner capture remain independent
linear data. Source frame/session/revision, projection, UVs, geometry, resource
identity and exact native suppression/provenance rules are unchanged. Appearance
is backend interpretation, not recovered SFC material/light state. No automatic
SFC or weapon-light following is claimed for the manual calibration rig.
[Guide](UE_APPEARANCE.md); [implementation/evidence](runs/2026-12-08-codex-ue-appearance-window.md).


## UE backend live appearance

Session-scoped appearance control is separate from neutral assets, source frames and native output. See [live contract](contracts/UE_APPEARANCE_LIVE.md).


### UE calibration comparison (live, backend-specific)

The private UE export uses the former reserved word following slot for a signed camera-space X offset (float). Replacement requires zero. Comparison requires finite negative X. Native cohort store v3 carries this shift as a double before the manifest checksum, using eight bytes of cell padding. Store offsets and source poses stay fixed. Build producer, receiver and component together. The read-only statistics decoder also accepts v2.

The upstream source DLL data stays unchanged. Opt-in UE output uses private Comparison16 and checksummed native descriptor version3 to retain original meshes for that committed image. Native commit result Displayed8 is cached per owner/frame for both lists; Inserted2 retains replacement semantics. Calibration GUI comparison/separation updates are independent controls, not source identity or an unqualified suppression flag. See [UE output contract](contracts/UE_OUTPUT.md#calibration-comparison-disposition). This is not a public renderer-neutral SDK extension.

UE calibration now supports native per-light ray-traced shadows via the existing appearance control channel. It is a UE backend rendering option, not new captured SFC light data. Source identity, output geometry/depth/owner contracts and D3D9 submission behavior are unchanged. See docs/contracts/UE_APPEARANCE_LIVE.md.

UE live appearance adds optional global r.RayTracing.NormalBias (backend field raytracing_normal_bias, category32, default0.01 for native-scale detail). It is a renderer tolerance, not recovered SFC data or a source-unit conversion. No source/output ABI changes. See docs/contracts/UE_APPEARANCE_LIVE.md.

UE now applies a backend-only metric conversion from the sponsor's FCA reference:
15.897722721099854 native units =305m. Geometry, translations, projection distances
and light lengths convert together; original source records and relative ship sizes
remain unchanged. Private UE export v4 carries raw centimeter depth and rejects old
unit versions. Its receiver restores source-projection native depth before insertion;
the renderer-neutral DLL, ordinary D3D9/Remix path and normalized native output
contracts are unchanged. See docs/contracts/UE_EXPORT.md and the metric-scale run.

UE backend calibration exposes native RT culling mode/radius/angle and per-light
Directional movable raster-shadow distance via the existing live appearance
channel/masks. Defaults preserve current participation; source records, owner
eligibility/lifetime, frame matching and normalized output are unchanged. This is
not a new neutral DLL payload or a D3D9/Remix setting. The reported zoom-dependent
shadow loss remains unproven; culling0 permits a direct gameplay comparison.


December9 isolates the UE final directional-lighting fade: it uses global native
r.Shadow.UnbuiltWholeSceneDynamicShadowRadius even for RT, with200000cm cutoff.
UE now converts this remaining range and exposes it live, independently of instance
culling. Source DLL/frame identity, D3D9/Remix, geometry and normalized native
colour/depth/owner contracts remain unchanged. Static/live old/new-radius sweeps
reproduce and correct the cutoff; sponsor gameplay acceptance remains next.


### UE adapter original-map emission (December9)

The neutral upstream interface already exposes active group flags, original
secondary resource/hash association and original pixels. UE DefinitionPublisher
now carries optional original-secondary payloads under explicit
active-secondary-original.v1 policy; the native UE loader binds them per group
to Emissive Color. Source role evidence is preserved, including UNPROVEN. This
does not change D3D9 submission, neutral wire, native insertion/depth/owner output
or resource epochs. Optional missing emission retains base rendering.

Independent live emissive_* settings reuse UE appearance material updates; no
source/graphics callback, refresh cap or new image processing. Bloom/GI remain
separate/unimplemented. qualify_illumination.py is development-only pixel and
missing-resource qualification, never imported by normal play. See
[UE source](contracts/UE_SOURCE.md) and [appearance live](contracts/UE_APPEARANCE_LIVE.md).

### UE bloom coverage gap — diagnostic, not a new interface

December9 actual shared-GPU receiver/native-compositor probe confirms postprocess
RGB outside physical depth/owner coverage is preserved upstream but intentionally
dropped at native surface insertion. Original source and D3D9 interfaces are
unchanged. No supported additive-radiance mode exists in the current return.
A separate glow contribution is proposed, not implemented; session/frame matching,
GPU leases and physical coverage remain mandatory. Normal receiver is byte-
identical with the probe macro absent; native bloom remains disabled in normal
appearance. [Owning output contract](contracts/UE_OUTPUT.md),
[evidence](runs/2026-12-09-codex-ue-bloom-return.md).

## UE glow support boundary

Glow remains unsupported; no neutral scene or public wire extension. Native
visibility is missing upstream of bloom. See [UE output contract](contracts/UE_OUTPUT.md#glow-candidate-boundary-december-9) and the December 9 glow candidate run.

## UE-native indirect-lighting interpretation

Live, optional UE adapter settings now select native Lumen hardware GI/reflections
under the existing appearance channel. This adds no renderer-neutral source
payload and no new D3D9/native-return wire or lease. Original source geometry,
images and units are unchanged; only UE-retained scene geometry contributes.
Native surface-depth/owner semantics are preserved. This is standalone-qualified
and awaiting sponsor gameplay acceptance; bloom remains parked. See
[appearance contract](contracts/UE_APPEARANCE_LIVE.md#gireflection-fields) and
[GPU evidence](runs/2026-12-09-codex-ue-gi-reflections.md).

## UE capture history ownership

Color capture exclusively owns its persistent Lumen/lighting view state. The
existing depth and owner passes reuse one separate component/view state, attached
at the same pose and synchronized to current projection, clipping distance,
selection and target extent. Owner postprocess requires a persistent numeric
view state; its lighting/GI/reflection/RT are disabled. Numeric state cannot reuse
or reset color history. Both components and their target references retire with
the owning world/camera. Existing color/depth/owner formats, source ticket,
resource epochs, GPU completion and leases are unchanged; no extra normal pass,
wait or queue. Stationary Sky Light/Lumen regression and viewport/resize/native
coverage pass; sponsor gameplay confirmation remains pending. See
[history investigation](runs/2026-12-09-codex-ue-lumen-skylight-ripple.md).

### UE appearance: ray-traced emission interpretation (December9)

Adapter-only optional emissive_raytraced_multiplier defaults1, live MID scalar;
original neutral image/association/UV and source-interface records unchanged.
Native UE RayTracingQualitySwitchReplace separates primary-camera map emission
from ray contribution. It affects Lumen GI and reflections, not GI alone. No
D3D9/UE source/output ABI or insertion-lifetime change. See
[appearance contract](contracts/UE_APPEARANCE_LIVE.md#ray-traced-emission-scaling).

### UE native Final Gather Quality (December9)

Adapter appearance adds optional lumen_final_gather_quality, default1, live
capture-settings update. It maps directly to UE's native postprocess property;
source images/geometry/camera, D3D9-neutral interface and UE output ABI unchanged.
Quality does not authorize different tickets or deadlines. See
[appearance contract](contracts/UE_APPEARANCE_LIVE.md#final-gather-quality).

### Diagnostic-only UE Lumen history reader (December9)

SFCBridgeDiagnostics is explicitly loaded only by a bounded development probe;
normal source capture, D3D9/UE input/output, replacement authorization and shared
resource leases are unchanged. Public IModule interface accepts the color
capture ViewState for synchronous read-only GPU observation. Renderer-private
knowledge stays inside that module, pinned to UE5.8.4; it is not the neutral DLL
consumer API. Capture/module/reference lifetimes drain before fixture shutdown;
no observer callback or wait enters normal play. See
[diagnostic procedure](DIAGNOSTICS.md#actual-lumen-history-development-only).

### UE consumer of original transient-light bank

The upstream source bank now has backend-neutral Python and C++ readers;
`SourceReader.snapshot(include_lights=True)` is the independent inspection seam.
UE consumes the same native source-frame light state directly, without routing
it through Remix's encoded-light packet. Original position/RGB/range/type and
raw records stay available to other adapters. Physical units, weapon-owner and
shape attribution remain unknown. D3D9 remains the separate Remix submission
backend; no new public SDK stability claim or visible weapon replacement is made.
See [source contract](contracts/UE_SOURCE.md#game-driven-transient-lights).

### Original damage state and reusable mapping

Live/source-capable: version3's existing per-row five-word damage record is now
consumed independently by Python and C++/UE, preserving scalar bits, source
family and owner/revision identity. Repairs are direct source-state changes.
Optional-invalid damage is ignored locally; mandatory frame integrity and pose
association are unchanged. Native polygon-normal projection is an optional
separate corner attribute, never a replacement for original UVs. Original resource
family/name associations are carried in a source-resource manifest. UE-specific
alpha interpretation, texture decoding and per-owner opaque material instances
remain downstream of that interface. No new stable SDK or native wire revision.

Diagnostic-only: the damage checkout retains bounded source transitions, source
weapon-light changes, applied UE tier changes and existing native timing/fallback
records. No normal callback loads diagnostic orchestration or reads back pixels.
See [source contract](contracts/UE_SOURCE.md#reversible-original-damage) and
[qualification](runs/2026-12-10-codex-ue-damage-repair.md).

UE damage visual interpolation is adapter-local:150ms cached per-owner tier
weights, no change to native five-word state or source lifetime/frame matching.
Custom Primitive Data indices0..3 are private UE implementation, not DLL/SDK
fields. Editor MCP damage/orbit tools are development-only, outside the public
rendering interface. See docs/contracts/UE_SOURCE.md and docs/UE_MCP.md.

### UE break-piece consumer (December10)

UE's explicit destruction checkout now reuses the existing indexed break source
and matching cohort insertion. Qualified per-binding original piece metadata is
preserved through neutral SourceReader/definition publication, not copied from
shared content. Session+child owner epoch owns live lifetime; parent retirement
is independent. Native production metadata has no visual-lifetime epoch: the UE
facade reports visual_epoch=null and retains raw visual_identity separately.
This is not a new SDK field or an invented visual epoch. Original simulation poses,
retirement rows, native indexed-list qualification, tickets and GPU leases are
unchanged. Unknown/unready pieces retain native drawing. Current contract and
qualification scope: [UE source](contracts/UE_SOURCE.md#live-break-piece-bridge--december10)
and [run](runs/2026-12-10-codex-ue-break-lifecycle.md). Live gameplay acceptance pending.

### UE damage tuning / UI follow-up (post-stream qualified)

New optional damage feather, fade duration and damage-SI gain live solely in the
UE appearance profile/adapter. No new source geometry/state, D3D9 connection,
shared ticket or output version. Private appearance change bit64 marks duration;
feather stays launch-time, damage gain updates material parameters. Existing
setting keys/values are preserved by UI-only category grouping. Compilation, CPU/GUI/native automation and actual GPU/native-return checks pass
after stream completion; qualified package active. Untimed appearance calibration
now enables accepted damage without diagnostic capture.
[Verification](runs/2026-12-10-codex-damage-tuning-ui.md).

UE-only feather refinement: optional transparent-start percentage joins the
existing opaque-stop percentage in one UI range control. Launch-time adapter alpha
only, no source/output wire or D3D9 connection changes. Both endpoints validated
and live-locked; original assets/state and saved stop values preserved. Actual
0→5/2→7mask/native qualification: [run](runs/2026-12-10-codex-feather-range.md).

UE-only damage roughness now derives shared linear maps in the existing launch
worker from original damage RGB. Optional colour controls/preview alter no D3D9
connection, neutral source image/state, ticket, output generation or lifecycle.
Existing damage weights mask/fade/repair roughness independently from intact hull.
No new callback or per-frame CPU image work. [Evidence](runs/2026-12-10-codex-damage-roughness.md).

### Indexed break packets over negotiated source streaming (December11)

The normal AST1 source transport now carries the existing indexed break packet
and sfc.break.piece.v1 resource/partition metadata instead of rejecting that variant.
Original fixed piece mesh is selected independently of allocated intact-budget
scratch; owner/checksum/resource associations remain original. Legacy and stream
use one serializer, and final ACK still owns release. This fixes the upstream DLL
connection used by UE and independent consumers; no D3D9/UE output version or new
renderer-specific source field. Existing native fallback/commit and appearance
remain unchanged. Eight saved packets from two parents verified through the
actual native worker/mapping/assembler; four shared shapes then qualify through
negotiated UE/native insertion. Live destruction acceptance still pending.
[Contract](contracts/UE_SOURCE.md) · [evidence](runs/2026-12-11-codex-break-streaming-fix.md).

### Optional native fixed-heavy break damage (December11)

Indexed break resource references may include `sfc.break.damage.v1` selection:
child owner epoch, original family0..2 and fixed level2. Existing optional mesh
header27..29 carries original whole-model mapping bounds. This is source semantics,
not UE health inference; existing per-frame five-word health and output contracts
are unchanged. Neutral consumers receive original UV0/images plus separate mapped
damage UVs and per-binding selection. Old/malformed optional data leaves base
geometry usable. Geometry sharing does not share owner selection. The UE adapter
reuses current feather/roughness/SI controls. [Source contract](contracts/UE_SOURCE.md)
and [verification](runs/2026-12-11-codex-break-damage-fix.md).

### Optional integrated performance observation — December11

Development-only fleet launcher adds read-only Windows/NVML1Hz sampling in an
isolated process. No new interface field, callback, native/D3D9/UE rendering mode,
GPU resource or timing policy. Existing native frame/fallback records remain timing
authority; GPU utilization/VRAM are whole-device samples including background apps.
Normal play does not import the tool. [Procedure and limits](DIAGNOSTICS.md#large-fleet-performance-checkout--opt-in-december11).

### Simultaneous supported break lifetime — December11 acceptance

Existing capture-first indexed source and native output contract now has sponsor
acceptance for2FCAparents/8movingheavy-damaged pieces sharing4assets. Childsession/
owner lifetime and perbinding provenance remain independent; no new wire/API or
visualtoken invented. Bothretire; originals stop beforechildren;zeroinvalid/partial
output. Twoisolated arrivalmisses retain existingnativefallback. Nativev1visualepoch
absence and remainingcloak/formation coverage stay disclosed,not silently qualified.
[Closeout record](runs/2026-12-11-codex-ship-closeout.md).

### December11 final-review boundary

Cloak now has sponsor functional compatibility acceptance; exact UE/native
contribution is unmeasured. No new transparency API is claimed. The accepted
indexed break connection remains enabled by explicit break/performance checkout
only: normal untimed calibration still disables source capture and decoding.
That activation omission must be corrected before claiming everyday integrated
ship lifecycle. No interface/payload or runtime behavior changed in this review.
[Final matrix and commit blockers](runs/2026-12-11-codex-ship-closeout.md).

### Normal untimed activation resolved — December11

Everyday UE appearance launch now enables the already-qualified indexed break
source/decoder alongside damage. No source/output wire, GPU ownership or timing
change. Diagnostics/recording remain OFF and duration stays untimed. The earlier
normal-entry activation omission is resolved. Actual normal native IPC decode/ACK
verified; accepted GPU/gameplay destruction reused without claiming a new live run.
[Evidence](runs/2026-12-11-codex-normal-break-activation.md).

### Optional UE damage projection — December 11

No native DLL, source transport, D3D9 or GPU-return payload changes. The UE
consumer optionally adds binding-qualified artistic rest-frame metadata to its
existing local definition. Source positions, UVs, original images and damage
state remain reusable and unchanged for other consumers. Session/root-owner
qualification and per-binding fallback are described in the
[UE source contract](contracts/UE_SOURCE.md#optional-ue-damage-rest-interpretation--december-11).
The default remains SFC-derived; optional renderer appearance is not a new source
capability claim.

[Volumetric damage evidence](runs/2026-12-11-codex-volumetric-damage.md) uses the existing UE frame and source severity unchanged.

Surface stamps adds no native/D3D9 payload. The UE adapter's optional
[surface mapping](contracts/UE_SOURCE.md#optional-surface-stamp-interpretation--december-11)
reuses existing source geometry, damage state, images and output transfer.

## Deferred UE Surface binding notifications — December 11

Implementation under qualification. The source-native scene layout/version,
asset descriptor, source revision and ACK are unchanged. For the opt-in Surface
stamps consumer, the single producer may advance an existing catalogue slot's
even guard (2→4) only while its descriptor stays byte-identical. This announces
an atomically published `<content>-<owner>-<revision>.surface.json` beside the
canonical base definition. It is not a new asset, suppression authorization or
frame output. Old readers safely retain the base and ignore this enhancement.

UE scans guards nonblockingly, loads sidecars on existing preparation workers,
and verifies session/PID/owner/revision/model/source/content/packet/raw geometry
against the retained binding. It creates a linear nearest-clamp float4 map of
source-corner atlas UV/region and updates only the binding's materials. Mesh,
BLAS, source UV0/UV1, camera/pose and native presentation stay retained. Optional
failures/stale updates do not reject an otherwise admitted ship. Stop cancels
and drains owned workers before their resources disappear. No callback file I/O
or wait; diagnostic readbacks and timestamps remain development-only.

[Current evidence](runs/2026-12-11-codex-deferred-damage-startup.md).

### Prepared damage and breakup lighting in UE

The optional [v2 damage library](DAMAGE_ATLAS.md) operates after base publication.
The UE adapter verifies the model, geometry level, family and layout inputs.
It stages immutable corner coordinates, a lookup and optional artwork planes.
Owner, revision and source identity still govern delivery. Qualified fragments
can carry the staged parent layout in their initial definition. The poller selects
candidates by parent epoch. The worker requires a unique piece range and ordered
geometry match. Missing or ambiguous matches retain deferred checks and ordinary
fallback. Each binding keeps its owner’s selected variant across geometry reuse.

The optional UE parent surface field `ue_break_preload` lists content digests.
Each session-local .warm file describes geometry and materials. Its image pack
may name the retained parent content. No entry creates a source owner or draw.
A live piece must still pass normal source admission. Its exact content determines
reuse and its owner determines damage. No change to the game DLL or wire layout.

Optional breakup lighting starts on the first renderable linked fragment.
A parent-scoped clock advances with sibling motion. Stationary debris can
therefore hold a phase. Only hull emission changes, independently of damage
heat. Neither feature adds a native packet field or changes GPU return timing.
See [breakup evidence and limits](runs/2026-12-16-codex-break-illumination.md).

The normal UE adapter now reuses the existing verified native FNV checksum
functions and retains an anchor-prioritized definition queue across unchanged
source frames. This changes neither source packet bytes nor native/D3D9 payloads,
source ownership, suppression authorization or GPU completion matching. The
validated sealed anchor/revision are additive fields in the Python source
snapshot. Offline/default frame consumers retain their former checksum path.
Negotiated intact mesh budgets survive enabling break observation; indexed-piece
qualification is unchanged. See [UE source contract](contracts/UE_SOURCE.md#existing-checksum-acceleration-and-definition-scheduling--december-11)
and [startup evidence](runs/2026-12-11-codex-ue-model-load-cpu.md).

Preparation may now retain an earlier validated owner observation until its
asset arrives; this is adapter preparation metadata, never a fresh source frame
or pose substitution. UE-only base prioritization and retained-texture read
reuse do not modify this interface, its ACKs or output matching. See the
[preparation contract](contracts/UE_SOURCE.md#preparation-observations-and-retained-image-reuse--december-11).

UE-only surface coverage fitting now uses content-qualified original-art
footprints on its optional worker. This changes no shared DLL/D3D9 packet or
source UVs, frame/owner matching, output leases or suppression. Initial base
admission does not wait for it. See [source lifecycle](contracts/UE_SOURCE.md#artwork-aware-optional-surface-preparation--december-11).

Bounded UE-only alternate-position scar packing reuses the existing per-corner
Surface map payload and optional notification lifecycle. No shared DLL or D3D9
extension; physical source geometry, images and UVs remain unchanged.
[Backend-only details](runs/2026-12-12-codex-damage-packing.md).

The offline painting-skin experiment is diagnostic-only. Its source-face IDs,
barycentric correspondence and CPU piecewise lookup are not new public payloads
or native admission capabilities. No original geometry/UVs, DLL/D3D9 contract,
frame matching or completed-output handling changes. Whole-FCA geometry and
exact live transfer remain unqualified; see [offline proof](runs/2026-12-12-codex-fca-wrap-proof.md).

### Optional prepared UE inputs — December 19

The [prepared generation](contracts/UE_ENHANCEMENTS.md) is local to the UE
consumer. The scene worker still validates live content and owner identity
before substituting predecoded arrays. Neither packet layout, acknowledgment
order, timing, shared GPU resources nor suppression rules change.

The local `damage-source.json` can carry `prepared` with schema
`sfc.damage-prepared.v1`, an object directory and an optional table
`channels` indexed by source pair and role. Each record carries source and
object SHA-256, dimensions and the applicable baked options. The UE worker
checks each channel against original input and options before use. An omitted
or mismatched record uses original conversion for just that channel. Optional
qualification output reports `prepared_channels`, `generated_channels`
and `damage_hashes`. These diagnostics do not alter native frame data.

## UE prepared storage compatibility

[Compact player storage](contracts/UE_ENHANCEMENTS.md#compact-player-storage) changes disk records only. UE still receives BGRA roughness. The game and renderer transport formats are unchanged.

## UE spatial sampling

The UE cohort launch fixes SFC_UE_SHIP_SCALE to 100, 125, 150 or 200 for the entire session. Absent defaults to 100. Native ticket, viewport, resource lifetime and projection remain in SFC pixels. Each paired GPU plane uses ceil(native extent × scale / 100) pixels and the scaled viewport origin uses floor. The native compositor addresses the same colour, depth and owner texel per hardware sample with integer sixteenths. Unexpected shapes fail admission. The single-sample native path remains available. The inspector has its own display scaling and does not exercise the SFC depth compositor. See [qualification](runs/2026-12-21-ship-quality.md).

### Triangle coverage, December 22

The replacement-only UE session reads `quality_aa` from the launch snapshot. Off (also missing) retains the ordinary compositor. Triangle coverage opts in through `SFC_UE_TRIANGLE_COVERAGE`. It does not change the colour/depth/owner wire formats. An optional per-content mapping supplies immutable indexed positions. The name carries process ID, content hash and session suffix. [Python publisher](../src/rendering/ue/triangle_geometry.py) and [native reader](../tools/remix_runtime/ship_triangle_geometry.h) agree on the common header plus PID, position and index counts, CRC32 and content ID. The ordinary ticket still determines owner, revision, view, projection, pose and lifetime.

At the real viewport, rasterize eight visibility samples with depth and slot IDs. Use a straight colour donor with matching owner and compatible projected depth. Preserve unaffected samples and write the visible depth once before subsequent SFC draws. If a sample lacks a safe donor, keep the original tuple or a clear sample. Unsupported, incomplete or shifted-comparison passes use the coherent standard path. A failed base admission leaves native drawing in place. Previously reserved cohort diagnostics count triangle draws, bypasses and initialization errors. The single-model inspector preview does not exercise the game lease or overlay order.

### Internal SMAA, December 22

The optional field `quality_interior_aa` selects Off (also absent), Adaptive or Bends only. The UE session passes `SFC_UE_INTERIOR_AA` as 0, 1 or 2 respectively and forces 0 outside replacement. The [D3D11 pass](../tools/remix_runtime/ship_interior_aa.h) processes colour before composition using the matched depth, projection and owner samples. It keeps the existing visibility, depth, slot identities, native overlays and fallback decisions. Triangle coverage remains independent. The compiled receiver includes the shaders and lookup tables. This adds no required fields to the public scene or texture payloads. [Integration evidence](runs/2026-12-22-internal-smaa.md#integration-checks). The launch values initialize the receiver. During a live replacement session, [AA controls](contracts/UE_APPEARANCE_LIVE.md#live-ship-aa) at offsets 52 and 56 select and acknowledge both modes together across all owners of one output. Indexed geometry can be published while coverage is off.

At 200% with Adaptive and 8× Geometry AA active, the final resolve may bind original colour from the same sealed frame at private shader slot t5 alongside filtered colour. The depth blend requires a valid local fit and full same-owner coverage. Otherwise the existing resolve applies. This adds no public field or shared surface and leaves depth and coverage intact.

### Offline AA qualification, December 22

The [indexed coverage and SMAA comparison](runs/2026-12-22-ship-aa.md) defines no new public interface. The private replay pairs the existing colour, owner and depth resources with projected geometry and per-instance transforms supplied by a fixture. The shipping receiver has no permission to substitute an approximate pose or unrelated surface, change coverage twice or suppress native drawing on a missing pair. An unsupported colour filter may only bypass to a valid coherent triplet. An invalid triplet retains native drawing. The inspector’s final colour alone cannot validate an owner-aware filter.
