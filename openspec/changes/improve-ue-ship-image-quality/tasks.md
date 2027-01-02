## 1. Baseline
- [x] 1.1 Record offline native edge and depth behaviour and a repeatable comparison. [Evidence](../../../docs/runs/2026-12-21-ship-quality.md)
- [x] 1.2 Establish standalone native timing and reference image with saved settings isolated.

## 2. Spatial rendering
- [x] 2.1 Implement scaled coherent capture and coverage-aware insertion with native fallback.
- [x] 2.2 Verify borders, mixed owners, viewport resize, depth, stale input and default parity offline.

## 3. Surface detail
- [x] 3.1 Add mip filtering and anisotropy for eligible textures, preserving exact tables.
- [x] 3.2 Before SMAA, compare current, box and tent downsampling offline. Separate silhouette coverage from surface detail and motion. [Keep current resolve](../../../docs/runs/2026-12-21-ship-quality.md#downsampling-before-smaa).

## 3T. Temporal feasibility before SMAA
- [x] 3T.1 Investigate built-in TAA on the real capture path offline and identify motion and history gaps.
- [x] 3T.2 Test fractional silhouette coverage through native insertion, including depth, overlap and background.
- [x] 3T.3 Assess DLAA and FSR Native AA reuse, document vendor-specific gaps and decide the order before 3A.

[Offline results and limitations](../../../docs/runs/2026-12-21-temporal-feasibility.md). No production temporal mode approved.

## 3C. Fractional coverage
- [x] 3C.1 Measure the FCA silhouette against a fine area reference and compare current scale options with native sample visibility.
- [x] 3C.2 Verify single application of coverage on GPU with mixed owners, depth and multiple backgrounds. Record cost and limitations.
- [x] 3C.3 Prove a bounded paired representation and actual UE edge colour on the return path, including stale and missing data fallback.

[Offline results and limitations](../../../docs/runs/2026-12-21-fractional-coverage.md)

## 3D. UE native TAA
- [x] 3D.0 Prove coverage and straight edge colour within one frame without eight scene captures. Verify sparse GPU consumption, varying interior depths, IPC generation rejection and fleet cost before live TAA integration. [Indexed GPU proof and limitations](../../../docs/runs/2026-12-22-ship-aa.md#3d0--single-frame-coverage)
- [x] 3D.1 Verify colour history, velocities, discontinuity resets and exact numeric planes with moving ships and camera through insertion. [Bounded camera cut and motion replay](../../../docs/runs/2026-12-22-ship-aa.md#3d1--taa-motion-and-cuts)
- [x] 3D.3 [Native TAA replay](../../../docs/runs/2026-12-22-temporal-return.md) verified moving-object velocity, history, crossing, zoom resets and experimental protected colour. Keep experimental. Proceed to 3E.3.
- [ ] 3D.2 Check inspector parity, launcher controls, performance, fallback and gameplay before qualifying native TAA.

## 3E. Vendor native AA
- [x] 3E.1 Qualify NVIDIA DLAA on the capture or document a defer decision.
- [x] 3E.2 Qualify AMD FSR Native AA on the capture or document a defer decision. Recheck fallback and inspector parity.

[Initial vendor decisions](../../../docs/runs/2026-12-22-ship-aa.md#3e--vendor-decisions). Neither backend is installed or offered.

- [x] 3E.3 [Offline interface audit](../../../docs/runs/2026-12-22-vendor-aa.md) verified capture inputs, reset markers and the disabled path after 3D.3. DLAA and FSR Native AA separately deferred. Neither installed or qualified.

## 3A. Independent ship AA
- [x] 3A.1 Prototype ship-only SMAA 1x and verify Off parity, safe bypass, native fallback, ownership and depth on feature levels 10.1 and 11.0.
- [x] 3A.2 Exercise independent Off, Adaptive and Bends only selection alongside triangle coverage at all four scales in player and inspector, including preview, export and MCP. Check preset changes, old profiles, snapshot-only launches, explicit save and unchanged preparation identity. [Integrated tests and one anomalous PNG](../../../docs/runs/2026-12-22-internal-smaa.md#integration-checks)
- [x] 3A.3 Run the [offline comparison](design.md#ship-only-smaa-and-offline-comparison) of 150% + SMAA versus 200% alone with 150% Off as control. Present matched stills, motion evidence, GPU timings, VRAM and visual trade-offs before gameplay.
- [x] 3A.4 [Verified private stage and pre-AA rollback](../../../docs/runs/2026-12-25-dlaa-extension.md#3a4-staging-and-43-handoff). Requalify and stage the AA build separately after offline acceptance. Keep the verified pre-AA player available for rollback.

[Original SMAA and indexed comparisons](../../../docs/runs/2026-12-22-ship-aa.md#3a--smaa-1x-scale-and-coverage). SMAA left outline error unchanged. The sponsor selected triangle coverage for the first rollout. After the gameplay check, work proceeds in order through 3G, 3D.3, 3E.3 and 3H. Retain 3F throughout. Controls and staging depend on reviewed evidence.

## 3F. Triangle coverage rollout
- [x] 3F.1 Compare depth-checked triangle coverage with the original single-frame proof on moving, overlapping and occluded ships and record the sponsor decision.
- [x] 3F.2 Integrate opt-in player coverage using the submitted geometry, camera and frame identity. Check unavailable data, safe fallback, opaque depth and ownership boundaries.
- [x] 3F.3 Integrate matching coverage for the inspector preview and saved images. Verify the preview and export boundary, Off parity and fallback.
- [x] 3F.4 Check independent selection at every scale, preset edits, missing fields, temporary snapshots, explicit save and unchanged preparation identity.
- [x] 3F.5 Measure the integrated path, requalify and stage a separate build. Verify the compiled launcher, previous player rollback and read-only preflight before gameplay.

## 3B. Additional ship quality controls
- [x] 3B.1 Test adaptive sharpening with zero-strength parity, halo checks and mixed-owner boundaries.
- [x] 3B.2 Test specular AA on hull and damage detail, including missing normals and emissive preservation.
- [x] 3B.3 Test bounded texture mip bias on eligible channels and exact lookup parity.
- [x] 3B.4 Compare shadow presets for close detail, distant stability and cost without changing lighting calibration.
- [x] 3B.5 Compare individual and combined quality, GPU timing and peak VRAM in player and inspector. Expose only qualified choices. Leave tone mapping for separate review.

[3B measurements and eligibility](../../../docs/runs/2026-12-22-ship-detail.md). No extra surface control qualified. Sharpening worsened motion, mip bias and additional shadow rays showed no consistent improvement, and the analytical normal-variance improvement needs individual stamp mips before a real render test. Keep tone mapping separate.

## 3G. Internal edges with triangle coverage

- [x] 3G.1 Exercise SMAA 1x on the actual guarded player path offline. Check Off parity, exact visibility, depth, same-owner crossings, mixed owners, native layers and bypass. [Safety replay](../../../docs/runs/2026-12-22-internal-smaa.md#3g1--safety)
- [x] 3G.2 Compare 150% triangle coverage with and without SMAA against 200% alone on matched FCA and fleet frames. Report lines, overlapping parts, fine detail, motion, GPU timing and memory. Present stills and motion for review. [Matched views and motion](../../../docs/runs/2026-12-22-internal-smaa.md#3g2--internal-quality-and-motion)
- [x] 3G.3 Record the sponsor decision on interior filtering before exposing it in the player or inspector. [Adaptive approved and Bends only allowed](../../../docs/runs/2026-12-22-internal-smaa.md#3g3--choice)

## 3H. Whole-ship decision

- [x] 3H.0 [Offline audit](../../../docs/runs/2026-12-22-quality-audit.md) traced raw UE through insertion against cropped 400% FCA sampling and reviewed costs and alternatives. Final display and matched gameplay remain open.
- [x] 3H.0a [Offline comparison](../../../docs/runs/2026-12-22-quality-audit.md#3h0a--fractional-area-replay) tested 150% area reconstruction against 200% Adaptive on markings, motion and overlaps. Keep experimental. Next is 3D.3.
- [ ] 3H.0b Before adopting area reconstruction, verify full frame time and equivalent player and inspector output. Retain the existing path if the candidate is dropped.

- [x] 3H.1 [Offline results](../../../docs/runs/2026-12-25-whole-ship-aa.md). Compare qualified combinations after 3E.3. Include internal edges, silhouette, camera motion, overlap, GPU time and memory before selecting modes for final gameplay and inspector checks.

## 3V. Vendor trials before 4.3

- [x] 3V.1 [DLAA trial](../../../docs/runs/2026-12-25-native-vendor-aa.md) verified 1:1 execution and resets. Retain spatial fallback. Automatic vendor switching remains unqualified.
- [x] 3V.2 Repeat for FSR Native AA after DLAA.
- [x] 3V.3 Compare qualifying modes against 3H.1 on detail, pan, overlap, identity, depth, GPU timing and VRAM. Review player and inspector eligibility before 4.3.

## 3W. Temporal rendering audit before 4.3

Evidence in [the DLAA audit](../../../docs/runs/2026-12-25-dlaa-audit.md).

- [x] 3W.1 Inspect post-conversion DLAA motion on moving and camera-only surfaces. Verify jitter, direction, units, view selection and history continuity.
- [x] 3W.2 Isolate current-frame and history contributions to edge darkening, including cut and newly exposed surfaces.
- [x] 3W.3 Reassess the spatial benchmark, document limitations and decide whether to advance DLAA.

## 3X. Final offline AA comparison

- [x] 3X.1 [Offline results and decision](../../../docs/runs/2026-12-25-dlaa-extension.md). Compare same-surface colour extension before DLAA against unchanged DLAA and the 200% spatial reference. Follow the design checks for boundaries, reveals, detail, motion, cost and exact visibility. Record the outcome or blocker once. See 3SR for the subsequent reconstruction study before 4.3. No vendor rollout or background capture.

3D.2 and 3H.0b remain conditional on future adoption. Neither is required for spatial release. 3A.4 rechecked the internal stage and rollback after 4.2. The combined 5Q package remains separate.

## 3Y. Internal depth blend after FCA review

- [x] 3Y.1 Prototype an offline GPU fit on both axes using original colour and guarded depth. Verify rejection, ownership and visibility. [Guarded resolve](../../../docs/runs/2026-12-26-depth-blend.md)
- [x] 3Y.2 Compare matched and high-contrast rim motion, held-out views, fine detail, GPU time and memory against Adaptive. [Offline comparison](../../../docs/runs/2026-12-26-depth-blend.md)
- [x] 3Y.3 Sponsor approved 200% Adaptive with 8× Geometry AA only. [Player and inspector checks](../../../docs/runs/2026-12-26-depth-rollout.md) include side-by-side, disabled and fallback paths. Keep 150% unchanged given the aft strut regression. Return to 4.3.

Future migration outside this delivery gate must qualify independent operation and coexistence with dgVoodoo2 alone, ReShade alone and both together. Preserve current prerequisites through this release.

## 3Z. Startup and whole-ship flicker before 4.3

[Offline results and gameplay procedure](../../../docs/runs/2026-12-26-player-timing.md)

- [x] 3Z.1 Restore packed texture discovery for moved development builds. Verify identity, wrong-package rejection and loose fallback. Preserve release verification.
- [x] 3Z.2 Replay FCA publication and reading against the December 17 packed payload. Report timing scope and byte parity separately from live first appearance.
- [x] 3Z.3 Attribute source, renderer completion, transfer and native insertion time with bounded diagnostics. Exercise camera distance changes offline. Identify unmeasured intervals.
- [x] 3Z.4 Test bounded adaptation on a replay of the failed frames and in the standalone gate. Preserve strict timing, frame identity, stop, timeout, missing renderer and native fallback. Requalify before gameplay.
- [x] 3Z.4a Stage live damage lookup and artwork uploads across registry updates. Keep base admission independent, cancel retired owners, bind complete layouts only and preserve break preloads. Verify offline with the same quality and deadline.
- [x] 3Z.4b Investigate remaining stalls with render-thread and fence timing. Separate late submissions from readiness and receiver delays before live qualification.
- [x] 3Z.4c Default native output to offscreen presentation. Keep a per-run diagnostic window option. Verify the actual receiver, damage, shared owners, zoom, startup checks and diagnostic contrast without changing graphics settings or the deadline.
- [x] 3Z.4d Repair passive export attachment and owner telemetry. Reject mismatched identities and obsolete schemas, test delayed consumer registration, and confirm real receiver observations offline.
- [x] 3Z.4e Compare offscreen queue, ready fence, and host timing under sustained zoom. Reproduce the 102-miss burst in replay and protect the timing estimate on missing readiness without extending any in-flight deadline or changing the cap. Retest fallback and qualify offline before gameplay. [Recorded replay and standalone timings](../../../docs/runs/2026-12-28-ue-timing.md#recovery-and-matched-zoom). The sustained failure remains live-only.
- [x] 3Z.4f Separate render queue, GPU fence and wake latency on matched offscreen and visible output. Trace late KFF membership and frame rejections. Test pacing for 5–8 ms headroom and a coherent owner reread under sustained zoom, with no change to quality, identity checks or deadline. Qualify an opt-in timed checkout before gameplay. [Offline evidence](../../../docs/runs/2026-12-28-ue-timing.md#december-28-offscreen-pacing-and-owner-stability).
- [x] 3Z.4g Replay cold FCA with valid first damage data. Eliminate competing ordinary layout work on prepared hits without gating base delivery. Verify missing, delayed and late arrivals. [Arrival audit and offline results](../../../docs/runs/2026-12-28-ue-timing.md#cold-fca-and-first-kff-arrival). Live stall remains open in 3Z.5.
- [x] 3Z.4h Exercise tier changes, repair, owner isolation, invalidation and fixed break damage. Skip redundant material writes while keeping every transition and existing fallback.
- [x] 3Z.4i Run isolated Shipping A/B in the simulator at unchanged Ultra, Adaptive and 8× Geometry AA. Compare matched synchronized 32/64, steady, staggered, frequent changes, replay and startup. Report applied events, material work, GPU costs, latency and misses separately.
- [x] 3Z.4i.1 Test resolving damage textures and parameter names once per owner binding. Compare a second build with the level-only improvement on cold and settled admission. Keep all required per-material writes and reject any visual or resource regression.
- [x] 3Z.4j Verify damage output, identity, depth, settings and qualified package integrity. Document the offline decision and any remaining gameplay gates.
- [x] 3Z.4j.1 Restore independent pixel verification for packed images and shared geometry. Check packed versus loose pixels, invalid ranges and hashes, and rerun the GPU owner and depth comparison without relaxing its tolerances. [Evidence](../../../docs/runs/2026-12-29-damage-materials.md)
- [x] 3Z.4k Remove duplicate validation on the immutable frame, preserving independent checks. Isolate startup scheduling and submission using recorded and standalone controls. [Offline evidence](../../../docs/runs/2026-12-30-mission-startup.md)
- [x] 3Z.4l Qualify the 50 ms first second per mission and fixed two-frame steady budget with rollover, lifecycle, timeout and rejection controls. Verify installed gates and settings. [Offline evidence](../../../docs/runs/2026-12-30-mission-startup.md)
- [x] 3Z.4m Confirm both windows in a two-mission gameplay test and review late fallbacks separately. [First window and zoom timeouts](../../../docs/runs/2026-12-30-mission-startup.md#gameplay-and-close-zoom) [Two live windows](../../../docs/runs/2026-12-31-zoom-baseline.md#mission-timing) used the correct allowance on all 3,554 requests.
- [ ] 3Z.5 Repeat Ultra Adaptive 8× Geometry AA zoom in gameplay. Compare first FCA appearance, missed deadlines and visible switches. Keep 4.3 open pending review. [Single-mission diagnosis and matched offline replay](../../../docs/runs/2026-12-30-extreme-zoom.md#single-mission-regression) isolated 173 steady timeouts at maximum zoom plus two startup misses. Resolve the live timing gap without relaxing the budget or quality. [Two-mission follow-up](../../../docs/runs/2026-12-31-zoom-baseline.md#coverage-at-the-same-zoom) found 529 timeouts in 1,037 maximum-zoom requests, one on approach and two at startup. Isolate execution and queue time at matched coverage.

## 3SR. Super Resolution before the combined gameplay checkout

[Super Resolution comparison](../../../docs/runs/2026-12-26-ship-super-resolution.md) rejected both tested backends at 2:1 for staging. Retain the spatial baseline for gameplay.

- [x] 3SR.1 Reproduce the [200% control](../../../docs/runs/2026-12-26-zoom-regression.md) under the design protocol. Verify plugin-disabled parity and record settings hashes, environment and baseline captures.
- [x] 3SR.2 Run DLSS Super Resolution offline. Record execution proof, frame and visibility checks, paired timings and images or a specific blocker.
- [x] 3SR.3 Repeat independently for FSR Super Resolution, including plugin absence and fallback. Identify the tested hardware and record any unsupported path.
- [x] 3SR.4 Publish control-first crops, motion clips and timing tables with a pass, reject or inconclusive decision per backend. Verify unchanged settings. Seek separate approval before staging any candidate.
- [ ] 3SR.5 Combine 3Z.5 and 4.3 in one baseline gameplay checkout after offline review. Use the FCA and Klingon. Record the first five seconds, owner changes, repeated maximum zoom holds and pullbacks, shields and UI. Match visible flashes to deadlines and fallback outcomes. Repeat separately only for an approved candidate after player and inspector qualification and preflight. Record sponsor observations per run.

## 4. Controls and delivery

This change qualifies graphics in internal builds. After quality acceptance including 4.3, complete [bundled roster layouts and combined checkout](../automate-library-damage-layouts/tasks.md#5q-bundled-roster-layouts-before-release) including 5Q.1–5Q.5, 5.4 and 5.5 before any standalone release. Earlier staging and quality-only gameplay do not qualify that combined package.
- [x] 4.1 Integrate qualified presets and custom controls into the player and inspector. Test old profiles, snapshot and explicit save.
- [x] 4.1a Enable live Triangle coverage and Interior AA in development. Verify all six combinations at four scales in the standalone fixture, including a launch with both Off. Keep scale and sampling fixed. [Evidence](../../../docs/runs/2026-12-22-internal-smaa.md#live-switching)
- [x] 4.1b Match replacement AA on the side-by-side UE copy. Exercise all six combinations at each scale, change separation and return to normal suppression. [Evidence](../../../docs/runs/2026-12-22-internal-smaa.md#side-by-side)
- [x] 4.2 Requalify and stage with compact storage, verify installed settings, rollback and preflight.
- [ ] 4.3 Confirm ship edges, motion, shields, depth and UI with the sponsor at Ultra (200%, 16x), 8× Geometry AA set to On and SMAA set to Adaptive during normal replacement. The first outline test improved outer edges but visible steps remained.
- [x] 4.4 Refresh contracts, evidence, handoff, status and dated Obsidian entry. Verify read-back and validation.

The first [triangle pass](../../../docs/HANDOFF.md#december-22--triangle-coverage-candidate) remains the baseline. Refresh records and verify read-back again for each new result.
