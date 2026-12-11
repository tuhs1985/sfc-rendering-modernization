# Live UE fragments: heavy damage omitted — December 11, 2026

Sponsor ran repaired break launcher. Reports pieces visible in UE window, specular
appearance, but no expected max damage. Points to preceding run for native-SFC
break appearance. No gameplay images were recorded, so preceding native visual
reference is sponsor testimony, not an image comparison inferred from logs.

## Current live evidence
UTC20261211-051828-838962-in-game,67.516s, one F-CA destroyed. Four independent
piece owners2147483649–52 admitted (_brk), all sameparent1, indices0–3, correct
partition ranges. Each1190–1191source samples,1051–1052changing poses, independently
retired. Native insertion counters984–1189perpiece, not merely separate-window
preview. No unavailable assets, native requested misses0,invalid0,partial0,dropped0.
Source2372frames,7definitions,6assets (intact F-CA,KFF and fourpieces).
Median source-to-display15.345ms,p9518.030,p9928.797,max35.768.
Game/UE exitnormal, errornull, graphics restored, original critical/settings
checks pass. Controller target-exit classification remains as previously recorded.

All four emitted definitions contain no damage_uv, and break source rows have no
qualified damage state. source_damage.projected_uv explicitly returns() for
break_piece; appendBreakRows calls cohort.offer(r) with no damage. This was an
explicit initial coverage exclusion, not a user-requested clean-fragment style.

## Pinned native behavior, byte verified
Retained dumpbin disassembly compared against current hash-pinned2.5.6.4 executable
using existing dependency-free Image reader:718instruction rows verified over
selected indexed draw/child/projection ranges. Evidence under
artifacts/ue-foundation/break-damage-review-20261211; no game/assets modified.
Indexed model0042E9D6:
- 0042EA96 calls the same lazy secondary mapping builder as ordinary damage.
- 0042EABC reads family argument[ebp+14]; computes family*12.
- 0042EAE5 loads family heavy primary from008F5824+family*12.
- 0042EAEB loads heavy SI from008F5800+family*12.
- Builds flags0x23material and submits secondary piece slice, returning0042EB34.
Previously qualified original resource table identifies these as heavy damage.bmp
and heavy damage si.bmp for family0; starbase/organic families share the offset.
Child constructor0041B72F/0041B73A stores original mode arg into child+0x15c;
draw0041B9E6 supplies it through visual0042FE7E into indexed model family argument.
Thus maximum/heavy selection is native behavior, not an assumption or inference
from self-destructed parent's last health scalar.

## Smallest corrective path
Capture original break model mapping bounds with the existing optional header
relationship, preserve original polygon normals/model-space positions and derive
the separate damage UV channel using existing mapping math. Carry the original
indexed draw's fixed-heavy/family selection as explicitly identified semantics;
do not invent a raw per-ship damage scalar or inherit stale parent damage.
Use the correct family heavy primary/SI and existing feather, damage roughness
and damage-only emission controls. Apply to retained piece material without
changing original diffuse, geometry, ship settings or material tuning. Keep
child lifetime/retirement independent. Absence of optional mapping/resources must
not discard a usable fragment or stop other owners.

Old saved packets lack captured mapping bounds; do not silently substitute min/max
bounds as native evidence. Standalone fixtures may label a diagnostic projection,
but live capture must carry actual original-model bounds. No separate discovery
run is needed to establish current native heavy-selection rule. Qualify corrected
UV/selection/SI/roughness on saved pieces, then use existing launcher for live
appearance acceptance. Implementation not edited by this review.

Task5.2 remains partial: live fragment movement/rendering now demonstrated, missing
native heavy damage appearance unresolved; second same-class destruction still
not live-qualified. Full fleet and broad ship acceptance remain separate. No Git.
