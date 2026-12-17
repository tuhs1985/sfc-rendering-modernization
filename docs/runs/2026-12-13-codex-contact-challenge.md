# Blind contact challenges and fixed-size damage packing, December 13

Offline phases 2 and 3 of automate-library-damage-layouts. No game session, installation, UE rendering, profile write or cache selection. Reuse the [blind run isolation and inputs](2026-12-13-codex-blind-damage.md). The worker sees one model, the artwork, manifest and profile. Historical joint names enter only during review.

## Where the curve holds

Group exposed links by component pair and include one ordinary shared-edge control per model. Challenge the longest edges at their midpoints from either side, using up to six rotated attempts anchored in common pigment. Require painted samples on both sides for all nine masks, no folds or painted open boundaries, frontier at most .05, stretch at most 2 and sampled edge difference at most .08. On rejection the challenge selects the original mapping for the affected source faces. This exercises local selection in isolation. It does not assemble a runtime hybrid mesh.

| Model | Curved groups / challenged | Ordinary fallback |
| --- | ---: | ---: |
| FCA | 9 / 66 | 57 |
| ZCL | 4 / 9 | 5 |
| KCL, asymmetric MAM, station RSB | 2 / 2 each | 0 |
| GDD, PF GFT and synthetic PF | 1 / 1 each | 0 |

The longest same-component control also used fallback on FCA (open boundary) and ZCL (folds and distortion). The last three models supplied shared-edge controls only. Installed PF designs had all appeared in prior work. For an unseen shape, scale first-LOD GFT positions by (1.21, 1.08, .84) in a temporary MOD under the benchmark folder. Use the same code and discard the temporary file. This tests geometric variation with existing topology.

On FCA the forced test accepted 0–3 and 2–15 of the historical direct links. It fell back on 0–11, 1–21, 2–18, 15–23, 18–26, 18–43, 21–27 and 21–44. See the previous report for bridge, rim, shells, fairings and pylons, including the exposed route around the missing 0–12 edge. One naturally placed scar in the new FCA layout linked six shells on a single mask. The forced test deliberately places paint at difficult boundaries. Its rejection rate cannot predict gameplay frequency. Keep fallback and do not advertise seamless coverage at every joint.

## Fixed physical size

The ordinary reference, measured at density one with 24 views at offset 71 and doubled, varied from 3.80% heavy on RSB to 17.28% on GFT. FCA was 12.38%. The previous adaptive FCA blind trial reached 19.18%. Neither is the general target. For the fixed-size experiment use the earlier pilot ship targets 3.92 / 7.80 / 16.45 percent at density two. Scale the other two families by their pigment areas relative to heavy ship art, giving 4.91 / 8.69 / 14.46 and 5.42 / 9.60 / 16.15. Density scales area linearly. Defaults halve those targets. These are experimental comparisons. Promoting them would lower FCA coverage relative to the adaptive run.

Fit on 24 training views. Test each of the nine channels independently within one percentage point on both 24-view sweeps at offsets 37 and 113. The table uses ship-art means for comparison even on stations. RSB's second and third family means were 4.65 / 8.28 / 13.79 and 5.13 / 9.11 / 15.35. Receipts retain all channels, geometric areas, per-view-set results, shortfalls, fallback reasons and timing. Wall seconds are preparation only. CPU includes checks. Peak memory is per worker. Bytes estimate an uncompressed NPZ, pending a UE representation decision. Several workers ran concurrently.

