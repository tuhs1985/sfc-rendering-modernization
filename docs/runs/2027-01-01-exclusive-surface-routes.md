# Where the ship and interface meet

January 1, 2027 · Exclusive tactical rendering · Experiment B, 3.1d · Offline

**Keep texture preparation running. Separate only the proven parts of a draw on the main image.** SFC puts at least one interface element on the same multisampled image as the ships. It then passes a packed version through the CPU. A display capture cannot tell us which triangles the game accepted or what the CPU intended to write. Live omission stays blocked. There is no reason to repeat WORK-001 unchanged.

## Two places to preserve the interface

1. On the 8× scene, SFC draws geometry, effects and some interface content. The [four-view replay](2026-12-31-native-layers.md#live-replay-in-four-views) isolated “Paused” on this surface **before** the CPU transfer. The label matched in 193 of 193 sampled cases, across 3,201,638,400 RGBA samples. Two views also had full steady controls on both sides. This is direct earlier evidence for one label. It does not show whether SFC combined a ship and the HUD in one API call in this encounter.
2. The translator resolves the scene, packs it into two 16-bit planes, copies the first to staging, maps for reading and writing separately, copies back, draws from both planes onto the 8× scene, then resolves for display. WORK observed 5,347 complete chains including all 4,794 model intervals. Which pixels the CPU writes, reads or leaves unchanged is unknown. Earlier [same-value and destination-dependent writes](2026-12-31-native-layers.md#why-comparing-pixel-changes-fails) produced the same original bytes but different correct outputs on a replacement background. A pixel difference cannot isolate the HUD.

The [terminal comparison](../../tools/ue_wrapper/exclusive/terminal_candidates.py) checked B-ink and WORK independently. In B-ink, of 5,931 indexed draws of size six, 696 fit the recorded state pattern. Only 193 were at the end and verified in isolation. The other 310 sampled intervals also contained an earlier matching draw. WORK contains 52,582 indexed draws of size six on the main scene. Among these, 57 end the scene. WORK lacks B-ink's blend state and pixel evidence.

| WORK display interval | Final six-index binding | What we actually observed |
|---|---|---|
| 559–561 | 230 | Three scenes before a primary ship appeared |
| 1,383–1,435 | 319 | Strong pause candidate. Source frames 824–876, two ships, fleet viewport 1680 × 980 at (200, 30). All 52 consecutive camera and ship-pose comparisons were identical. The same four preceding draw signatures also ended the intervals on either side. |
| 5,093 | 336 | First KFF breakup frame. The draw follows a missile-shaped pair. All 2,234 such pairs have a following six-index draw. This one happens to come last. |

All three bindings came from 256 × 256 preparations. Number, size, timing, position at the end and a stationary camera can narrow an investigation. None proves an interface command.

## Accounting for the main image

The [reader](../../tools/ue_wrapper/exclusive/review_surface_routes.py) checks the approved replay snapshot, the two private asset packets and reference tables, clocks, drawing ranges, attachment changes and dependencies. [WORK-001](2027-01-01-exclusive-operations.md#first-native-work-recording) was native SFC, run `20270101-181415-254161-in-game`. Resource numbers are local to that recording.

The observation contains **642,863 draw attempts**. There were 632,046 on the main image, 116 offscreen preparations, 10,694 packing and unpacking draws and seven unclassified draws in five other intervals. Main colour alternated between 43 and 51, each observed 2,397 times, with depth 44. The tactical viewport varied inside a 1920 × 1080 surface. The first six-vertex draw precedes the model wrappers in each model interval. Treat it as unclassified.

| Disjoint main-image ranges | Calls or groups compared | Draw attempts | Indices |
|---|---:|---:|---:|
| Intact ship candidates | 9,318 | 524,008 | 97,237,512 |
| Alternate view, SPACE04 | 4,794 | 11,403 | 186,894 |
| KFF breakup pieces | 1,285 | 37,983 | 488,646 |
| Two passes following the piece geometry | 1,285 pairs | 2,718 | 488,646 |
| Named missile geometry | 2,234 | 4,504 | 209,100 |
| Remaining mixed-purpose work | Unknown | 51,430 | Includes non-indexed draws |

**580,616** ranges fit the comparisons. **Zero** ranges have an independently verified in-game ownership and execution record. The remainder includes effects, non-indexed work and an FCA submission before its first published revision.

- [Primary geometry](../../tools/ue_wrapper/exclusive/surface_routes.py) uses the current model and view, flat face normals, both material passes and cumulative index counts. It permits a translator to cut a run into multiple indexed draws. All 9,318 current-revision submissions had a single fit in order. One of 9,319 lacked a revision. Additional cuts numbered 22,840. The 394,163 repeated material bindings did not change. The previous prediction also fit on 7,324 of 8,861 transform changes. Reversing the two passes also fit all 4,531 KFF submissions. Do not assign a shader or suppress work from this pattern.
- [Additional comparisons](../../tools/ue_wrapper/exclusive/surface_correlations.py) use the existing reader for 411 local models. The alternate view used SPACE04 at level zero. Clipping each projected face against all six homogeneous planes reproduced both pass counts and the changing material runs in every interval. Five visible texture sizes matched the local bitmaps. That includes the 4096 × 2596 region.
- All five KFF pieces matched the signed position and face ranges. The BRK file changes material order. Joining by name and projecting the piece transforms accounted for all 37,983 reuses of the intact KFF bindings during breakup. For every piece, two further passes with the same visible index count used 350 then 351. They are consistent with an overlay. The recorder cannot name their pixels.
- The missile basename and transform agree with both local passes in all 1,120 intervals. Both material images are 128 × 128. Command order cannot distinguish which shader sampled which one. Several projectiles have identical lengths. These comparisons give no unique projectile ID.

## Preserving the 116 temporary targets

In 23 intervals the recorder saw 116 distinct source textures, each cleared and then updated with a boxed upload. It records the presence of a box, not whether it covers the entire resource. Each new destination received a four-vertex draw without depth. Its next draw bound that destination at pixel slot zero on the indexed main scene. These are consistent with texture conversion. The busiest interval, 562, produced 83. The 116 recorded viewports ranged from 8 × 64 to 4096 × 4096, totalling 46,723,584 pixels. These are drawing dimensions, not a VRAM measurement.

| Association | Outputs | Independent check |
|---|---:|---|
| Current KFF and FCA materials | 10 + 84 | Predicted material runs and each referenced local bitmap size agreed |
| SPACE04 candidates | 5 | Clipped geometry, stable run mapping and image dimensions |
| Missile pair | 2 | Named geometry and both sizes |
| Following fragment passes | 2 | Same ordered pair, each with the full visible count of its piece |
| Other | 13 | No individually supported model association |

**Keep all 116.** There were 550,198 bindings, 144 in the producing intervals and 550,054 in later intervals. Of these, 525,408 were inside model comparisons and 24,790 outside. Two outputs, 341 and 344, were bound only in their first interval. The other 114 were bound in later intervals. No repeat writer was observed for a destination in the recording. All 116 received destruction notices only after the final display. A new upload in a different run must create a new content version even when the object survives.

- Preserve the original resource creation, clear, partial upload, bindings and preparation command in order. Retain prior contents and every input until its last dependent use. Check all 128 pixel slots. Of 116 preparations, 110 also bound an updated buffer in slot 1. Six had external initial bindings in slots 1 and 2. All had an external binding in 16–19. Binding does not prove sampling. Preserve unknown initial inputs and do not cache those identifiers between sessions.
- The main draw can change without a texture becoming disposable. Leave preparation in the translator and make a decision only on independently classified main ranges. Match the actual colour and depth attachments on each draw. Track resource lifetime and content revision across Present and viewport changes. Do not force a flush or a readback in play.
- The 116 describe this capture only. Never hardcode the number, slot, viewport size, attachment IDs or a whitelist of models into the renderer. Treat new producers, cross-resource copies, overwritten versions or incomplete ownership as unresolved. In that case keep the full native route.

## Independent hardware checks

The [hidden x86 application and observer](../../tests/exclusive_texture_reuse.cpp) replayed the 23 bursts and texture dimensions using the pinned translator and a private configuration. Only the schedule, sizes and the division by **first** binding (21 in primary candidates, 95 elsewhere) came from WORK. Synthetic colours, quads, roles and subsequent uses were deliberate tests. On first use 21 calls were wholly world and 95 mixed the HUD and world in both orders. Four more scenes reused all outputs, changed only their left halves during world-only work, then revealed the updates twice.

[The independent check](../../tools/ue_wrapper/exclusive/texture_lifetime.py) compared successful Device3 returns, translated attempts, per-resource links, pipeline statistics and every colour and depth sample. The reference issued UI geometry only. Each mode covered 27 scenes at 64 × 48, 8×, or 663,552 colour/depth pairs. Two hardware runs on the RTX 4070 Ti gave byte-identical readbacks. This comparison does not measure real game timings or certify live execution.

| Case | First-use conversions | Conversions on reuse / edit / reveal / repeat | Observed difference from reference |
|---|---:|---|---|
| Full traversal and original drawing | 116 | 0 / 116 / 0 / 0 | World visible as intended |
| UI-only reference | 95 | 21 / 0 / 116 / 0 | Reference |
| Filter source before translation, retain texture binds | 95 | 21 / 0 / 116 / 0 | Zero colour and depth errors, work deferred until visible |
| Keep preparation, filter known main ranges after translation | 116 | 0 / 116 / 0 / 0 | Zero colour and depth errors, no deferred conversions |
| Deliberately skip the update conversions | 116 | 0 / 0 / 0 / 0 | Edit frame matched, then **6,768 stale colour samples** on each reveal. Depth matched. |
| Keep the wrong half of the mixed calls | 116 | 0 / 116 / 0 / 0 | **9,120 colour and 9,120 depth errors**, despite the correct counts |

With preparation retained, all 116 original calls returned successfully for 1,266 first-use main indices. Only 570 reached the main surface. The hardware counted 422 triangles, 232 from conversion plus 190 retained, against 654 in the full control. The wrong selection also gave 422. For the separate [mixed-order test](2027-01-01-exclusive-operations.md#what-a-translated-draw-leaves-out), both source orders again produced identical translated metadata in 40/40 pairs. The two returns tests each gave 1,074 successful calls and 185 translated indexed draws. All 24 deliberately mixed calls stayed mixed. A fixture that knows the right cut in advance cannot supply a missing native boundary.

## What blocks a live trial

The current recording ends at **attempts**. The [005 model observer](../../tools/ue_wrapper/exclusive/native_observation.h) records entry. The translated trace does not include accepted source spans, actual shader reads, CPU write intent or independent GPU completion. Two final buffer unmaps still fail the [strict shutdown check](2027-01-01-exclusive-operations.md#shutdown-and-replay-limits). Keep the 257 destruction events and both unmaps. Do not loosen the check. Replaying the same scenario with the same recorder cannot supply the missing signals.

The next engineering step is a separate passive evidence extension. Keep the current control and production path unchanged.

1. Record list entry and return, owner or UI producer, device, target generation, topology, clipped span and pending count at each end. Reuse [the existing interval proof](2026-12-31-native-layers.md#offline-reconstruction) on a continuous triangle stream. Count successful indices plus three times pending triangles. Require the actual result of each source call and reconcile all translated splits and merges in order. Include non-indexed draws and separate stream resets. Never assign a whole flush to whoever triggered it.
2. For the surface route, identify the drawing operation, clip rectangle, source and destination, write mode and read dependence. Observe independent command semantics including same-value writes or prove equivalent native execution on a second background. Capture initial and final map state so shutdown can close without guessing.
3. Qualify the richer observer with the existing mixed, clip, offscreen, wrong-version, changing destination and loss tests, including overhead and storage. Use an independent GPU witness for actual world work. Keep 200% Adaptive, 8× Geometry AA, 16× AF, the calibrated appearance and deadlines of 50 ms for the first second and 33.33 ms thereafter.
4. Only then combine the next necessary passive skirmish with MCP review, zoom and the HUD cases. Keep 3.1d, 3.2b and 4.1 open. No 4.2 trial, extra user run for zoom or switch to another provider.

## Reproduction and retention

From the active engine checkout, with [the project Windows Python](../../README.md) and SFC closed, review the existing evidence. No game, input, settings or recorder changes are required.

```powershell
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$ex = 'tools/ue_wrapper/exclusive'
& $py -B "$ex/review_surface_routes.py" --library --ink --save
& $py -B "$ex/texture_lifetime.py" review test-7acww7w5
& $py -B "$ex/texture_lifetime.py" review test-nimg273n
& $py -B "$ex/boundary_operations.py" review test-jpimgz51 test-ka14li97
& $py -B "$ex/accepted_operations.py" review test-ri24gdir test-wx9m0ypd
```

The [report generator](../../tools/ue_wrapper/exclusive/review_surface_routes.py) writes under ignored `artifacts/ue-exclusive/operations/routes`. Its full SHA-256 is `0dfa073f4c70e1878d48ac23cddfab4e607ad244d140f75ae7296c895c04c30c`. The earlier inventories and this report select the same verified 116-item schedule, SHA-256 `4b66eba88b6f3ea24500736143dadb03be348b96227b9f850e2447a41f9a8b5b`. Each uncompressed hardware record has SHA-256 `a3dec651e4878f5766ad4a9f7ab3c1a76be24acb276808cfd88851bb7989d076`.

To repeat the private hardware control, use the [build script](../../tools/ue_wrapper/exclusive/build_texture_reuse.ps1), then run the following with Windows graphics access. This creates a fresh isolated test directory. The supplied configuration hash and active keys are checked separately because the private ReShade copy writes defaults on exit.

```powershell
& "$ex/build_texture_reuse.ps1"
& $py -B "$ex/texture_lifetime.py" run work-001-0dfa073f4c70.json
```

The first hardware review sampled a tile edge with partial coverage. The corrected check compares interior samples on both halves of every tile and still compares all samples across the full frames. It reproduced the result on a second independent run. The 85 gameplay MCP checks required the normal Windows process context for synthetic peer communication. The restricted run could not start 16 peer tests. The Windows rerun passed. All 154 exclusive checks and 231 pairing checks passed.

**Storage and settings.** The mixed-control verification shares the live recorder reservation. Archived only the retired October `artifacts/player-replacement/run215/closed-fixture-support.zip` under `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\ExclusiveScene-20270101\player-replacement\run215`. Verified the 24 fixture DLL copies, index and whole archive on D: before removing the C: duplicate. Kept the index locally. ZIP SHA-256 `c6736e7cb79c56fbcc4c9176aa18ec83a184e9178ff566a7da95aa065d9dff1a`. Recovered 24,621,490 bytes of counted evidence space. Both current read-only preflights passed. All 593 protected files matched the control. Rebudget the new recorder before any future capture. No launch or calibration change.
