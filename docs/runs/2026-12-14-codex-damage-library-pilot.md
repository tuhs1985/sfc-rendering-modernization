# 4.1–4.2 — Offline library pilot

Sponsor accepted all six crossing examples from [3B.2](2026-12-14-codex-ue-card-fitting.md). Preserve a preference for lower reuse without a blanket 8% rejection. That review did not approve a whole-hull density change.

## Identity and recovery

The v2 index separates relative model aliases and file SHA-256 from ordered points, polygons, materials, corner normals, UVs, physical scale and LOD. Layout keys include the generator revision, family, variant, projection options, density, scar size, feathering, all nine original artwork pairs and an optional card digest. Live light controls are excluded. Original footprint preparation uses all families, so any of those images changes the key. The worker currently builds from original art only. The custom pack selector remains unwired.

Each content-addressed index page is limited to 64 KiB. A small candidate root points at ordered pages. Lookup checks source and geometry-derived key before returning a layout hash. Persisted charts carry source face indices, barycentric subdivisions, scar regions and UV coordinates. These are preparation records for the atlas. No UE consumer or live marker switch is included yet.

One isolated CPU worker runs at a time, with single-thread numerical libraries. It emits file progress and writes verified checkpoints. Cancellation uses the unique path in the start event. Worker output, checkpoints, scratch files and candidate roots stay under wrapper data. The current v1 selection stays separate. The worker checks a 64 MiB free-space reserve plus estimated output bytes. No full-library concurrency estimate yet.

Process tests used a real pseudo-fighter, cancellation on the next model, restart, a forced exit after flushing a pending candidate and before replacement, a forced disk reservation failure, a malformed input, a temporary Windows junction and a corrupt layout. The candidate stayed intact on failed switches. A resumed job reused verified work and regenerated a damaged object. These tests exercise the candidate boundary, not launcher activation. Unit tests include default and changed options, all image positions, aliases, removals, revised sources, page corruption, chart validation and a 600-entry synthetic index. 184 damage tests passed.

## Measurements

Copied game, surface-packing-proof-20261212 profile, original artwork, family 0 and variant 0. The final worker includes thin-surface balancing and two extra validation view sets. Values below supersede the faster exploratory build. They include chart preparation and verification inside the worker, excluding parent startup.

| Model | Time | CPU | Peak working set | Layout bytes | Scars |
|---|---:|---:|---:|---:|---:|
| LPFT | 7.25 s | 7.20 s | 310 MiB | 44,569 | 25 |
| FCA | 79.13 s | 78.11 s | 339 MiB | 623,514 | 36 |

The second invocation reused both in 0.45 seconds including parent startup. These are explicit offline costs. All six saved appearance profile hashes matched. No gameplay, package qualification or fleet-wide preparation occurred.

## Visual review before 4.3

Review figures in artifacts/ue-foundation/data/curved-layouts/v2-pilot/fca-review.png and fca-compact.png. CPU visualization of original artwork on neutral hulls, taking the strongest alpha when scars overlap. A is enabled v1 88103f46. B reads the staged v2 charts from disk. C is a review-only control removing five complete scars to minimize deviation from the original three-level target over 12 directions. It preserves size and placement of the rest. It can remove a desirable crossing. No C layout was stored.

| Projection | A current | B automatic | C coverage correction |
|---|---:|---:|---:|
| Light above | 4.33% | 5.85% | 4.41% |
| Heavy above | 18.98% | 24.21% | 18.85% |
| Heavy below | 15.95% | 16.77% | 15.47% |

B measured 4.74%, 9.57%, 19.18% across the independent view sets. C measured 3.91%, 8.04%, 16.12% on its own optimization views. Only the table compares the same views. Recheck independent views after choosing a policy. Sponsor selected B, the automatic 36-scar FCA, and found all three examples acceptable. Keep the untrimmed automatic result as the reference. C remains a diagnostic control. This does not authorize a global density increase or change saved profiles. The worker still depends on the local development geometry library. The launcher, packaging and deferred reads are outstanding.

## Reproduction

From the repository with the Windows project Python, supply the copied game root and saved profile. Preparation writes only the pilot subdirectory. The comparison also requires the corresponding enabled v1 FCA reference.

~~~text
python tools/ue_wrapper/prepare_damage_library.py --game GAME --profile PROFILE --label pilot assets/models/lpft/lpft.mod assets/models/fca/fca.mod
python tools/ue_wrapper/check_library_process.py --game GAME --profile PROFILE
python tools/ue_wrapper/view_library_layout.py --game GAME --profile PROFILE --label pilot
~~~

## B to lookup atlas

A single stamp per source triangle cannot represent B. Across twelve 320 px views, picking one chart per face by summed visible alpha over all tiers (still allowing subdivision) lost 1.34/1.76/4.48% of FCA pigment and 24.79/29.43/31.92% on LPFT. This is a simulated restriction, not a measurement of v1 gameplay.

