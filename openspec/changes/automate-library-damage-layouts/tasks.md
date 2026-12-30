## 0. Mathematical foundation

- [x] 0.1 Compare triangle area, visibility-sampled area and projected damage on the captured FCA. Check exposure against nested and overlapping boxes.
- [x] 0.2 Test FCA count transfer and reduced-view coverage estimates on HCA, HFT, FBCH, RLN and FCV. Record independent view errors, size limitations and preliminary surface-distance results in the design.
- [x] 0.3 Turn the offline experiment into a repeatable benchmark with pinned input identities, convergence, rotations, remeshing, narrow gaps, hidden-paint controls, uncertainty and time and memory comparisons. Retain additional unseen shapes for blind testing.
- [x] 0.4 Compare area-weighted blue-noise sampling, Euclidean and contact-aware geodesic spacing with curvature penalties. Hold physical scar sizes and artwork constant. Measure actual pigment, component spread, seam errors and runtime. Select the simplest method that passes.
- [x] 0.5 Validate a size-aware starting budget and target policy on all three artwork families, including infeasible tiny hulls. Confirm independent visibility tolerance before generalizing.

## Roster census

- [x] 0.6 Exercise the Blender project headless decoder on the installed roster and compare positions, corners, UVs and material partitions with six retained ships.
- [x] 0.7 Run the offline census across eligible ship, fighter and station paths. Reconcile exclusions and failures, quantify geometry, exposure, contacts, coverage, capacity, timing and memory, and verify no active layout or settings changes.

[Census evidence](../../../docs/runs/2026-12-13-codex-roster-census.md) includes the copied roster, holdouts, six exact matches and independent repeat. Historical census includes fighters. [Revised scope and offline benchmark](../../../docs/runs/2026-12-13-codex-damage-benchmark.md) excludes fighter-only rows and retains PF. The independent reader avoids shipping third-party code. Contact acceptance remains open at 2.2.

## 1. Establish disk to runtime identity

- [x] 1.1 Inventory the copied model tree read-only. Reconcile all paths, duplicates, variants, break files, non-ships and unknowns. Select representative and held-out models before tuning.
- [x] 1.2 Review the Blender project's standalone reader, format tests and reuse rights. Demonstrate headless model and artwork reads without installed development projects, captures or a running game.
- [x] 1.3 Compare FCA, FBCH and a held-out model against captured geometry. Prove exact matching or reversible corner mapping. Reject reordered ambiguities, changed scale, wrong LOD and same-name substitutions. Document the first unmatched transformation before advancing.

## 2. Replace manually selected contacts

- [x] 2.1 Build deterministic local intersection and visibility analysis. Test adjacent faces, UV splits, coplanar overlap, hidden triangles, separated gaps, thin shells and nonmanifold fans.
- [x] 2.2 Derive curved charts and chained contacts automatically. Remove reliance on prepared census files, hardcoded joint IDs, axes, seed faces and pose lists. Use ordinary mapping for unsupported regions.
- [x] 2.3 Run an FCA blind rebuild with proof data unavailable to the generator. Compare bridge, saucer rim, both shells, fairings and pylon roots. Check nine artwork pairs and same-component edge continuity, distortion and real gaps.
- [x] 2.4 Repeat unchanged on held-out hulls including an asymmetric ship, pseudo-fighter and station. Reject solutions that require per-ship code or handwritten exceptions.

## 3. Automate density and size

- [x] 3.1 Establish family and level targets using independent views and existing density semantics. Record the FCA reference separately from general targets. Verify default settings and different physical scales.
- [x] 3.2 Automate deterministic placement, rotations, collision checks and repacking at fixed size. Test impossible targets and report achieved coverage and fallback areas.
- [x] 3.3 Validate with independent camera samples, all applicable levels, progression and repair. Measure CPU time, peak memory, cache size and material continuity before scaling the job.

