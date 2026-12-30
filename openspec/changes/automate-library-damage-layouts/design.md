# Design

## BRK-only textures

Use the existing enhancement material builder for fracture art. Full generations already inventory the BRK model. Damage-only preparation needs the same verified images and optional roughness for additional material pairs. Resolve them in the existing deferred worker, after intact admission. Reuse a shared session pack for fragments needing additional images. Keep geometry checks and per-face transfer independent of speculative warming. Never select an offline trial library for the player automatically.


## Spatial transfer on destruction

The December 29 KCL has 350 intact and 403 breakup faces. Its texture coordinates and normals give no unique anchor triangles. Use oriented geometry to recover a rest transform offline. Keep exact corner indices and add sparse barycentric coordinates for verified subfaces. Match the selected layout at staging so a single transfer serves every variant. Reject ambiguous transforms, backfaces, gaps, caps and cross-chart interpolation. Preserve fingerprint, owner and piece checks, fixed heavy damage, preload and the current deadline. Version the preparation output and read existing exact records. No gameplay fitting, profile edits or automatic roster activation.

## 3A.5 decision, December 14

Select the lookup atlas for persistent scars and 3B card trials. Preserve ordinary mapping for unavailable or unsupported data. No hybrid is justified for persistent damage. Keep temporary impacts separate. [Evidence, tradeoffs and reopening criteria](../../../docs/runs/2026-12-14-codex-ue-damage-fleet.md#3a5-decision). Live integration remains pending.

## Agreed sequence, December 13

1. Finish 2.2-2.4. Blind generation starts from one ordered disk model, selected profile and original artwork. Restrict saved evidence to an independent evaluator. Never seed the generator with FCA proof indices or use held-out hulls to tune it. Mark unsupported regions for ordinary mapping.
2. Finish 3.1-3.6 with existing art. Compare rotation and alternative seeds against a single agreed per-hull reference. Keep physical size independent of pixel dimensions. Measure fallback and cost explicitly.
3. Compare the UE 5.8 lookup atlas, batched mesh decals and current method in 3A. Decide before selecting storage or preparing the library.
4. Use 3B for expanded damage cards. Adopt the [authoring design](../evaluate-damage-projection/design.md#parked-future-damage-cards-and-stamp-libraries) here. Leave the earlier experiment as history. The synthetic reader alone does not qualify packing or rendering.
5. Build incremental preparation in 4. Qualify deferred lookup, owner assignment and fragment inheritance in 5. Never put the generator on the initial model path.

## Blind surface rebuild, December 13

[Phase 2 evidence](../../../docs/runs/2026-12-13-codex-blind-damage.md). Challenge unpainted contacts and ordinary fallback next. Keep 2.2-2.4 open.

## Independent scar rotation, December 13

[Four-hull offline comparison](../../../docs/runs/2026-12-13-codex-scar-rotation.md). Deterministic turns reduced local repetition while preserving scale and coverage within 0.42 points. Variant and card previews are offline only. These pilots do not close automatic surface generation or production packing. No changes to saved settings or enabled layouts.

## Adaptive sizing trial, December 13

[20-hull comparison](../../../docs/runs/2026-12-13-codex-adaptive-roster.md). Explicit offline ceiling and local smaller stamps brought 18 of 20 hulls within the pilot tolerance at all three levels. Review FBCH excess, LDD medium, thin coverage on LFA/ZCV and complex-hull preparation cost. No settings or enabled layout change. Obsidian sync pending while unavailable.

## Whole-hull packing trials, December 13

[20 designs and seven scale comparisons](../../../docs/runs/2026-12-13-codex-roster-packing.md). Ship-relative sizing recovered all three PF and the small Lyran and Mirak shortfalls. Local thin areas still need attention. Offline FCV fallback isolated two singular fits. Nine distortion warnings remain elsewhere. Keep 2.2 and 3.2 open. No profile, launcher or enabled layout changes. Obsidian sync pending while unavailable.

## FCA coverage recovery, December 13

[Whole-layout offline replay](../../../docs/runs/2026-12-13-codex-damage-repack.md) corrected 18 and 31, preserved the other 32 placements and added two fixed-size scars. All nine coverage channels were within 0.27 points on two independent sweeps. Next test full-layout packing on other hulls and record local fallback areas before closing 3.2. No launcher, profile or layout changes. Obsidian sync pending while closed.

## Automatic damage retries, December 13

[Offline scoring proof](../../../docs/runs/2026-12-13-codex-damage-retries.md) corrected the two FCA strut streaks and preserved four visual controls. Next verify full-layout collisions and restore lost coverage through packing. OpenSpec 2.2 and 3.2 remain open. No launcher or settings changes. Obsidian sync pending while closed.

## Context

The [FCA proof](../../../docs/runs/2026-12-12-codex-local-damage-continuity.md) establishes a useful visual reference. The original curved wrapping passed gameplay. The denser revision 88103f46 has offline evidence only. Current preparation depends on a saved damage manifest, specific packets, a failed boolean's input census, fixed component numbers, seeds and ten extra poses. Keep these as regression inputs. They cannot be prerequisites for users.

A read-only count in the copied Assets/Models tree found 409 MOD files, 136 ending in _brk.mod. The other 273 are unclassified. Counts are a snapshot, not acceptance constants. The existing decoder consumes live packets. A MOD file is a separate input contract.

## Goals / Non-Goals

One launcher action should process a never-played library, then update it incrementally. Every file gets an outcome. Success means independently verified layout reuse on unseen hulls, with explicit exceptions. Remain compatible with the existing surface stamp settings, damage progression, repair and qualified break behavior. Exclude new art, bump maps, battle-time fitting, changes to SFC and automatic support claims for unrelated scenery.

## Decisions

### 1. Prove the disk to live join first

Evaluate the sibling Blender SFC MOD Import Export project's standalone inspector and parser for format coverage, ownership and dependency terms. Reuse a verified headless reader where permitted. Otherwise implement the minimum documented read-only subset here. Never import a sibling checkout, Blender or editor at runtime. Compare disk FCA, FBCH and a held-out shape against retained packet corners. Establish hierarchy transforms, unit conversion, winding, triangle expansion, material partitions, duplicate vertices and LOD selection. Separate file identity from geometry identity.

Prefer the existing exact geometry key. If ordering differs, prove a reversible face and corner permutation including duplicate handling before using it. Verify mapped triangles back against live geometry. Reject ambiguous matches, even when filenames or bounds agree. Require comparison on previously unseen models before investing in bulk generation. Captures are verification fixtures only.

### 2. Inventory and incremental scheduling

Walk the selected model root read-only without following redirected directories. Classify by content, supported metadata and verified relationships. Include modded paths, variants, pseudo-fighters and stations. Associate break resources with intact parents only when proven. Explicitly report scenery, malformed inputs and unresolved cases. Hash file bytes for refresh and deduplicate identical geometry with compatible scale, damage family and corner mapping. Keep path aliases distinct. Read installed damage art through the existing source resolver. Remove all dependence on archived manifests and local absolute paths.

Snapshot layout inputs once per job. Include geometry, physical scale, artwork and feather-derived footprint, density, size, orientation, variation, offset and algorithm version. Exclude lighting and unrelated display controls. Reuse compatible geometry analysis across profile changes. Handle the current default density and size case where SurfacePreparation skips footprint loading. Ensure prepared lookup works at defaults as well as adjusted settings.

### 3. Generate a surface contact graph

Retain original triangles. Split disconnected fans for analysis, index bounding boxes and intersect candidate triangle pairs locally. Classify shared edges, true intersections, coplanar overlap, tangencies, hidden surfaces and real gaps. Require two verified barycentric endpoints and exterior evidence before crossing. Derive tolerances from local scale and test thin gaps. Avoid entire-mesh booleans and voxel closing because the former failed on FCA and the latter can bridge separated parts.

Generate donor and receiver relationships from painted contacts. Transport frames around folds, jointly reconcile meeting patches and verify newly reached contacts until stable or bounded. Use sparse local solves with measured memory limits. Remove all assumptions about FCA axes, shell IDs, tile sizes and face order. Keep the existing single motif per triangle only in the ordinary fallback. The prepared representation must support multiple independent scars within a single source triangle. Preserve unambiguous regions and ordinary stamps elsewhere.

### 4. Optimize actual visible damage

Use existing chart fitting and measured alpha footprints. Estimate visibility with reusable depth-tested samples distributed around each hull. Compute each level as summed visible damage alpha divided by visible hull pixels. Use the correct light, medium and heavy triplet for the family. Evaluate a single stable layout across levels, including repair. Exclude buried paint from rewards. Penalize clustering, stretch, seam jumps and concentration on one component. Choose deterministic candidate positions and rotations, repack conflicts and vary count without silently shrinking or scaling individual marks.

Keep the existing density meaning. The FCA reference at density 2 and size 1.25 measured approximately 3.92%, 7.80%, 16.45% on 48 views. Use these as a regression comparison, never a universal constant or a second 25% boost. Calibrate family-specific targets against ordinary reference coverage and the accepted pilot appearance before freezing the policy. Proposed pilot tolerance is one percentage point absolute per level on independent views. Report infeasible targets separately. Preserve physical size and continuity ahead of forcing a match.

### 4a. Decide how UE renders prepared damage before bulk generation

The [roster census](../../../docs/runs/2026-12-13-codex-roster-census.md) found that XSS reserved 370 of 394 triangles for only 0.84% visible heavy damage. A flat 320 m square produced 0.91% to 11.48% heavy coverage as tessellation changed. A fixed physical layout produced 15.44% across the same six triangulations. This motivates an isolated UE 5.8 comparison. Neither solution has passed on arbitrary hulls.

Use the same deterministic scar placements, physical sizes, artwork, appearance snapshot, severity transitions, lighting, resolution and camera sequence for both candidates. Include the existing ordinary method as a control. Keep generated test data separate from the enabled library. Compare one sparse XSS panel, the full XSS, and FCA bridge, rim and nacelle joins. Repeat on geometrically identical retessellations. Preserve original positions, indices, UV0, material groups and game ownership.

- A + C. Build an independent metric analysis surface offline. Map source triangle addresses and barycentric coordinates to a dedicated damage atlas that references the original artwork. Test seams, sparse allocation, filtering and memory at the selected physical detail.
- D. Generate conforming patches offline and batch compatible patches per hull or fragment and material. Test shared geometry across instances with independent damage states. Avoid one actor per stamp. Verify capture inclusion, depth precision, overlap, clipping, sorting and long-distance stability. Use projected decals as a small control for projection bleed across gaps.
- Hybrid. Only if independent transient marks become necessary, test a small number of transient decals with synthetic localized impacts. Check that fading or removing them leaves the underlying damage intact. Live impact capture, new art and weapon-specific behavior remain separate follow-up work.

Compare matched output in standalone UE and through the existing colour, depth and ownership return. Check glow and Lumen contribution separately, normal response, roughness, illumination, repair and fragment inheritance. Require no new coverage outside the hull or on neighboring ships, no depth or owner changes from cosmetic damage, and no startup wait. Measure preparation time, disk, RAM, VRAM, upload, draw calls, GPU time and frame-time tails at equal screen coverage for single and repeated ships. Keep shader warm-up separate.

Reject candidates that fail continuity, coverage, return correctness or fallback. Compare surviving candidates on measured cost and complexity. Batched mesh decals may replace the atlas entirely. Adopt a hybrid only for a demonstrated additional benefit. If neither passes, retain ordinary mapping and record the limiting case. Record the decision before fixing a new cache format or running bulk preparation.

### Approved station scale and optional material maps

The sponsor chose B for large stations. For the starbase artwork family only, multiply the saved scar width and spacing by sqrt(longest span in metres / 305) above 305 m. Retain existing small craft scaling and ordinary ship sizes. Track changes in family-specific cache identity. Reduce atlas sampling independently of stamp size when a station cannot fit. Compare the result with direct chart replay before enabling it. Preserve ordinary fallback for infeasible layouts.

Future art handoff from the separate art project uses albedo with alpha, optional tangent-space normal, height, roughness and emissive. Preserve matching extents, crops and stage registration. Propose DirectX tangent normals and linear data maps. Rotate and reorient normals through the local chart basis, including mirrored charts. Height is a possible offline source for normals, without implied mesh displacement. Give authored roughness precedence over automatic generation. Mask every contribution by alpha, including during repair. Qualify rotated and mirrored lighting under a fixed light before shipping. The current card reader handles colour, alpha, illumination and roughness only. No external artwork import, mandatory companion or modification to the original BMP workflow is authorized by this note.

### 5. Publish and consume

For the [whole-hull FCA comparison](../../../docs/runs/2026-12-14-codex-damage-library-pilot.md), B is the preferred untrimmed automatic reference. A and C were also acceptable. Preserve physical sizes and existing density settings. No universal increase or hardcoded placement count follows from this review.

December 14 visual review accepted all [six FCA placements](../../../docs/runs/2026-12-14-codex-ue-card-fitting.md). Prefer lower reuse. A repeat score above 8% alone cannot disqualify a wrap. Retain the other quality checks. No universal repeat tolerance follows from this sample.


Use the existing launcher action and a single headless preparation backend. Show progress by completed files, current model, reuse and fallback counts. Estimate disk needs before starting. Measure per-model peak RAM, CPU time, scratch space and output bytes on the pilot before selecting concurrency. Bound simultaneous work by memory, allow cancellation between expensive phases and checkpoint verified results. Avoid retaining full per-view buffers across the library.

Time cold CPU layout generation and atlas creation separately for identical hulls, profiles and seeds. Compare one process at a time with a bounded process pool, keeping numerical libraries single-threaded per process. Isolate mutable module state and scratch files. Compare validated output bytes and separate pool throughput from single-job latency. Keep checkpoint publication and final selection under one writer. Before choosing production concurrency, measure larger mixed batches, reuse of invariant geometry across variants, memory pressure and cancellation.

If profiling identifies sufficient parallel work, prototype optional DirectCompute for coverage scoring, visibility or atlas rasterization. Include upload, synchronization, readback, device loss and CPU retry in the comparison. Keep deterministic placement and publication on CPU. Require matching results or separate review of any differences before adoption. Never require a GPU to build a library.

Stage content-addressed files inside wrapper data only. Verify checksums and counts through the consumer before atomically switching a versioned index. Replace the current 65,536-byte marker read assumption with a small root and bounded index shards verified beyond the real library size. Keep the previous selection until successful activation. Resume verified work after interruption. Clean only unreachable generator-owned files after readers release them. Keep v1 readable and Disable reversible.

Load only in deferred preparation after base publication. Use qualified parent mapping for fragments. Misses, revised mods and corrupt entries use ordinary stamps locally. Never run the generator during launch or gameplay. Keep routine diagnostics off. Detailed per-view data belongs only to explicit development tests.

## Risks / Trade-offs

The primary blocker is whether disk geometry predicts exact runtime corners. Stop that integration if a reversible relationship cannot be established and report the specific transformation. A visually plausible mismatch is unsafe. Long skinny triangles and incompatible contacts may need local fallback. Record achieved coverage and reasons by model. Compare full cold and unchanged refresh runs, evaluate a second copy with no development evidence, and measure first-ship readiness independently before replacing the proof workflow. No dependency enters a distributable package without terms and clean-copy verification.

## Mathematical investigation, December 13

### Measurement contract

Treat the triangles as a piecewise linear surface. Preserve local adjacency and verified intersections, including open sheets. A single smooth equation or watertight solid would require assumptions about missing surfaces. Triangle area is half the length of the cross product of its two edge vectors. Its sum includes internal faces. Sample by area rather than vertex count so adding tessellation does not increase a panel's expected share.

Distinguish three measurements. Raw coverage averages damage alpha over all triangle area. Exposure coverage averages it over surface samples with at least one unobstructed ray. Projected coverage sums damage alpha at frontmost pixels divided by total hull pixels across equal-solid-angle view directions. A deep recess may count fully for exposure yet appear in few pixels. Use projected coverage for the artistic objective. Measure each level separately on the same locations. Camera changes never reposition scars.

### Offline pilot

Used the six packet hashes checked against the retained density audit, FCA scale 19.18514 metres per unit, existing packing profile, density 2, scar scale 1.25 and the standard ship triplet throughout. The FCA layout was 88103f46 and FBCH 780b025b. Other rows used ordinary surface preparation with the same options and artwork. HFT is a small-geometry stress case. The comparison is about estimation, not equivalent packing quality. No new library-generated models or gameplay observations.

For each mesh draw 60,000 triangles with replacement proportional to area, then uniform Dirichlet barycentric points with NumPy seed 732. For each point test up to 32 Fibonacci directions for a clear line, using projected spatial bins, exact triangle depth comparisons, two-sided blockers and exclusion of the originating face. Stop at first clear direction. This estimates reachable area, not an exact exterior union. Coplanar duplicates can overcount and narrow openings can be missed. The nested cube control exposed all outer samples and zero inner samples. Two overlapping unit cubes offset by (0.4,0.3,0.2) returned 9.0873 versus analytic 9.08 square units.

Use check_fca_coverage.visible_samples and coverage with 12 directions at 280 square, then a separate 24-direction set at 560 square. Orthographic, two-sided, per-pixel depth and filtered original alpha. The 24-view calculation is a higher-resolution reference, not ground truth. This first experiment used in-memory analysis. Task 0.3 owns the reusable harness.

| Hull | Raw m² | Reachable m² | Marks | Light % | Medium % | Heavy % | Heavy predicted from FCA count % |
|---|---:|---:|---:|---:|---:|---:|---:|
| FCA | 75,927 | 64,826 | 35 | 3.896 | 7.788 | 16.432 | 16.432 |
| HCA | 60,039 | 60,039 | 17 | 3.243 | 6.426 | 13.012 | 8.618 |
| HFT | 507 | 507 | 2 | 0.427 | 0.812 | 1.840 | 120.059 |
| FBCH | 182,297 | 144,817 | 61 | 2.923 | 5.785 | 12.453 | 12.820 |
| RLN | 62,440 | 61,312 | 19 | 2.066 | 3.911 | 8.733 | 9.431 |
| FCV | 306,398 | 302,261 | 103 | 2.482 | 4.879 | 10.447 | 10.371 |

The deliberately naive predictor is 16.432% × (marks / 35) × (64,826 / reachable m²). Its impossible HFT result illustrates why one FCA-derived amount per mark cannot generalize. Actual motif sizes, clipping and occlusion vary. Do not clamp away that evidence. The FCA itself gives 14.779% heavy raw, 15.600% reachable and 16.432% projected. Ordinary FCA at the same settings gives 13.272% projected heavy. Keep the two baselines distinct.

| Hull | Raw heavy % | Reachable heavy % | 12-view light / medium / heavy % |
|---|---:|---:|---|
| FCA | 14.779 | 15.600 | 3.936 / 7.846 / 16.506 |
| HCA | 12.708 | 12.708 | 3.277 / 6.519 / 13.076 |
| HFT | 1.642 | 1.642 | 0.442 / 0.845 / 1.892 |
| FBCH | 11.872 | 12.842 | 2.993 / 5.877 / 12.682 |
| RLN | 8.477 | 8.525 | 2.066 / 3.903 / 8.710 |
| FCV | 10.177 | 10.187 | 2.494 / 4.880 / 10.485 |

Across the five comparison rows and three levels the mean absolute discrepancies from 24 views were 0.199 percentage points for raw area, 0.159 for reachable area and 0.051 for 12 views. Largest 12-view discrepancy was 0.229 points on FBCH heavy. Values calculated from rounded pilot results. This validates a scoring approximation on existing layouts only. Testing an optimizer on independent views remains essential.

### Placement research

A preliminary weighted farthest-point trial compared direct centroid distance with shortest paths through shared edge midpoints. Select the face maximizing its projected share times squared distance to the closest selected face capped at 35 m. Match the mark count above. Compare projected share within 12 m graph distance. Direct versus graph results in percent were FCA 11.3/11.2, HCA 16.1/17.2, HFT 53.5/53.5, FBCH 21.1/24.7, RLN 28.8/31.7 and FCV 23.0/28.7. This proxy favors graph distance by construction, ignores contacts between separate components and depends on tessellation. It measures no paint. A face touching a shared bend over 45 degrees occupied 14.3% of projected FCA weight versus 80.2% on HCA. Treat curvature as a candidate penalty, never a universal exclusion.

Start with a pilot batch of actual motif footprints at selected physical sizes. Estimate incremental visible alpha per motif from cached depth-tested samples. Use target fraction divided by mean incremental fraction only as an initial budget. Recompute marginal gain on still-unpainted pixels after each batch. Score light, medium and heavy together, stopping on tolerance or exhausted useful candidates. Evaluate paired rotations and shapes at fixed size, use graph distances only on verified connections and keep a separate unseen validation set. Compare against area-weighted random and surface Poisson sampling before committing to a solver. See [surface sampling](https://web.cs.umass.edu/publication/docs/2010/UM-CS-2010-022.pdf) and [geodesic methods](https://geometry-central.net/surface/algorithms/geodesic_distance/).

### Full roster census before bulk preparation

Use Geometry references from shiplist and ftrlist in the copied installation. Count each resolved model path once and retain aliases. Include conventional ships, PF-class pseudo-fighters and bases. Exclude fighter-only paths. A fighter list alias never disqualifies a PF or ship. Exclude rows classified PLANET, MONSTER, SPECIAL and NONE. A shared path remains included when a qualifying row also uses it. Reconcile all other model files separately, including _brk, space backgrounds and unreferenced mods. Do not equate exclusions with broken models.

Use the Blender project's unmodified headless MOD reader as a development dependency by explicit path and verified digest. Keep it outside the package. Measure native mesh geometry at the common FCA scale, intersection complexity, reachability, curvature, placement capacity, coverage, elapsed time and worker memory. Use in-memory ordinary stamps for comparative evidence. No persistent layout generation, active selection changes or game writes. Verify the six retained captures separately. Reserve other models for blind placement evaluation.

## FCA exposed surface replay, December 13

[Offline results](../../../docs/runs/2026-12-13-codex-exposed-fca.md). All four prior passes retained. Scar 28 passed,
21 drifted and five others lost joins, stretched or folded. OpenSpec 2.2
remains blocked on reliable multi-shell fitting. Next compare smaller
connected charts on 31 against 30 without closing real gaps. No game or
settings change. Obsidian sync pending while closed.

### December 13 offline decisions

[Reproduction and measured limits](../../../docs/runs/2026-12-13-codex-damage-benchmark.md). Exclude ordinary fighter-only models. Keep PF including shared aliases. The initial historical census and HFT pilot remain evidence only. The exact-match development decoder uses original container bytes, ordered geometry and an explicit scale and variant. A separately pinned Blender reader is an oracle only.

For offline scoring start with physical area and Euclidean spacing. Estimate initial count from sampled visible pigment and decrease separation before changing the scale. Compare a separate proportional scale on small hulls and report infeasible fixed-scale requests. Do not change user preferences. Treat geometric distance through verified surface connections as an alternate for constrained regions. Reserve KCL, GDD and RSB for unseen placement tests. The three installed PF designs have now all been seen. Reserve an additional mod or synthetic shape for blind PF testing.

The coverage solver works on separate overlapping charts. It is independent of final representation. Current transverse contact discovery rejects ambiguous cuts. Shared-corner fitting across entire intersecting faces can collapse charts even when the seam matches. Next isolate exterior subfaces along the cut, retain barycentric source references and check visible distortion before choosing a renderer. Require the same frozen placements and ordinary controls for both UE candidates. No chart or representation change is enabled for play.

## Offline phase 2 and 3 decisions

[Challenge and packing results](../../../docs/runs/2026-12-13-codex-contact-challenge.md). Exercise exposed contact pairs independently of placement. Use the ordinary mapping for rejected local fits. Keep fixed-size and adaptive benchmarks distinct. The shared pilot targets remove ordinary hull variation from the offline comparison. They are not new saved settings. Validate both independent sweeps, retain raw roughness diagnostics and compare visible contributions. Compare each variant with the same model's seed zero. The previous KCL, GDD and RSB holdouts have now been used. Select new holdouts for future blind claims.

## Phase 4.3 selection boundary

Pilot-02 has three named stamps. Progressive-01 uses its own declared set. Treat the 16 positions on the planned sheet as capacity only. Read declared rectangles across the three tiers and ignore undeclared pixels. For custom ships choose the stamp before its position, orientation and surface extent. Use physical dimensions and cropped alpha at all three ages to score candidates on the exposed mesh. Account for spacing, overlap, distortion and staged coverage. Reuse geometry and verified contacts. Keep stock layout sites, artwork and coverage out of the custom solver. Prepare the original layout independently for fallback. Version the binding cache so previous substitutions cannot pass for direct placement. Verify actual packed coverage offline before activation. Keep appearance data separate from coverage so edits to colour, illumination or roughness can reuse placement. Prefer original SFC artwork on an unavailable custom binding.

Keep a verified v2 selection independent of the existing v1 marker. Select only after verifying the complete candidate, using a single atomic publication. Disable must not erase reusable work. Clearly distinguish offline selection from the gameplay adapter. The existing game reader cannot consume overlapping charts. Phase 5 qualifies live lookup, fragments and rendering. For prepared progressive relief, use registered DirectX normals rotated into the hull tangent frame. Linear height shades cavities without changing geometry, depth or opacity. Use 25%, 55% and 100% cumulative sites as the initial estimate. For direct custom placement, use measured staged coverage to decide when to introduce later hits. Each starts light and advances one tier per subsequent stage. Reverse this schedule on repair. Preserve legacy untagged layouts and original SFC images.

## 5.3 — enhancement preparation and launcher

The readiness audit and interaction review are in [the run record](../../../docs/runs/2026-12-17-enhancement-readiness.md). Keep the existing one-action damage worker as an input to a broader preparation coordinator. Expose the same operation to the compiled launcher and automation. A player can build with no mod pack installed. One add-on directory owns the executable, local runtime, settings, selected packs, generated data and bounded recovery state.

Use a content-addressed dependency manifest. Include normalized game-relative asset, LOD, source and companion hashes, active overrides in user order, generation settings and format/producer versions. Use logical identities and exact live verification rather than paths or timestamps alone. Build into staging, validate output, atomically select a complete generation, retain the prior selection for rollback. A failed optional override falls through per asset. Enforce wrapper-local writes and reject unsafe pack paths. Diff dependencies so a light angle does not regenerate geometry, while a changed texture rebuilds affected maps. Keep the inspector on the same resolver.

Prepare portable mesh arrays, groups, derived UVs, decoded texture payloads, roughness, illumination associations, original damage families, card planes, layouts and fragment geometry on disk. Measure scope for cooked UE meshes separately. Runtime still validates live identity and owns camera, pose, damage/repair, lights, ownership, GPU resource creation and release. Keep expensive fitting and roster scans out of play. Resolve explicit valid overrides, then verified generated data, then supported per-resource conversion on a miss, finally native rendering. Keep the existing fast initial display and background BRK scheduling. Record hits, misses, generated work and timing in bounded diagnostic mode.

The release build compiles and tests the launcher once, stages verified dependencies and emits a manifest. The player starts an executable with no compiler or source tree. Keep development rebuild and qualification as separate operations. Review Play, Enhancements, Mods and Advanced views against the first-run and recovery criteria in the audit. Preserve calibration, explicit save and existing profile identities.

## 5.3 storage review

The installed FCA and LPFT pair uses 271.4 MB for two variants each. The old estimator assigned 68 MiB to every custom layout, including stations. Report projected full output separately from free space. Prefer per-model observations, distinguish shared costs and count one original layout for stations. Keep real write-time space checks.

Retain verified GPU sheets and a small versioned stamp index. Keep full floating-point crops available from the source art in preparation tools. Verify sheet identity, preserve legacy packs and keep the inspector in sync. Store opaque grayscale roughness in R8. Preserve exact BGRA at existing consumers and use full storage for other data. Compare old and new libraries offline, including repeated reads, corruption, rollback and exact image and binding parity. Measure conversion time separately from live readiness.

Future work only includes fast lossless compression, sparse atlas storage and further cross-model deduplication. Require measured load parity before deployment.

## Precomputed layouts for the first standalone

Use the [roster handoff](../../../docs/runs/2026-12-22-roster-handoff.md) as development evidence. The two-hull pilot does not establish full-roster cost. Produce a versioned, read-only layout pack offline using the same builder as explicit preparation. Start with the existing inventory of ships including pseudo-fighters and eligible stations, excluding ordinary fighters and scenery. Record unsupported entries. Verify redistribution rights for each derived payload before inclusion. Measure download, installed and peak update sizes before selecting the final contents.

Use the existing enhancement manifest and resolver. Bind each entry to the relevant source geometry, corner ordering, LOD, layout algorithm and format, variant seed, placement inputs and artwork footprint. Verify payload hashes and add-on-relative paths. Resolve a valid selected override first, then a matching local rebuild, then the bundled entry. A stale local result must never hide a valid bundled one. Shading-only changes do not invalidate placement. Changed shading resources still need their own validation.

Keep local results separate from the pack under the add-on. On explicit preparation, compare dependencies before queuing work. Reuse compatible variants and rebuild only missing or invalid entries, including affected dependents. Use the 5P worker checks and CPU retry. Publish verified results atomically and retain rollback. Updating the pack must preserve local work and preferences. During play use the existing per-asset SFC fallback on a miss. Never wait for a layout worker.
