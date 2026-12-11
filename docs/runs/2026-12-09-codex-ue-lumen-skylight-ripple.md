# Lumen and Sky Light stationary ripple

Sponsor reports shaded/whole-hull moving ripple with Lumen, stationary or moving
camera, intact model/textures. Disabling Sky Light removes it. Treat this as a
confirmed interaction; the internal mechanism is unproven. Sponsor has exited
normally and authorizes controlled comparison. Preserve saved settings and all
existing dirty work on codex/ue-native-insertion (c96f892). Bloom remains parked;
ship task2.4 acceptance stays open. Fuel48%, day baseline52/stop37, no override.

Use systematic debugging: compare matched stationary original FCA color-only,
then depth, owner and combined numeric capture passes, Sky Light on/off. Measure
actual temporal pixels before raising quality or modifying the integration.
Current color/depth/owner reuse one SceneCapture. Its owner pass resets post-
processing; pinned StochasticLighting.cpp1039+ nulls depth/normal history when its
inputs are absent, while LumenScreenProbeGather.cpp1879 requires depth history.
This is a concrete hypothesis, not yet runtime proof.

Epic UE-396764 describes shared radiosity resets from SceneCapture but targets
fix5.8.4 (commit58524658); our5.8.4CL58902052 must not be diagnosed from that
report alone. Epic emissive documentation also warns about small/bright source
noise; global Sky Light ripple requires its own comparison.
No GPU/build started while the sponsor's game was running. No live hook change,
profile edit, engine modification, added waits or temporal AA proposed.

## Reproduction and focused RED

lighting-stability-red-01 uses unchanged captured FCA geometry/images, a labeled
closer stationary camera and private profile copies (GI Lumen, reflections None,
full Hit Lighting). 64-frame warmup then16consecutive images; no SFC or motion.
Mean adjacent RGB change over identical11,523hull pixels (8-bit display levels):
color-only+Sky0.73746; depth+Sky7.60575; owner+Sky7.60671; both+Sky7.22784.
Sky off: color-only0.47866 versus both3.13396. GI off+Sky both0.46362.
Thus the auxiliary passes amplify temporal noise, most visibly with Sky Light.
This is stronger than the generic small-emissive-noise explanation.

verify_history rejects the old actual GPU result: depth7.606 exceeds1.725
(two times color-only plus0.25sampling margin). It also requires identical
physical coverage and stable average lighting, preventing a dimmer/hidden-ship
shortcut from passing. PNGs preserve all sample pixels losslessly; reports keep
per-frame checksums. Original profile/scene bytes are unchanged.

Pinned source: DeferredShadingRenderer.cpp4340 invokes QueueExtractStochasticLighting;
StochasticLighting.cpp1039–1052 clears per-view depth/normal history when a capture
has no corresponding inputs. LumenScreenProbeGather.cpp1803/1879 consumes that
history for valid temporal reprojection. Reusing the same view for numeric passes
is therefore unsafe for Lumen accumulation. No engine patch is needed.

Single fix under test: retain the color camera/view state exclusively for color.
A lazily created auxiliary SceneCapture, attached at the identical camera pose,
uses the same projection, target extent, culling distance and source-component
selection for depth/owners. The corrected version owns a separate persistent view state required by the owner material; it has no RT or lighting. Numeric
postprocess is limited to the existing stencil-owner material. Resources and
paired-output identities/formats/leases remain unchanged; no added refresh cap,
quality boost, exposure change, wait or prediction. Numeric view releases with
its owning world/camera; nothing is written to original game assets/settings.

## Prototype coverage rejection

The first separated-view candidate reduces the lighting variance but its physical
mask has418pixels versus the established11,523. Its initial stability-only
qualified.json is invalidated by rejected.json; do not accept it. Pinned
Engine/Private/Materials/Material.cpp2097 ignores this blendable postprocess
material when View.State is absent. Correct the numeric camera to keep its OWN
persistent view state with GI/lighting disabled, rather than sharing color state
or having no state. Absolute mask equality with the red reference is added to
acceptance; do not merely compare masks within each candidate. No prototype was
activated in normal play. The underlying history fix remains the same.

## GREEN and review reservation

Corrected candidate lighting-stability-green-02 passes actual GPU history checks.
Every case's ownership mask is byte-equal to the old reference (11,523 pixels).
With Sky Light: color-only adjacent variation0.73734; depth0.73741; owner0.73740;
both0.73739, versus old both7.22784. Mean hull brightness86.54677 matches isolated
color86.54683. No Sky: both0.47866 matches color0.47867. Thus auxiliary-pass
amplification is removed without dimming, hiding geometry or adding AA/quality.
Native Lumen residual stochastic noise remains; no zero-noise or live-game claim.

Reuse existing gi_controls_review helper, gpt-6.1-sol medium, verification role.
Read-only current dirty C:/Project/SFC-Modernize Engine/codex/ue-native-insertion
at c96f892 plus this focused fix. Review NumericCapture ownership, projection,
state separation, resize/teardown and numerical semantics against pinned source
and red/green evidence. No writable paths/tests/build/GPU/game/process/Git/children.
Lead owns activation and all shared resources. No broader appearance review or
competing plan. Shared meter last48%, day52/stop37; no per-task attribution.

## Final validation and limits

Shipping builds. 98 focused Python tests pass. Eight actual native fixtures
(player additive/replacement, six-owner additive/replacement, saved calibration,
viewport, resize, GI+Sky six-owner) each commit60with zero invalid/partial. Four-
pose GI GPU return preserves depth/owner and native near/far/text. Recording-off
untimed calibration preflight passes. Standalone temporal regression is RED on
old code and GREEN on corrected code with byte-equal original masks and stable
mean lighting. User gameplay retest remains required; do not close ship2.4 yet.

Independent gpt-6.1-sol medium source/evidence review finds no blocking code issue;
corrected the low-severity outdated 'no persistent history' wording. Reviewer
ran no GPU/build/tests. Current code uses two components, three existing passes:
color exclusively retains its lighting history; one shared numeric component has
its own persistent view state for the owner material, with lighting/RT/GI off.
It is attached to the same camera pose and copies current projection, distance,
selection and target extents. Reused per world, not allocated per ship/frame.
No new GPU wait or pass is introduced in normal play. The existing diagnostic-
only timestamp failed-attempt minor remains separate/unmodified.

Source-matched package activated, six changed files backed up and hash-verified
in Shipping/indirect-stage/history-activation.json and history-rollback. No GUI
or profile change in this fix. 56 native-return raw arrays (116,121,600bytes)
losslessly compacted to PNG/NPZ with history-compaction.json; sample BMPs likewise
stored as verified lossless RGB PNGs. Failed prototype evidence is retained and
explicitly rejected. No new game copy/ZIP, engine patch, discovery trace or live
SFC launch by Codex. Current calibration/scene input bytes preserved by fixtures.

Next sponsor checkout: same untimed appearance CMD, enable Lumen GI + Sky Light
with Hit Lighting, hold camera still, then pan/zoom. Restore GI None for comparison
if useful. Confirm the broad traveling ripple is gone and shields/text remain
normal. Small native Lumen sampling noise is still measured; zero noise is not
claimed. Bloom remains deferred; no Git action requested/performed.

Continuity completion: existing Obsidian tracker and two-paragraph restart note
updated/read back, bloom Parking Lot entry preserved. All task-owned rendering
processes exited. Fresh weekly47% versus day52/stop37, shared decline5points;
no attribution or override. OpenSpec/diff checks and normal preflight pass.
Only sponsor gameplay confirmation remains for this fix. No Git actions.
