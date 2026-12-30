## Side-by-side parity

Select AA independently of whether the game retains its original ship. Use the camera-space X displacement sealed by the producer for that exact output to project the outline. The colour filter already receives shifted pixels. Older comparison packets lacking a valid shift fail closed. The inspector has no second native draw.

## Context

For 3H.0, compare a captured FCA against a 400% offline reference. Label cropped or fixed-LOD samples explicitly. Separate raw shading and mip selection, interior filtering, resolve, handoff and native composition. Compare the same pose and lighting where possible. Treat unmatched gameplay screenshots as visual feedback only. Keep tone mapping and player settings fixed.
UE returns colour, depth and owner indices to a native 8-sample target. The source camera and SFC UI stay native. Existing foreground and replacement eligibility remain authoritative.

## Goals / Non-Goals
Reduce staircase edges and surface shimmer. Keep the shipped baseline free of temporal history for AA. No global driver edits, game asset changes, bloom or full-scene replacement.

## Decisions
- Measure native first. Evaluate 100/125/150/200 percent axes, bounded by actual dimensions and allocation cost. Keep camera and native gate coordinates distinct from capture dimensions. Pair all planes per frame and generation.
- Use native sample coverage with per-owner depth checks. Never average IDs or paint uncovered samples. Compare overlap, oblique edges and viewport transitions against an offline reference.
- Build mip levels for eligible continuous material channels with appropriate colour space and wrap. Exclude numeric tables. Use independent quality fields and preserve existing calibration. Expose Performance, Balanced, High, Ultra and Custom only with qualified combinations.
- Compare the inspector at equivalent resolution before staging. Leave old generation available and stage separately. Diagnostics remain optional.

## Downsampling first

Compare the current eight-sample return against area-weighted box and tent reconstruction using subpixel pans over sloped silhouettes, thin geometry and fine interior detail. Measure coverage error separately from detail error and temporal instability. Retain the original per-sample owner and depth. Reject incompatible taps and normalize remaining colour weights. At native scale bypass downsampling. Use the existing resolve for the SMAA comparison unless a candidate passes separate GPU validation. Do not stack unmeasured changes.

