# Exclusive tactical rendering — engineering plan

## Context

The next deliverable is a playable experimental encounter using independent UE colour and depth with the original SFC controls and interface. [The recording](../../../docs/runs/2027-01-02-exclusive-encounter.md) already established enough of A to attempt integration. Keep the current replacement path available for rollback.

### Live trial sequence

Checkpoint the work branch without merging. Review CONTACT-004 alongside the existing evidence. Start B with a plain background at the existing submission boundary. Preserve traversal, deferred work, CPU painting, the 116 observed offscreen preparations and any additional dependencies. Test the combined candidate offline and in packaged recovery controls before a supervised live attempt. Omit only proven world ranges. On an unsafe split, restore a complete native frame or stop safely and report the first failure.

Once the narrow split works, feed the same frame's camera, viewport, placements and revisions to UE for ships, calibrated lighting and environment. Preserve SFC input, menus and UI. A known missing visual such as a weapon sprite can stay on the defect list for this trial. Missing ownership, unsafe target access and stale presentation remain blockers. Keep A, B and combined results separate.

Measure visible swaps, missed frames, latency, CPU submission, GPU execution and clocks against matched replacement scenes before adding effects. Restore one family at a time in order of observed impact. Request new evidence only for a named gap that changes the next implementation decision. Evaluate DxWrapper after this sequence or at a concrete blocker. Keep full acceptance criteria for any exclusive or release claim.

