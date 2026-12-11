# Tasks

December9 sponsor authorized calibration closeout and the bloom return-path
check. Preserve saved settings; remaining implementation follows its own gates. Work in order, closing one
vertical increment before opening the next. Update contracts/evidence/continuity
at every meaningful checkpoint, not just task 6.3. A discovered limitation does
not authorize dropping a gate: record it and obtain the specific scope decision.

## 1. Close intact-ship calibration

- [x] 1.1 Reconcile the current sponsor illumination result with existing appearance evidence; close `configure-ue-appearance` task 5 only when its actual checkout criteria are satisfied, and retain a reproducible accepted profile without overwriting user tuning.
- [x] 1.2 Record the ship capability matrix from design.md with current supported/native-only/unknown states, evidence and owning source-versus-UE contracts; preserve separately scoped direct-producer and SFC-07 gaps.

**Gate:** one stable, understood intact-ship appearance; no confusion between
self-lit material, manual fill, GI, reflection or bloom.

## 2. Finish the ship lighting pipeline

- [x] 2.1 Qualify native UE Standard Bloom using the existing capture and real native return. Use a bright original-map fixture to isolate hull-edge halo clipping, background/black-marking behavior and native shields/text. Record existing ReShade interaction and the smallest missing relationship before editing the return contract.
- [ ] 2.2 **DEFERRED by sponsor December 9; separate post-ship bloom branch.** Implement only the demonstrated bloom control/coverage change, including native Intensity/Threshold controls and exact output/ticket/resource semantics if an extension is needed. Verify bloom on/off/restoration pixels, depth/owner integrity, moving camera, foreground effects and unchanged disabled baseline; stop for a scope decision if a broader architecture is required.
- [x] 2.3 Determine pinned UE 5.8.4 GI/reflection viability using actual runtime-built FCA geometry and SceneCapture, with original emission plus receiver/second-ship fixtures. Inspect native representations/capture support, separate direct/Sky/self-lit/indirect/reflected contributions, test camera-away/return and measure GPU/settling cost. Report supported methods or the exact cooked-data/engine/input blocker.
- [ ] 2.4 **PARTIAL; remaining emissive flicker/highlight work DEFERRED with bloom by sponsor December9.** Add only qualified GI/reflection modes and native-named settings to the existing window; preserve defaults until accepted. Validate live versus restart-only controls, native pixels, multiple ships, camera transitions and performance. If task 2.3 cannot supply a usable mode, leave this task open pending the sponsor's explicit scope decision rather than inventing one.

**Gate (December 9 updated scope):** bloom and remaining emissive-flicker/highlight work are explicitly deferred; proceed to game-driven weapon lights with current settings intact; other chosen appearance facilities demonstrably survive native insertion;
no halo depth fabrication, fake GI, unnoticed temporal prerequisite or silent
change to current timing. The sponsor accepts the resulting profile.

## 3. Game-driven scene and weapon lights

- [x] 3.1 Reuse saved light/weapon evidence and expose the smallest missing neutral records to UE and an independent reader. Preserve source frame/session, activation, position/direction/color/type and known intensity/attenuation; retain unknowns. Distinguish persistent native scene lights 0/1, manual calibration lights and UE artistic overrides.
- [ ] 3.2 **IMPLEMENTED; offline GPU/internal-source/overlap checks pass, live acceptance pending.** Bind retained UE light objects with metric conversion, update/deactivation/mission lifetime and explicit native-versus-manual calibration mode. Expose enhancement parameters in the existing window without rewriting original values; qualify source-radius and inside-hull hardpoint behavior before applying any offset.
- [ ] 3.3 **SAVED DATA + STANDALONE NATIVE/GPU PASS; sponsor combat checkout pending.** Verify phasers and moving photons from saved data through actual GPU/native output, stale/inactive light cleanup, overlapping weapons and unaffected neighboring owners; prepare one targeted combat checkout and record sponsor acceptance/performance.

**Gate:** correct light movement and on/off timing, no stuck lights or doubled
scene lighting, and no need to remodel weapon effects or invent source strength.

## 4. Reversible damage

- [x] 4.1 Carry existing qualified damage state/family and original resource associations through the neutral reader/definitions to UE; establish evidenced blend and pure-black key semantics from retained damage runs, not a blanket texture-alpha assumption. Verify increase, repair, owner/session identity and optional resource failure without UE.
- [x] 4.2 **SPONSOR FUNCTIONAL/APPEARANCE PASS December10; 5% feather accepted. Live light damage/repair plus standalone cross-level/native coverage evidenced; integrated fleet performance remains task6.** Apply retained damage layers without geometry reload or unintended opacity/material changes. Qualify original pixels, first application, cross-level blending, repair/removal, native solid markings/foreground behavior and a targeted combat checkout; unavailable optional damage must not blank the ship or stop the scene.

