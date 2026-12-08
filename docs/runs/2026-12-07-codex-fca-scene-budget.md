# FCA and later fighters — shared texture-cache budget

Run20261208-041112-556443-in-game (December7 Eastern). Sponsor reports FCA stayed
native. Error=null, normal game/UE exit and graphics restoration pass.

## Cause

FCA owner14/revision24 was captured but pylin.bmp could not enter the shared
decoded-image cache. It is512x512,1,048,576decoded bytes (263,222encoded), far below
the128MiB individual-image limit. The scene already used134,152,400bytes of its
134,217,728-byte image-session budget, leaving65,328bytes. "Decoded image byte
budget" misleadingly did not distinguish full cache from oversized individual file.

Eleven unavailable bindings: FCA24, eight KFT fighters36..43 and two HFT44..45.
UE admitted all34published definitions with zero rejections. Native1219committed
frames/53797suppressed submissions. NCL/fcl owner15/revision25 inserted/suppressed
1111times, demonstrating the preceding geometry correction in actual SFC.

## Correction and verification

Replaying all45saved transfers/original images needs166,852,816decoded-image bytes
(~159MiB),31,377,360estimated geometry bytes: all45bindings/19shared assets/264images
admit, zero unavailable. Report: artifacts/ue-foundation/fca-budget-replay-20261207.json.
Serial warmed-file replay1.407s is not live startup timing.

TOML/Python/UE defaults now512MiB retained images/1GiB estimated source, growing on
demand rather than allocated upfront. Individual-image128MiB/capture16MiB/scratch
512MiB and appearance/timing remain. Budgets are source estimates, not RSS/VRAM caps.
Session-cache rejection explicitly reports used/incoming/limit. Development checkout
prints each failed binding/reason once, not every frame. Both new regressions failed
before implementation and pass now; the existing isolation test uses its configured
limit rather than hardcoded256MiB.

71UE/24asset/9scene-bundle checks pass. Shipping rebuilt. Current packaged player
and cohort additive/replacement checks each60commits, zero post-first misses/
invalid/partial. Six-owner captured FCA/NCL replacement:467suppressed submissions,
same zero failures. Final evidence: native-insertion/fleet-budget-20261207-*.
Three launcher preflights, strict OpenSpec and whitespace checks pass. No owned
game/receiver/fixture helpers remain; no SFC launched by agent.

Repeat the same fleet through the existing cohort replacement launcher. Corrected
full-fleet live appearance remains pending; saved replay is not sponsor visual
acceptance. No original assets/settings altered and no new commit/push.

## Sponsor correction: demand-grown retained caches

Raising defaults only moved the failure threshold. Per sponsor request, retained
image/source totals now default to zero, meaning no aggregate admission cap, in
TOML, Python and UE. Optional positive limits still work; per-file, native capture,
scratch concurrency, identity and hardware checks remain separate. Allocation is
on demand; actual system/GPU memory exhaustion is still possible. No new timing
limit, image resize, eviction or asset-lifetime behavior was introduced.

Regression first reproduced old rejection with byte counters above previous
ceilings and a real tiny BMP read; corrected reader admits it. A separate asset
installation test crosses the old source ceiling. Optional-cap refusal remains
covered.73UE and7budget checks pass. Live full-fleet acceptance remains pending.

Shipping rebuild and current player/player-replacement/cohort/cohort-replacement
GPU-native checks pass:60commits each; mixed6owner FCA/NCL replacement442suppressed,
zero invalid/partial results. Evidence:demand-cache-20261207-02-* under existing
native-insertion artifacts. Three normal launcher preflights pass. Source defaults
and actual child arguments use zero aggregate limits. No gameplay launched.

First package attempt was sandbox-blocked in UE's normal per-user log directory;
task-owned packaging processes were stopped and the authorized build reran with
access, exit0. First standalone attempt used a different historical camera fixture
and failed its native coverage assertion (592covered,0pixel mismatches). Repeating
with the established persistent-fca-01 input passes without renderer changes.
These failures remain in local evidence; no qualification threshold was relaxed.

## Live fleet confirmation — December7 Eastern

Run20261208-043945-946155-in-game confirms demand-grown caches in actual SFC.
Both aggregate session limits are0.49preparation jobs published49definitions;
UE admitted49/rejected0, sharing13geometry/material sets.216original images total
154269904bytes (147.12MiB), above the former128MiB cap, plus29278464estimated
geometry bytes. No unavailable asset records or native capture-unavailable files.

Every one of49bound owners has native insertion and suppression receipts. FCA
owner6/revision9:3831insertions/3831suppressions,0unavailable attempts.31fighter
owners across FFT4/HFT9/IFT6/KFT6/ZFT6 all inserted and suppressed. FCL/NCL also
inserted3870times. This establishes loading/replacement delivery, not independent
visual acceptance of every pixel.21temporary per-owner unavailable attempts
(HFT9/IFT1/IDN11) did not prevent any owner loading and are not asset-budget errors.

3947committed source frames;1requested miss/longest requested fallback1;
invalid0/partial0/source_rejected0. Median frame period16.6674ms; p9517.5956ms.
Game exit normal, UE exit0, original critical/settings unchanged, proxy restored.
Separate shutdown observation: controller exit8/gate_clean_unloaded=false because
Target exited before controlled component removal. Controller not left running;
this is not an asset-load failure. No source edit or additional game run required
for this review. Work remains uncommitted; wider gameplay gates remain explicit.