| Hull / seed | Marks | Light / medium / heavy % | Wall s | CPU s | Peak MB | Bytes |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| FCA 0 | 22 | 3.63 / 6.96 / 16.21 | 50.8 | 61.9 | 192 | 452958 |
| FCA 1 | 22 | 3.68 / 7.03 / 16.22 | 50.2 | 60.9 | 193 | 442178 |
| FCA 2 | 22 | 3.63 / 6.96 / 16.20 | 50.3 | 61.4 | 192 | 441198 |
| LCA 0 | 22 | 3.72 / 7.19 / 16.17 | 7.4 | 9.2 | 146 | 33654 |
| LCA 1 | 22 | 3.89 / 7.39 / 16.56 | 7.5 | 9.3 | 150 | 34158 |
| LCA 2 | 22 | 3.76 / 7.24 / 16.29 | 7.9 | 10.0 | 151 | 34494 |
| ZCL 0 | 20 | 4.18 / 8.67 / 16.36 | 10.4 | 12.2 | 145 | 35912 |
| ZCL 1 | 20 | 4.01 / 8.51 / 16.02 | 8.4 | 10.1 | 140 | 34008 |
| ZCL 2 | 19 | 4.19 / 8.50 / 16.06 | 9.3 | 10.9 | 146 | 36603 |
| GDD | 7 | 3.98 / 7.58 / 16.50 | 10.5 | 12.3 | 186 | 17807 |
| MAM | 125 | 3.79 / 7.47 / 16.57 | 28.8 | 42.4 | 224 | 34421 |
| RSB | 1907 | 3.67 / 7.34 / 15.67 | 20.4 | 34.8 | 168 | 165963 |
| GFT | 1 | 4.09 / 7.61 / 16.41 | 7.1 | 8.3 | 194 | 10245 |
| Synthetic PF | 1 | 4.02 / 7.48 / 16.29 | 10.8 | 12.9 | 255 | 10721 |
| FCA default | 17 | 1.81 / 3.47 / 8.06 | 41.1 | 51.4 | 186 | 416541 |
| LCA default | 16 | 1.81 / 3.48 / 8.10 | 6.6 | 8.4 | 143 | 30716 |
| GFT default | 1 | 1.78 / 3.48 / 8.64 | 14.1 | 15.3 | 221 | 9545 |

All 17 runs passed the offline gates. No alternative seed rejected. Compare seeds 1 and 2 with seed 0 of the same source, artwork, profile and target using damage_targets.variant_errors. Maximum differences across nine means were .085, .385 and .359 points on FCA, LCA and ZCL respectively. No repeated exact anchors across seeds per model. Tile width stayed 78.125 m throughout, 62.5 m for defaults. This holds physical scale constant for each source stamp, not identical footprints between different stamp designs.

The initial 192 candidates are supplemented with 128-candidate batches scored against uncovered pigment. Stop at target, two stalled batches or 110 seconds of recovery, with a 300-second child timeout. Incomplete trials stay offline. The station needed 1,731 extra marks and default GFT needed one same-size replacement. Budget a separate GPU check before assuming the station is economical. Collision and impossible capacity tests retain shortfalls.

At fitted face centres the CPU replay evaluates alpha, colour, illumination and roughness through damage, midpoint blends and reverse repair. It checks a stateless material reference only. Raw roughness changed by .902 at transparent boundaries. Store that raw signal separately and compare the contribution after weighting filtered roughness by damage alpha. Original colour, SI and mask checks remain. The largest remaining sampled edge jump was .076. No claim about GPU filtering, gameplay transitions or full-library acceptance.

## Repeat

Use the previous report's game, model and Python variables. Substitute first-LOD models and layouts as needed. Add --defaults for an in-memory size and density comparison. Omit --pilot to use the ordinary reference.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$profile = 'artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json'
& $py tools/ue_wrapper/damage_blind.py --game $game --source $model --profile $profile --challenge
& $py tools/ue_wrapper/damage_blind.py --game $game --source $model --profile $profile --fixed --pilot --recover --layout 0
& $py -m unittest discover -s tests -p 'test_damage_*.py'
~~~

Local receipts under artifacts/ue-foundation/damage-benchmark/blind use local- and verified-recover-pilot- prefixes. The next decision is the phase 3A isolated UE comparison before cache selection. Preserve current enabled layouts.
