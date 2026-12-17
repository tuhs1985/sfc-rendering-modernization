# FCA local damage continuity, December 12

Offline only. Keep current UE 5.8 charts. Under the original buried-paint rule, neither alternative passed the
original-triangle transfer gate for the forced saucer/bridge crossing.

## Reproduction

Run `python -B tools/ue_wrapper/compare_local_damage.py` in the documented
environment. It prints JSON and reads the retained wrap proof, damage manifest
and surface-packing-proof-20261212 profile. The local result is
`artifacts/ue-foundation/local-damage-comparison.json`. It records input hashes,
all nine artwork pairs, and timings. No captured data belongs in Git.

Proxy face 2712, original subset face 1827, region 2, 100 m tile. This is a
deliberately favourable crossing from the earlier isolated joint proof. All
methods use the same physical anchor and orientation. The harness checks
the original FCA faces, placement and saved curved coordinates. It tests
32-bit original corner values on 2,742 exterior cells with 256 deterministic
area probes per relevant triangle and 129 points per seam edge (endpoints
repeat). Bilinear CPU samples use the shared feathered alpha on colour,
illumination and roughness. This does not simulate UE mip filtering.

| Method | Both sides painted | One side painted | Peak channel jump | Fit ms |
|---|---:|---:|---:|---:|
| Current welded | 0 | 5,480 | 1.000 | 9–11 |
| Common plane | 5,488 | 0 | 0.000013 | 33–35 |
| Curved, transferred | 4,080 | 1 | 0.0707 | 70–72 |

Counts use any of nine masks above 1/255 at each of 16,770 seam samples.
Each mapping crosses different amounts of the join. Counts measure continuity
within each placement, not a common target coverage. Two independent runs
matched exactly apart from time. Fits include transfer where needed but exclude
exterior construction, loading and measurement. These are not ship load times.

* For artwork pair 3 the exposed alpha-weighted areas on components 0 and 1
  were 437/0, 439/342 and 420/319 square metres respectively. The common plane
  matched within 0.000012 texel at paired samples but compressed one texture
  direction to 0.0021 of nominal on steep geometry. 11.39 square metres of
  paint fell on out-of-range faces. Flat, disconnected gap and reversed thin
  back controls passed for this projector.
* Curved mapping stayed within 0.594–1.298 of nominal and paired samples
  differed by at most 0.072 texel. The largest alpha jump was 7.07 percentage
  points. Peak masked colour, illumination and roughness jumps were 0.036,
  0.041 and 0.061. The curved exterior is a transfer reference, not art truth.
* Sampling the original triangles against the exterior split showed 26, 46
  and 40 triangles respectively with both exposed and buried pigment for
  the same artwork pair on each triangle. This is not evidence of visible
  bleed in gameplay. It demonstrates why a whole-face accept/reject flag
  cannot keep these exposed scars and suppress all buried paint.

## Decision

Stop these two transfers before broader qualification. The next experiment
would clip damage coverage inside each affected original triangle using its
exterior subcells, testing an offline reference first. Preserve original hull
geometry. Require gap and back controls for any new representation, rim,
pylon, alternate ships, storage, peak memory and end-to-end timing before
runtime work. No new dependency on initial loading, no settings edits,
no UE or game change. No test requested.

## Follow-up — opaque overlaps and additional hulls

The sponsor accepts covered paint when opaque geometry conceals it and damage
continues across both exposed surfaces. This supersedes the clipping decision
above. The 40 FCA triangles are diagnostic counts only. The original comparison
reproduced exactly excluding time. Its 130 seam edges are shared by index.
84 are labelled new by UE. No runtime or settings changes.

### Reproduce