**Gate:** damage and repair both work with no transparency interval, flicker or
whole-scene material stall. Additional damage-triggered particles stay follow-on.

### Damage tuning and UI follow-up — sponsor authorized December10

- [x] 4.3 Wire optional Damage Feather (%), Damage Transition Duration and Damage Emissive Strength into the existing appearance tool, preserving saved profiles and accepted5%/.15s/1x defaults. Feather is launch-time; duration and SI-only strength are live. Reorganize crowded controls into seven categories with scoped sub-tab resets, without changing existing setting keys or values. **Post-stream CPU/UI/native automation and actual packaged SI-isolation/live-control/native-return checks pass; saved settings preserved. Normal untimed calibration now enables accepted damage without diagnostic capture. See December10 damage-tuning-ui run.**

## 5. Destruction and break models

- [ ] 5.1 Reconcile existing destruction captures/Remix implementation with the neutral UE path, then expose actual intact-parent/visual-epoch/fragment-index/pose/retirement relationships. Reuse original `_brk.mod` geometry/images and caches; use a bounded new capture only for a named relationship absent from saved evidence.
- [ ] 5.2 **SIMULTANEOUS LIVE DESTRUCTION/APPEARANCE ACCEPTED December11; first-capture readiness/light-retirement and unsupported/late evidence reconciliation remains.** Connect live intact-to-fragment replacement using matching committed output and per-owner/piece fallback. Verify two same-class destructions, moving pieces, intact/light retirement, cached reuse, unsupported/late files and native explosions/shields/text; obtain targeted gameplay acceptance and measure first/repeated break admission.

**Gate:** no enhanced intact ghost, duplicate originals, stale debris, global
failure or arbitrary small fragment limit. Cached geometry replay alone does not pass.

## 6. Ship completion checkout

- [ ] 6.1 Run the integrated coverage matrix: shared/unique/late ships, fighters/carriers, fast pan/zoom, fleet menu/UI changes, weapons, damage/repair, multiple destructions and mission transitions. Characterize cloak/formation count explicitly and verify supported behavior or documented per-owner native fallback; keep optional LODs separate.
- [ ] 6.2 Compare base/texture/enhancement/break readiness and source-to-native presentation timing against the accepted matched baseline; check tails/fallback streaks, no accumulated queue and stable resource ownership. Verify normal early exit, immediate relaunch/recovery, recording-off untimed normal play, bounded evidence and unchanged protected client files.
- [ ] 6.3 Reconcile accepted/rejected/unknown features in OpenSpec and owning ICD/contracts, link offline/GPU/gameplay results in the run record and handoff/status, update/read back Obsidian and restart instructions, and report ship completion separately from full-scene/interface/release completion. Commit/push/merge only if requested.

**Gate:** sponsor accepts supported ships across their combat lifecycle, with
known native-only cases and measured cost. Do not claim full UE/Remix parity,
background replacement, public SDK or a packaged UE alpha from these checkboxes.

December9 execution: sponsor accepts intact-ship calibration and authorizes the bloom return-path check. Tasks1.1/1.2/2.1complete as recorded in docs/runs/2026-12-09-codex-ue-bloom-return.md. Bloom is NOT an accepted working feature: actual GPU return retains611/333/615/341positive-luminance exterior pixels, while unchanged native surface composition retains0. Step2.2remains open for a distinct glow contribution/foreground contract and subsequent gameplay acceptance. No GI/weapon/damage/break work performed.

December 9 step 2.2 checkpoint: development-only additive exterior-RGB candidate
rejected by actual GPU native-occluder and background-offset fixtures. Isolated
bloom plus source visibility/order is missing; broader presentation work requires
the explicit scope decision above. No production contribution or UI enabled.
See docs/runs/2026-12-09-codex-ue-glow-contribution.md. Task remains unchecked.

## Sponsor scope decision — December 9