Keep the current resolve for the SMAA experiment. The [offline probe](../../../docs/runs/2026-12-21-ship-quality.md#downsampling-before-smaa) found no flat-colour silhouette improvement under fixed sample visibility. Test a uniform silhouette first. If SMAA only improves interior edges, report that limitation and review coverage reconstruction separately before relaxing any visibility constraint.

## Additional controls

- Evaluate CAS-style adaptive sharpening after smoothing on isolated ship colour. Zero strength bypasses it. Check ringing and avoid edge bleed. Verify licensing and device support before taking a dependency.
- Evaluate specular AA by accounting for unresolved normal variation in roughness mips on eligible materials. Preserve authored base maps, emissive intensity and damage masks. Use existing roughness when inputs are absent. Never trigger preparation on launch.
- Start with a conservative mip bias range of −1 to +1 levels and zero as neutral. Limit it to continuous textures with mip chains. Compare oblique registration lettering in motion.
- Measure shadow preset cost, noise and small-feature retention at near and far zoom. Keep light direction, intensity, softness and distance calibration fixed. Retain the current path if a preset is unsupported.
- Test one control at a time with temporary snapshots, then combinations in player and inspector. Keep defaults equivalent to current behaviour. Tone mapping and exposure changes are out of scope.

## Temporal feasibility before SMAA

1. Trace the UE 5.8 scene capture and inspect actual history in an isolated offscreen FCA run. Compare AA off and on. Separate view-state persistence from successful temporal accumulation. Check numeric plane flags, motion, camera cuts and invalidation needs.
2. Test fractional visibility offline against known colour, depth, ownership and background. Distinguish existing multisample coverage from a filtered colour edge. Establish what additional data would be needed to reproduce a subpixel silhouette without halos or writing depth outside the ship.
3. Compare native-resolution DLAA and FSR Native AA requirements with the actual scene capture, including jitter, velocity, depth, exposure, masks, view selection and reset lifecycle. Separate common inputs from vendor integration. Report untested paths explicitly.

The [feasibility study](../../../docs/runs/2026-12-21-temporal-feasibility.md) found history on the colour view but edge colour outside the exact owner mask. The first player check improved outlines and left visible stair steps. Use the following order for the renewed review. Retain Off and the current return path throughout.

1. Fractional coverage. Test the captured FCA at native sample positions against a finer area reference. Preserve per-sample owner, depth and straight colour. Compare black, bright and coloured backgrounds, thin edges, crossing owners, native occlusion and invalid inputs. Use dense reference data only in the lab. Measure payload cost before designing the live representation.
2. Internal SMAA. Compare the actual guarded triangle pass with and without SMAA 1x. Hold scale, sampling, shading and each frame fixed. Distinguish same-surface lines and contrast edges from depth breaks where one part moves in front of another. Measure changed and protected samples, motion residuals, surviving fine detail, timing and memory. Reject a pass that trades aliasing for illegible lettering or moves ship colour across a boundary. Present matched crops and motion for sponsor review before exposing a filter.
3. UE native TAA. Revisit the bounded replay with actual velocity and history checks, discontinuities and reset behaviour. Prove a colour source independent of the capture background, stable motion and history reset on the paired return. Verify actual ship and camera movement, overlap, damage, destruction, viewport and mission changes. Require inspector parity before player exposure.
4. DLAA and FSR Native AA. Recheck both against the proven inputs and effective capture support independently. Record hardware and fallback conditions. No frame generation or unapproved installation. Document gaps for unavailable backends.
5. Compare viable combinations on the same scenes. Include silhouette, overlap, hull detail, motion stability, native depth, GPU time and peak memory. Judge the whole ship. Do not stack filters by default.

## Ship-only SMAA and offline comparison

Use spatial SMAA 1x without temporal history. Prototype edge detection, blend weights and neighbourhood blending on the isolated ship return before native composition. Keep owner and depth exact. Consult coverage when finding silhouettes, reject colour taps across owners or depth breaks and renormalize valid weights. Skip unsafe blends. An opaque interior improvement alone does not demonstrate smoother silhouettes. Keep the Off path unchanged and allocate no SMAA intermediates for it.

Replay the same saved FCA and six-ship camera sequence at native 1920×1080 on the game’s D3D11 feature level 10.1 and check compatibility on 11.0. Use temporary launch snapshots, fixed 16× anisotropy, identical lighting, damage, exposure, framing and native sample pattern. Hold sharpening fixed. Compare these three cases.

| Render scale | SMAA | Purpose |
|---|---|---|
| 150% | Off | Isolate the filter's contribution |
| 150% | On | Candidate |
| 200% | Off | Higher-resolution reference |

Record effective scale and AA so fallback cannot count as a pass. Compare final native composites at matching frames with full views and identical pixel crops of the saucer rim, diagonal struts, nacelles and hull lettering. Include slow pan, zoom, distant ships, overlap and fleet viewport changes. Compare edge stair steps, motion shimmer, detail loss and halos. Verify sample visibility, depth and HUD against the same-scale unfiltered run. Check shield ordering separately.

Alternate run order after warm-up. Report median and p95 GPU frame time, filter cost, peak VRAM and rejected frames per case across at least three repeats. Separate offline fixture timing from gameplay. Reject contamination or incorrect visibility. Recommend 150% plus SMAA only if it visibly improves 150% alone and compares favourably with 200% alone on detail, motion and cost. Otherwise keep Off and report the trade-off before any preset change.

For the internal comparison add 150% triangle coverage alone and the same pass with SMAA. Use the selected player shader in both. The earlier indexed prototype and a silhouette score alone cannot establish interior quality. Keep 200% alone as a comparator, not ground truth. Protect independent owner and depth planes, including same-owner discontinuities, with a colour-only bypass where a neighbourhood is unsafe. If accepted, keep internal SMAA separately switchable, absent by default and independent of triangle coverage, render scale and texture sampling. Mirror changes in inspector preview, export and MCP.

## Risks / Trade-offs
200 percent costs four times the pixels. Measure GPU time and memory. Guard stale frames and unsupported dimensions by falling back safely. Reject incorrect depth or halo artifacts even if average quality improves.

## Migration Plan
Keep missing quality fields equivalent to current behaviour. Validate standalone, requalify hashes and stage with compact storage before gameplay. Retain the previous player for rollback.

## Surface review

The [standalone comparison](../../../docs/runs/2026-12-22-ship-detail.md) supports a first gameplay test at 150%, 16x sampling and triangle coverage. Keep the existing preset definitions and Off default. The extra sharpening levels increased motion residuals. Preserve the neutral sampler and automatic shadow count. Normal variance is promising on the damage sheets, but their runtime artwork planes have no lower mips. Any further test must isolate stamps at preparation time, keep the address table exact and check the real camera sweep before exposing a control.

## Reviewed triangle coverage rollout

On 22 December the sponsor chose direct triangle coverage for the player and inspector after the motion comparison. The initial rollout excludes native TAA, vendor modes and SMAA. The follow-up above evaluates these separately. Ship AA is a launch choice independent of scale, preparation and light calibration. The optional field `quality_aa` accepts `Off` (also implied by absence) and `Triangle coverage`. Preserve the selection on preset edits. Continue using disposable profiles unless the user saves.

Use projected triangles from the submitted mesh at the correct pose and camera. Sample visible surfaces individually, pairing straight colour with source depth and ownership before the final blend. Do not use a colour key, interpolate numeric planes or multiply coverage twice. Fall back to the existing resolve on an unavailable optional pass and preserve the ordinary rejection of stale frames. Inspect live preview and export at the real output boundary. Test against known edges, overlaps, shared assets and moving frames, with AA off as a byte control. Measure overhead, preserve the previous player as rollback and qualify the separate build before asking for a gameplay check.

## Interior filter choice

After reviewing the [two-angle comparison](../../../docs/runs/2026-12-22-internal-smaa.md), the sponsor selected Adaptive and allowed Bends only. Offer one live choice `quality_interior_aa` with values `Off`, `Adaptive` and `Bends only`. Off covers absence. Keep the separate triangle setting. Use a shared shader with two weighting variants, one pass sequence, pinned build-time resources, and no lookup or shader compilation dependency on the player's installation. Avoid altering visibility, other settings, preparation or existing presets. Protect the game's immediate context and verify inference of the active mode through the process boundary. Mirror the choices for inspector live GPU, CPU fallback, saved PNG and MCP. A mode selection alone is insufficient evidence that the filter ran. Latch both AA choices at the first replacement of a sealed output. Reuse the live appearance mapping for the native request and acknowledgement. Keep render scale and sampling fixed.

## Native AA trials after 3H.1

Use isolated UE 5.8 copies and project-local plugins. Require actual vendor execution on the persistent ship colour view at 1:1. Record capture exclusions and any adapter work. Retain the 200% Adaptive plus Triangle Coverage benchmark, protect visibility and keep vendor history separate from depth and identity. No saved preference edits.

## DLAA audit

Use the private NVIDIA project. Read the converted motion input, identify ship dispatches independently of the preview, check reprojection from known transforms and compare matched history and reset runs. Separate geometric coverage, source colour and boundary colour before assigning cause. Preserve spatial controls and saved settings.

## Optional graphics tools and internal creases

Separate the native image quality baseline from downstream sharpening. The long-term path owns the graphics handoff, depth restoration, presentation and recovery. Define one owner per operation and explicit hook order for each supported configuration. Make overlapping effects independently switchable. Preserve user files and settings, report unsupported combinations and fall back safely. Qualify neither tool, each alone and both together for launch, camera motion, occlusion, UI order and shutdown. Compare a common pre-effects frame and record downstream changes separately. This future migration does not block the current standalone or relax preflight.

After 3X, test a spatial fit of two visible slopes in projected depth on either axis. For credible crossings integrate neighbouring original colours once in place of Adaptive. Retain Adaptive elsewhere. Keep owner, visibility, depth and alpha unchanged. Compare the marked FCA rim, independent views and motion against supersampled references. Reject regressions on text, silhouettes, gaps or overlapping owners. Measure GPU time and memory before proposing shared player and inspector delivery.

## One final ship-only comparison

Use the existing private DLAA fixture. Extend colour from the same visible surface into clear samples before temporal processing. Reject ambiguous donors and never overwrite another ship. Leave the independent geometric coverage, depth and ownership unchanged. Apply physical coverage once at insertion. Compare the existing DLAA control and 200% Adaptive with Triangle Coverage using the same aft and crossing sequences. Measure signed rim error, halos, revealed surfaces, settled lettering, motion, GPU time and memory. Use separate timing runs without synchronous diagnostic readbacks.

Close native AA research here. Evaluate reconstruction separately under 3SR. Record unavailable inputs or inconclusive results and continue to spatial checkout. Even a win requires separate approval and player and inspector qualification before promotion. No vendor dependency in the first package.

Defer feeding SFC scenery into UE to the environment investigation. Check same-frame availability, depth, motion, synchronization and duplicate drawing before assuming a background input helps. Confirm where native UI can be preserved given interleaved draws before committing to battlefield replacement.

## 3SR. Offline Super Resolution experiment

Reproduce the [December 26 zoom control](../../../docs/runs/2026-12-26-zoom-regression.md) with one FCA in the isolated UE 5.8 lab. Render 3840×2160 directly and return 1920×1080 through 16× filtering, 8× Geometry AA, Adaptive interior AA and depth blending. Compare NVIDIA DLSS SR first and AMD FSR SR second. Target 1920×1080 input reconstructed to 3840×2160 before that same return path. Log actual input, output, preset, sharpening, hardware, driver, plugin and build. Label any unsupported ratio or changed return pass separately. Disable dynamic resolution and frame generation. Match lighting, camera, assets and post-processing using disposable profiles. Compare saved settings hashes before and after.

Prove execution on the persistent ship capture with backend diagnostics and actual resource extents. Check jitter, velocity scaling, exposure, history resets on cuts and owner changes, and disocclusion. Verify reconstructed colour aligns with current-frame coverage, owner and depth at presentation. Keep the spatial visibility reference independent of temporal history. Test disabled and missing plugins. A failed backend must not block the other test.

Capture matched stills and time-aligned motion clips separately from performance runs. Include whole ships and 1:1 crops of the shallow saucer rim, registry, windows, nacelle overlaps and a crossing second ship against light and dark backgrounds. Check shimmer, ghost trails, lost lettering, boundary darkening, occlusion, shields and native text. Use identical poses and timestamps.

For each backend run control, candidate, candidate, control. Repeat noisy pairs. Record startup, first insertion and the first 60 commits separately. Then replay 42 seconds at distances 80, 21.1, 14 and 80 with 5 seconds far, 2 approaching, 22 held near, 1 moving closer, 6 cropped, 2 withdrawing and 4 recovered. These are synthetic distances. Count early misses. Join frame, sequence and cohort within each run. Report per-phase median, p95 and p99 start-to-ready time, stage timings, actual budgets, timeout counts and rates, longest consecutive fallback, peak VRAM with measurement scope and GPU timestamp cost where available. Flag competing load and missing samples.

Require exact identity and visibility checks, no new visual defects, no worse fallback rate or streak and repeatable p95 improvement beyond control variation before recommending staging. Report inconclusive if variation obscures the result. Keep the current player and inspector unchanged pending approval.

## Bounded player timing

Bind packed-image support to verified package identity across relocation. Benchmark the same FCA asset first. Distinguish preparation, renderer output, transfer and native insertion before adapting the wait. The prior adaptive 40 ms ceiling is superseded for UE cohort replacement by the mission startup policy below. Never renew it on wake or reuse an older image. Preserve Strict and unrelated consumers.

### Damage changes within one material binding

The [simulator controls](../../../docs/runs/2026-12-29-bridge-costs.md) isolate synchronized changes as a repeatable stall after preparation. Each owner already binds all three levels. Reuse them only for that owner's current materials, damage family and library generation. Reset on material creation or refresh, including layout, model and appearance changes. Preserve the level selection, repair and fade, fragment start, original fallback, emission and roughness paths. Keep damage delivery in the requested frame. Do not stagger updates, skip telemetry or share mutable material state between owners.

Compare the current packaged control with a separate Shipping build using the same cook, hardware, inputs, telemetry, AA and per-request deadline. Use matched steady-state requests at 32 and 64 owners with simultaneous changes, then check steady, staggered, frequent changes, replay and startup separately. Count actual applied changes, binding work, losses and timeouts. Check image and depth parity independently of timing. Keep diagnostic evidence separate from a qualified player build and live gameplay.

During required rebinds, resolve each level's texture triplet once for the specific owner and surface. Use stable parameter names. Keep texture references local to this call so changing families or replacing a library cannot leave stale pointers. Compare with the level-only change separately. Correlation between a warmup miss and a layout arrival alone does not establish causality.

## Mission startup deadline

Use one monotonic clock per replacement session. Start at the first qualified primary request. Only requests inside the first second receive 50 ms from native frame start. After that use two 60 Hz periods, including during zoom. Keep the existing fixed ticket on wakes and across all members. Recognize a new mission from teardown of the prior roster and a tactical scene break followed by fresh intact ownership. A pause, target resize, ship change or fragment alone cannot rearm it. Keep Strict, additive and unrelated adapters unchanged.

Remove the extra checksum inside receiver validation and reuse its validated anchor slot. Keep independent boundary reads and identity, depth, generation, asset and lifetime checks. Compare recorded startup against fixed and historical budgets and exercise GPU transfer offline before live verification.