- The [December 31 zoom run](../../../docs/runs/2026-12-31-zoom-baseline.md) recorded 523 of 529 maximum-zoom misses at FCA coverage of at least 65%. Reproduce those views. A new architecture still pays UE shading cost.
- The [5.1 tests](../../../docs/runs/2026-12-31-native-layers.md#comparison-results) preserved the original in 144/144 range trials. [Repeated blended draws](../../../docs/runs/2026-12-31-native-layers.md#first-difference-within-a-frame) also varied independently. Full-scene reconstruction has its own criteria. The parked 5.1 colour and attribution questions remain open.
- [Paired presentation](../../../docs/runs/2026-12-30-engine-pairing.md#matched-native-presentation-runs) demonstrated a window and input path with complete images. A UI-only source, independent scene cadence and an end-to-end performance gain are unverified.

## Goals / Non-Goals

Keep SFC authoritative for simulation, visibility, input, targeting, damage and mission transitions. UE owns tactical world colour and depth. Retain original interface logic and operations. Pass through native menus outside tactical play. Scope the proof to a recorded encounter with an FCA and Klingon opponent where available. Record exact assets and missing coverage before testing. Treat full roster support, direct simulation extraction and shipping as separate decisions.

## Decisions

### 1. Establish a recoverable control

The December 31 checkout includes local changes beyond commit 315142f. Before edits, inventory tracked and untracked dependencies, toolchain, test-copy files, settings, binaries, receipts and reference captures by hash. Verify that the control can be reproduced independently. Keep generated evidence private. Stage experimental binaries and results under a separate project artifacts subfolder. Give the trial its own opt-in entry and identity. Preserve normal launch, control binaries and receipts.

Use the [existing pairing milestones](../evaluate-ue-engine-pairing/design.md) for window, input and recovery. Keep a native control with identical observation enabled, a suppression trial and a separate low-overhead timing run. Compare at matched mission events. Lock the camera path, viewport, load, assets, settings and tolerance table before results. Record machine and GPU load. Serialize tests sharing the GPU or copied game.

### 2. Component disposition

These are initial engineering judgments. Verify actual callers, resource owners, tests and release dependencies before changing each boundary. A component may remain required by the inspector, simulator or normal launcher after the exclusive path bypasses it.

| Boundary and current owner | Disposition for the proof | Evidence required for reuse or later retirement |
|---|---|---|
| [Coordinator](../../../src/session/coordinator.py), [paired session](../../../tools/ue_wrapper/pairing/paired_session.py), preflight and restoration | Reuse. Add an isolated trial mode later. | Rejected mismatches, interrupted startup, exit and restoration with identical protected hashes. |
| [Window](../../../tools/ue_wrapper/pairing/paired_window.h), [input](../../../tools/ue_wrapper/pairing/paired_input.h), menu handoff | Reuse with new readiness criteria. | One visible cursor, correct clicks, focus loss and return, Forfeit, second mission and normal exit. |
| [Live owner registry](../../../tools/m1_component/m1_live_scene.h), [ship interception](../../../tools/m1_component/m1_component.cpp) | Keep ownership, pose and lifetime evidence. Move frame timing and camera publication outside ship admission. | Zero-owner scene followed by return, late assets, cloak, same-model owners, fragments and retirement without stale visibility. |
| [Live source](../../../src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private/SFCLiveSource.cpp) and [source contract](../../../docs/contracts/UE_SOURCE.md) | Adapt through an optional versioned scene input. Preserve the current packet format for existing consumers. | Reject incompatible versions, partial frames and stale generations. Replay identical records through simulator and packaged consumer. |
| [Prepared geometry](../../../src/rendering/ue/prepared_geometry.py), [materials](../../../src/assets/sfc_mod_materials.py), calibrated ships, damage, BRK and lights | Reuse. Extend asset coverage only where a fixture needs it. Keep modded-asset preparation and background loading. | Match calibrated ships, texture revisions, repair, fragment appearance and first-use timing. A weapon light alone cannot establish a visible beam. |
| [World subsystem](../../../src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private/SFCWorldSubsystem.cpp), lighting, AA, inspector | Adapt ship-only visibility and camera handling for a world view. Preserve shared shading and the inspector. | Compare fixed poses, lighting, silhouettes, internal edges and motion at normal and maximum zoom. Carry shared rendering changes to inspector and check parity. |
| [Paired final callback](../../../tools/ue_wrapper/pairing/paired_final.h), completed-image exchange | Keep for menus, control and recovery. Isolate final-image and ReShade dependencies from scene publication. | Replace tactical image dependence only after UI operations, device resets and presentation work without world pixels. Qualify wrapper independence separately. |
| [Native insertion](../../../tools/native_insertion/gate_wait.h), per-owner return, cross-engine world depth merge and alternate native image | Bypass in the isolated exclusive world. Keep timing, identity, freshness and failure checks at frame level. | Candidates for retirement from tactical play after complete world coverage, safe recovery and a separate production decision. Existing control and rollback consumers retain their path. |
| [Simulator](../../../tools/ue_wrapper/bridge_simulator.py), [native layer fixtures](../../../tests/paired_hud_replay.h), [paired review](../../../tools/ue_wrapper/pairing/paired_review.py) | Keep as regression tools. Extend with recorded scene and failure fixtures. | Reproduce control failures and known successes. Keep private traces and diagnostic readbacks out of player builds. |
| dgVoodoo2, ReShade and [DxWrapper alternative](../evaluate-dxwrapper-dual-frame/design.md) | Keep installed control intact. Use DxWrapper early for a specific blocker. Always assess long-term compatibility in milestone 6. | Prove operation with each optional dependency absent and present before claiming independence. Track licensing, reproducibility, patch burden and recovery. |

### 3. First implementation increment — passive scene publication

Start in the simulator. Reproduce the producer's dependency on a prepared anchor and the UE reader's camera lookup in row zero. Use a sequence of two visible ships, zero ships with moving camera and a resized viewport, then one returning ship. Include a missing frame as a separate negative control. Add an independent reader before enabling any suppression.

    SFC frame and camera observations → versioned scene record → recorder or UE
    SFC interface operations          → ordered UI stream     → trial display
    SFC completed menu images         → existing presentation → menus

Identify a validated tactical boundary that observes the installed camera and seals a complete frame without a ship or a completed colour image. Compare candidate event order with native frame starts and presentation. A present callback may corroborate delivery. Repeated displays, resource uploads and ship count cannot advance simulation identity. If the camera is unavailable, mark the frame incomplete and locate an earlier source. Never manufacture a ship or reuse a previous pose.

| Record | Minimum information |
|---|---|
| Header | Schema version, capability flags, session, mission, device generation, source frame, monotonic start, simulation time or explicit unavailable status, pause, absolute deadline, viewport and camera with coordinate convention. |
| World | Explicit full visible set including empty, owner plus generation, asset revision, transform and scale, visibility decision, damage, breakup, environment selection, ordered transient events and their lifetimes. |
| UI and operations | Same frame key, target, order, clip, source version, blend or destination operation, depth semantics and any dependency on a world result. Classify grid, reticles and inset geometry separately. |
| Completion | Bounded counts, resource readiness, source provenance, missing families, sealing status and reason for rejection. Distinguish measured events, inferred values and synthetic fixtures. |

Use the existing transport if it can negotiate the capability safely. Keep immutable records and resource versions alive through consumer completion. Bound queue and memory use. Reject partial, duplicate, late, stale or mismatched records without blocking SFC. A missing asset cannot erase other owners or turn an incomplete frame into a valid empty view. Record a miss and recover when required content is unavailable. Reset on mission and device changes. Verify no mixed frame between world and UI.

#### 3.1 Formation evidence inside the passive proof

The fleet observation found up to 180 primary submissions for 72 distinct owners in a single scene. Keep SXS1 intact. Test an opt-in envelope containing the unique owner observations and a separately ordered list of positions. Each entry identifies the owner slot and source ordinal for this frame only. Bind the list to its exact scene and verify independent counts, the asset catalog, first transforms, deadlines, sequence, checksum and every reference. Never assign extra owner epochs to group members. Treat same-transform repeats as ambiguous until the pass can be proven. An unresolved revision rejects that sample. A recorded primary-only replay can test fidelity with an explicit subset label. It cannot grant visibility for the whole world.

Compare all numbered scenes offline against the original draws and send a representative sample across the x86 to packaged UE boundary, including the peak, changing counts, incomplete and malformed controls. Keep GPU output and the live launcher untouched. The BRK and alternate pass need independent source evidence. Geometric coincidences and player observations guide follow-up checks only.

#### 3.2 Two battles through one reader

Keep the [passive observer](../../../docs/runs/2026-12-31-exclusive-scene.md#23d-two-missions-in-one-session) identical across runs. Select the expected mission count explicitly. Require the roster to retire, observe the menu independently, then prove that the next roster is fresh. A second mission retains the original frame and sequence numbers. Check camera, viewport, ordered primary submissions and displays separately in each tactical interval. Each fragment must have a prior primary submission by its own parent in that mission. Never infer a new mission from a gap, pause, resize or device transition.

Start offline grace at the first witnessed publication of each mission. Verify the absolute deadline per record. Continuous producer and reader checks span the menu. Overlap headless UE batches by one record so no adjacent transition escapes review. Older pose-only recordings use synthetic scheduling. Neither their timing nor a passive replay proves live enhanced deadline behaviour.

### 4. Experiment B — can SFC keep running?

1. **Observe.** Account for each target, clear, draw, copy, lock, write, readback, query and present, including offscreen dependencies. Follow copies back to their sources. Identify world-only, UI-only, mixed and unknown operations. Retain state updates, resource lifetimes and CPU traversal. Prior owner records cover a subset of the scene.
2. **Prove classification offline.** Use captured and synthetic streams with changing targets, mixed submissions, clipped geometry, transparent shields, menu changes and a 3D inset. A world-only batch may contain several ships. Mixed UI/world operations need proven separation. Unknown operations block suppression of that interval. Verify a deliberately hidden world draw fails the audit.
3. **Prove recovery before live use.** Use packaged synthetic windows and a known clear target. Inject invalid state, resize, missing consumer, device loss, timeout, loss of focus and interrupted exit. Stop forwarding input on invalid presentation. Discard partial output. Restore pass-through on the next verified complete native frame or end through the coordinator's recovery procedure. Suppressed draws cannot be recovered retroactively.
4. **Run an isolated live pair.** Compare passive and suppressed trials using the verified test copy. Keep a plain background and original UI. Use the same script for target selection, fire, pause, camera motion, HUD and fleet changes, destruction, Forfeit, mission two and exit. Correlate changes in game state with observations independent of the suppressed pixels. Obtain user confirmation of control and interface behaviour.
5. **Account for GPU work.** Reconcile attempted operations with executed, suppressed and failed dispositions. Track unknown classifications independently. Corroborate with a GPU capture covering hidden targets and both processes. Require zero native world rasterization and zero unknown operations in each claimed exclusive interval. Report control, transition and recovery frames separately. Retain UI work and measure its cost.

A blank display alone proves nothing. B passes only with continued game state, correct control, coherent scene production, verified suppression and recovery. If full visual verification requires A, keep that separate integration claim open.

#### 4.1 Source evidence from the OP comparison

Use the January 1 decomp handoff as static guidance. The 2.5.5.2 and 2.5.6.4 images match across the 120,576-byte backend and 126 checked dispatch slots. All 382 indexed range comparisons were reproduced, including eight changed manifest routines. Verify the actual 2.5.6.4 client and asset generations. Camera selection, shield and sky resources, and UI paths vary outside the matching code. Keep private research and binaries outside this checkout.

Keep one original traversal. It produces selection rectangles used by the next tick, effect updates, lazy texture loads and UI. Draw the grid in its original position before ships. Respect shield depth, the later reticle and pause overlay, then the CPU writers and separate front and back cursor operations. Keep any unverified inset or producer unknown.

1. Observe genuine list calls and returns, including optional damage and fragment slices. A continuation can also be a skip destination. Separate the material selection passes within a list. A successful outer return can hide a failed pass or an empty selection. Distinguish a clipped fan's actual success from the earlier face counter.
2. At a successful append with n final corners recover the last n vertices and the last 3 × (n − 2) indices from the **post** counts. Texture changes and the 72-triangle threshold, including equality, can drain an older owner's work inside the append. Retain producer, role, pass, state, device, attachment lifetime and ordered ranges until the real device result. Cross-check successful indices plus pending on continuous triangle streams. Track inline drains, points, lines, resets and failures separately. Bound and coalesce without losing identity. No forced flush.
3. Compare ordered ranges to translated splits and merges and an independent execution witness. WORK-001 has 128,960 indexed main draws beyond the native 216-index capacity. Counts and proximity alone cannot assign ownership. Preserve all 116 preparations. The remaining 13 candidate associations require loader, generation, upload and consumer evidence. Four account for 24,014 of 24,711 unassigned bindings. A shared atlas can supply pause, shields and weapons. Test a cold world use followed by a HUD use before considering omission at Device3. If the first call triggers needed preparation, retain translation and test only proven raster ranges downstream.
4. On successful scene end preserve the real surface writers once. Verify nested logical and physical locks, re-lock after a copy, format, pitch, clip, cache and cursor lifetime. Rebuild both translated planes from the correct underlying image. Test unchanged words with different samples, skipped, opaque and destination-dependent 555/565 strokes, overlap and stale contents. Begin map accounting before the first display and retain through teardown. An unseen opening, unknown work or unpaired release rejects the evidence.
5. Measure actual timing at both boundaries. Across 4,794 model intervals the median scene-start to first resolve callback was 1.520 ms, scene-end entry marker to that callback 0.0263 ms, and resolve to read callback 12.0614 ms. These are CPU observation intervals in the native control. They give no guaranteed UE budget. Measure readiness before packing, preserve mission deadlines and use a separate low-overhead timing run.

Keep Fleet 005, WORK-001 and its two unmatched buffer unmaps unchanged. New diagnostics must stay passive, bounded and independently verifiable. A standalone fixture establishes only the exercised contract. Require actual producer evidence in the next necessary control before claiming 3.1d or 4.1. No change to 5.1 or DxWrapper.

The [January 2 source tests](../../../docs/runs/2027-01-02-exclusive-source-observer.md#recovered-renderer-checks) used the matched renderer and text functions with controlled inputs. Preserve the actual fan index order. A device draw or a later texture cache hit cannot establish that the earlier bind succeeded. Retain the requested and effective texture and the result of the operation. Keep logical UI locks distinct from physical mappings. Track surface identity through copies, re-lock, cursor operations and final release. Test 555 and 565 independently.

Use compact producer records for the next passive diagnostic. Separate complete bounded correctness checks from representative timing. [At 1,250 calls](../../../docs/runs/2027-01-02-exclusive-source-observer.md#cost-and-storage), copying all geometry added 20.602 ms at the median, mostly at the existing surface lock. The rotating sample certified zero complete frames. It may help diagnosis but cannot authorize omission. Retain unknown ranges and reject a missing beginning, an incomplete tail or any loss. Start observations before the first map and keep independent lifetime receipts beyond the last display. A late destruction and an unpaired unmap are different events.

The offline receiver has no live supplier for all these results. Require a separate, tested integration with the actual producer and device before the next combined passive run. Preserve all 116 preparations and leave the 13 candidate producers unresolved until observed. Keep the ordinary launcher, inspector, timing limits, 5.1 and DxWrapper unchanged.

### 5. Experiment A — can UE reconstruct the encounter?

Start with the closed contact run. Select exact primary submissions in order, match the actual model and camera, then use the existing Shipping renderer on an independent target. Save inspectable output and identify the first divergence. Exercise movement, zoom, roster changes and available damage with retained data. Keep missing observations explicit and label any separate controls. A working ship view is an intermediate result. Test scene and interface gaps on that view before scheduling a new capture. MCP automation follows an actual need for repeated trials. The text check remains available when destination handling requires it. No native graphics, input or deployment changes are needed for this first render.

Replay the same recorded observations onto cleared UE targets with UE-generated depth. Withhold native world colour, depth, coverage masks and composite images. Vary reference pixels independently and trace all inputs. Reference images belong in the comparison harness. Preserve original asset access and SFC's decisions about visibility and effect timing.

Build up in order. First match camera, ships, damage and fragments. Next resolve the actual sky and scenery transforms. Cross-check the common MOD reader against Blender's handling of corner indices on planet, asteroid and space assets before expanding it. Then add the recorded weapon, impact, shield and destruction effects. Prefer observed events or attributed primitives with texture, blend, ordering and lifetime data. Log every absent or inferred family. Check foreground and occluded cases.

Verify UI on dark, bright and patterned destinations. Reproduce destination-dependent writes over the new image. Include pause, cursor, targeting, HUD, fleet menu, grid and any inset 3D. The [packed surface controls](../../../docs/runs/2026-12-31-native-layers.md) show why a simple image difference is insufficient. Compare calibrated UE ships against prior successful replacements and SFC behaviour against native recordings.

### 6. Required legacy graphics compatibility evaluation

SFC still calls DirectDraw and Direct3D for devices, surfaces, menus and interface operations even when UE owns tactical 3D. Evaluate DxWrapper for these duties after B and A reach a result or stop. Every exit from the proof leads here, including success, failure and inconclusive evidence. If translation blocks B or A, run the relevant subset early and repeat the failing fixture. Carry forward results only when the build, settings and tested boundary match.

Reuse [DxWrapper tasks 1.1–1.5 and 7.1](../evaluate-dxwrapper-dual-frame/tasks.md) for the stock x86 Dd7to9 control and maintenance review. Record which modules actually loaded. Compare the existing dgVoodoo2 control and isolated DxWrapper runs with the same profile. Test each with ReShade absent and present where supported. Keep conflicting translation DLLs in separate runs. Identify any continuing dependence on the final-image callback, including menu presentation and recovery.

Assess the original graphics calls with world drawing enabled first. Where suppression is available, repeat the UI and scene checks with it enabled. Record which operations require real graphics results, which can pass through and which need an adapter. Measure matched costs and count misses under the existing quality and timing policy. Keep dual-frame transport and ship omission as separate qualifications for the paired route.

Recommend adoption for review only with demonstrated compatibility, bounded costs, verified restoration, reproducible builds and acceptable maintenance and redistribution terms. Otherwise identify a bounded adapter study, a reason to park, or an inconclusive result with missing evidence. A failed prerequisite stops dependent trials. Document that outcome and retain the working control. Report separately whether dgVoodoo2 and ReShade can each be removed, coexist as supported options or remain required. The evaluation itself authorizes no installation change.

### 7. Decision and transition to implementation

| Finding | Action |
|---|---|
| Missing observations or ambiguous trace | Mark inconclusive. Name the missing signal and smallest additional capture. |
| B blocked by translated batching or target access | Test only the relevant [DxWrapper gate](../evaluate-dxwrapper-dual-frame/tasks.md) after scope review. Repeat the same fixture. |
| SFC needs native world results or an unavailable simulation signal | Identify the exact dependency. Preserve 5.1 and review scope before deeper extraction. A successful offline image cannot clear B. |
| B passes, A has gaps | Keep the passive source. Prioritize missing events, assets or UI operations by their impact on the recorded encounter. |
| Both pass | Include the milestone 6 recommendation and unresolved dependencies. Propose a separate live integration change using the same scene contract. Require review before adoption. |

After approval, first integrate one live encounter with UE world and native controls behind an opt-in switch. Then expand the family matrix to shared hulls, fighters and PFs, stations, environmental variants, special weapons, cloak, modded assets and transitions. Qualify combined fleet load, launcher and inspector parity, failure recovery and a clean install. Only then consider a default switch with a tested session-level return to the established renderer. Remove obsolete branches in a later reviewed change after caller inventory, regression coverage and rollback verification.

### Offline qualification of source evidence

Use the [atlas review](../../../docs/runs/2027-01-02-exclusive-boundary-audit.md) to separate application ticks, scene attempts, accepted placements, drains, surface access and delivery. A framework epoch cannot identify the back image. Preserve the original scene and ordinal across identical placements. Keep effective state and texture revisions until the last consumer. Test compact and full controls on identical events. Static paths and simulated outcomes cannot authorize live omission. The five offline checks precede connecting the real producer under 3.1d.3e.

### 4.3 First connected source observation

Use one new, explicitly selected diagnostic alongside the qualified controls. Keep the client file, normal launchers, MCP controls, renderer and inputs unchanged. Identify the exact build and record observation start and stop independently in each stream. Join records by observed placement, execution order and clock domain. Treat an incomplete first interval, unknown caller, uncovered device route, failed operation or missing tail as a limitation. Never invent a successful result from an absent callback. Record enough to decide what remains without turning a passive capture into a suppression test.

First exercise the actual diagnostic components offline with target-specific controls, failures and retained recordings. Keep large GPU readbacks confined to independent offline controls. Verify costs and admission before a single short native session combining the rendering and MCP questions. Additional implementation or research must answer a specific failure in the evidence.

### 4.4 Closed recording and targeted text check

Before any repeated trial, use [the closed contact recording](../../../docs/runs/2027-01-02-exclusive-contact-recovery.md) to check resource epochs, versioned writes and merged or split draws. A successful interval fit remains a candidate until payload or independent execution confirms it. Keep the full control available. A targeted single-mission follow-up may exercise missing bitmap destinations under the same observer and MCP protections. Never infer missing v72 pen coordinates from the combined rejection counter, import a historical proof into a new launch or downgrade the fixture checks.

### 4.5 Reuse one sample for A and the text check

The first UE images exposed missing input for the original interface. CONTACT-001 has no usable glyph destinations and lacks projected immediate vertices. Keep the passive observer and its original off switch. Offer a separate, explicit world sample in the same copied-client transaction. Sample only known tactical producers, with bounded counts and validated device arguments. Keep grid lines that precede ship draws in original order. For text, use a verified live pen association, a real ship in the same scene, the clip and colour, and a local coverage fingerprint. A fingerprint with local fonts can identify a letter. Keep these private with the recording and entirely outside MCP. Never copy destination pixels, names, strings, raw masks or addresses. Preserve the separate position-only path.

Exercise the existing camera, owner, translated-work and closed MCP checks together with the new evidence. Retain failed calls and unresolved payloads. Require a matching scene, explicit outcome, local asset validation and a closed, restored session before using a sample. No suppression, new interception sites, input control or claims that diagnostic draws establish complete HUD or effect parity.

### 4.6 Direct primitive coverage

[CONTACT-003](../../../docs/runs/2027-01-02-exclusive-split.md) cannot distinguish 61,141 direct ranges by caller. Separate point, line and indexed commands at their native submission, including deferred work. Use the existing BeginPrimitive observation. Verify each atlas candidate against the allowed build and assign small stable labels. Keep reviewed sites, leads, unknown sites and observed results distinct. A name, texture number or position within a frame alone cannot determine a role.

Use a new version behind an explicit option. Record projected vertices only in a bounded tactical sample. Preserve the old versions and keep the diagnostic out of normal play and MCP. A local primary can allow sampling but must not repair the native link or clear scene issues. Account for skipped, mixed, oversized and failed work. First replay offline, verify negative cases and check the actual x86 writer and reader. Combine the next necessary gameplay evidence into one short encounter. No new graphics interception sites, input control, screen capture or suppression.

## Risks / Trade-offs

Use [mission timing](../../../docs/runs/2026-12-30-mission-startup.md) from native frame start, existing first-offer arming, 50 ms for the first second per qualified mission then 33.33 ms steady. Validate the second mission reset. Empty views, resize, pause and retries confer no extra grace. Keep 200% Adaptive, 8× Geometry AA, 16× filtering and calibrated settings. Preserve existing exact checks.

Report unique frames, gaps, stale or missing work, input-to-present latency, CPU time, GPU queue and execution, RAM and VRAM at median, p95, p99 and worst where applicable. Include normal zoom, sustained maximum zoom and matched fleet load. Separate optional instrumentation overhead. A blank trial measures residual cost only. Combined live performance remains open until world and HUD run together. Release qualification requires a separate decision on missed-frame behaviour without a complete current native image.
