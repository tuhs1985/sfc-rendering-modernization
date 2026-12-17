# Damage projection: sponsor visual rejection and model-switch brief

December 11, 2026. Documentation-only checkpoint; no investigation, settings,
runtime changes, builds, GPU tests or game/process actions in this checkpoint.

## Current goal and acceptance

Sponsor wants **one continuous damage pattern across the model**, crossing UV
seams and material boundaries. Merely proving that the material does not use
source UV0 is insufficient. Do not reinterpret this as a request for more
isolated stamps, stronger emission, coverage/intensity tuning alone, or a hit-
location growth simulation (no new impact data was supplied).

The optional prototype has NOT passed sponsor visual acceptance. Prior CPU,
GPU and native transport tests remain valid within their documented scopes;
they do not establish that the chosen projection produces the desired appearance.
Do not close OpenSpec evaluate-damage-projection tasks3.4/3.5 or adopt a new default.

## Evidence and exact feedback

Screenshot (local/private, do not copy into Git):
[CFA screenshot](<C:/Project/SFC-Remix-Return-Test/StarFleetOP 2026-12-11 17-18-36_272.png>).
User intended to test Triplanar first with the prepared comparison profile.
Actual active mode/run/profile snapshot has not yet been verified.

Sponsor: "I want it so that the damage spreads accross the model, not giving a
shit about seams or anything."
Then: "there was some wierdness with the specularity mapping... it look i was
getting some where there was no damage textures"; clarification: "or it was just
transparently wierd".

The screenshot shows scattered dark/orange scars, several narrow streaks, and
an abrupt-looking difference between saucer-top and front-rim marks. This is
visual evidence of the undesired appearance, not proof that a particular UV
seam, shader channel, renderer fallback or alpha defect caused it. Actual hull
transparency is NOT established. User was dissatisfied with the result.

## Implementation to inspect

Actual checkout: C:/Project/SFC-Modernize Engine, branch
codex/damage-texture-followup, base master30e40c0. Chat's alpha-startup-indicator
worktree is obsolete for this work. Existing source/docs are dirty and unstaged;
README.md and private attachment/workstation-note edits are unrelated and must
be preserved. No commit/push/merge authorization for this prototype.

- src/rendering/ue/appearance-controls.json and appearance_profile.py: selected
  mode/defaults; mode is launch-time, tile/rotation/offset/variation/sharpness live.
- tools/ue_wrapper/appearance_window.cs / appearance_live.cs: Save & Launch saves
  the selected profile, then creates a launch snapshot. Saved file alone does
  not establish which live mode or later scalar changes were active.
- src/rendering/ue/scene_definition.py and damage_projection.py: opt-in rest-frame
  metadata, session/owner/revision/root association, cached rest correspondence.
- SFCBridgeEditor/BuildBridgeCommandlet.cpp and DamageProjectionMaterial.h:
  separate SourceLit/SourceLitHard/SourceLitTriplanar graphs; actual projected
  sampling, axis blending and shared colour/mask/SI/roughness treatment.
- SFCBridgeRuntime/Private/SFCSessionSubsystem.cpp: optional UV2..5 pack raw source
  rest positions and **flat geometric face normals**, independently of source
  smooth lighting normals. Mesh construction/group and coordinate boundaries.
- SFCWorldDamage.cpp / SFCWorldSubsystem.cpp: binding-local material parent,
  frame/seed parameters, damage library and tier/fade application, live rebinds.
- src/rendering/ue/damage_projection_math.h: scale-independent normals; optional
  hard-axis relative1e-5tie rule in shader/reference is already implemented.
- SFCDamagePreparation.cpp, SFCSessionDamage.cpp, damage_alpha.h: derived mask,
  roughness and original SI, texture upload and retained shared resources.

These UE C++ files are under
src/ue_wrapper/Plugins/SFCBridge/Source/{SFCBridgeEditor,SFCBridgeRuntime}.
Existing per-tier graph applies masks after alpha-premultiplied axis blending.
Trace it rather than assume that shared coordinate wiring proves visual agreement.

