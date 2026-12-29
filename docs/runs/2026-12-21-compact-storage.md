# Compact prepared storage, December 21

OpenSpec 5.3h–j. Offline FCA and Lyran LPFT, two layouts each. Temporary builds reused four existing layouts and card mappings. Building 192 resources took 4.906 s. Repeating took 2.812 s with all 192 reused. Neither measures cold layout generation.

| Active library | Previous | Compact |
|---|---:|---:|
| Referenced bytes | 271,097,909 | 179,573,849 |
| Shared artwork record, bytes | 75,500,563 | 3,127 |
| 59 distinct roughness maps, decimal MB | 21.37 | 5.34 |
| Material access, median ms | 212.235 | 201.455 |
| Including all four damage bindings, median ms | 647.50 | 288.70 |

Ten alternating warm trials in sibling temporary directories. Timings are cumulative. An earlier installed versus temporary comparison showed slower material access. The final comparison matched storage locations and removed a redundant digest calculation. No cold disk, GPU, VRAM or in-game timing claim.

All 192 decoded resources matched byte for byte, including 61 roughness records. All four custom bindings matched and all non-pack attachments had identical SHA-256 digests. No warnings. The profile, active marker and game configuration were unchanged. 116 focused tests passed.

Pair forecast fell from 479,515,840 bytes to 194,497,276 cold or 179,545,142 with observations. Roster estimate fell from 14,648,047,328 to 4,917,249,630 bytes. Only two of 98 models measured. Allow space for staging and rollback.

Installed internal.1 check returned ready, recording off. Developer calibration preflight reports stale cohort replacement qualification. Repeat standalone qualification and rebuild the player before deploying compact data. No game launch or installation changes.