- [x] 3.4 [Measure independent rotation](../../../docs/runs/2026-12-13-codex-scar-rotation.md) on FCA, LCA, ZCL and ZCV against the fixed controls, including per-triangle scale and independent views.
- [x] 3.5 Exercise repeatable alternate placement seeds and simulated owner assignment, then sample a synthetic four-stamp card at physical size.
- [x] 3.6 Bound preparation cost and compare every alternative layout to the same hull reference, including coverage and scar sizes. Record rejected seeds and distinctness.
- [x] 3.7 Compare an explicit offline ship-relative ceiling and smaller local stamps against the same 20 fixed-size hulls including PF. [Coverage and preparation costs](../../../docs/runs/2026-12-13-codex-adaptive-roster.md). Preserve profiles and enabled layouts.

[Offline phases 2 and 3 evidence](../../../docs/runs/2026-12-13-codex-contact-challenge.md). Includes local fallback, independent masks, bounded variants and cost. No production preset or UE qualification implied.

### Local distortion and partial scar retention

Complete 3.9 and 3.10 before starting 3A.2. Keep the same accepted placements for both UE candidates. All work in this section is offline. Preserve saved settings, enabled layouts and initial model loading.

- [x] 3.8 Calibrate visual scoring against the 351 saved FCA attempts. Preserve original review IDs. Weight severe local stretch, directional distortion and bright pigment on the receiving surface. [Calibration evidence](../../../docs/HANDOFF.md#fca-local-stretch-calibration-december-13) shows all seven sponsor rejects (#52, #55, #70, #99, #152, #155 and #175) below 75 while retaining all 68 previously qualifying attempts above that line. Treat 75 as provisional. Keep fold, stretch and real-gap checks independent of rank.
- [x] 3.9 Recover usable portions of scars. Begin with FCA #52 and #152. Isolate distorted faces, preserve valid neighbours and try local remapping across verified contacts first. If that fails, feather only the unsafe continuation and remeasure visible coverage. Retry placement at unchanged size if too much detail is lost, then retain ordinary fallback where needed. Recheck geometry, aligned colour, mask, illumination and roughness through damage and repair. Compare all seven rejects and good controls with matched views, including #11 and the narrow failure on #175. Report remaining cutoffs and lost pigment.
- [x] 3.10 Freeze the recovery rules and verify them on Lyran and Mirak thin hulls, pseudo-fighters and previously unseen geometry without per-model exceptions. Separate known controls from blind results. Compare coverage by level, scar size, local distortion, fallback count, preparation time and memory against the previous method. Present matched images and document any regression before the UE comparison.

[Offline recovery results](../../../docs/runs/2026-12-13-codex-local-scar-recovery.md) cover 109 trials with fixed rules. Sponsor selected the middle remaps for FCA #52 and #152. The continuity replay preserved all 61 crossings and added seven. Use identical selections in both UE proofs. Whole-layout density remains unverified.

## 3A. Compare UE rendering options before selecting a cache format

- [x] 3A.1 Freeze matching FCA, XSS and retessellated panel fixtures. Define tolerances, retain ordinary controls and test multiple scars within a single triangle.
- [x] 3A.2 Build an [isolated UE 5.8 proof](../../../docs/runs/2026-12-13-codex-ue-damage-atlas.md) of the independent analysis surface and damage lookup atlas. Verify physical scale, seam filtering, memory and live shading.
- [x] 3A.3 Replay the same placements as [batched conforming mesh decals](../../../docs/runs/2026-12-13-codex-ue-damage-mesh.md). Check projected decal bleed separately. Compare overlap, viewing distance, repair, breakup and emission.
- [x] 3A.4 Compare standalone GPU captures and returned colour, depth and owner data. Measure cold and warm preparation, storage, memory, draw calls and frame costs for one ship and fleets. Confirm no changes to active layouts or settings. [Standalone fleet evidence](../../../docs/runs/2026-12-14-codex-ue-damage-fleet.md) covers shared-texture D3D11 normalization only. Live insertion remains unqualified for these methods.
- [x] 3A.5 Record the decision and evidence for atlas, batched decals or fallback. If justified, test a hybrid with synthetic localized impacts before accepting the extra complexity. Keep live impact integration separate. [Atlas selected with ordinary fallback](../../../docs/runs/2026-12-14-codex-ue-damage-fleet.md#3a5-decision). No hybrid justified.

## 3B. Expanded damage cards after the UE decision

- [x] 3B.1 Validate tier associations, varied patch sizes, alpha, companion alignment and filtering. Check original artwork parity with no card selected. [Offline card validation and original artwork parity](../../../docs/runs/2026-12-14-codex-damage-cards.md).
- [x] 3B.2 Fit against actual stamp support in metres. Test real artwork through the selected UE method, including repair, shading and missing inputs. [Standalone FCA proof](../../../docs/runs/2026-12-14-codex-ue-card-fitting.md). Sponsor accepted all six FCA examples. Prefer low reuse without a blanket 8% cutoff.

## 4. Build incremental offline preparation

- [x] 4.1 Version the identity and index. Test default and adjusted profiles, changed images, feather settings, aliases, model replacements, removals, multiple artwork families and unrelated lighting edits.
- [x] 4.2 Implement bounded workers, progress, cancel and resume. Verify disk shortage, interrupted writes, malformed files, redirected paths and previous-selection rollback at the real process boundary. [4.1â€“4.2 index and process evidence](../../../docs/runs/2026-12-14-codex-damage-library-pilot.md). Candidate root only. Active selection deferred to 4.3.
- [x] 4.3 Extend Prepare & enable and Disable with an independent library selection, progress, cancellation, counts and fallback reasons. Use the three declared Pilot-02 stamps. Verify original art, partial sheets, missing packs, interrupted replacement, shading-only reuse and changed footprints. Keep profiles, live v1 and game files intact. Phase 5 owns live consumption. [Launcher and three-stamp verification](../../../docs/runs/2026-12-15-codex-damage-selection.md).
- [x] 4.4 Process the complete copied library twice. Reconcile every file, report success and fallback by family, cold and warm costs, verify no unchanged rebuilds and test a synthetic index beyond 65,536 bytes. [Full offline roster results](../../../docs/runs/2026-12-15-codex-damage-roster.md).

- [x] 4.5 Use custom stamp dimensions and alpha directly for placement, orientation, spacing and staged coverage. Keep stock fallback independent and invalidate previous substitution bindings on preparation.
- [x] 4.6 Check footprint sensitivity, shading reuse, gaps, fallback, FCA window continuity and coverage on different hull shapes offline before use. Preserve saved profiles. [Offline comparison](../../../docs/runs/2026-12-16-codex-progressive-release.md#direct-custom-placement)

- [x] 4.7 Balance authored pigment across shells and local areas, retain physical scale and check thin surfaces and stock fallback offline. [Five hulls and saved fragments](../../../docs/runs/2026-12-16-codex-progressive-release.md#regional-coverage-and-breakup)

## 5. Qualify deferred consumption

- [x] 5.1 Read only matching layouts after initial publication. Verify v1 migration, missing and corrupt entries, disabled mode, slow storage and unrelated owners with a deliberately blocked lookup. [Deferred reader proof](../../../docs/runs/2026-12-15-codex-deferred-library.md).
- [x] 5.2a [Offline and standalone proof](../../../docs/runs/2026-12-17-layout-arrivals.md#prepared-breakup). Prepare verified BRK corner correspondence with the library. Check first fragment admission against the exact parent layout, preserve fallback and leave unmatched fracture faces unpainted.
- [x] 5.2b [Preload reusable BRK geometry, materials and textures after intact readiness](../../../docs/runs/2026-12-17-layout-arrivals.md#background-brk-preload). Compare matched standalone arrivals with preloading disabled and verify intact timing, owner isolation and fallback.
- [x] 5.2 Connect the verified atlas and card bindings to UE material delivery. Verify stable per-owner variant assignment across camera changes and repair, matched parent and fragment mapping, ambiguous pieces, repeated geometry, late arrivals and mission restart. Compare base-model readiness and frame timing with preparation disabled. [Accepted live preload check](../../../docs/runs/2026-12-17-layout-arrivals.md#live-preload-check) confirmed all 12 first bindings with a small residual swap. [Delayed admission, timing and mission checkout](../../../docs/runs/2026-12-17-layout-arrivals.md). [Two-layout evidence](../../../docs/runs/2026-12-16-layout-variants.md).
- [x] 5.3a [Inventory remaining live preparation and review launcher usability](../../../docs/runs/2026-12-17-enhancement-readiness.md). Distinguish reusable data from session work.
- [x] 5.3b Build, test and publish the launcher separately from player startup. Verify a precompiled launch, repeat use and failed update without profile changes.
- [x] 5.3c Define the add-on manifest, asset dependencies, mod ordering and exact runtime identity. Test invalidation, missing inputs and rollback with the inspector and gameplay consumers. [Contract](../../../docs/contracts/UE_ENHANCEMENTS.md) and [offline proof](../../../docs/runs/2026-12-19-enhancement-preparation.md#53c-shared-identity-and-selection).
- [x] 5.3d Build a shared headless and launcher preparation path. Generate reusable model, material, texture, damage and BRK assets incrementally. Verify cancellation, measured progress, disk estimates and per-asset results. [Evidence](../../../docs/runs/2026-12-19-enhancement-preparation.md#53d-shared-builder).
- [x] 5.3e Make validated prepared assets the normal path. Prove zero redundant generation on hits, selective fallback on a changed model, clean native fallback and comparable initial readiness under fleet load. [Evidence](../../../docs/runs/2026-12-19-enhancement-preparation.md#53e-prepared-consumption).
- [x] 5.3f Complete the player UI pass on all sections. Test first run, mod selection, updates, errors, recovery, tuning, keyboard navigation and DPI. Retain every saved setting and development calibration feature. [Evidence](../../../docs/runs/2026-12-19-enhancement-preparation.md#53f-launcher-checks).
- [x] 5.3g Stage portable dependencies, notices and installed checks. Remove Codex, compiler, development paths, qualification receipts and source dependencies from the player entry point. [Dependency review](../../../docs/UE_PLAYER.md#dependency-review) and [isolated stage](../../../docs/runs/2026-12-19-enhancement-preparation.md#53g-portable-player).
- [x] 5.3 Standalone GPU replay and clean packaged checkout without developer paths or captured inputs. Check wrapper-only writes, rollback and unchanged game and profile hashes. [Installed checks and staged GPU evidence](../../../docs/runs/2026-12-19-enhancement-preparation.md#53-standalone-and-installed-checks).
- [x] 5.3h Correct the storage estimate for shared data, measured layouts and stations.
- [x] 5.3i Replace redundant player artwork with a versioned index, preserving legacy reads and inspector compatibility.
- [x] 5.3j Store eligible roughness in R8 and compare FCA and LPFT image bytes and offline load time. [5.3hâ€“j evidence](../../../docs/runs/2026-12-21-compact-storage.md)
The earlier staged checkout is baseline evidence only. Final standalone checkout follows 5P and 5Q below.


## 5P. Explicit roster preparation performance

- [x] 5P.1 Benchmark cold FCA and Lyran PF layout and atlas workers serially and in parallel in isolated scratch. Compare elapsed time, memory and validated output hashes. [Pilot results](../../../docs/runs/2026-12-22-roster-worker-pilot.md)
- [x] 5P.2 Profile mixed hulls and variants, assess geometry reuse and choose a memory-aware CPU worker limit. Verify deterministic checkpoints, cancellation, resume and rollback before launcher adoption. [Core placement and reuse pilot](../../../docs/runs/2026-12-22-roster-cpu-placement.md). FCA and LPFT passed layout parity. [Launcher checks](../../../docs/runs/2026-12-22-roster-cpu-placement.md#5p2--launcher-backend-verification).
- [x] 5P.3 Evaluate optional GPU acceleration against the best CPU baseline for measured hotspots. Include transfer cost, parity and CPU fallback. Record a go or defer decision. [GPU comparison](../../../docs/runs/2026-12-22-roster-gpu.md). Pursue hybrid raster trials. Defer launcher adoption and GPU fitting.
- [x] 5P.4 Integrate batched CPU visibility and optional worker-only OpenCL visibility and hybrid rasterization. Verify detection, CPU fallback and reference outputs in isolated preparation. [Worker results](../../../docs/runs/2026-12-22-roster-gpu.md#worker-integration).

## 5Q. Bundled roster layouts before release

- [x] 5Q.B1 Reproduce the KCL failure, prepare spatial BRK transfer and verify the five live piece identities against the selected parent UVs offline.
- [x] 5Q.B2 Test all remaining models in the same fleet offline. Record coverage, ambiguity, cost and fallback. Check existing variants, unchanged settings, cache reuse and the normal entry point. Leave gameplay separate. [KCL and fleet evidence](../../../docs/runs/2026-12-29-spatial-break.md).
- [x] 5Q.B3 Remove the fragment percentage cutoff. Verify both layouts, blank unmapped faces, zero-match fallback and unchanged identity checks.

- [x] 5Q.B4 Inventory the eligible roster and prepare BRK-only material resources. Verify both preparation paths and missing or changed inputs.
- [x] 5Q.B5 Warm the additional resources after intact publication. Replay KCL first, audit fleet coverage and qualify offline without changing the active selection. [Roster and replay evidence](../../../docs/runs/2026-12-29-brk-materials.md).
- [x] 5Q.B6 Confirm in gameplay that exterior damage follows KCL fragments and fracture art remains visible without a preload flash. [Gameplay evidence](../../../docs/runs/2026-12-29-brk-materials.md#gameplay-result).
- [x] 5Q.B7 Trace first appearance versus warm resource availability and native membership. Keep identity checks and the deadline intact. [Offline reproduction](../../../docs/runs/2026-12-29-brk-materials.md#first-fragment-admission) complete. Gameplay 151146 showed one missing first return for each of five sequential KCL arrivals.
- [x] 5Q.B8a [Live viewport verification](../../../docs/runs/2026-12-29-fragment-activation.md) closed after 350 changes, 123 rectangles, one target generation and 20.92 ms median with and without changes. The coincident breakup miss remains under B8. [Offline qualification](../../../docs/runs/2026-12-29-maximum-viewport.md) passed. Keep cohort capture and shared planes at the scaled native target size across UI changes. Preserve exact active pixels, depth, ownership, AA, deadlines and physical target retirement. Check sequential KCL replay, fixed and delayed controls, and viewport transitions before gameplay.
- [x] 5Q.B8b [Offline timing investigation](../../../docs/runs/2026-12-29-fragment-activation.md#offline-isolation) completed. Isolate first fragment publication, activation, capture, RHI submission and receiver delay offline using the latest KCL order with fixed and changing viewports. Preserve the installed settings, quality and deadline.
- [x] 5Q.B8c [Signal native capture and streamed publication](../../../docs/runs/2026-12-29-fragment-wake.md) with polling recovery. Verify separate native waits, moving and fixed UI, five-ship controls and installed Shipping replay. Keep existing admission and render budgets.
- [x] 5Q.B8d Publish fragment liveness before sealing, guard against stale writes and report failed receiver predicates. Verify late owner and both installed replay controls. [Evidence](../../../docs/runs/2026-12-30-fragment-qualification.md)
- [ ] 5Q.B8 Admit newly arriving fragments before the first cohort submission where budget permits. [Shipping replay and cold control passed](../../../docs/runs/2026-12-29-brk-materials.md#first-frame-fragment-binding). [Timed gameplay and sequential replay](../../../docs/runs/2026-12-29-sequential-kcl.md) found 3/5 first UE returns and 2/5 first insertions live. [Five-ship retest](../../../docs/runs/2026-12-29-five-ship-kcl.md) showed 1/5 first insertions and two fallbacks at a fixed viewport. Receiver trace showed late delivery without rejection. Offline notification tests passed. Recheck live submission tails and first-frame membership with transfer52. Track the existing first-use geometry coverage bypass separately. Preserve quality, identity and deadline.


Start after [ship image quality](../improve-ue-ship-image-quality/tasks.md#4-controls-and-delivery) including 4.3. Keep quality-only test staging independent. The [5P handoff](../../../docs/runs/2026-12-22-roster-handoff.md) qualifies development preparation only.

- [ ] 5Q.1 Review redistribution rights, inventory, variant counts, format, integrity and storage budget. Define portable identities and a release allowlist excluding original models, personal settings, captures and machine paths. Record unsupported cases.
- [ ] 5Q.2 Produce a versioned layout pack offline. Verify FCA and Lyran PF against explicit preparation, then measure the eligible roster including stations, LODs and variants. Report supported, reused, omitted and failed entries, time, memory, compressed, installed and peak update bytes.
- [ ] 5Q.3 Resolve the pack in a clean add-on and the inspector. Prove zero layout jobs on first use, repeat launch and shading-only changes. Check variant agreement, override priority, startup time, stock fallback and unchanged game and profile hashes.
- [ ] 5Q.4 Exercise one modified hull, one added hull, extra variants and changed placement inputs. Verify targeted explicit rebuilds, CPU and accelerated parity, unchanged unaffected entries, missing or corrupt data, unsafe paths, cancellation, pack upgrade and rollback.
- [ ] 5Q.5 Requalify and separately stage the combined compiled launcher, quality controls, layout pack and 5P workers. Test without development dependencies or OpenCL, then with acceleration. Verify stock fallback, notices, add-on-only writes and recovery before sponsor checkout.

## First standalone release review

Require 5Q.1â€“5Q.5, 5.4 and 5.5 before distributing any standalone release. Internal test builds remain available. Publishing requires separate authorization.

- [ ] 5.4 Sponsor checkout of the combined 5Q.5 build after offline and standalone acceptance. Inspect mixed hulls, struts and nacelles, progression, repair, destruction and fallback with a replaced mod. Record pending observations separately. [Next checkout](../../../docs/runs/2026-12-19-enhancement-preparation.md#sponsor-checkout-pending).
- [ ] 5.5 Update the owning appearance and interface contracts, dependency review, evidence record, handoff, repository status and Obsidian tracker. Reconcile outstanding proof tasks without declaring untested models supported.

## 6. Deferred follow-up after 5.4 â€” accumulated hull scuffs

Plan only. Keep this outside the current library acceptance gate. After 5.4, open a separate implementation change for hit capture and per-ship rendering before wiring gameplay. The shared layout describes where a mark can go. Each ship remembers what happened to it.

- [ ] 6.1 Prove a hull hit independently of damage tier. Review the [source contract](../../../docs/D3D9_INTERFACE_CONTROL.md#original-damage-state-and-reusable-mapping) and [damage observations](../../../docs/runs/2026-11-03-codex-live-damage-layer.md) first. Establish an owner lifetime and a stable hit identity or sequence. Verify two hits within one tier, simultaneous hits, repeated frames, and a hit that penetrates shields. Shield-only contacts, firing lights, repair, initial damage snapshots and camera reentry must add nothing. A scalar change alone cannot count hits. If the signal is insufficient, record the missing interface evidence and keep gameplay disabled.
- [ ] 6.2 Prove placement separately from hit detection. Prefer a verified hull contact transformed into ship-local space at the time of impact. Check moving and turning ships. Reuse prepared surface lookup, orientation and gap protection. If only the impacted region is known, compare deterministic placement inside that region offline. Require approval before using approximate placement. Never present a random location as a measured hit.
- [ ] 6.3 Prototype the existing Scuffs-A-01 sheet offline. Its index describes 16 static cells with explicit alpha, DirectX normals, roughness, height and zero emission. Respect its offline-only designation. Require a runtime-approved pack before enabling it. Vary cell and rotation per distinct hit, retain the choice, and keep scuffs independent of progressive scar stages and their coverage targets.
- [ ] 6.4 Accumulate each confirmed hit once per ship lifetime, including hits while off camera. Keep shared model data immutable. Preserve marks through repair, camera changes, temporary native fallback and renderer reconnection without replaying old hits twice. Start new owners clean even when slots or models are reused. Propose mission-local retention first. Decide campaign persistence and fragment inheritance separately before extending lifetime beyond the intact ship.
- [ ] 6.5 Composite base hull â†’ accumulated scuffs â†’ current reversible damage. Apply the upper layer's actual coverage to colour, relief, roughness and illumination so opaque damage hides scuffs and feathered edges blend correctly. Transparent pixels must leave the underlying material unchanged. Repair or fade-out reveals the original marks in place. Test by scuffing both before and underneath an existing scar, then repairing to zero. Compare against a scuff-only reference.
- [ ] 6.6 Compare a bounded per-ship mask allocated on first hit with a compact list of marks baked into that mask in batches. Stress repeated hits to saturation without evicting older wear, delaying first ship display, rebuilding shared assets or accumulating unbounded work. Measure preparation, frame cost and memory with two identical FCAs, a thin hull and a fleet. Verify missing art or unavailable scuff data leaves ordinary damage, repair and replacement working. Require offline, standalone UE and copied-game evidence separately.
