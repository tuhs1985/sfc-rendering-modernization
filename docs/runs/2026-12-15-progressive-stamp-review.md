# Progressive stamp review set 01 — 2026-12-15

Review-03 is private and pending art review. The approved A controls retain the H07 pixels, placement and widths. All other widths are trial frame widths including the gutter. No production art, runtime, atlas or scuff changes.

Local evidence lives in C:/Project/SFC-Damage-Art-Review/Set-01. Open Review.html in place for the FCA comparisons, clay and offline sheets. SFC-Damage-Review.zip contains only the two manifests and fifteen authored maps. Keep the FCA captures local.

## Authoring and offline checks

Each of the nine new identities has three editable Blender masters. Use the rev2/Master-02.blend in a tier when present, otherwise Master-01.blend. The second pass adds a recessed service deck where dark gaps overwhelmed the structure. The clay boards show plan and opposing grazing views. The 2D finish uses independent heat placements, broken char and selective exposed metal. Review-02 had too few opaque continuous slope samples on Light Photon C. Review-03 extends coverage over deformed metal on photons and ruptures without changing the checker.

Run finish3.py and verify3.py from the private folder against retained projections. The inspector and offline reader accepted all 12 IDs. All 36 cells passed raw projection checks and 288 orientation checks. The tests also checked premultiplied mip levels, clear eight-pixel gutters, increasing coverage and emission, 16-bit height and ZIP readback. A matches the pilot across all fifteen maps. Each tier has four unassigned fourth-row cells with zero alpha and heat, flat DirectX normals, linear roughness 128 and height 32768. The pale and dark boards include 256, 64 and 32 px views.

## FCA material preview

The local UE 5.8.4 inspector rendered the same face at near and 4.8× camera distance. Each identity has three cooled, three heated in reverse tier order and three distant cooled views. Heavy adds quarter orbits and opposing 10° and 190° rig offsets at both distances, plus one quarter-turned and mirrored close view. The 216 selected frames use original FCA receipts for Rupture A and all phasers, verified identical across both map sets and manifests. The earlier batch stopped intentionally after those views. UE03 contains the remaining seven sequences. The viewer reads the selected files directly. Height remains an offline reference. These are standalone renders, with gameplay persistence and live damage transitions untested.

At 4.8× distance, the count of pixels differing from clean by more than three levels in any channel increased at every tier for all 12 IDs. Light ranged from 113 to 399 pixels, Medium from 371 to 1,019 and Heavy from 703 to 2,035. The same threshold against flat-normal controls changed 13,615 pixels for rotated and mirrored Rupture C, 10,895 for Phaser B and 11,461 for Photon D. This demonstrates relief response alongside the directional projection tests. The final clean bookends matched exactly. All 30 viewer modes loaded in headless Edge. Blender, UE and the test browser closed.

## Review recommendations

| Identity | Frame (m) | Decision for review |
| --- | ---: | --- |
| Rupture B | 34.18 | Keep the narrow taper. Check it against Phaser B at distance. |
| Rupture C | 43.64 | Keep the hook. Its wider end exposes the recessed structure well. |
| Rupture D | 39.20 | Keep the branching junction. The arms remain distinct when heated. |
| Phaser B | 50.40 | Keep the long sweep and widening exit. Check length beside A. |
| Phaser C | 43.64 | Review the even spacing. Both cuts survive reduction but look mechanical. |
| Phaser D | 46.80 | Keep the skips. Light reads as separate dots until the groove develops. |
| Photon B | 35.20 | Review the oblique tail against the shorter phaser strikes. |
| Photon C | 31.60 | Keep the cluster. Check merging pits as it gets heavier. |
| Photon D | 32.80 | Review the radial silhouette. The pointed ends risk a star shape. |

Review B–D individually before promotion. Leave the fourth row unassigned. The separate scuff shine and persistence check remains open.
