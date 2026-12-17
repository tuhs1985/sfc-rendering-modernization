# Adaptive damage sizing across 20 hulls

Offline only. Same 20 designs, original artwork, geometry hashes and training/validation split as [fixed packing](2026-12-13-codex-roster-packing.md). No generated layouts installed. All 11 profile and prepared-layout hashes unchanged. No game or GPU test.

Run tools/ue_wrapper/check_damage_adaptive.py at the repository root using the same --game, --profile and --reader inputs as check_damage_roster_pack.py. Retain pack-test-*.json controls. New local receipts are adaptive-<model>.json under artifacts/ue-foundation/damage-benchmark.

## Whole hull

Percent of visible hull covered by ship artwork, averaged over two independent sets of 24 angles at width 420. Reference 3.92 / 7.80 / 16.45 with one percentage point tolerance. These are research comparisons. The ceiling multiplies tile and spacing by min(1, longest extent in metres / 305). The configured tile never grows. Fixed zero indicates no experimental placement. Prep includes adaptive analysis. Total includes separate verification. Timings are single wall-clock observations, sometimes concurrent, excluding shared initialization.

|Hull|Fixed heavy|Ceiling heavy|Final light|Medium|Heavy|Scars|Prep s|Total s|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|LCA|16.19|16.19|3.84|7.94|15.67|43|5.43|10.38|
|LCL|15.40|16.09|3.95|8.10|16.09|40|3.66|6.01|
|LDD|1.61|16.76|4.46|8.90|16.76|35|4.25|6.77|
|LDN|16.23|16.23|4.01|8.15|16.14|113|5.03|11.44|
|LFA|16.20|16.20|3.90|7.86|16.62|194|7.02|15.34|
|LFF|6.73|16.22|3.96|8.26|15.91|46|4.90|9.39|
|ZCA|17.60|17.60|4.12|8.11|16.23|58|6.19|11.51|
|ZCL|16.34|15.58|3.98|8.49|15.85|39|6.71|11.86|
|ZCV|16.47|16.47|3.96|8.05|15.69|107|7.79|13.85|
|ZDD|9.84|16.42|4.16|8.37|16.42|18|4.83|7.07|
|ZDN|18.15|18.15|4.33|8.36|16.65|76|7.99|13.79|
|ZFA|16.34|16.34|4.04|8.03|16.73|119|6.82|13.04|
|ZFF|16.59|16.38|4.24|8.35|16.38|24|3.56|5.60|
|LPFT|0.00|15.92|3.95|8.00|15.92|25|3.39|5.35|
|RFT|0.00|16.56|3.93|7.90|16.21|44|4.25|8.95|
|GFT|6.28|15.58|3.62|7.25|15.58|38|3.36|6.04|
|HCA|16.31|16.31|3.99|8.22|15.86|37|4.69|9.14|
|RLN|16.06|16.06|4.01|7.90|16.06|32|3.56|6.33|
|FBCH|19.93|19.93|4.92|9.77|19.93|77|56.23|75.87|
|FCV|16.84|16.84|3.99|7.93|16.84|142|33.64|52.68|

## Local distribution

Before means after applying the ceiling. After means after the local pass. Values are heavy percentages. The 8,192 independent visible samples use nearest surface along either normal direction as a thickness proxy. Nearby intersecting shells may also register as thin. Open rays are excluded from the regional comparison. Same threshold as the prior probe, 9.766 m on ships and one eighth of the reduced tile on PF.

|Hull|Thin before|Thin after|Thicker before|Thicker after|Removed|Added|
|---|---:|---:|---:|---:|---:|---:|
|LCA|8.77|16.21|23.69|15.94|6|17|
|LCL|15.97|15.97|16.53|16.53|0|0|
|LDD|17.32|17.32|16.29|16.29|0|0|
|LDN|13.32|15.19|17.75|15.95|5|14|
|LFA|11.21|12.32|18.18|18.19|0|13|
|LFF|14.63|16.68|22.11|14.92|4|9|
|ZCA|10.58|14.76|22.78|16.88|7|13|
|ZCL|9.90|16.47|23.93|14.79|8|18|
|ZCV|8.14|12.06|24.38|18.37|11|33|
|ZDD|17.19|17.19|11.18|11.18|0|0|
|ZDN|13.45|16.35|20.74|17.20|8|11|
|ZFA|12.87|15.78|18.41|17.33|3|25|
|ZFF|18.36|18.36|9.76|9.76|0|0|
|LPFT|15.62|15.62|16.47|16.47|0|0|
|RFT|14.80|15.65|19.44|16.84|2|4|
|GFT|18.06|18.06|15.87|15.87|0|0|
|HCA|11.23|16.04|19.10|16.07|3|9|
|RLN|16.31|16.31|11.08|11.08|0|0|
|FBCH|20.04|20.04|20.98|20.98|0|0|
|FCV|17.14|17.14|17.08|17.08|0|0|

Local fitting uses a different set of up to 16,384 samples and protects corrected and flagged placements. If thin regions trail thicker regions by more than two points and fall below the heavy reference by over a point, search at 60% of the capped size. Both regions must have at least 5% of samples. Seek at least 65% of new heavy paint on thin regions. Score the three ship levels jointly with whole-hull coverage weighted fourfold. Double-check overlap against the full training set across nine artwork channels and retry conflicts. The larger search pool and top-up address local candidate starvation and sampling error. This pilot does not address thick-only deficits.

Heavy passes improved from 10 to 17 to 19. All-level passes improved from 8 to 15 to 18. LDD medium and FBCH medium/heavy remain high. Thin coverage improved on all 11 adjusted layouts. LFA and ZCV remain near 12% thin coverage. No sampled seam jumps on paired fitted edges. The earlier residual distortion warnings and two FCV fallback fits remain outside this sizing task. RFT, LDN, LFF and ZDN repeats reproduced both coverage sweeps, regional probes and seams. 104 focused tests passed.

Keep the feature in offline preparation pending regional quality review, cost reduction on complex hulls and existing OpenSpec integration gates. No default size change, game-start work or enabled layout replacement.
