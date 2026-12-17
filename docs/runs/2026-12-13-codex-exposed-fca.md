# FCA exterior cut replay, December 13

OpenSpec automate-library-damage-layouts 2.2 remains open. Offline research only. No enabled layout or renderer change.

## Reproduction

Start with [the frozen FCA receipt and input variables](2026-12-13-codex-damage-benchmark.md). Use $inputs including the profile. Shapely is a development-only triangulation dependency under the ignored benchmark folder.

```powershell
& $py -B -m pip install --only-binary=:all: --no-deps --target artifacts/ue-foundation/damage-benchmark/geometry-lib shapely==2.1.2
& $py -B tools/ue_wrapper/check_damage_exterior.py @inputs --views 24
& $py -B tools/ue_wrapper/check_damage_exterior.py @inputs --views 96
& $py -B -m unittest tests.test_damage_exterior
```

Local exterior-24.json and exterior-96.json contain per-scar attempts, input hashes, timing and visible alpha. The harness verifies the placement digest before testing. Keep the frozen positions, original scale, profile, ordering and nine art pairs. Absolute measurements are for offline Python and this FCA only.

## Method

Split each triangle into cells along transverse intersection lines in barycentric coordinates. Include crossings within one connected part, which contributed 81 additional face pairs. Complete dangling cuts with auxiliary edges inside the same face. Classify each subtriangle using line of sight to its centroid. Split long edges at corresponding shorter edge endpoints only between proven crossing faces. Match ordinary manifold edges or confirmed crossing segments with endpoints agreeing to 1e-7 m. Shared coordinates alone cannot connect surfaces. Test boxes include an overlapping pair with analytic exterior area, nested shells, point contact and a real gap.

Expand one ring at a time across the exposed graph. Unfold onto opposing sides, jointly fit shared coordinates, compare rigid gradient fitting, bounded singular values and a pinned center and direction when a seed survives. Use the original visible portions when the seed is buried. The direction sweep tests exposure sensitivity. It cannot prove every subtriangle fully visible or classify coplanar contacts.

Check all original component pairs, folds, maximum twofold distortion, painted open edges and 0.08 seam tolerance. Compare 129 samples per shared edge after float32 conversion using alpha, diffuse and illumination. A perfect shared-edge match alone cannot detect lost joins. Measure original heavy ship pigment retained as sum of minimum original and fitted alpha divided by original alpha on the same visible samples, 24 rotated directions at 420 square. A provisional 90% overlap screen flags moving scars. This is an additional offline diagnostic, not a user preference or game restriction. No UE shading, repair or gameplay claims.

## Results

24 and 96 directions retained 8,698 and 8,743 subtriangles respectively, with 1,400 and 1,411 cross-face joins. The two trials took 22.34 and 30.45 seconds at about 126 MiB peak working set. Both classified the same five placements as passing. The 96-direction rigid trial follows.

| Scar | Result |
|---|---|
| 5, 24, 30, 32 | All previous passes preserved, including 18/26 at the nacelle. Heavy overlap 93–99%. |
| 28 | New pass on 0/11 and 11/12. Peak stretch factor 1.17, overlap 97.3%. |
| 21 | Geometric pass. Rigid overlap 55%, best alternate 76%. Stronger source anchoring traded drift for excess stretch. |
| 9 | Paint on 14 unmatched edges. Bounded fit misses 2/15. |
| 18 | Five folded faces and 18 painted open edges. |
| 20 | Bounded fit passes distortion but loses 4/6 and 6/15. |
| 29 | Rigid stretch factor 21.5. Bounded fit still exceeds 5.9. |
| 31 | Multi-shell nacelle crossing still folds on five faces and reaches two open edges. Extreme distortion persists on narrow subfaces. |

Coverage uses the sampled exterior, so excluded areas cannot count as proof of correct mapping. Both filtering runs used the same camera set for overlap. Uniformly increasing exposure directions did not resolve the six outstanding placements. Do not close gaps by proximity or promote this trial. Next separate the connected exposed patch into smaller charts with shared cut coordinates, certify only their painted footprint, and retest 31 against 30. Repacking alternative scar poses is a separate experiment and cannot count as a frozen replay pass. Keep ordinary fallback and the enabled manual layout.

81 tests passed including seven exterior checks. Active profile and prepared-layout hashes unchanged. Obsidian sync pending while closed.
