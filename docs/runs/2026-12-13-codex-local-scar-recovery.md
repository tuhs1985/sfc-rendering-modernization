# Local damage recovery on exposed surfaces, December 13

Offline OpenSpec 3.9 and 3.10. The test exercises individual forced charts. No layout installation, runtime integration, client writes, UE rendering or saved-setting changes. The [previous crossing challenge](2026-12-13-codex-contact-challenge.md) supplies the baseline. A trial is a placement attempt. Several attempts can address the same joint.

## Continuity decision after visual review

The sponsor chose the middle remaps on FCA #52 and #152. Retain the low-reuse search and 8% default. For a local remap alone, permit up to 45% excess reuse when all nine masks cross the intended contact, each retains at least 90% of its source pigment, and protected detail retains at least 90%. This provisional bound accommodates the 42.3% observed on #152. Stretch, gap and size rules stay fixed. No hull identifiers enter selection.

Repeating the 109 trials produced 68 crossings, 3 partial and 38 declined. No prior crossing was lost. Nine choices changed on FCA, KDD and ZCL. FCA #52 heavy visible area went from 0.535% to 0.725% and #152 from 0.517% to 0.779%. The two panels matched the reviewed PNGs byte for byte. Other models have numerical evidence only. This does not establish whole-layout density. 158 damage tests passed.

The commands below now write thresholds/continuity and compare to the retained thresholds/recovery.csv baseline. Preserve that baseline. The following original results describe the earlier rule.

## Method and limitations

Measure directional ratio, local stretch and compression per exposed face. Protect valid neighbours. When a majority of a component's painted area exceeds 2x and another component has a painted anchor, rebuild the affected component within this stamp. Try up to four entry edges, unfold from a verified contact and stop propagation at blank pigment. No connections across gaps. Incompatible closures are separated by a three-source-texel smooth fade. This distance field can attenuate nearby paint and has no runtime representation yet.

Keep mask, colour, illumination and roughness on the same coordinates and apply a common fade. CPU face-centre samples exercise nine artwork pairs with forward and reverse material interpolation. Heavy ship pigment guides local diagnosis. Two 24-direction depth-tested sweeps at offsets 37 and 113 measure visible coverage independently. Source retention counts each texel once even if several faces receive it. Excess counts on different surface positions estimate repeat risk. A repeat is not necessarily visible from the same camera.

Experimental review criteria are at least 75% source pigment retained for each mask, at least 90% surviving pigment on protected samples, and at most 8% excess source reuse on the masks and bright heavy artwork. The reuse bound is a separate experimental choice from the historical .08 seam limit. These criteria differ from the 75-point visual ranking. Comparing against the area of the stretched original instead penalized correct repairs. When remapping fails, test feathering without continuation, then 90, -90 and 180 degree turns without resizing. A turned mark must paint both sides of the intended edge on all nine masks. This check rejected a misleading RBC result. Ordinary means decline this attempt and retain fallback eligibility. No fallback frame was rendered.

## Results

109 attempts on 13 models. 34 strict passes all still crossed. 61 attempts crossed after recovery, 8 retained partial pigment without satisfying the nine-mask edge test, 40 declined. Breakdown by action was 49 preserved, 9 local remaps, 8 feather only, 3 rigid retries and 40 ordinary. These are geometry and source reuse tests, not 61 sponsor-approved placements. The original challenge stops trying alternatives after its first strict success, so the pool is biased toward difficult cases.

FCA #52 and #152 both lose the stretched stripe with local remapping, but projected excess reuse peaks at 20% and 42%. The conservative filter picks feathering, keeping at least 83.0% and 86.7% of the stamp across masks. #52 loses the original crossing. #152 still paints the tested edge, although little extends down the visible strut. #155 retained a rotated retry. #55, #70, #99 and #175 declined. Controls #11, #15, #92 and #114 retained the contact. #11 heavy coverage was 0.193% before and after. No user preference has been assumed between the middle and right images.

| Hull | Forced trials | Crossed / partial / declined | Seconds | Process peak MiB |
| --- | ---: | --- | ---: | ---: |
| FCA | 11 | 6 / 1 / 4 | 51.1 | 348 |
| ZCL | 39 | 14 / 5 / 20 | 22.4 | 293 |
| LCA | 6 | 0 / 0 / 6 | 3.9 | 242 |
| LCL | 1 | 1 / 0 / 0 | 3.4 | 279 |
| GFT, LPFT, RFT | 3 | 3 / 0 / 0 | 3.2, 2.9, 2.0 | 308, 278, 242 |
| HDD, KDD | 9 | 3 / 2 / 4 | 3.2, 39.0 | 308, 342 |
| HFF, RBC, RDE | 9 | 9 / 0 / 0 | 4.4, 6.6, 8.2 | 331, 303, 329 |
| RDN | 1 | 1 / 0 / 0 | 4.2 | 294 |

30 additional slender probes select up to three separated shared edges per model by adjacent height relative to edge length. LCA, LCL, GFT, RFT, HFF, RDE and RDN retained all three each. LPFT retained one, RBC two, ZCL none. None of the six original LCA attempts had a safe anchor. PF samples are shared edges, not evidence of overlapping PF parts. HDD and KDD were development controls. HFF, RDE and RBC entered after preliminary tuning. RBC prompted a retry correction. RDN was held back until the final rules and provided four straightforward controls. No per-hull recovery parameters. FDD was exploratory only, with 257 attempts taking 199 seconds before the final rules. Its results are excluded from the comparison.

Mean visible light / medium / heavy percentages for the matched subset retained, including partial results, before and after are FCA 0.144 / 0.297 / 0.903 to 0.139 / 0.268 / 0.580, ZCL 0.181 / 0.375 / 0.774 to 0.155 / 0.321 / 0.647 and KDD 0.085 / 0.174 / 0.351 to 0.075 / 0.155 / 0.301. These losses include removed streaks. The average affected heavy surface share in those subsets fell from 18.9%, 17.9% and 11.4% respectively to zero above the 2x bound. Nominal tile widths were unchanged within each comparison. Before deploying, repack lost coverage at whole-hull level. Do not claim density parity. Timing includes diagnostic views, repeated candidates and chart preparation, with concurrent workers. The comparison stage alone took 15.6 s on FCA and 13.8 s on ZCL. These are not game startup times.

## Reproduction

From the repository root use the original threshold inputs and the same Windows Python. Keep the FCA fits, ranking, geometry and artwork manifest together. Run once per model to isolate memory.

~~~powershell
$game = 'C:\Project\SFC-Remix-Return-Test'
$profile = 'artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json'
$env:OPENBLAS_NUM_THREADS = '1'
foreach ($hull in 'fca','lca','lcl','zcl','gft','lpft','rft','hdd','kdd','hff','rbc','rde','rdn') {
    & $py tools/ue_wrapper/check_local_repair.py --game $game --profile $profile $hull
}
foreach ($hull in 'lca','lcl','zcl','gft','lpft','rft','hff','rbc','rde','rdn') {
    & $py tools/ue_wrapper/check_local_repair.py --game $game --profile $profile --thin $hull
}
& $py tools/ue_wrapper/report_damage_repair.py
& $py -m unittest discover -s tests -p 'test_damage_*.py'
~~~

Local outputs under artifacts/ue-foundation/damage-benchmark/thresholds include recovery.html, recovery.csv, repair-review and thin-review. Earlier directories are exploratory only. 157 damage tests passed. Revisit the duplicate penalty against matched visuals before freezing placements for the UE comparison.