The offline worker now keeps the chart checkpoint, builds a separate immutable tagged UV atlas, verifies it and indexes both addresses. The renderer can sample original artwork later. Highest summed tier support wins at each texel. The scale trial uses two samples per metre at 305 m and above and increases inversely with span on smaller craft, up to 16. Guard pixels extend across original triangle edges. Bounds are 1024 × 4096 per lookup, with unsupported layouts kept out of the candidate. The dimensions, tag limit and sampling policy remain experimental. Revisit large faces before full-roster preparation.

| Model | Atlas bytes incl. corners | Extra worker seconds | Light / medium / heavy coverage change vs direct | Maximum relative absolute alpha error |
|---|---:|---:|---|---:|
| FCA | 6,067,556 | 1.91 | −0.092 / −0.153 / +0.119% | 1.239% |
| LPFT | 3,244,196 | 1.48 | −0.050 / +0.127 / +0.938% | 2.254% |

These are relative percentages of reference pigment. A fixed two samples per metre produced 16.53% heavy absolute error on LPFT. Warm preparation reused both charts and atlases. Isolated process recovery rebuilt a truncated atlas without refitting. 187 damage tests passed. On UE 5.8 the isolated DamageLookup shader used the saved atlas data on two views per model. Worst channel error versus CPU atlas sampling was 0.00115% or less. Repair reversed exactly. Doubling red emission and halving roughness preserved alpha and red colour. This measures shader parity, separate from chart fidelity and live insertion. Use the preparation command above then check_library_atlas.py and check_library_gpu.py in tools/ue_wrapper with --game and --profile. GPU additionally takes --engine C:/Project/Dependencies/UE_5.8 and requires the existing isolated AtlasProof build.

## Station sizing preview (B selected)

KBS spans 1,584 m. Cancelled the full unscaled station job during offline preparation. No station candidate activated. Reproduce with tools/ue_wrapper/view_station_scale.py --game GAME --profile PROFILE. Local output under data/curved-layouts/v2-station-study/scale.png. The sizing preview uses real starbase artwork and seeded rotated placements before contact repair and final atlas fitting. The alternatives change positions as well as width. A uses FCA-scale stamps, B uses square-root growth beyond 305 m, C uses linear growth. For 1,853 / 348 / 70 placements, heavy training coverage was 14.48 / 14.44 / 14.35%, and this particular viewing angle shows 14.89 / 15.83 / 20.14%. These are visual alternatives, not final packing times or launcher settings. Keep the approved FCA reference unchanged. No live consumer switch until matching, family and fallback are qualified.

## Station B and final distortion checks

Use square-root scale above 305 m for the starbase family, leaving ordinary ship scale unchanged. The first KBS atlas overflowed. Trial packing now lowers sampling by 5% of the original rate per step to a minimum of half, without resizing scars. Outside that range use fallback. KBS fit at 0.614 samples/m. Break ties between transparent marks by distance to pigment, allowing the shader to interpolate original UVs through empty guard pixels. With identical KBS placements heavy relative absolute error versus direct charts dropped from 6.149% to 0.177%. FCA and LPFT heavy errors dropped to 0.538% and 0.260%. These figures compare the saved alpha lookup to direct sampling in twelve offline views.

KBS retained 341 placements, coverage 4.96 / 8.75 / 14.51%, 30.66 s fitting + 6.11 s lookup worker, 30,874,364 bytes including corners. FSB initially had 608 placements and 19 fit warnings. Final heavy sampling flagged nine visible stretched marks including streaks on supports. Rechecking after rotations and filling only from qualified spare positions removed nine and added thirteen. 612 final placements, 12 with no sampled heavy pigment, zero remaining flags under this sample. No claim for unobserved angles. Validation coverage changed from 5.262 / 9.193 / 15.184% to 5.230 / 9.174 / 15.203%. Repaired FSB took 120.20 + 5.61 s in offline workers and 33,235,252 bytes. Some CPU testing overlapped. Warm replay reused it. Standalone UE 5.8 on the repaired FSB passed repair and independent shading checks from two angles, worst CPU atlas to GPU relative error below 0.011%. KBS GPU proof predates the transparent guard change. No live run or selection change.

Reproduce with prepare_damage_library.py --family 1 and --label station-check for assets/models/kbs/kbs.mod or station-repair for assets/models/fsb/fsb.mod, including --game and --profile as above. Use the same label with view_station_atlas.py, check_library_atlas.py, and check_library_gpu.py (GPU also needs --family 1 and --engine). check_station_stretch.py --label station-repair checks the final layout. With the retained prior large-station fixture, --label large-station --compare station-repair writes matching-camera comparison.png under v2-station-repair. The highlighted areas lose local marks. Sponsor review pending on redistribution versus retaining some smaller local damage.

192 damage tests passed. Offline damage_lookup.resolve matched the retained FCA packet with 6,370 faces and independently supplied model hash, family, LOD, variant, art and scale. This is a reader boundary only. Still need verified live family and source binding, worker invocation, UE surface material and launcher integration. Keep 4.3 and 5.1 open. The separate art effort's optional normal and height maps are recorded as future design work only.
