# Damage tuning and appearance UI cleanup — December 10, 2026

Sponsor asks to tune damage through the appearance tool, independently strengthen
its illumination, then requests a smart cleanup of the crowded UI. Sponsor is
streaming: code/documentation edits only; no builds, tests, GPU work, editor/game
launches, app restarts or candidate activation. Test expectations authored first
but execution explicitly deferred. OpenSpec complete-ue-ship-integration task4.3
owns this source increment; accepted damage and prepared break checkout stay
historical verified baseline, not qualification of these new source edits.

## Wiring (unverified until post-stream checks)

| Control | Default / range | Application |
| --- | --- | --- |
| Damage Feather (%) |5 /0..100 |Launch-time original-primary alpha preparation,0 hard black key |
| Damage Transition Duration (seconds) |.15 /0..2 |Live per-owner fade;0 instant; duration change retains current mixture |
| Damage Emissive Strength |1 /0..100 |Live gain on damage SI maps only;0 off |

Existing global Illumination strength, tint/shaping, diffuse modulation, enable
and ray-traced multiplier remain master controls. Normal ship emission input is
unchanged by damage gain; no bloom or GI implementation change. Default1 means
legacy damage SI interpretation. Feather snapshots a validated launch scalar into
CPU worker; source RGB/SI/assets and geometry stay intact. New fields are optional
in old profiles and only saved when user explicitly saves. Duration uses existing
private update scheduling and active fades, no wire/frame cap or prediction.

Seven top-level categories: Setup, Lighting, Materials, Illumination, Damage,
Image, Rendering. Setup holds Profile/Comparison; Lighting Key/Fill/Sky/Weapons;
Materials Surface/Roughness map; Rendering Quality/GI-reflections. Category and
section metadata are presentation only; existing keys, values and section reset
semantics remain. Footer resets selected sub-tab. Capture/layout test traversal
updated for nested pages; no UI window opened during this work.

Generated SFCAppearanceFields.inl updated by existing source generator only;
this is not a build or test. Native/Python/GUI expectations edited but NOT RUN.
No new agents or background jobs. Current calibration SHA256
 d6d8e2916dac2d5ef00200edfdb23043c331e96c69564c182ea93d1dfd5726a9
remains unchanged by these edits. No stage/commit/push. Running packaged binaries
and editor materials were deliberately not replaced.

## Required resumption after stream

1. Run focused Python appearance/profile/live/damage/break tests, native alpha and
transition tests, generated-field consistency and native appearance automation.
Compile the appearance window and run its model/live/layout/capture checks at
650/840px heights, visiting every nested section; inspect screenshots and reset
scope. Verify no old saved value or profile bytes change without explicit Save.
2. Full build.ps1 -Configuration Shipping -OutputPath existing Shipping/indirect-stage;
normal editor DLL build plus BuildBridge and cook, not the historical -Plugin
link-only command. Verify actual updated dependencies/material generation.
3. Actual GPU compare baseline damage1x with0/4x: original ship emission and base
pixels remain invariant outside damage mask; SI glow responds; original source
RGB/geometry preserved. Change/restore live gain and duration, including mid-fade
retarget and repair, no geometry/image rebuild or pause. Feather5 matches accepted
CPU mask; alternate/zero feather applies after relaunch and live mutation rejects.
4. Refresh required player/cohort/additive native checks, damage/break regression,
launcher preflight and exact updated semantic/profile receipts. Activate via delta
rollback only after passing; protect the latest sponsor-saved profile rather than
restoring the historical hash if he has tuned again. Update evidence/Obsidian.
5. Continue pending live break checkout, then sponsor's full-scale test.

No test/build/pixel/pass claim is made for the new control wiring or UI layout.

## Post-stream execution and verified result

Sponsor said "ok, start your thing"; the stream hold is lifted for this work.
Native alpha772 checks and transition2016 checks pass, including alternate/hard
key and duration retiming/instant cases. Focused Python53 cases pass, including the new calibration activation regression. Final C# UI self-test855checks/102fields passes:
seven categories, nested section selection, bounded layout at650/840heights and
Damage reset preserving normal Emissive Strength. All13section screenshots
captured and Setup/Damage visually inspected; rows/help/controls fit. Material
sub-tab label "Surface" retains internal Materials reset identity.

Standard editor/BuildBridge/Shipping build completed. A focused extension to the
existing SFCDiagnostics+SFCLiveAppearanceCheck fixture loads original damage SI
for a fixed diagnostic tier, reuses the existing16-image cap and writes damage
receipts alongside existing image/resource receipts. Ordinary live source mode
returns before this offline branch; normal play does not load diagnostic images
or record pixels. No discovery capture or production per-frame logging added.
After that single diagnostic-only code edit, the actual editor DLL was rebuilt
normally, then the Shipping build skipped regenerating UNCHANGED already-cooked
material assets. This did not reuse a stale dependency or old material generator.

Actual packaged GPU test: artifacts/ue-foundation/damage-controls-20261210/qualified.json.
Two independent processes with original captured FCA geometry/UVs/maps and private
isolated-lighting profiles, undamaged and heavy. Live damage gains1→0→4→1,
duration.15→.45→.15, and rejected live feather8. Undamaged output differs by at
most2byte levels (measured SDR dither). Heavy gain4 versus0 brightens270pixels;
mean RGB across image .15322(off), .26031(1x), .31031(4x). Restore/duration/invalid
changes return within2byte levels, weights remain correctly settled; accepted
live duration readbacks match and feather stays5. Asset/image/material build
counts stay constant within each process, normal exit0, saved scene/profile
bytes unchanged. This proves damage-only self-emission gain, not bloom or Lumen
quality, and does not substitute for in-game destruction/full-scale acceptance.
Mid-fade duration continuity is covered by deterministic native tests; no claim
that these fixed-tier image samples measure a moving retarget trajectory.

Native UE SFC.Appearance.ProfileValidation automation:one successful test,
exit0, no failure, report under damage-controls-20261210/automation. Nine changed
package/receipt files activated after real-image qualification with hash checks
and delta rollback at Shipping/indirect-stage/damage-controls-activation.json.
Required player/cohort/additive native baselines:60commits each; damage120 and
one retained indexed-piece regression60. All zero misses/invalid/partial. Selected
break piece is a regression, not all four requalified against the new material.

Validation found the old appearance launcher left SFC_DAMAGE_TEXTURES off. Added
a failing regression, then enabled the already accepted source damage flag and
manifest in CalibrationSession, using normal CohortSourceService (no diagnostic
service). Its session remains untimed and recording OFF. Exact calibration,
damage and break entry-point preflights pass, with no SFC game launched. Latest
saved profile d6d8e2916dac2d5ef00200edfdb23043c331e96c69564c182ea93d1dfd5726a9
is byte-preserved; optional defaults fill memory only. No Git actions.

Next: open the normal appearance tool, choose the existing calibration profile,
and inspect/use the Damage tab. Pending two-FCA destruction checkout then sponsor
full-scale test remain the ship-integration order. No extra game copy, new GPU
transport or appearance reset. No remaining background renderer/editor/helpers.
