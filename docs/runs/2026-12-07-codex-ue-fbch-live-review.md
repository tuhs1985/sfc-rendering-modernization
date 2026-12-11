# FBCH live recheck — December 7, 2026

Run: `20261207-220907-198229-in-game`, UE cohort replacement, ExtraFrame,
zero offset. Sponsor reports no crash but a model did not load; the visual
identity of that model is not confirmed. Sponsor clarified that one ship stayed
native while the other ships used UE replacement, rather than the whole scene
failing. Do not infer full fleet acceptance.

## What the saved evidence establishes

- FBCH is present: `assets/models/fbch/fbch.mod`, owner epoch 10, revision 17.
- Its published definition contains 2,989 positions, 15,894 corners/indices and
  54 material groups. All four inactive-secondary fields are reported as inactive.
- Parent publishes 50 definitions / 16 asset sets; unavailable assets is empty.
- UE registry reports 50 admissions, zero rejections and 16 geometry builds.
  Thus this run did not reproduce the prior required-secondary association error.
- The initial saved FBCH model/view/projection places all 2,989 positions in front
  of the camera and within clip XY bounds. This is a CPU projection check of the
  initial definition, not proof of actual GPU pixels or later camera visibility.
- Native evidence records 4,234 committed frames, one requested readiness miss,
  zero invalid/partial results and 285,600 suppressed mesh submissions. These
  totals establish functioning fleet insertion, not individual FBCH replacement.
- Median presentation period 16.6548 ms; p95 17.8018 ms. Source-to-presentation
  median 13.5523 ms, p95 14.9508 ms. One 10.024-second period is present; do not
  characterize uninterrupted gameplay solely from these aggregate values.
- Normal game exit, UE exit 0, proxy restoration and protected client/settings
  checks pass. Controller exit 8 means the game exited before controlled component
  removal; clean live hook unload was not demonstrated in this run.

## Remaining relationship

Current saved gate records identify the scheduling anchor, not each cohort member.
The native implementation maintains bounded per-owner inserted/suppressed/
unavailable counters, but this launcher's final report does not persist that table.
UE admission totals likewise do not prove that every admitted owner became eligible,
was included in each rendered subset, or contributed correctly inserted pixels.
No saved per-owner trace establishes which of those boundaries omitted the reported
ship. Do not call the issue fixed or identify another missing texture from this run.

First clarify whether one or all ships lacked replacement. If one remains missing,
use the existing per-owner counters and bounded eligibility/subset evidence to join
that owner's binding to its actual native insertion; keep this diagnostic-only.
No renderer or appearance changes were made during this review. Current alpha and
OpenSpec gameplay acceptance remain unchanged.

## Shutdown-only diagnostic follow-up

Development-only AdmissionCheckoutService now samples the existing native cohort
counter table once after service stop, while the parent still owns its mapping.
Two bounded reads are compared without retry; v2 layout/PID/session are validated
and exact owner/revision/model/source bindings are joined to prepared filenames.
The existing result.json retains `source_inspection.native_owner_counters`.
No new native instrumentation, per-frame work, wire or replacement decisions.

Counters distinguish recorded insertion/suppression from recorded unavailability.
Absent counters remain inconclusive. Foreign/recycled identities and unstable
snapshots are not usable evidence. These counters do not prove visible GPU pixels
or enumerate every early native/UE eligibility rejection; they identify the next
boundary to inspect rather than manufacture a root cause from aggregate success.

Seven focused tests pass, including an actual parent-owned shared mapping and
stop/summary wiring. Initial tests failed before the reader existed. Full UE
Python discovery passes 60 tests; replacement preflight, strict OpenSpec validation
and whitespace checks pass. No new GPU/native binary was required or changed.
Repeat the larger fleet checkout including camera views of the ship that stayed
native, using the unchanged launcher. No SFC launched by agent, no new commit/push;
task4.2 and broader gameplay acceptance remain open.

## Next live run — NCL exceeds inherited geometry limits

Run `20261207-223637-948521-in-game` retained a stable, identity-validated native
counter snapshot. All 29 published owners have nonzero insertion and suppression;
UE admitted all29 definitions /10 asset sets with zero rejections. FBCH is owner6,
revision8:6,445 inserted and6,445 suppressed, unavailable0. This establishes native
replacement activity for FBCH, rather than merely asset admission. Counters still
do not prove pixel appearance at every camera angle.

Sponsor identifies the ship remaining native as a Federation NCL. The copied
game's shiplist maps F-NCL and F-NCL+ to `assets/models/fcl/fcl.mod`. No FCL packet
or definition exists in this run. Read-only MDLS chunk inspection of that exact
local file establishes one LOD,7,002 positions,13,988 triangles (all POLY corner
counts are3),41,964 corners and four material groups. Local file SHA256:
`a32a0275ca1553823b889e9c464e30a574f9b0b6e05344b125ed2c736e3961de`.
No game asset was changed or published.

`LiveMeshPacket=BasicMeshPacket<8192,32768>` in m1_mesh_export.h rejects the
13,988-polygon model as MeshStatus::Count before transfer. LiveScene::observe then
marks that owner failed, so unchanged owner/LOD does not retry every camera switch.
The same limits already exist in backup c9e85ca, predating the recent FBCH fix.
Independent downstream blockers are src/assets/mesh_decode.py:14, the native
suppression count check in m1_component.cpp:1583 and UE SFCSceneData.cpp:75–76.
Changing only the first check would not make the model work end to end.

The portable mesh packet for these counts is1,763,000 bytes before references,
below the existing2,097,152-byte asset-transfer slot. A fix should coordinate
preallocated capture capacity, byte-bounded decoding, native admission and UE
definition limits; qualify its actual memory footprint and full NCL output.
Increasing a fixed packet's worst-case arrays also affects native retained memory,
even where the actual serialized model fits; do not simply delete count checks.
No runtime/capacity change was made during this review.

Owner ID8 is absent from the published list, but its native identity was not saved;
do not label that ID as FCL solely from the gap. The shiplist/file/count evidence
independently demonstrates why the sponsor's NCL cannot pass current capture.
Machine-readable local evidence: artifacts/ue-foundation/ncl-capacity-review-20261207.json.

Run otherwise:8,493 committed frames,0requested readiness misses,0invalid/partial;
217,445 suppressed submissions. Median presentation period16.6487ms, p9517.9858ms;
source age median13.6109ms, p9515.209ms. A5.032s period remains in the raw evidence;
its gameplay cause is not established. Normal game/UE exit, proxy restoration and
protected files/settings checks pass. No new discovery run is needed to establish
the geometry-capacity blocker. Gameplay coverage remains partial until NCL support
is fixed and checked.