Bloom is deferred by explicit sponsor direction after the rejected glow candidate.
Task 2.2 stays unchecked/deferred and is not a ship-completion blocker. Continue
with 2.3 GI/reflection qualification, then remaining supported ship lights,
damage and destruction gates. Do not broaden presentation now or enable bloom.
After ship integration is accepted, the sponsor anticipates merging this branch
to main and starting a separate bloom branch; neither merge nor branch creation
is authorized by this future intent. Carry the retained visibility/signal evidence
into that later change. Current calibration and accepted native insertion remain
unchanged. Obsidian CLI unavailable; existing Parking Lot/Tracker/Restart update
pending, with this repository decision authoritative until synchronization.

December 9 GI checkpoint: task2.3 qualified using pinned engine, original-map
receiver and reflection fixtures, camera-away/return, GPU timestamps and actual
native return. Step2.4 dropdowns/live update/restoration are implemented and
standalone-qualified; sponsor gameplay acceptance remains outstanding, so its
checkbox stays open. Bloom2.2 remains explicitly deferred. See the GI run record.

December 9 task2.4 checkout found Lumen+Sky stationary whole-hull ripple. Fixed
numeric captures overwriting color history using an independently owned numeric
view state; matched temporal/coverage/native/resize tests pass. Keep2.4 open for
sponsor retest. Add stationary consecutive-frame stability through ALL numeric
passes to the acceptance gate; color-only/still screenshots alone are insufficient.
See docs/runs/2026-12-09-codex-ue-lumen-skylight-ripple.md. No bloom scope change.

December9 task2.4 follow-up: matched current-rig emission1 produces measurable but
subtle receiving-hull contribution; original emission20/dark-rig proof does not
establish perceived brightness under calibration. Glow/occlusion alone is not
acceptance of visible map-driven spill. No new settings/default change or control
failure established. See the emissive-spill run; keep sponsor acceptance open.

December9 task2.4 sponsor-authorized extension:independent Ray-Traced Emission
Multiplier implemented/default1/live. Native switch preserves primary-camera
emission and scales Lumen GI/reflections. Cooked stationary/live/native-return
and five gate fixtures pass, calibration bytes unchanged,99Python/778GUIchecks.
See docs/runs/2026-12-09-codex-ue-emission-separation.md. Task2.4stays unchecked
until sponsor appearance acceptance; no bloom or other ship-lifecycle work added.

December9 sponsor confirms independent emission control works in game; reports
noise at multiplier3/5/10/20 with fill off. Retained20and100stress comparisons
isolate noise before native return; numeric history remains stable. Current
native Final Gather Quality defaults1. No new source/quality setting change;
next2.4substep is measured native quality1→2→restore with GPU/tail/admission
cost, preserving calibration. See docs/runs/2026-12-09-codex-ue-emissive-noise.md.
Task2.4remains open; bloom and combat lifecycle scope unchanged.

December9 Final Gather Quality increment:optional/default1/live field implemented,
calibration bytes intact. ABBAquality1/2and1/8 stationary noise/GPU comparisons,
live1→2→1, three six-owner native pipeline comparisons and five baseline gate
fixtures pass;100Python/789GUIchecks, source-matched Shipping package and untimed
preflight pass.2noise gain modest,8larger gain/higher cost; no default chosen for
sponsor. docs/runs/2026-12-09-codex-ue-final-gather-quality.md records timings/tails,
1280x720native-fixture limit and numeric frame-order analysis correction.
Task2.4remains open for sponsor appearance/gameplay acceptance; bloom parked.

December9 sponsor says Final Gather Quality does not meaningfully stop flicker;
the control remains functional, not an accepted remedy. Epic/pinned-source
research identifies native bright-ray clamping and temporal-history behavior.
Actual per-pixel history accumulation remains unmeasured; component persistence
alone does not establish it. Next2.4diagnostic must isolate GI/reflections and
history validity before one-variable clamp/history experiments, preserving
wanted brightness and checking motion/lighting response/cost. No production
change or experiment yet; docs/runs/2026-12-09-codex-ue-flicker-research.md.
Task2.4remains open; no broader scope/AA/default change inferred.

December9 history-first increment complete:actual packed GPU history on the
stationary hull reaches10, negative control loses history, no warmed fast-update
marking. Separate clamp/history/reflection/zero-ray and response/camera-return
tests measured noise, wanted brightness and slower response.20reduces33%flicker
but afterglow persists; no trial applied to settings. Default-unloaded diagnostic
module,103Python checks, five native fixtures and untimed preflight pass.
Evidence docs/runs/2026-12-09-codex-ue-history-controls.md. Task2.4remains open for
explicit tuning/visual acceptance; no default/UI/presentation change inferred.