## Next investigation (read-only first)

1. Establish the actual active mode, launch profile snapshot and available live
   values for the screenshot/session. Use existing working files/evidence if
   present. Normal calibration is untimed/recordingOFF; cleanup may have removed
   transient files. Say what is unavailable rather than infer from a saved file.
2. Inspect screenshot at the saucer top/front rim and relevant saved FCA surfaces.
   Determine whether discontinuity follows material/mesh groups, geometric-normal
   changes, projection directions, coordinates, or another boundary. Flat normal-
   driven weights at adjacent faces are a hypothesis, not a confirmed diagnosis.
   Object-local triplanar still samples different 2D planes and is not by itself
   a guarantee of a continuous-looking mark around sharp changes in orientation.
3. Trace colour, effective damage mask, SI and roughness together through axis
   blending, tier transitions and opaque hull composition. Check for double/
   missing alpha, unpremultiplication issues, different contribution/coordinates,
   fallback material/UV path, and partial-alpha regions whose roughness contrast
   is visible when the colour looks absent. Distinguish actual mask mismatch,
   perceptual shading contrast, and true transparency; none is yet proven.
4. Reuse saved data to isolate colour-only, mask-only, roughness-only, emission-
   only and ordinary hull shading. Prefer existing fixtures; add only targeted
   diagnostics that answer the missing question. Do not confuse aggregate mean
   image pass or transport/membership success with this visual requirement.
5. Research appropriate UE-supported mechanisms if the current projection cannot
   meet the goal. Existing options A/D/B/C are in OpenSpec. Do not prematurely
   prescribe volumetric textures, decals, smoothing, or another architecture.
   Establish cause and explain the smallest justified correction before expanding.

No GPU tests/builds or process cleanup while the sponsor may still be playing.
Do not ask for another broad capture before checking retained evidence. Do not
change appearance/profile defaults, reset tuning or silently alter the material
look. Preserve all CURRENT profile values, including new user tuning, rather
than restoring the earlier calibration hash as if it were immutable forever.

## Available verification, limits and resources

[Implementation record](2026-12-11-codex-damage-projection-implementation.md)
contains117Python tests, UI5091checks, UE automation,12,740saved normal checks,
SM5/6cook, GPU channels/repair/pieces/fallback and480native commits. These do not
invalidate the sponsor's visual rejection. Diagnostic rest-pattern interiors
met mean<1RGB, but rare max outliers reached195Hard-axis/145Triplanar; their
cause is unqualified and is worth correlating with the symptom.

Fixtures: artifacts/ue-foundation/damage-projection-research/prepared-03 plus
final-{gpu,live,pieces,invalid,pattern,channels,native}-20261211 directories.
Tool: tools/ue_wrapper/qualify_damage_projection.py. Raw source remains in
artifacts/remix-runtime/runs/20261211-062508-249919-in-game/gate.
Active UE: artifacts/ue-foundation/Shipping/package/Windows; build receipt and
changed-file rollback retained under Shipping. No new runtime baseline adoption.

Last verified original calibration SHA7e71c7676ccbb7462732b399c6eb7e5d6ff22be1bbd2c167bcbed63271163f3a
is HISTORICAL, before this user test; preserve new tuning. Separate comparison
profile: damage-projection-test-20261211.json. Current settings must be read afresh.
Counted evidence plus544MiBreservation last measured19,918,135,840bytes: little
headroom. Recheck before diagnostics, retain originals/final fixtures, prune only
verified obsolete generated data. No new game copies or broad logging campaign.

User offered Astra for this problem; switching models does not authorize
competing plans, resets, commits, or runtime interruption. This handoff supports
an independent focused read-only investigation first.

Obsidian CLI could not connect because Obsidian is closed at this checkpoint.
Project tracker/restart mirror update is pending; this repository checkpoint is
authoritative. Fresh available weekly28%, baseline34/stop19, shared decline6points,
reset1797128823, no extra daily-spend override and no task-cost attribution.
