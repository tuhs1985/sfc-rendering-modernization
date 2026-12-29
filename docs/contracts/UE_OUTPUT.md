# UE output contract v1

Current qualification (December7): intact-ship multi-ship insertion is complete
on reconciled CPU/GPU and copied-game evidence, including shared/late owners,
mission transitions, dynamic viewport and exact native suppression. See the
[acceptance map](../runs/2026-12-07-codex-ue-multi-ship-closeout.md). Dated pending
statements below are historical; this is not full UE feature parity or SDK release.
Normal early game exit uses process-exit reclamation; live in-process unload is
a distinct outcome and is not claimed from controller exit8.

Experimental backend contract. This record covers the descriptor and lease
state machine in `src/rendering/ue/ue_output_contract.h` and
`ue_output_leases.h`. The one-shot comparator uses explicit process arguments.
The [raw paired-export protocol](UE_EXPORT.md) now qualifies persistent UE-to-
D3D11 exchange before normalization. The explicit UE game-pool adapter now
publishes independently qualified normalized output into the existing pool;
this is not current suppression authorization.

The descriptor is 280 bytes under x86 and x64. It carries 128-bit session
identity, asset content, owner epoch, revision, source frame and sequence,
camera/pose and cohort hashes, activation, device and target generations,
output sequence, resource/slot epochs, peer PIDs, adapter LUID, dimensions,
64-bit producer-owned NT texture/fence handles, completion values and formats.
Export width/height are distinct from the full native target width/height.
Explicit viewport x/y place the image without changing its captured projection.
Admission rejects overflow, clipping and a changed viewport on an existing lease.

Live admission requires explicit source frame and sequence. Replay descriptors
require explicit diagnostic admission and cannot enter the default live path.
Do not fill absent native fields with guessed values.

The producer owns its NT handles. A named, current-user-only session mapping
will carry descriptors. The receiver duplicates them from the exact expected
producer process. Opening a numeric handle in another process directly is invalid.
Compare actual LUID and opened descriptors. Native game-pool handles retain their
existing 32-bit constraints. Normalize into that pool instead of truncating the
64-bit producer handles.

Colour uses B8G8R8A8_UNORM. Native depth and owner coverage use R32_FLOAT, with
owner bits copied by `asfloat(owner)`. Source linear depth requires conversion
through the original projection. UE raw export v4 supplies centimeter depth;
the UE receiver converts the projection's distance numerator with the pinned
FCA unit factor, preserving original P22/P23 for source admission. The resulting
native depth and this normalized contract remain unchanged.
The native empty-depth sentinel is -1234.

## Lease behavior

There are two slots. Publish only an idle slot, with a new slot epoch. Validate
the full source identity against the expected transaction, then compare the
resource descriptor against the admitted lease. Keep GPU objects until release.

Publication does not imply GPU completion. Acquire requires the producer fence
to have reached the ticket's value. Release requires both a matching receipt
and the consumer fence to have reached its value. A later GPU timeline value
completes earlier work. UINT64_MAX indicates device removal and cannot qualify
completion. Shared fence values increase across both slots.

Stop prevents new publications/acquisitions and retires outstanding slots.
An unacquired slot can cancel only after its producer write completes.
An acquired slot still needs its matching completed read. A lost acknowledgement
keeps that generation retired. A new epoch cannot reuse those resources early.

Budget calculations cover two UE source planes, four export planes, four
normalization planes and six native game-pool planes, at four bytes each.
The conservative total is 64 bytes per full-target pixel against the existing 128 MiB cap.
Diagnostic readback staging is additional and requires separate reservation.

`ue_output_normalizer.h` can draw directly into caller-owned native-format
targets. It creates shader/views once on resource admission and updates only
constants per frame. Colour, physical depth and packed owner coverage are written
in one draw. Margins are cleared, and opaque black retains valid coverage.
It owns no image allocations, waits, readback or file access. The caller must
hold input leases and qualify GPU completion before publishing the destination.
The receiver now uses this helper directly against existing native game-pool
targets when explicitly enabled; the default standalone path is unchanged.

## Verification

The x86/x64 fixture sends 27 valid/invalid descriptors to actual child processes,
preserving handles above UINT32_MAX. It exercises wrong sessions, owners, assets,
revisions, frames, camera/cohort identity, peer processes, LUIDs, generations,
formats/bounds, and diagnostic versus live admission.