December9 sponsor explicitly parks emissive-flicker/highlight compression with
the bloom follow-up and authorizes wiring weapon lights now. Keep all measured
history/clamp/response evidence and current settings; no candidate applied.
Task2.4remains partially open/deferred, not silently complete. Proceed3.1–3.3
using existing source light transport and Remix evidence; advanced visible weapon
replacement/per-weapon shaped-light enhancements remain separately scoped.

December10: sponsor reports damage passes; live source/applied records confirm
light damage and repair. MCP medium/heavy previews use the same helper; artistic
mask inspection remains open, no alpha change. Editor-only drag orbit added and
horizontal direction corrected after direct user feedback. Next agreed test is
multi-ship weapon lighting; do not equate editor proof with integrated acceptance.

Sponsor requests narrow damage-mask feather: clear pure black to opaque2%
encoded brightness. Implemented in UE primary-map alpha only, original pixels
and saved calibration intact;769native checks, source-matched builds and native
qualification/preflight pass. Final visual approval pending in MCP preview.

December10 damage-transition checkpoint: sponsor requested quick noninstant
appearance changes. Adapter uses150ms per-owner smooth crossfades including
repair and mid-fade retarget, with original source state and settings preserved.
Native helper, actual rebuilt/cooked material, MCP endpoints and final GPU/native
insertion pass; source/runtime fractional weights observed. Live fade appearance
acceptance remains pending; no additional task gate checked. See
 docs/runs/2026-12-10-codex-damage-transitions.md.

December10 destruction execution: sponsor accepts the5% damage appearance and
orders breaks next, then his full-scale checkout. Dedicated break launcher enables
the existing indexed capture/receiver path, preserves per-binding original piece
relationships and uses the established generic UE retained-instance/native gate.
Native v1 lacks an independent visual-lifetime epoch: raw visual_identity stays
opaque, visual_epoch=null, session+unique child owner epoch owns lifetime. No
pointer relabeling, relaxed ticket matching or new discovery run. Task5.1 remains
open for that explicit source provenance gap; task5.2 awaits targeted live factory,
separation/retirement, repeated destruction, native-effects and timing acceptance.
See docs/runs/2026-12-10-codex-ue-break-lifecycle.md; normal calibration unchanged.

December10 post-stream task4.3 validated and activated: actual damaged/undamaged
GPU images prove SI-only gain/live restore, duration readback and locked feather;
855GUI checks and native772/2016checks pass. Normal calibration flag gap fixed via
RED→GREEN test, recording off/untimed retained. Task5.2still needs sponsor live
break checkout; task6full-scale acceptance remains open. No Git actions.

December10 task4.3feather refinement complete: one two-handle bar with transparent
start and opaque stop, exact numeric fields, keyboard access and ordered/equal
endpoint semantics. Old stop key preserved, new start defaults0. Native1030,
Python54/UI866 and actual packaged0→5/2→7renderer checks pass; both endpoints
locked live. Refreshed native baselines/damage and launcher preflights pass.
Sponsor saved/closed the window, candidate installed, latest profile preserved.
See docs/runs/2026-12-10-codex-feather-range.md. No live break acceptance inferred.

## Sponsor refinement — December 10: independent damage roughness

- [x] 4.4 Prepare damage roughness during existing launch-time damage-library work, shared across ships. Preserve original RGB/SI, hull roughness and saved settings. Inspect original damage colours; expose optional dark/bright/red-orange/green/blue roughness and a simple original/map preview. Qualify linear upload, damage-mask/fade/repair isolation, live-lock, native return and cleanup; report GPU versus gameplay evidence separately.

Task4.4 verification: docs/runs/2026-12-10-codex-damage-roughness.md; tested frontend installed after sponsor save/close, installed5009checks pass, saved profile unchanged. Live gameplay acceptance remains separate; break/fleet gates and diagnostic-storage cleanup remain open.

December10 task5.2 live review: one friendly FCA destroyed, visible native-fallback pieces but zero UE break admission. Current negotiated-budget sendStream rejects a.piece.owner and selects budgetMesh rather than indexed captured a.mesh. Repair existing streaming packet+piece metadata support and add saved-piece actual transport regression; no new discovery needed. Task5.2 remains unchecked. See docs/runs/2026-12-10-codex-ue-break-live-review.md; runtime unchanged by log review.

