# Budgeted source assets — December 7, 2026

Sponsor approved correcting NCL capture and supporting more detailed models/larger
original textures using configurable budgets and transfers exceeding one slot.
Branch codex/ue-native-insertion; current alpha, appearance and ExtraFrame preserved.
No commit/push authorized for this increment.

## Implemented

Startup-frozen asset-preparation.toml defaults:16MiB combined mesh/references,
128MiB per encoded/decoded image,128MiB retained images,256MiB estimated retained
source,512MiB Python decoder scratch,128MiB definition JSON. Exact numeric values
are passed to UE. Invalid profiles fail before launch. These are resource budgets,
not process RSS/VRAM caps; native scratch, reassembly/encoding copies, Python object
expansion and UE JSON/mesh/GPU intermediates add overhead.

AST1 capability at reserved base160..191 negotiates ordered asset chunks across
the same four2MiB slots. Mapping version4 and source rows/catalogue identities
remain. Legacy absence retains its descriptors. Native arrays are preallocated
before hooks; capture does not resize them. Actual packet lengths bound acceptance
rather than8192triangles/32768corners. Position/source scratch is additional working
storage, avoiding rejection of fitting assets by reserving worst-case positions
inside the wire budget. Worker encoding/I/O/chunk publication stays off callbacks.

Reassembly validates identity, generation, offsets and lengths. Intermediate ACKs
release copied chunks; final ACK remains after validated complete consumption.
Partial input cannot publish a binding. Slots/owners progress independently; close
discards partial private data. Native suppression, Python decoder, catalogue
readers and UE import now accept byte-bounded detail. No queue/timing/GPU change.

UE image preparation bypasses hidden16MiB encoded-file and4096-axis restrictions.
Lazy header probing checks original dimensions/bytes before loading. Workers reserve
actual encoded size+3*BGRA bytes, so small files still decode concurrently. Shutdown
wakes reservation waiters before joining. Original pixels/UV convention, Pillow
protections and native RHI texture limits remain; legacy helper defaults remain.

## Verification

131 focused Python checks pass:69UE,24asset,9scene-bundle,10native-gate,
16startup/recovery and3runtime-support. Strict OpenSpec validation and
git diff --check pass; all three read-only UE launcher preflights pass.

Initial feature tests failed before implementation. Python checks cover chunk
identity/order/close, budgets, concurrent scratch/cancellation and unchanged images.
The old catalogue rejection test now checks the new byte/uint32 boundaries while
preserving byte identity for legacy-size inputs.

`build_asset_stream.ps1 -Output artifacts/ue-foundation/asset-stream-20261207-final2`
builds x86/x64 capture checks and actual x86 worker/IPC qualification. Synthetic
NCL-sized13,988triangles/41,964corners succeed even at a fitting2MiB budget; actual
over-budget counts reject. A24,000-triangle2,880,332-byte native mesh streams across
slots to Python while another owner completes independently. Byte hashes match
native output files. No SFC or GPU is involved in that CPU/IPC test.

Pinned Shipping builds. Native x86/x64 publication, gate1220checks/architecture,
cohort193checks/architecture, flush12300checks, player129checks, corner snapshots
and output-boundary regressions pass. Packaged GPU/native player and six-owner
cohort additive/replacement each60commits, zero post-first misses/invalid/partial.
Repeated captured-FCA24,000-triangle2,924,492-byte chunked two-owner replacement
also60commits/120suppressions, zero post-first misses/invalid/partial. These are
standalone synthetic fixtures, not actual NCL appearance or live startup timing.

Final hash-bound GPU receipts are under
artifacts/ue-foundation/native-insertion/capacity-live-20261207-*;
actual CPU/IPC receipt is asset-stream-20261207-final2/qualified.json.
No owned fixture/UE/receiver helpers remain after qualification.

Original-size4097x1 texture passes four changing-frame GPU colour/depth comparisons.
The dormant readback parser expected privatev2; corrected to strict currentv3/
320bytes/checksum with old-version/corrupt-packet tests. An initial large-fixture
invocation used the wrong consumer argument; failed evidence retained as tool
misuse, corrected command passes. No runtime regression is inferred from either.

Independent gpt-6.1-sol/medium review found an effect-survey-only intermediate-ACK
anchor hazard. It now requires a final descriptor; legacy remains. Focused tests
and SFC_EFFECT_JOIN_PRODUCER compilation pass. This diagnostic is not normal UE.

## Remaining

Repeat copied-game cohort replacement with the Federation NCL, camera changes,
shields/text and late fighters. Actual FCL capture/appearance remains pending.
Task3.8 stays open for that qualification; broader gameplay4.1..4.3 remains open.

Native source supports65,536positions and currently qualifies256material groups.
Asset budget range2..128MiB bounds startup working storage in the32-bit process;
larger implementation ranges need qualification. Legacy break capture/stream
variants are not expanded; current UE launchers keep break mode off and existing
Remix breaks remain legacy. Full8K image/gameplay coverage is not claimed: the
profile documents an opt-in budget example, still subject to Pillow/RHI/memory.
No game assets/settings, continuous capture, new game copy or archive created.
