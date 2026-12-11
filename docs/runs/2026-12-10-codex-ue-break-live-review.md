# First UE live break review — December 10, 2026

Run UTC20261211-045233-187360-in-game, copied installation,90.438s.
Sponsor reports one friendly F-CA destroyed and visible fragments, but did not
check whether UE rendered them. Do not mark task5.2 accepted. Local derived
analysis: run/break-review.json, retaining original result/manifest and telemetry.

## Observed result
Manifest break_models=true, ExtraFrame, zero offset. Source3485frames, five
definitions/three unique assets. Admitted F-CA(twoowners sharing one asset), KFF
and two KFT fighter bindings. No unavailable UE assets or rejected UE admissions.
Two FCA replacements received1166/3324native insertion counters; others continued.
Break telemetry: zero owners/bytes/dropped, no source-breaks.jsonl, no _brk
definition among admitted assets. Revision sequence1,2,3,8,9 skips4–7. The gap is
consistent with four FCA pieces, not standalone proof identifying rejected rows.
Damage entries all unhurt; self-destruction is not damage/repair qualification.

## Concrete transport blocker
Normal UE source Receiver negotiates asset_budget (manifest16MiB mesh budget).
LiveScene run sends those assets through sendStream whenever assetBudget!=0.
tools/m1_component/m1_live_scene.h sendStream explicitly rejects a.piece.owner
with the budget-or-unsupported-stream-variant reason, before publishing bytes.
Thus valid break metadata cannot cross this path. It also uses a.visit(), which
prefers budgetMesh when allocated, while observeBreak captures into a.mesh.
Removing only the guard is insufficient: the selected captured indexed mesh,
original reference JSON and sfc.break.piece.v1 metadata must all be serialized.
The legacy transfer branch already carries the piece metadata. Preserve that
contract rather than inventing a wire or classifying this as a UE material fault.

Current manifest source-component hash matches the qualified local DLL
8a27b88f2909f2c06b9a3510cc4725b656bbec7775c99aa7afdfe31cc7a80c4e.
Source inspection identifies a deterministic present-code limitation; finalized
run does not retain individual native rejected packet bodies/reasons, so do not
claim per-revision confirmation. Fallback explains why fragments can be visible
without UE admission.

## Timing and cleanup
3397coordinated frame commits/8404owner insertions,10865mesh suppressions. Native
header misses0,invalid0,partial0,dropped0; two stale candidates rejected.
120original-only frame records include startup/ineligible periods, not120deadline
misses; longest requested fallback0. Median gate9.509ms,p9514.205,p9915.825;
source-to-display15.449ms,p9518.106,p9919.792,max38.440. Native-frame elapsed
median15.585ms,p9518.234,p9919.989,max38.571. Inter-frame interval median16.673ms,
with10.047smax gap outside measured native frame work; reason not established.

Result errornull, game exitnormal, UE exit0, controllerexit8/clean_unloadedfalse
because target exited before controlled removal. Process death releases module;
controller not left running, broad proxy restored, original critical files and
launcher settings unchanged. Do not call this an unloading-in-live-process pass
or a renderer crash. User settings unchanged by this review.

## Next action
Repair existing native streaming fragment serialization and add an actual
chunked transfer regression using saved indexed FCA pieces, including parent/
index/partition identity, child epoch, texture references and pose/retirement.
Then rerun focused native/UE qualification and prepare the same targeted gameplay
checkout. No further discovery run needed to establish the current guard.
Runtime code left unchanged by requested read-only log review; no Git actions.
