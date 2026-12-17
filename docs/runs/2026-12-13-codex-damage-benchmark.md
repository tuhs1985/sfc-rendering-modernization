# Damage preparation benchmark, December 13

## Scope and reproducibility

Offline only. No SFC run, GPU proof, launcher change, generated game data or enabled layout. The 14 fighter-only paths from the original census are now excluded. Retain all eight PF entries across RFT, LPFT and GFT. The 409 paths reconcile to 77 ordinary ship paths, three PF, 18 stations, 14 fighter-only, 136 break and 161 outside roster. The eligible 98 have 92 ordered geometries. A shared fighter alias cannot veto a qualifying PF, ship or station. KCL, GDD and RSB remain unseen by the placement solver.

Use Windows Python at the repository root. The independent geometry reader accepts the observed triangle subset. The Blender project remains an external reference for these development checks. Its distribution terms are unresolved and no source was vendored. The new reader decodes the measured MDLS, MOD0, VTXS and POLY records independently. In a temporary directory with only damage_identity.py and damage_resources.py, isolated Python and Pillow decoded FCA, XSS, the three PF models, three FCX variants and 18 original images. The external reader's two import-format tests passed. Unsupported layouts, invalid indices and non-finite data are rejected.

```powershell
$py = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$inputs = @('--game','C:\Project\SFC-Remix-Return-Test','--reader','C:\Project\Blender SFC Mod Import Export\addon\io_scene_sfc_mod\mod_format.py')
& $py -B tools/ue_wrapper/check_damage_identity.py @inputs
$inputs += @('--profile','artifacts/ue-foundation/appearance/profiles/surface-packing-proof-20261212.json')
foreach ($mode in 'ordinary','spacing','policy','scaled') {
    & $py -B tools/ue_wrapper/damage_benchmark.py @inputs --mode $mode
    if ($LASTEXITCODE) { throw "Failed $mode" }
}
& $py -B tools/ue_wrapper/check_damage_benchmark.py @inputs
& $py -B -m unittest tests.test_damage_benchmark tests.test_roster_census tests.test_damage_footprint tests.test_damage_surface tests.test_damage_surface_preparation tests.test_wrap_mapping tests.test_wrap_skin tests.test_wrap_controls
```

The identity comparison needs the previous census and retained packets. It rechecks each eligible file hash and writes scoped.json under artifacts/ue-foundation/damage-benchmark. All 98 first variants agreed with the external oracle. FCA, FBCH, RLN, FCV and HCA exactly matched retained positions, polygon material partitions, ordered indices, normals and UVs. RLN was held out of the new placement tests. No remapping needed. Reject shifted corners, changed scale or materials, duplicate plausible variants, changed source digest and wrong variant index. FCX outside the roster provides three distinct variants as a negative control. Source hashes belong in a preparation index. The game packet alone cannot prove a particular file path.

## Measurements

Each case runs in a fresh process. Times are elapsed seconds, memory is peak Windows working set including interpreter and arrays. Pin the external reader, copied inputs, 18 artwork files and profile. The panel uses 36 copies of region 2 at a 78.125 m full-sheet scale in a 6 by 6 grid on a 320 m square. At 800 square samples the ordinary heavy ship result rose from 0.912 to 11.482 percent across 2 to 2,048 triangles. Fixed physical positions produced 15.440 percent at every resolution. One triangle received 21 distinct painted stamps. This corrects reversed interpolation weights on alternate triangles in the earlier exploratory panel calculation.

Use 12 orthographic directions at 280 square for training. Vary sampling resolution to 420, increase directions to 24 and rotate by 37 and 113 degrees. Sum visible filtered alpha divided by visible hull pixels. Report empirical 2.5 and 97.5 percentiles from 1,000 whole-view resamples. These describe view sensitivity, not independent randomized trials. A nested painted box returned zero inner hits and 71,390 shell hits. No chart crossed the 0.0001 gap. Coplanar or tangential contact alone cannot authorize continuation.

With identical size and motif sequence, compare random area draws, 38 m Euclidean rejection sampling, approximate geodesics through five points per verified edge or contact, and a preference for lower curvature. On FCA at 13 marks these painted 7.21, 6.53, 7.28 and 6.61 percent heavy across 2, 3, 2 and 3 components. The latter three accepted 13, 19 and 18 marks before the next motif stalled. Selection alone cost about 1, 660 and 1,921 ms. HCA at ten marks gave 5.67, 5.86, 5.64 and 5.86 percent. Prefer Euclidean spacing with progressively smaller separation for the coverage trial. Graph distance helps capacity locally but does not consistently improve coverage. The graph is an approximation and can overestimate distances.

