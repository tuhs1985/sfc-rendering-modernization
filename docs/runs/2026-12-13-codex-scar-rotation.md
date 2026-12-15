# Independent scar rotation, December 13

Offline study on the damage branch. No profile, launcher, UE, prepared-layout or original art writes.

The adaptive candidate pool uses random area-weighted triangle positions but passes one profile basis to every chart. A distortion retry can turn a stamp in 45-degree increments. A mark that already fits never receives that retry. Thin-surface additions use the same basis.

The new pass in tools/ue_wrapper/damage_rotation.py runs after adaptive packing. It tests twelve angles from an independent deterministic full-circle sequence for each mark. Nearby copies of the same artwork incur a distance-weighted penalty for parallel physical axes, including half turns. The score uses a local tangent approximation. It measures repetition, not human preference. Each candidate keeps the pivot, artwork, scale and neighbours. It must satisfy the marginal overlap and nine-mask coverage checks. Rigidly turning only the existing chart rotated just five FCA scars. Removing its boundary check in isolation admitted 31, at risk of cutting artwork. Instead grow along verified connected edges, test paired seams and retain the initial turn when needed. Original triangle UV edge lengths are checked to 1e-10 absolute tolerance plus NumPy relative tolerance.

## Offline comparison

Same original art, lighting, cameras and anchors in each pair. Two independent sweeps of 24 views at 420 pixels. Mean ship coverage in percent before and after. Last column is the largest absolute movement in percentage points across all nine masks in either sweep.

| Hull | Turned | Light | Medium | Heavy | Repetition score | Max movement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FCA | 23/36 | 4.68 → 4.75 | 9.46 → 9.60 | 18.90 → 19.20 | 45.72 → 13.67 | 0.354 |
| LCA | 40/43 | 3.84 → 3.92 | 7.94 → 8.04 | 15.67 → 15.82 | 39.76 → 7.77 | 0.172 |
| ZCL | 35/39 | 3.98 → 3.91 | 8.49 → 8.36 | 15.85 → 15.97 | 42.08 → 9.44 | 0.196 |
| ZCV | 94/107 | 3.96 → 4.02 | 8.05 → 8.25 | 15.69 → 16.08 | 162.33 → 35.84 | 0.413 |

Maximum movement rounded up. Full paired edge replay including artwork and illumination measured peak normalized differences 0.068, 0, 0.044 and 0.028 respectively, within the 0.08 experimental threshold. This does not certify unpaired boundaries. The clean rebuild reproduced every rotation angle used for the images.

Use the Python and input arguments in [benchmark](2026-12-13-codex-damage-benchmark.md) with tools/ue_wrapper/check_damage_rotation.py. Default cases reproduce the four comparisons. Run unittest discover -s tests -p 'test_damage_*.py' (123 passed). Receipts under artifacts/ue-foundation/damage-benchmark/rotation-<case>-<index>.json. Images in visual-review/<case>-rotation.png are private offline replays.

## Variants and cards

Use --cases lca --layouts 0 1 2 for independent anchor and turn seeds. Layout zero retains the earlier controls, including the frozen FCA choice list. Other seeds use the general roster algorithm. LCA counts 43, 49 and 40 with heavy coverage 15.82%, 16.17% and 15.61%. The acceptance flag compares each orientation pass to its own starting layout. It does not qualify an alternative layout against a fleet-wide target. LayoutPool models least-used assignment per session and owner epoch with explicit retirement.

Optional --preview-card path/to/pack.json counts nonzero sampled support per stamp and level. Version 1 uses alpha authored or black-key, three ordered levels with color and optional illumination and roughness relative paths, and stamps with unique string id, pixel rect [x,y,width,height] and width_m. All cards share dimensions. The preview maps each centered stamp to fitted local metres with a stable shuffled cycle. Transparent guard samples isolate neighbors. Synthetic four-stamp artwork reached all four hulls. The fixture tests sample isolation and registration only.

Before production, pack against actual card footprints, test artistic results with real cards, validate whole-layout coverage across variants, preserve parent binding on fragments and integrate explicit preparation and deferred consumption. No live assignment, game-side card support or public format qualification is claimed.

FCA counts for layouts 0/1/2 were 36/31/33. Heavy coverage measured 19.20%, 18.61% and 17.95%. The last variant is 1.25 points below rotated layout zero. Keep it experimental. General placement uses a pilot target separate from the frozen FCA. The three-case FCA process ran for several minutes offline. A complete preparation time should be recorded separately from the orientation pass on future runs. The LCA index 1 rerun with the optional four-stamp fixture reproduced the original score and coverage.