December11 task5.2 streaming repair implemented/qualified: actual negotiated native
worker transfers eight saved packets byte-exact; existing fragment metadata/resource
associations preserved. Fourshared shapes ×2owners pass UE/native AST1 with60commits
each/no misses/invalid/partial, standard fourbaselines and exact launcher preflights
pass. New component active with rollback, saved settings unchanged. Independent
read-only review no blocker; small savedpieces/onechunk and synthetic GPU lifetime
limits explicit. Task5.2 stays unchecked pending repeat live destruction acceptance.
docs/runs/2026-12-11-codex-break-streaming-fix.md.

December11 second live checkout: four pieces from oneFCA demonstrably UE/native
rendered,1051+pose changes each, independent retirement, no requested misses/
invalid/partial. Sponsor reports no damage. Pinned indexed model verified to use
heavy primary/SI by original family; current break damage/state-UV exclusion is
incomplete coverage, not approved styling. Task5.2 remains open: carry actual
break-model projection bounds and fixed-heavy/family semantics without inventing
raw ship scalar, apply existing damage/SI/roughness controls, qualify appearance
and second same-class destruction. See docs/runs/2026-12-11-codex-break-damage-review.md.

December11 task5.2 damage correction implemented: indexed original-model bounds
and fixed-heavy family now reach per-owner UE materials, reusing damage/SI/roughness
controls. Native capture/stream and saved-piece GPU/native/pixel checks pass.
Historical diagnostic annotations are explicit; live actual-bound appearance and
second same-class destruction remain pending. Task5.2 remains unchecked.

December11 targeted break checkout accepted by sponsor. Run20261211-055250-450353
has4moving/retired pieces from1parent, fixed-heavy tier2/family0 applied to all4,
normal game/UE exit and graphics restore. Same-class second destruction remains
unobserved here;5.2 not closed wholesale. Sponsor authorizes optional bounded
system performance monitor for6.1/6.2 large-fleet checkout. New explicit launcher
reuses supported lifecycle/timing, records1Hz Windows/NVML sensors in isolated
helper, excludes normal play. Local unit and actual sensor/lifetime checks pass;
big battle telemetry pending sponsor run.

December11 integrated fleet run20261211-060502-538932-in-game:34bindings/16assets,
normalgame/UEexit/restoration,58.71averageFPS over98.31replacement-active seconds,
CPU/GPU/RAM/VRAM report retained in docs/runs/2026-12-11-codex-fleet-performance-results.md.
5requestedmisses/5771,longest2,0invalid/partial,no growingqueue. No breaks recorded
this run; sponsor big-fleet visual report and remaining coverage/lifetime/recovery
gates still open, so6.1/6.2notmarkedcomplete by this one measurement. No code edits.

December11 sponsor-requested pre-closeout cleanup:14.62GBobsolete generated files
removed with per-file hashes/reasons and retained equivalents. Current packages,
rollbacks,settings,raw inputs and recent evidence retained; performance/break/
calibration preflights PASS. Evidence under20GBwithreservation. No runtime change
or feature completion inferred. docs/runs/2026-12-11-codex-pre-closeout-cleanup.md.

December11 simultaneous run20261211-062508-249919-in-game accepted by sponsor:
2same-classparents,all8moving/retired pieces,4shared shapes,heavy damage/SI settings
applied toall8,4108commits/2isolated arrivalmisses,0invalid/partial,normalexit/files
restored. This satisfies repeated live destruction; do not request it again.
Readiness metrics observedneutral→UEheavy only,not capture→firstpixel. Independent
review retains visualepoch/cloakformation/matchedtiming gaps rather than silently
closing wholechecklists. docs/runs/2026-12-11-codex-ship-closeout.md.

December11 final closeout review COMPLETE (not implementation/checklist completion).
Sponsor adds cloak functional compatibility pass; renderer attribution unknown.
80focused tests and all3preflights PASS. Concrete remaining activation omission:
normal CalibrationSession damageON/breakOFF, unlike successful BreakSession and
performance path. Promote sourceflag+receiver break mode without diagnostics before
normal-path completion merge. Full5.1/5.2/6criteria retain specific source/formation/
measurement limits; no silent waiver or archive. Final matrix and scoped commit
exclusions: docs/runs/2026-12-11-codex-ship-closeout.md. No source/runtime/Git changes.

December11 sponsor-authorized normal activation FIXED: CalibrationSession enables
break args/source/decoder without checkout service or diagnostics/timer.82tests,
3preflights and actual normal setup/native saved-piece stream/decode/ACK PASS;
settings unchanged. The final-review activation blocker is resolved; scoped code
commit/merge ready, not full OpenSpec archive or waived coverage. Remaining explicit
limits retained. docs/runs/2026-12-11-codex-normal-break-activation.md.
