# FCA full-layout recovery, December 13

Offline experiment for OpenSpec 2.2 and 3.2 following [individual retries](2026-12-13-codex-damage-retries.md). The input is the 34-mark experimental exposed-surface layout, not an installed game layout. The target is its measured pre-retry visible union for each of nine artwork channels. Do not apply these numbers as universal density settings.

Run tools/ue_wrapper/check_damage_repack.py with the same --reader, --game and --profile inputs as check_damage_retry.py. Receipt lives at artifacts/ue-foundation/damage-benchmark/repack-fca.json. No layout is exported. The benchmark preserves the two starting fit choices for 20 and 21. Only the regression harness knows FCA indices.

- Score corrections on 24 depth-tested views at width 280. Preserve the other 32 placements. Keep the 78.125 m tile.
- Filter unused placements from the same seeded pool, reserving 15 m around original seeds. Of 52 candidates, 37 passed the local checks. Exclude placements that overlap more than 5% of their alpha mass in any sampled channel. This checks sampled collision, not exact geometric non-intersection.
- Score incremental alpha on the remaining unpainted area. Compare singles and complementary pairs among the best 16 candidates, recomputing collisions before placing a second scar. Stop when no improvement is available. Report achieved values and shortfalls even for infeasible targets.
- The first 12-view single-placement trial returned 18.67% heavy coverage at 37 degrees. The final 24-view paired trial added candidates 13 and 14 to reach 36 marks. Both sampling and search changed between trials.

| Independent views | Stage | Ship light | Medium | Heavy |
|---|---|---:|---:|---:|
| 37 degrees | Original | 4.662 | 9.220 | 18.855 |
| 37 degrees | Corrected | 4.430 | 8.968 | 17.906 |
| 37 degrees | Repacked | 4.675 | 9.463 | 18.878 |
| 113 degrees | Original | 4.654 | 9.183 | 18.854 |
| 113 degrees | Corrected | 4.423 | 8.931 | 17.904 |
| 113 degrees | Repacked | 4.681 | 9.451 | 18.917 |

Each independent sweep used 24 views at width 420. Maximum absolute difference across ship, starbase and organic art on this hull was 0.268 percentage points, inside the one-point pilot tolerance. Ship heavy overlap fell from 0.764 to 0.734 points on the first sweep. No sampled colour or illumination mismatch on paired fitted edges. This does not certify unpaired edges or all original contacts. First paired run took 56.56 seconds with 146.58 MiB peak process memory, including preparation and independent scoring.

Keep library qualification open. Measure failure and fallback by region on other hulls before publishing any layouts. This experiment addresses visible coverage and preserves reviewed controls. It does not implement the UE lookup, repair and breakup checks or runtime fallback. No profile or prepared-layout changes.
