# Offline packing across 20 ship designs, December 13

OpenSpec automate-library-damage-layouts 2.2 and 3.2 remain open. All six ordinary Lyran paths and seven Mirak paths plus three PF shapes, HCA, RLN, FBCH and FCV. No ordinary fighter-only paths, stations or reserved holdouts. No settings, installed layouts, game files or launcher changes.

Run tools/ue_wrapper/check_damage_roster_pack.py with the same --game, --profile and --reader as check_damage_repack.py. Use --cases for subsets and --thickness for the additional regional probe. Local pack-test and pack-probe JSON files live under artifacts/ue-foundation/damage-benchmark. Uses the census hashes, external Blender reader, deterministic candidate and spacing sweep, 96-direction exposure surface, 24 fitting views and two independent 24-view checks at width 420. Ship artwork percentages below average the two independent sweeps. No placements means zero experimental coverage, not a prediction of in-game fallback.

Fixed trials retain the FCA proof tile of 78.125 m. SCALED trials multiply both tile size and spacing by span divided by 305 m in memory only. The FCA comparison values 3.92%, 7.80% and 16.45% are experimental. Initial choices aim at those values plus other artwork channels. Repacking restores the actual pre-retry visible union, which can itself be too high or too low.

Prep is elapsed time through packing. Total includes seam and independent view checks, and the extra probe on scaled LCL, LDD, LFF and ZDD. CPU is process time. Excludes interpreter and shared input initialization. Single measurements with concurrent activity, not release performance guarantees. Corrected counts successful retries. Flagged counts remaining distortion warnings or solver fallback, not confirmed visual defects.

| Model | Scars | Light % | Medium % | Heavy % | Prep s | Total s | CPU s | Corrected | Flagged |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| FBCH | 77 | 4.92 | 9.77 | 19.93 | 43.42 | 54.65 | 54.08 | 3 | 3 |
| FCV | 142 | 3.99 | 7.93 | 16.84 | 20.95 | 31.90 | 31.56 | 0 | 2 |
| GFT | 1 | 1.51 | 3.93 | 6.28 | 5.81 | 6.88 | 6.73 | 0 | 0 |
| GFT-SCALED | 38 | 3.62 | 7.25 | 15.58 | 3.07 | 5.52 | 5.47 | 0 | 0 |
| HCA | 31 | 4.11 | 8.38 | 16.31 | 3.18 | 5.04 | 5.03 | 0 | 0 |
| LCA | 32 | 4.00 | 8.17 | 16.19 | 3.29 | 5.15 | 5.11 | 0 | 0 |
| LCL | 17 | 4.06 | 8.45 | 15.40 | 3.41 | 4.86 | 4.81 | 0 | 0 |
| LCL-SCALED | 40 | 3.95 | 8.10 | 16.09 | 3.04 | 5.37 | 5.34 | 0 | 0 |
| LDD | 1 | 0.45 | 1.02 | 1.61 | 4.93 | 5.94 | 5.91 | 0 | 0 |
| LDD-SCALED | 35 | 4.46 | 8.90 | 16.76 | 3.45 | 5.95 | 5.91 | 0 | 0 |
| LDN | 104 | 4.04 | 8.20 | 16.23 | 3.15 | 5.78 | 5.70 | 0 | 0 |
| LFA | 181 | 3.80 | 7.65 | 16.20 | 3.99 | 7.57 | 7.53 | 0 | 0 |
| LFF | 6 | 1.84 | 3.93 | 6.73 | 3.90 | 5.00 | 4.98 | 0 | 0 |
| LFF-SCALED | 41 | 4.08 | 8.45 | 16.22 | 2.89 | 5.13 | 5.05 | 0 | 0 |
| LPFT | 0 | 0.00 | 0.00 | 0.00 | 4.04 | 4.04 | 4.02 | 0 | 0 |
| LPFT-SCALED | 25 | 3.95 | 8.00 | 15.92 | 2.95 | 4.51 | 4.45 | 0 | 0 |
| RFT | 0 | 0.00 | 0.00 | 0.00 | 3.42 | 3.42 | 3.42 | 0 | 0 |
| RFT-SCALED | 42 | 4.02 | 8.07 | 16.56 | 2.37 | 4.48 | 4.48 | 0 | 0 |
| RLN | 32 | 4.01 | 7.90 | 16.06 | 2.96 | 5.24 | 5.22 | 0 | 0 |
| ZCA | 52 | 4.45 | 8.72 | 17.60 | 3.79 | 5.86 | 5.81 | 1 | 0 |
| ZCL | 25 | 4.13 | 9.03 | 16.34 | 5.58 | 7.44 | 7.25 | 1 | 1 |
| ZCV | 85 | 4.14 | 8.29 | 16.47 | 3.36 | 5.78 | 5.77 | 0 | 3 |
| ZDD | 5 | 2.76 | 5.30 | 9.84 | 6.05 | 7.31 | 7.16 | 0 | 0 |
| ZDD-SCALED | 18 | 4.16 | 8.37 | 16.42 | 3.93 | 6.15 | 6.09 | 0 | 0 |
| ZDN | 73 | 4.71 | 9.02 | 18.15 | 6.23 | 8.50 | 8.34 | 0 | 2 |
| ZFA | 97 | 3.95 | 7.81 | 16.34 | 3.61 | 6.03 | 6.00 | 0 | 0 |
| ZFF | 14 | 4.71 | 10.17 | 16.59 | 3.45 | 4.95 | 4.92 | 0 | 0 |

## Thin regions

Separate 8,192-point visible-surface sample from 16 views per selected layout. Thin means the nearest other surface along either direction of the normal is within 9.766 m (one eighth of the reference tile). LPFT uses one eighth of its reduced tile. Overlapping shells can also register as thin. Unresolved rays are listed separately. Matched repeats reproduced the original coverage arrays exactly.

| Model | Thin samples | Thin heavy % | Thicker heavy % | Open samples |
|---|---:|---:|---:|---:|
| LCA | 4024 | 8.77 | 23.69 | 0 |
| LCL | 3783 | 14.82 | 14.91 | 0 |
| LCL-SCALED | 3783 | 15.97 | 16.53 | 0 |
| LDD | 6122 | 0.44 | 4.43 | 5 |
| LDD-SCALED | 6122 | 17.32 | 16.29 | 5 |
| LFF | 6271 | 3.21 | 16.47 | 0 |
| LFF-SCALED | 6271 | 14.63 | 22.11 | 0 |
| LPFT-SCALED | 5827 | 15.62 | 16.47 | 0 |
| ZCA | 3434 | 10.58 | 22.78 | 117 |
| ZCL | 4942 | 11.44 | 25.60 | 34 |
| ZDD | 7618 | 11.19 | 1.89 | 0 |
| ZDD-SCALED | 7618 | 17.19 | 11.18 | 0 |

## Limits

Nine distortion warnings remain across FBCH, ZCL, ZCV and ZDN. FBCH added four scars and is over the pilot reference. The initial FCV run stopped after 17.31 s on a singular fit. The offline fitter now isolates numerical failures by lifting the affected original chart onto exposed faces. Two of 142 placements used this path. No sampled seam jumps across fitted pairs. This does not qualify open edges or certify visible appearance.

Try a size ceiling for smaller hulls and local spacing based on underpainted regions. Retain the fixed-size comparison. Whole-layout results alone miss thin-area undercoverage on LCA, ZCA and ZCL. No runtime adoption or changes to saved settings.
