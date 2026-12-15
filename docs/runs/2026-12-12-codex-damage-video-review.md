# Damage coverage and destruction transition review — December 12

Scope: review latest sponsor test/video and compare with preceding rejected
version. No production or saved-setting edits, UE build, game launch or Git
operations. Inline lead review; no new helpers or model escalation.

## Actual evidence and limits
The normal appearance launcher records OFF and removes finalized/restored
working files. Latest retained run remains20261212-034740-362674-in-game, which
predates this test. There is no retained telemetry for this specific playthrough;
do not attribute prior GPU receipts or CPU measurements to it.

Sponsor supplied local video:
Starfleet Command Orion Pirates 2026.12.11 - 23.59.09.01.mp4
Duration184.260844s,1920×1080,60fps. Reviewed sparse overview then targeted
source-timestamp samples at158–164s, including10fps at160.7–162.0s. Audio was not
requested or used. No previous-run video was supplied, so numerical comparison
below is a deterministic reconstruction, not matched gameplay-pixel measurement.

## Coverage and scar-size comparison
Same saved FCA/HCA source packets, actual Y30 profile, tile100, variation0,
density1.5/size1.25 and standard-heavy original art;4096 fixed area samples per
face,101 per edge. Compare backed-up pre-correction V4 mapper against current
production footprint mapper. CPU audit only, not actual run logs. Retained JSON:
artifacts/ue-foundation/Shipping/density-review-20261212/matched-previous-current.json.

| Model | Previous marks | Current marks | Previous painted m² | Current painted m² | Change |
| --- | ---: | ---: | ---: | ---: | ---: |
| FCA |35|23|4924.61|6646.30|+34.96%|
| HCA |28|13|5186.75|5758.92|+11.03%|

No sampled painted-edge disagreements for either version. The corrected23/13
baseline scars each grow25% linearly against the original baseline. Preceding
V4 had no stable scar-to-scar pairing: its many smaller placements make a single
percent size comparison misleading. Median physical atlas-sheet fit scale rises
25→70.3125m FCA,25→78.125m HCA; these are chart scale parameters, NOT uniform scar
widths across motifs. Original baseline comparisons of+53%FCA/+51%HCA are still
valid but do not describe gain over immediately preceding V4.

Video overview/close views show detailed distinct scars on saucer and nacelles;
large clean regions remain. Sponsor reports improved appearance and wants more
density. Record that tuning request without inventing an amount or changing
size/settings. Exact whole-hull visible coverage cannot be measured from this
moving-camera video without masks and matched damage severity.

## Destruction transition
At160.712s the newly separated pieces show stretched/native-style scars. They
persist in sampled frames through161.8s. At161.9s, while the game is paused, the
saucer changes back to compact wrapped scars;163s confirms that appearance.
The sampled interval suggests roughly1.2s, not an exact first/last-frame bound.

The implementation explains this transition:
- SourceService schedules base definitions and enqueues optional Surface fitting
  independently. Catalogue publication need not wait for the map.
- DeferredSurface qualifies a fragment against retained parent geometry, derives
  inherited per-face coordinates, and sends a later exact-binding notification.
- BindOwnerMaterials in SFCWorldDamage.cpp selects SourceLitSurface only when a
  qualified rest frame AND SurfaceMap are available. Before that, it retains the
  original native-style material mapping.
- FixedBreakDamageFamily selects heavy damage immediately. Thus initial fragments
  can already be UE-rendered yet use native-style damage UVs; the video does not
  prove the original SFC renderer itself was active during every early sample.

Existing delayed Shipping fixture deliberately demonstrates base fragments then
mapped fragments, so prior PASS did not qualify seamless first-fragment mapping.
There is no new-session telemetry to split this1.2s into capture, proof, queue,
map preparation, UE import and notification. Permanent fallback for geometrically
unqualified GFT/RFR pieces is a separate known limitation.

## Recommended next increment
Preserve scar scale1.25, projection rotation and all other tuning. Increase
coverage independently once the desired amount is selected. Separately qualify
first-fragment continuity: measure actual parent/piece proof and map readiness,
reuse/cache inherited coordinates as early as exact geometry permits, and bind a
ready map on first UE activation. Do not serialize initial intact-model load or
hide a failure by leaving a clean fragment. Preserve fallback for genuinely
unqualified pieces. A targeted saved-piece readiness fixture can establish the
preparation fix before requesting another live run.

No implementation or acceptance closure is implied. OpenSpec11.3 remains open:
visual result improved, requested tuning and destruction continuity unresolved.