## Coverage trial before cross-shell correction

Use one shared set per model for all nine masks. Estimate a starting count from the median of the three target-to-pilot ratios per family. Sample at most 20,000 accepted candidates in this experiment. Recompute incremental pigment under alpha overlap, trying separation from 38 down to 15 m. The reference ship target is 3.92 / 7.80 / 16.45 percent. Scale the other trial targets by the corresponding sheet's total alpha relative to heavy ship. This gives 4.91 / 8.69 / 14.46 for station and 5.42 / 9.60 / 16.15 for organic. They are test values, not approved appearance changes. Physical size stays fixed across comparable methods.

| Model | Marks | First independent light / medium / heavy % | Fit seconds | Total seconds | Peak MiB |
|---|---:|---|---:|---:|---:|
| FCA | 34 | 4.14 / 8.28 / 16.47 | 7.12 | 31.12 | 152 |
| HCA | 31 | 4.11 / 8.38 / 16.35 | 1.78 | 5.36 | 109 |
| XSS station art | 6,203 | 4.73 / 8.37 / 13.88 | 15.10 | 27.42 | 270 |
| RFT scale trial | 42 | 4.03 / 8.07 / 16.64 | 0.93 | 3.94 | 126 |
| LPFT scale trial | 25 | 3.98 / 8.08 / 16.01 | 1.41 | 4.54 | 96 |
| GFT scale trial | 38 | 3.61 / 7.23 / 15.57 | 0.85 | 3.90 | 151 |

At fixed size no candidate survived on RFT or LPFT. GFT reached 6.38 percent heavy. The separate PF experiment scales both footprint and spacing by longest span divided by 305 m. No runtime resizing. A visible size policy would need to distinguish physical size and proportional scaling. The estimates use the FCA unit calibration. No canonical dimensions are assumed.

Freeze FCA and XSS placement hashes in check_damage_benchmark.py. For remeshing, keep the exact positions, transfer child barycentrics to parents and sample the original artwork. This checks fixed layout replay, not identical placement after rerunning stochastic sampling on another mesh. Ordinary XSS at 394, 1,576 and 6,304 faces gave 0.84, 2.50 and 5.95 percent heavy station coverage. The trial does not yet test an actual UE texture atlas or decals.

Across receipts, maximum absolute differences in percentage points were 0.125 for resolution, 0.222 for direction count and 0.222 for rotations. The largest difference between training and independent coverage was 0.185 points. Worst target error was 0.876 points. The remeshed replay matched to six decimal places. Acceptance limits for these experiments are 1 point per level, 0.01 point for identical remeshed placements. All 18 benchmark unit tests plus 56 associated regressions passed. Profile and enabled layout hashes matched the starting set.

## FCA contact blocker

The independent crossing finder splits nonmanifold fans, rejects tangency and coplanar overlap, requires two consistent barycentric endpoints and samples visibility just inside each side with 24 directions. It retained 1,249 segments in 58 component pairs out of 1,590 transverse segments in 71 pairs. A sampled rejection is not proof that every point is buried. The earlier 0/12 pair has 35 raw cuts and no direct accepted cuts here. The graph reaches 12 through 11. Hidden crossings and disconnected gaps are negative controls. This stage does not solve coplanar overlap.

For each active cut, compare 129 interpolated samples in nine alpha masks. Reject an alpha jump above 0.08, a flipped chart, or a singular value outside 0.5 to 2. These are local checks on the whole fitted support. They may reject distortion on hidden or unpainted portions. They do not certify the final visible image or the other material channels.

11 of 34 placements encountered exposed cuts. Simple rigid propagation passed none. Shared-corner least squares passed two, tangent projection zero and eight iterations of rigid gradient relaxation one. Expanding through newly painted boundaries and resolving up to four times passed indices 5, 24, 30 and 32. Midpoint subdivision increased the measured cut pieces to 2,630 and passed the same four. One split trial exceeded the offline dense solver's 512-vertex bound. No launch path uses this bound.

Index 30 crossed 18/26 successfully. Index 31 reached a four-hop chain including 2/18, 2/43, 18/26 and 18/43. Its expanded fit matched alpha within 0.001 but folded eight faces and reached about 37-fold distortion. Dividing triangles uniformly still left 26 folds there. Matching a cut alone can hide severe distortion elsewhere. No evidence justifies a library rollout or replacing the current FCA layout.

Next isolate visible subfaces along actual intersection lines, including opposing exterior sides and buried continuations. Compare indices 30 and 31 before running unseen shapes. Retain source barycentrics and assess both true pigment and empty gaps. Remeasure coverage after continuation and fallback. Standalone UE, appearance checks, contact-aware repair and breakup remain open.