In-process lease tests cover matching/stale acknowledgements, stopped pools,
two slots, shared-fence monotonicity, resource reuse and generation rejection.
These are state-machine checks. The [actual GPU experiment](../runs/2026-11-22-codex-ue-actual-gpu-output.md)
separately establishes UE-to-D3D11 resource sharing and GPU fences.
The later [persistent adapter](UE_EXPORT.md) qualifies actual UE publication,
two-slot GPU reuse, target-generation retirement, receiver failures and
cancellation during a read in both packaged configurations. Its normalized
outputs remain private by default. The later explicit native-pool adapter is
qualified below; native presentation still remains required for insertion.

The separate Windows GPU fixture now reuses two real slots over twelve changing
frames, forcing both occupied before a delayed consumer acknowledges either.
Its early-disconnect case retains unacknowledged output. This earlier fixture
is distinct from the later persistent UE test. The normalization fixture separately checks 17,974,164
GPU pixel values across odd dimensions, the historical 1280×360 case and a
1720×1020 tactical image at 200,30 in a 1920×1080 target. It recreates targets
while retaining the normalizer, with changing frames, margins and exact bits.

## Native pool adapter — November 23

The native-pool contract defines independent source/target admission and legacy
metadata mapping. The writer owns one late source binding and delegates
resources, reservation, publication and retirement to existing GameOutputWriter.
The receiver's --game-pool is default-off and rejects original-mesh replacement
authorization for this additive increment. GPU completion precedes READY;
native read leases remain independently owned. No additional output queue,
image surfaces or deadline are introduced.

Actual packaged UE/x64 receiver/x86 consumer tests and exact native resize,
held-slot and GPU-fence checks pass. See [boundary evidence](../runs/2026-11-23-codex-ue-native-game-pool.md).
Standalone read-completion event pacing and diagnostic readbacks are test-only.
Live native insertion and suppression are not established by these checks.

The final adapter cohort identity is the complete sealed native-frame checksum,
matching the existing native gate ticket; original camera/pose is checked
independently. A same-pose/different-seal fixture is rejected. The optional
additive native hook policy can commit output without zeroing either original
list. Actual hook checks pass; live insertion is still unqualified.

## Native-target pixel layout and additive gate — November 23

The existing native Pool now admits version 3 (legacy camera-surface pixels) or
version 4 (full native-target pixels). Version 4 requires NativePixelsFlag=2 in
reserved[2]; CohortFlag=1 remains independent. Version 3 forbids the new flag;
unknown flags and inconsistent versions are rejected before resource import.
Pool size stays 576 bytes, with the same two slots and metadata. Old receivers
reject version 4. Rebuild both endpoints when adopting this extension.

UE's writer alone opts into version 4. Its normalizer already clears native
margins and places the tactical crop at the original viewport offset. The native
compositor samples these images one-to-one, clipped to the qualified viewport.
Legacy version 3 and the default compositor argument keep their current Remix
mapping. No second crop/scale, allocation, queue or synchronization is added.

The explicit additive UE component now joins the retained registry to this
output path. A unique configured F-CA selects the player fixture; original
source identity is unchanged by a fixed UE-only native-world offset. The existing
Acquire/Commit boundary inserts colour/depth before later native effects/text,
while the additive hook leaves both original mesh lists unchanged. This mode
forbids replacement and all-ship authorization. Readiness follows normalization
and GPU completion; native read leases remain distinct from UE export leases.

Both packages pass 60 consecutive standalone native coordinator commits with
zero post-start misses and correct native occlusion. This does not establish live
SFC insertion; the prepared default-off gameplay checkout remains required.
See [qualification and command](../runs/2026-11-23-codex-ue-additive-insertion.md).

### Live additive result

The sponsor checkout now confirms correct native depth. The gate commits all
2,270 requested transactions with no timeout/invalid/partial result; native
cleanup restores protected files/settings. There are 433 no-request frames,
which require separate eligibility analysis before claiming seamless replacement.
This is a live additive result only; suppression remains disabled.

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

## Asset reactivation without target recreation — November 24

Source-backed UE game output derives its opaque activation tag from
(uint64(owner_epoch)<<32)|revision. The receiver independently derives it from
native selection/catalogue before exact frame admission. Rebuild both endpoints;
earlier activation=1 semantics do not authorize this output. Neutral source
layouts and Remix remain unchanged.

A new player epoch needs positive old-owner retirement/recycled-slot evidence.
Visibility does not qualify. UE drains raw export slots; the receiver rebinds
only with both native output slots idle (native GPU read leases complete).
Busy skips; it does not wait or reuse unsafe resources. Matching target surfaces/
imports, device/target generation and monotonic output/fence/slot epochs remain
alive. Physical target changes keep the existing recreation handshake.

Historical pending-source-slots counts an unused legacy live input ring, not
UE work backlog. Native pool/gate occupancy remain meaningful; export occupancy
is not inferred from that legacy metric. Standalone lifecycle was qualified first; the live three-mission result below
now qualifies this fixture. [Record](../runs/2026-11-24-codex-ue-session-reactivation.md).