Use tools/ue_wrapper/check_local_joints.py --prepare with the saved packet audit.
Pass the printed + separated cases and artifacts/ue-foundation/local-joints-20261212
as -Cases and -Fixtures to the existing isolated UE 5.8.4 WrapSkin commandlet
(-NullRHI -unattended -nosound -nop4 -nosplash). Run the script without
arguments for the comparison. Keep results.json and all geometry local.
Three serial groups returned exit 1 due to rejected cases. All 37 output
records were present and checked individually. These are selected pairs,
not random samples or estimates of fleet coverage.

* 25 cuts rejected. Seven pairs had no usable join. Two FCV pairs failed
  original-face correspondence. FCA 26/29 folded in all 96 attempted fits.
  Complete component pairs can have open edges even where a local join works.
* RLN 0/3 had 32 paired painted samples but zero shared indexed seam edges.
  Coincident vertices already weld in the existing method. No incremental win.
* FBCH 25/46 had 19 indexed joins and 25 after position welding. Searching by
  painted area alone initially picked a stamp with no paint on a new cut.
  Restricting the search to actual cuts revealed a real discontinuity.

FBCH region 2, identical artwork and 100 m tile. The channel jump is the
maximum normalized difference across masked channels and nine texture pairs.
New-cut counts require simultaneous coverage of the same artwork on both sides.
One-sided counts span all welded seams and use the union of nine masks.

| Seed | Turn | Paired on new cuts | One-sided | Peak jump | Smaller receiver area, pair 3 |
|---|---:|---:|---:|---:|---:|
| 1911 | 0° | 492 | 12 | 1.000 | 170.4 m² |
| 1907 | 270° | 144 | 0 | 0.0625 | 48.5 m² |
| 1904 | 270° | 568 | 5 | 0.0631 | 186.8 m² |

Area estimates use 32 probes per cell during placement. Neither count nor
area alone measures visual quality. These are offline diagnostic alternatives,
not live rotation overrides. The original chart rejected 1911 as ambiguous.

### Gap and back controls

Two parallel detached faces 1 mm apart stayed separate at both central seeds.
Both near-edge attempts failed closed at the boundary. A connected plate of
the same thickness stayed clean at the centre but wrapping around its actual
rim painted 32 and 31 of 2,048 reverse probes for the two edge anchors.
This follows connected geometry. It does not jump across the gap. It also
means a rule prohibiting every visible reverse mark conflicts with intentional
rim wrapping on this control. Preserve the existing chart on ambiguous cases.

### Recommendation

Continue with a restricted hybrid offline. Require a verified intersection,
test post-transfer seam agreement before ranking area and retry orientation
before shrinking. Do not rely on coincident positions as proof. Retain accepted
charts for open or ambiguous cuts. Before adoption compare the two rotated
cases visually, qualify intended rim extent versus exposed reverse paint,
and measure preparation and memory on the full asset path. No live checkout yet.

## UE 5.8 deferred checkout

Sponsor accepted minor seams and connected rim wraps. Development only.
Run tools/ue_wrapper/prepare_curved_layouts.py with retained source packets,
qualified submeshes and packing profile to populate the ignored
artifacts/ue-foundation/curved-layouts directory. Original triangles only.
Uses the measured 100 m joint stamp with existing packing elsewhere. Whole
overlapping marks removed to avoid truncation. FCA 2712 replaces three with
one (27 total), FBCH 1904 rotated 270 degrees replaces two with one (61).
Geometry, footprint or preparation option changes revert to regular charts.
No profile writes, runtime boolean operations or base-path cache lookup.

Standalone evidence in artifacts/ue-foundation/local-joints-20261212 under
gate-add, gate-replace and gpu/delayed. Six owners passed. The saved FCA
and four fragments used layout 8 fca-join. Forced delay proved separate base
presentation. Surface arrival changed 2835 hull and 2755 debris pixels by
more than seven levels without rebuilding materials or geometry. No live
latency claim. FBCH readback verified at the cache boundary only. Untimed
calibration preflight passed. 19 focused Python tests passed.

## Aft strut review, 23:40 Eastern

