# Roster damage census, December 13

## Scope and reproduction

Development-only, read-only inputs. Use the repository Windows Python from the repository root. No Blender application, Unreal Editor, SFC process or installed packages from another project are launched. Pass the trusted local Blender project's standalone source explicitly. Its SHA-256 is pinned in the census tool. No reader source or proprietary model data is copied into this repository for distribution. Permission for independent redistribution remains unverified.

```powershell
$python = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
& $python -B tools/ue_wrapper/roster_census.py --reader 'C:\Project\Blender SFC Mod Import Export\addon\io_scene_sfc_mod\mod_format.py' --game 'C:\Project\SFC-Remix-Return-Test' --profile artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json
& $python -B tools/ue_wrapper/roster_report.py
& $python -B -m unittest tests.test_roster_census
```

Append `--verify-captures` to the first command to require exact agreement with the retained six-model audit. That check compares all ordered positions, triangle corner indices, corner normals, UVs, material slot numbers and polygon offsets. The first run passed FCA, FBCH, HCA, HFT, RLN and FCV. Those comparisons do not establish runtime identity for other models, transformed variants, multiple LODs or fragment inheritance.

Outputs under `artifacts/ue-foundation/roster-census` are local analysis only. The census JSON is checkpointed after each result. Wait for successful command completion before creating reports. The CSV includes all three artwork triplets, and the HTML is filterable and sortable. No prepared layouts are written. Process working set peaks are lifetime per worker, not additive simultaneous peaks. Layout and total seconds measure offline jobs, not gameplay latency.

## Roster and measurements

Resolve qualifying Geometry paths from shiplist and ftrlist in the copied game. Fold case and slashes. Include ship, fighter and station references even if a special row also names the same hull. Exclude SPECIAL, MONSTER, PLANET and NONE rows. 1,427 qualifying references map to 112 paths. Of 409 MOD files, 136 are separate break files and 161 are outside the selected roster, including scenery, special objects and unused assets. A non-roster file is not necessarily invalid. All 112 selected files contain one MOD0 and triangular polygons, totalling 118,633 triangles.

Use the longest model-axis span at the FCA 305 m scale. No instance transforms or claims of canonical ship length. Estimate accessible area with 12,000 area-weighted samples and 24 ray directions per mesh. Narrow openings and coincident surfaces are limitations. Measure steep bends above 45 degrees on two-sided edges. Count pairs of fan-split edge components with positive length transverse crossings. Coplanar overlaps, tangencies, edge-only contacts and self intersections within a single component are outside that count.

Compare ordinary surface packing in memory at density 2 and scale 1.25. All nine alpha masks use the copied game art. Estimate coverage using depth-tested 280-square orthographic projections over 12 Fibonacci directions. The primary summaries use station art on station references and standard art on ships and fighters. This is an analytic convention, not evidence of the family selected by game code for each model. Stamp counts are achieved placements, not theoretical maxima.

| Group | Paths | References | Median light | Median medium | Median heavy | With transverse crossings |
|---|---:|---:|---:|---:|---:|---:|
| Ships | 80 | 1,218 | 2.23% | 4.31% | 9.38% | 33 |
| Fighters | 14 | 68 | 2.43% | 4.61% | 10.34% | 1 |
| Stations | 18 | 141 | 0.66% | 1.19% | 2.03% | 5 |

The ordinary FCA result (13.25% heavy) is separate from the enabled custom layout (16.45% at 48 views). No active layout was substituted. Results are unsuitable for claiming library-wide curved wrapping.

## Follow-up checks

Re-evaluated GBS, XSS, HSB, KSB, HFT, GFT and RLN with 24 directions at 560 square. Station heavy coverage differed by under 0.04 percentage points. XSS reserved 370 of 394 triangles for 333 marks but achieved only 0.836% heavy coverage. HSB reserved 647 of 658 for 625 marks at 1.151%. Current one-stamp-per-triangle storage limits large panels. Swapping station art to standard art on the same station placements only raises median heavy from 2.03% to 2.30%. Median accessible area per stamp was about 14,020 square metres on stations and 2,579 on ships. Compare offline panel subdivision or a separate multi-stamp layer before increasing the global density control. HFT and GFT each had two marks but measured 1.84% and 13.03% heavy at higher resolution. Test actual footprint fit independently of mark count.

Reserve KCL, GDD and RSB for blind placement comparison. Their census measurements may be used as controls but do not tune candidate generation on these models. Include non-stock inputs before making portability claims.

## Verification and next decision

The four-worker first pass took 76.323 seconds including six capture checks. The second pass without captures took 74.888 seconds. All common non-timing and non-memory measurements matched for 112 rows. Peak individual worker working sets reached 94.18 MiB in the first run and 91.94 MiB in the second. All five profile hashes, the enabled selection and all five stored layout file hashes were unchanged. Report CSV and HTML each contained all 112 rows.

There were 112 distinct file hashes but 102 distinct ordered position and triangle streams. GBS/HBS/IBS/KBS/LBS/RBS/XBS share one geometry. GMS/HMS/LMS/RMS/ZMS share another. Geometry analysis can be reused subject to the usual full identity and layout checks. Median triangle reservation was 37.15% for ships, 32.75% for fighters and 85.25% for stations. The count of 39 paths with transverse intersections is a screening result, not a count of damaged seams.

Next isolate placement limitations on sparse large panels and validate generalized corner matching with reordered and modified negative controls. The present development reader is external and hash-pinned. Its standalone import succeeded. Packaging or relicensing it is separate work. No GPU or game run required for this census.