### Live reactivation result

Three in-process missions now pass: epochs/revisions2/2,5/5,6/6, 6,315 matching
commits/primary suppressions, no requested misses/invalid/partial/unmatched
suppression or interior no-request gaps within each committed mission interval.
Repeat FCA capture-to-commit is137.725/153.885ms versus3,232.922ms initially,
with identical content-reference reuse. Native pool<=2, gate<=1; no progressive
source age across missions. Cleanup/restoration passes. This is one-player
base-textured UE coverage; a cross-backend cache benchmark is not claimed.
[Record](../runs/2026-11-24-codex-ue-session-reactivation.md#three-live-missions-passed--november-24).


## Explicit UE cohort extension — November24 implementation

The generic normalized descriptor above remains v1/280bytes. Its paired raw
UE-private channel is now v2/320bytes; see [UE_EXPORT](UE_EXPORT.md). The
receiver separately enables native cohort mode; player-only mode still rejects
cohort flags. It independently samples the exact sealed source frame, current
owner epochs and immutable asset catalogue for each selected row, then builds
the existing native_cohort v2 manifest. An omitted scheduling anchor is valid;
an anchor is not permission to replace every owner.

The manifest is written through the existing upstream proof store before pool
reservation and its matching slot proof after actual GPU completion. Coverage
uses full owner bits from the frame-specific table, not a union labelled with
the anchor. Existing native acquisition/lease and capture-first suppression
rules remain authoritative. CPU contract and GPU lookup tests pass; packaged
multi-ship capture/insertion and live acceptance remain pending.

### Packaged ownership qualification - November24

Shipping/Development two-owner and Shipping six shared-FCA owner fixtures
pass actual native insertion/pixel checks. The internal stencil utility runs
at SceneColorAfterTonemapping, avoiding later processing of numeric IDs.
Omitted-first and dead receiver checks pass. Live cohort gameplay, mixed
models,lifecycle,100+ and full performance qualification remain open.

## November27 larger/mixed qualification

The unchanged private v2 output passes Shipping100shared/6mixed owners and
Development128mixed owners through actual GPU/native insertion. Native effect/
depth/text pixel comparisons pass; distinct owner regions were observed for
all128. Late KFF admission occurs after20existing FCA commits. This does not
close current-source pixel provenance, cohort target/lifetime changes or live
performance. See November27 cohort run record; normal budgets/slots unchanged.

## December3 frozen-source and final-pixel qualification

Completed cohort output is now independently compared against source geometry,
textures and exact model/view/projection/viewport: colour>99.3%, sampled owner/
depth100%; a deliberately substituted older image fails. Existing native
far/near effects/text comparisons also pass. Optional fixture-only --oracle
writes two bounded triplets; no normal-runtime recording or wire change.

A newer mutable owner revision does not itself invalidate a sealed in-flight
frame; native membership requires exact frame/sequence/hash/revision/model/
source. x86/x64 tests verify the old proof cannot authorize a changed ticket.
Retirement/recycled epoch still reject. Full integrated lifecycle remains open.

Historical December3 gap (resolved for standalone native recreation December4): native notices advance
both device/target labels; UE producer currently treats changed device as a
terminal generation. Previous generation-only fixture is not equivalent.
Do not claim resumed UE output across real resize or remove checks silently.
See December3 lifecycle/provenance run record.

## December4 native target recreation

Game-pool device labels identify the native consumer generation, not a physical
UE RHI device. Same-session forward native device+target/resource generations
use the existing export/native lease retirement exchange; new allocation waits
for retirement acknowledgement. Generic replay device changes and physical UE
GPU/fence failure remain terminal. No native ABI or synchronization-policy change.

Actual native receiver recreation, RGBA8/D32 8xMSAA1280x720->1600x900, passes
Shipping/Development with60complete frames/120member suppressions/six native
pixel checks, zero invalid/partial. Transition fallback is1frame Shipping and
3frames(longest2)Development. Live resize/driver reset are unqualified.
See [December4 record](../runs/2026-12-04-codex-ue-cohort-resize.md).

## December6 capture-owned render updates

Explicit native cohort mode disables the hidden primary 3D world view, retaining
manual colour/depth/owner captures and the Slate preview. Previous viewport state
is restored at EndPlay. Player-only/inspection defaults remain unchanged. Before
component/PSO/proxy admission, PrepareDiagnosticOwner/Cohort call public
UWorld::SendAllEndOfFrameUpdates, the same step CaptureScene uses before rendering.
This removes reliance on incidental primary-view updates without weakening exact
ticket or GPU completion/lease checks. SFCMainViewBaseline and SFCNoMainView
comparisons require explicit diagnostics.

Current128mixed replacement qualifies60full frames, two single-frame misses,
16.10ms median source-to-pool readiness. It is a synthetic fixture, not live frame
time. Separate intermittent starts with zero catalogue admission remain open;
see December6 run record. No native/source ABI or queue-depth/timing change.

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
[Implementation, tests and command](../runs/2026-12-06-codex-ue-cohort-replacement-launcher.md).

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

## Opt-in appearance colour capture — December8

A validated frozen -SFCAppearance profile selects calibrated-lit versus original
reference capture. Lit colour uses FinalColorLDR with manual exposure, grading and
SDR display encoding; the shared colour resource remains BGRA8 UNORM. No header or
resource-format change and no downstream second gamma conversion. Source depth
and owner IDs remain physical/numeric R32 data. Capture source and full colour
postprocess settings are restored after numeric passes; grading never reaches
ownership decisions. Provenance/membership/lease/suppression policy is unchanged.
No-profile rendering retains the existing proof. See [appearance guide](../UE_APPEARANCE.md).


## Live appearance and output

[Live appearance](UE_APPEARANCE_LIVE.md) acknowledgement is game-thread acceptance, not GPU output completion. Existing colour/depth/owner synchronization and admission remain authoritative.


## Calibration comparison disposition

For live AA the private export includes the signed view-space X translation for the returned image. The v3 native cohort manifest binds the translation to the frame and output checksum. Apply it to the view matrix before projection for triangle coverage only. Interior AA reads the already shifted colour, depth and owner planes. Never translate those planes twice or shift the source camera. Reject a mismatched disposition and translation.

Calibration alone opts into SFC_UE_COMPARISON=1. Private export Comparison flag16 is sealed with the image packet; receiver maps it into native output descriptor ComparisonVersion3. Layout is unchanged; default/legacy descriptor remains version2. Generic validation refuses version3 unless the native calibration receiver explicitly allows it. Source frame/sequence/session/cohort, GPU fences and colour/depth/owner matching remain unchanged. No global live checkbox is consulted to decide suppression of an already-produced image.

After committing comparison colour/depth, native dispatch returns Displayed8. Capture hook caches that committed disposition for the selected owner/frame and retains both original mesh lists. Replacement retains Inserted2 and existing zero-count suppression. Comparison status is sampled before GPU lease release. Failure before commit leaves originals. Older descriptor consumers reject the new version; these semantics require the qualified component/adapter set. No renderer-neutral scene format change.

## Bloom return-path qualification (December9)

The current output remains first-hit physical surface colour/depth/owner. Native
UE Standard Bloom can create RGB outside that surface; the unchanged normalizer
preserves the RGB but assigns uncovered pixels owner0/depth-1234. Native
DepthCompositor intentionally discards them. Actual GPU fixture proves
611/333/615/341positive-luminance exterior pixels and0native halo pixels, with
physical depth/owner unchanged. This does not establish working in-game bloom.

A distinct radiance contribution with defined blending/foreground/overlap rules
under the same completed output lifetime is PROPOSED in ship task2.2, not a
supported packet mode. Never expand physical owner coverage or fabricate depth
to carry a halo. Existing additive/comparison modes retain originals; they do not
provide additive light blending. No wire/resource/lease change in this diagnosis.
See [run record](../runs/2026-12-09-codex-ue-bloom-return.md).

## Glow candidate boundary (December 9)

No new public output mode is supported. A compile-time development probe shows
that exterior final RGB leaks through fully nearer native opaque geometry and
includes graded background when image Offset is raised. Physical owner/depth
composition itself remains correct. Cohort membership is not a native visibility
mask. A separate native bloom signal and evidenced native occlusion/ordering
relationship are prerequisites; ticket matching and once-only lease accounting
alone cannot provide them. Broader presentation scope is pending sponsor choice.
See [candidate evidence](../runs/2026-12-09-codex-ue-glow-contribution.md).

## Optional native indirect lighting and reflections

Lumen hardware Hit Lighting changes physical surface RGB only; it adds no output
resource, coverage expansion, depth rule, owner ID or lease. Actual four-pose GPU
return tests preserve depth/owner and subsequent native near/far/text behavior.
Live method toggles use the existing profile channel; acknowledgement is still
acceptance, not GPU readiness. None defaults preserve old profiles in memory and
within the established 2 LSB disabled-color tolerance. No bloom contribution is
supported. UE only lights/reflects retained UE geometry, with no inferred native
SFC background participation. Gameplay acceptance remains pending.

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
[history investigation](../runs/2026-12-09-codex-ue-lumen-skylight-ripple.md).