Screenshots 23-40-31_676 and 23-40-46_220. Reconstructed heavy pair 3 on
the saved FCA from layout 361f1d67. Local diagram under
artifacts/ue-foundation/local-joints-20261212/views/fca-aft-detail.png.
No profile or game changes. Untimed screenshots do not establish frame identity.
For the full FCA intersection census, sampled 101 points per nonzero segment
across nine masks. Neither upper pylon contact (1/21 and 2/18) nor fairing
contact (1/44 and 2/43) exceeded 5% alpha. Within each pylon the 9 and 8
painted edges respectively had no jump over 5% across 129 samples per edge.
Shell contacts 18/26 and 21/27 had one-sided coverage. Representative points
had clear aft sightlines in the full mesh. These are approximate views rather
than exact screenshot reprojections. Pylon 2 to secondary hull 15 also has
one-sided pigment, visibility there not established.

## Explicit preparation and selection

Loose proof layouts no longer enable curved mapping. The script publishes
a selection only after validating each prepared file. Ordinary stamps still
use the existing background worker. No automatic curved preparation or
profile edits. Script disabled after tests.

Under local-joints-20261212 the packaged UE delayed tests script-enabled
and script-disabled passed on the saved FCA and four fragments, producing
five layout 8 records (27 stamps) and five layout 7 records (29 stamps)
respectively. The optional-add and optional-replace gates and 24 focused
tests passed. Untimed calibration preflight passed. The recording launcher
could not reserve 544 MiB under its 20 GB limit. No live SFC launch or
general model generation. Sponsor confirmed B at the nacelle overlap.

## FCA contact extension, December 13

The pinned input intersection census supplies lines only. Verify each line
against both source triangles. Continue chart frames through connected
triangles and fit shared vertex UVs along the contacts, jointly solving
overlapping shells, fairings and struts. No new game geometry or launch work.
The prior whole-model boolean output remains rejected.

The original 7 painted component pairs had 72 segments with mask differences
above .05. After continuation 14 pairs carry paint, including both underside
shells and their neighboring joints. Zero segments exceeded .05 on readback
across 1,738 nonzero intercomponent segments, 129 samples each, nine masks.
Maximum alpha difference .04348, masked diffuse .0267, illumination .0259,
roughness .0379. Both shell pairs below .000011 alpha difference.
This samples component contacts, not every interior triangle edge or pixel.
Long skinny strut faces and transitions between motifs can still stretch.
Two independent pylon marks merge into shell charts (27 to 25 stamps).
CPU comparison, prior left and updated right, local-joints-20261212/views/extended.png.
No live gameplay or GPU result for this revision.

36 focused tests and untimed preflight passed. Explicit launcher script
refreshed the previously enabled layout 361f1d67 to a3897e89. FBCH 780b025b
and profile C8633F8F unchanged. No automatic generation during play.

## FCA coverage increment, December 13

Sponsor passed the curved intersections. Old FCA file a3897e89, new 88103f46,
same layout key 361f1d67. Explicit script refreshed the enabled selection.
FBCH hash 780b025b and all appearance profile hashes unchanged. Ten additional
stamps on unoccupied faces (four saucer, three secondary hull, three nacelles)
use existing sizes. Original 25 retain identical float32 UVs and regions.
The offline search tried 12,500 poses with 609 fits. Only the ten selected
poses are reproduced during explicit preparation. No runtime work added.

Depth-tested orthographic visible alpha divided by projected ship pixels,
aggregated over 48 directions at 640 square. Standard ship light 3.135% to
3.918%, medium 6.237% to 7.804%, heavy 13.145% to 16.446%. Relative gains
24.995%, 25.140%, 25.116%. Separate 24-view 560-square regression measured
25.120%, 25.116%, 25.083%. Camera-specific results vary. All nine masks and
masked channels passed component seam checks. 36 focused tests and untimed
preflight passed. No live test of this density yet.
