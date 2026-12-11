# Zoom-dependent shadow loss with RT culling disabled

Sponsor reports a repeatable zoom-out threshold beyond which all shadows vanish,
including after testing native RT culling0. Game is still running: no settings
write, renderer restart, build activation, capture hook or GPU test during play.
Current saved profile requests key Directional RT shadows; saved culling3 does
not establish the currently applied unsaved/live control value.

Investigate independently: UE's remaining shadow selection/fade/denoiser limits,
and integration fallback/projection eligibility. Do not assume every visible ship
is still the UE replacement. Reproduce a camera-distance sweep from saved data
offline before a production correction; keep lights/materials fixed. Culling
controls themselves are verified in the previous run, not proof of this cause.

Checkout C:/Project/SFC-Modernize Engine, codex/ue-native-insertion HEAD c96f892,
large existing dirty appearance/unit/source work preserved. No commit requested.
December9 shared baseline52%, stop37%, reset1797128823; previous-day override
does not create a new task allowance. No attributable task-cost claim.

Read-only helper reservation: existing metric_scale_review, gpt-6.1-sol medium,
verification role brief. Outcome: pinned opaque RT shadow cutoffs independent of
r.RayTracing.Culling. Writable paths none; no GPU/game/build/capture/process,
receipt, tests, children or git operations. Lead owns live read-only metadata,
interface tracing, plan/continuity and subsequent serial reproduction.

Controlled source-backed result: appearance/zoom-fade-02/qualified.json, no SFC
process or native fallback involved. Native camera depths170000/190000/230000cm:
old200000cm fade gives453/419/0shadow pixels and contrast224405/149450/0.
Changing only radius to10000000cm gives453/419/333pixels and contrast
224405/203455/158355. Contrast is measured above2LSB dither threshold. Culling0,
normal bias0.01, key SourceAngle0 and all lights/materials held fixed.
Native CVar values read back per case. Original source geometry/images untouched;
synthetic camera derivation explicitly labeled, no fresh SFC pose claim.

Root path: pinned LightRendering.cpp GetDeferredLightParameters forces false for
precomputed-validity when RT is used. DirectionalLightComponent.cpp then selects
r.Shadow.UnbuiltWholeSceneDynamicShadowRadius (200000cm) instead of per-light CSM
range; DeferredLightingCommon.ush interpolates the directional mask to fully lit
past its fade. SourceAngle0 bypasses denoiser; opaque rays are unbounded. This
isolates the separate final-lighting fade, not RT instance culling or transmission.

Correction under task15: preserve prior source-unit radius by converting200000
through the same metric factor ->383702752cm (native float). Expose exact CVar
name live as unbuilt_shadow_radius/Quality mask32. Keep existing source, appearance,
per-light and culling settings; old profiles receive the new optional default in
memory, no file rewrite. Probe override remains explicit; production verification
uses profile setters without diagnostic overrides. Test first failed missing
new default, then94UE tests and672GUI checks/79fields pass.

Final read-only helper follow-up reservation: same metric_scale_review role/model,
same no-write/no-runtime constraints. Inspect corrected default/global setter,
diagnostic-vs-production separation and zoom fixture provenance; no new resources.


## Final production verification and handoff

appearance/zoom-fade-production/qualified.json uses normal profile setters only,
no probe overrides. Native200000cm fades to0shadow pixels at230000cm; corrected
383702752cm preserves333. Near/mid/far contrasts224456/149450/0 versus
224456/203455/158355, with native readback and original source hash verified.
The final-lighting fade is demonstrated independently of SFC/native fallback.

appearance/zoom-fade-live/qualified.json at230000cm: corrected/200000/restored
changes333pixels then restores0differences above2LSB; actual native radius and
culling0 confirmed. Stable1asset/56images/1material builds, unchanged launch bytes
and normal exit.94UE tests,672GUI assertions/79fields, generated table and Shipping
build pass. Independent read-only final review found no blockers; runtime results
are lead-executed. No engine/shader patch or source scale/data change.

Canonical Shipping/package activated after game/renderer exit was verified;
previous package/receipt retained in Shipping/zoom-shadow-fix-stage/rollback,
samev4receiver. Five native output modes each60commits,0invalid/partial: player/
cohort additive/replacement plus saved-lighting six-owner replacement at230000cm.
Both current untimed recording-off and timed preflights pass. Source/output frame,
colour/depth/owner matching and native foreground rules remain intact.

First diagnostic input attempted duplicate hard links for shared image aliases;
deduplicated names before any rendering. No asset content changed. Removed694.7MiB
of superseded generated service caches, incomplete input links and intermediate
probe package. Original saved inputs, passing images/final native inputs, reports
and every rollback folder retained. Exact paths in fix-stage/cleanup.json. No
new game copy/ZIP. Existing settings window left untouched to preserve edits.

Next: save/close old settings window, reopen the same appearance CMD and repeat
zoom while inspecting bridge/saucer shadows, native shields and pause text. New
Quality native radius is live;200000cm reproduces old cutoff, corrected optional
default383702752cm restores prior source-scale range. All existing saved controls
remain; culling can stay0 for comparison. Save explicitly to persist tuning.
Gameplay acceptance remains task5open. Uncommitted/unmerged; no Git action asked.
