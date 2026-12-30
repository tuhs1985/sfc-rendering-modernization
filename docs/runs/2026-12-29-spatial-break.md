# December 29 — spatial transfer of hull damage to BRK fragments

## KCL first

The recorded mission (local run 20261229-133759-389577-in-game) had prepared layouts active for FCA and LPFT only. KCL was outside that selection. Preparing KCL separately exposed a second problem. The old UV and normal signatures found no usable anchors between the intact 350 faces and the 403 BRK faces. Changing the selected library alone would not have fixed this.

Explicit preparation now estimates uniform scale and translation from distinctive triangle shapes and verifies positions and winding in the intact model's rest frame. It records oriented corner indices and, for contained subdivisions, weights inside one intact triangle. Ambiguous transforms, overlapping exact claims, reversed faces, gaps and unmatched cuts are unsafe. Unmatched UVs stay blank. The original half-fragment cutoff was removed in 5Q.B3. After identity checks, one verified hull face is enough. Zero matches retain fallback. Geometry, ownership and fragment checks remain in force. The solver runs outside gameplay. Deferred staging applies the recipe to the selected variant. Existing break.1 records remain readable and new preparation writes break.2.

KCL matched 341/403 faces and all five pieces. The other 62 faces have no verified transfer. Replaying the recorded revision 5 parent and revisions 36–40 through the source reader and definition publisher gave all five pieces the correct parent lookup on first publication in both variants (ff9f54601c54 and ee1a2efbb0f6). This is a packet check, not a rendered gameplay test. The optional material preload still misses kcl_1_5 and kcl_1_5i, which the intact parent does not supply. The real fragment definitions succeed. Check BRK-only material resolution separately before claiming seamless timing.

## Fleet after 5Q.B3

Replaying the same prepared files with no percentage cutoff admitted 76/76 pieces in each variant. All 11 additional fragments carried valid UVs (249 and 245 additional triangles respectively). Comparing per-face.jsonl against results.jsonl showed only admission flags changed. Unmatched surfaces keep blank damage coordinates. A one-of-four fixture failed before the change and passed afterward, with zero matches, ambiguous parent and wrong geometry still rejected. All 122 tests, four Shipping checks (per-face-qualification) and both preflights passed again. The historical roster scan below predates this change.

## Fleet before 5Q.B3

Two Progressive-01 variants per eligible LOD 0 model in an isolated unpublished library. FFT, HFT, IFT and KFT remain excluded under the fighter policy. Both variants admitted the same 65/76 fragments, previously 20/76 by geometry. 18,336/20,154 triangles correspond. Valid atlas coordinates include data on pieces below the admission threshold and measure neither visible paint nor surface area.

| Hull | Matching faces | Admitted pieces | Faces with UVs, first / second |
| --- | ---: | ---: | ---: |
| FCA | 6370/6370 | 4/4 | 3559 / 4262 |
| FCV | 6650/6650 | 5/5 | 5174 / 5368 |
| HCL | 487/520 | 5/5 | 275 / 326 |
| HCV | 416/569 | 5/6 | 352 / 376 |
| ICV | 415/821 | 2/5 | 385 / 386 |
| IDD | 388/702 | 4/5 | 364 / 364 |
| KCA | 531/694 | 4/5 | 307 / 313 |
| KCL | 341/403 | 5/5 | 295 / 274 |
| KDD | 528/684 | 3/5 | 410 / 408 |
| LCL | 407/423 | 5/5 | 307 / 308 |
| LDD | 488/507 | 6/6 | 323 / 341 |
| LPFT | 334/386 | 4/4 | 147 / 185 |
| RDD | 321/414 | 7/8 | 281 / 273 |
| RFT | 225/360 | 2/3 | 201 / 194 |
| RLN | 435/651 | 4/5 | 273 / 252 |

A separate LOD 0 geometry scan of 78 available roster pairs increased models with any correspondence from 33 to 77 and eligible pieces from 90 to 307. ZCA remains on fallback. No model lost eligible pieces. This scan did not generate all roster layouts.

## Verification

- A fresh BRK preparation pass over the 15 loaded parents took 1.779 seconds total (KCL 38.6 ms). Reuse took 171 ms total (KCL 10.4 ms), with the solver blocked to detect recomputation. Fresh files matched the previous bytes. These times exclude intact layout generation and gameplay.
- 122 offline regression tests passed, including native shared memory. Single and six-owner additive and replacement Shipping qualifications passed. Timed check.cmd without execution and untimed calibration preflights passed. No gameplay or visual acceptance claimed.
- Local evidence under artifacts/bridge-simulator/transfer52 includes kcl.json, fleet.json, results.jsonl, geometry.json, fleet.log and qualification. To repeat the prepared-file check from the repository root with the project Python, substitute kcl.json for fleet.json to run KCL alone.

~~~powershell
$lab='artifacts/bridge-simulator/transfer52'
python -B tools/ue_wrapper/check_spatial_break.py --directory "$lab/data/curved-layouts/v2-check" --profile artifacts/ue-foundation/appearance/profiles/progressive-01-20261216.json --scratch $lab --manifest "$lab/fleet.json"
~~~

Profiles and active selection were preserved (selected.json SHA-256 prefix 74aa150167d2). The isolated test did not activate KCL. Prepare a library containing the desired models before gameplay. The evidence allowance was restored by archiving 37 verified redundant v2-variants-dec16 files (203,579,228 bytes) under D:/Project/SFC Modernization/SFC-Modernize Engine/Archive/SpatialBreak-20261229. SHA-256 checks covered the local library and archive before removal.
