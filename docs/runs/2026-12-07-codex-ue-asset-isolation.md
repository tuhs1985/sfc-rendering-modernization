# FBCH secondary flags and asset isolation — December 7, 2026

## Result and corrected diagnosis

Sponsor explicitly asks to keep a single unresolved model from stopping the scene
and to try loading FBCH using the saved data. The saved model does load. The earlier
"missing secondary" interpretation was incomplete: FBCH groups 0, 2, 1 and 3 have
flags 0x03. The secondary-texture flag 0x20 is clear, so their raw secondary words
are inactive and do not require resource-table entries. ID 7582116 and name offset
403273640 must not be dereferenced as active texture references for those groups.

Evidence: tools/m1_component/m1_texture_references.h lines 53 and 84 already skip
secondary lookup when source.words[0] lacks 0x20. The packet decoder validates that
the captured group flags match the references. The Python reader omitted this
activation test. Native capture was not failing to supply a required FBCH resource;
the consumer incorrectly demanded one. No new SFC discovery capture is needed.

The four primary files (barbck.bmp, barfrnt.bmp, barbot.bmp, bartop.bmp) exist and
prepare successfully. Saved FBCH geometry is unchanged: 2,989 positions and 15,894
corners. Its 54 published primary-image payloads are hash-checked against original
decoding. No MOD geometry conversion, generated substitute texture or guessed
secondary material is used. Current UE secondary contribution remains unapplied;
this does not introduce illumination/material enhancements.

## Implementation

- SourceReader respects flag 0x20. Nonzero inactive secondary words are retained as
  explicit per-binding evidence, not looked up as images. Required primary images
  are attempted first. A genuinely unresolved/unreadable optional secondary does
  not prevent valid base geometry and primary images from rendering.
- The optional secondary_evidence array records group, resource_id, name_offset,
  filename, status (inactive or unresolved) and a bounded reason. It is attached to
  each revision's origin and definition, including asset_reference instances.
  Native labels do not enter portable content identity. Shared assets retain their
  separate owner/revision evidence; already-resolved active identities stay stable.
- AssetUnavailable is limited to required base-resource/budget admission failure
  after packet decoding/owner checks. The parent records that revision, acknowledges
  consumed bytes under existing session/generation rules and omits its catalogue
  binding. Other completed jobs and subsequent slot reuse continue. Only that mesh
  remains native; no entire-scene shutdown or fabricated successful replacement.
- Malformed packet/checksum, stale revision, session mismatch, unexpected programming,
  storage/publication and device failures are not broadly swallowed. Retirement is
  checked before installing or reporting a late result. Existing memory limits stay.
- Failed image-cache futures are removed after notifying existing waiters, permitting
  later retry without retaining large failed decode tracebacks. Worker unavailability
  results carry messages without traceback/cause buffer retention. Healthy image
  single-flight and geometry sharing are unchanged.

Changes are in the UE source reader/definition publisher/status summary and explicit
development qualification tools/tests. No native hook, engine shader, binary wire,
output queue, ExtraFrame deadline, appearance setting or worker-count change.
Existing CMD launcher and copied-install recovery remain unchanged. No helper agent,
SFC launch, new game copy, stage/commit/push/merge; dirty baseline preserved inline.

## Verification

Initial tests reproduced the missing behavior before implementation. Final results:
56 UE tests (12 new asset cases), 10 native-gate, 16 startup/recovery and 3 runtime
support checks pass. New cases cover valid primary despite unresolved secondary,
flag-clear inactive data, unreadable optional images, per-binding metadata, portable
shared identity, bad/good concurrent jobs, exact ACK, stale revision refusal, retired
owner, primary-budget refusal, failed-cache retry and traceback release. Packet
checksum failure still propagates.

Actual shared-slot and saved FBCH qualification:
artifacts/ue-foundation/asset-isolation-20261207-final/qualified.json.
A real mapped transfer with a missing primary is consumed without a live binding;
a good transfer admits, both exact generations ACK, the failed slot is reused at
next generation [2,2], and later good ownership shares one geometry asset. The
same tool prepares the saved FBCH with original images. Its standalone input uses
an explicitly borrowed captured pose/camera, not a claim of recovered live FBCH
position. Earlier exploratory qualification folders are historical, not final proof.

All 18 saved transfers from the failing run also prepare/admit in a sequential
resource-budget replay: 18 bindings, 14 retained asset sets, 295 decoded images,
123,366,608 image bytes and 21,918,496 asset bytes; unavailable set empty, FBCH admitted.
See artifacts/ue-foundation/fbch-fleet-replay-20261207.json. This is a resource check,
not a replay of live owner retirement or a four-worker performance benchmark.

Final actual packaged Shipping GPU/native fixtures (all 60 frame commits):

| native-insertion folder | Suppressed submissions | Post-first misses | Invalid / partial |
| --- | ---: | ---: | --- |
| asset-final-20261207-player | 0 | 0 | 0 / 0 |
| asset-final-20261207-player-replacement | 60 | 0 | 0 / 0 |
| asset-final-20261207-cohort | 0 | 0 | 0 / 0 |
| asset-final-20261207-cohort-replacement | 384 | 0 | 0 / 0 |
| asset-final-20261207-unavailable-member | 383 | 0 | 0 / 0 |

Cohorts use six mixed/shared owners including saved FBCH. The unavailable-member
case supplies a seventh valid transfer with an unresolved primary: it stays native
and unbound while all six supported owners continue. Actual receiver Acquire/Commit,
GPU transfer, owner coverage and native foreground checks run; these are not SFC
visual acceptance or live timing. An earlier intermediate additive fixture had one
isolated miss; final-source rows above are the current results, not a blanket claim
that every experimental run was miss-free. Mode qualification receipts are refreshed
from actual executions. Current player/cohort launchers pass read-only preflight.

One diagnostic check initially expected exactly four inactive entries but also
counted zero-ID/name-offset fields. The record is now limited to nonzero inactive
IDs; current proof identifies the four FBCH groups. This was a fixture/metadata
qualification refinement, not another game failure.

## Next sponsor checkout

Repeat the larger scenario that failed, including FBCH. Check that it loads, that
other ships continue, and that camera/menu/UI, shields/text and late fighters behave
normally. Existing 90-second cue, 285-second ceiling, ExtraFrame and current settings
remain. No manual timestamps or repeat discovery needed. Real visible swap timing
and appearance remain unverified after this change.

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_cohort_replacement_session.cmd"
```

Approved task 3.7 is complete offline/standalone; gameplay tasks 4.1–4.3 remain open.
Progress 12/15 includes the newly approved follow-up. Public Remix alpha unchanged.
