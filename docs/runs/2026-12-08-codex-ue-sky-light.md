# UE Sky Light calibration control

December8,2026; user requests wiring the former Remix dome-fill equivalent into
UE appearance tuning. Same branch/change, no commit or merge. Sponsor confirmed
the prior elevation/facing correction works before requesting this increment.

## Implementation

Native movable USkyLightComponent, SourceType=SpecifiedCubemap. A transient16x16
linear-white cube supplies surrounding illumination without scene/background
capture or sky geometry. Lower Hemisphere Is Solid Color is disabled to provide
fill from every direction in space. Real Time Capture and sky shadows are off;
existing AO/GI/reflection methods, timing, geometry/materials and output contracts
remain unchanged. Cube is owned through the component and actors use the existing
world lifetime/Stop cleanup. The component uses UE's standard capture processing;
no artificial warmup delay, per-frame recapture or custom light evaluator.

[UE Sky Lights documentation](https://dev.epicgames.com/documentation/unreal-engine/sky-lights-in-unreal-engine)
documents specified cubemaps and one-time versus real-time capture. Local pinned
TextureCube.cpp/CreateTransient and SkyLightComponent.h APIs were checked before
implementation. White cube is12KiB BGRA data before renderer processing, not ship
content or a new artist asset. This is environmental fill, not a claim of Lumen
bounce illumination or parity with Remix's dome strength/occlusion.

Window adds Sky Light: Enabled, Intensity Scale, Light Color R/G/B. Defaults off,
Intensity Scale1,white; useful slider0..5 with numeric range0..100. No assumed
conversion from Remix0.12. Older57-field profiles load with these five defaults in
memory without modifying saved files. Required missing fields/unknown values are
still rejected. Python/GUI/native agree; schema remains1 with documented optional
fields and strict versioned boundaries. Current settings window was open and locked
its EXE; tested an alternate executable instead of closing it or discarding edits.
The normal launcher rebuilds the main EXE after sponsor closes/reopens the window.

## Verification

New Python Sky/legacy regression failed for missing sky_enabled before wiring.
After implementation161focused Python tests pass; window517assertions/62fields pass,
including loading a legacy profile without file mutation. Shipping build passes.
Actual rendered off/on/intensity/colour and native output qualification follow below.

Actual pixels-sky campaign passes21variants, including sky_only with no key/fill.
Lit-region mean: dark0.095, SkyScale0.3=118.89,SkyScale0.6=168.40; red-only tint
passes channel dominance. Existing material/image/local-light/facing controls pass.
This proves actual illumination, not a GUI flag or metadata-only binding.

Current native sky-20261208-* receipts pass player/cohort additive/replacement,
mixed FCA/NCL and tinted/graded Sky cohort:60commits each,0invalid/partial;
suppression0/60/0/439/360 respectively. This exercises immutable output leases,
cleanup and numeric owner/depth integrity independently of Sky colour. No SFC game
was launched. Three normal preflights plus saved legacy and Sky-enabled profiles
pass. Sponsor visual calibration of Sky remains pending.

Removed284byte-identical superseded native definition copies (130.22MiB) after
hash matching to retained current Sky qualification definitions. Current inputs,
reports, source captures and saved profiles remain; inventory is
native-insertion/sky-redundant-definition-cleanup.json. Storage limit unchanged.

Direct Shipping launch with sponsor's original57-field profile passes native parsing and rendering; file bytes unchanged (appearance/native-legacy-sky/qualified.json). Primary frontend EXE remains locked by the sponsor's open window; alternate current-source build passes517assertions. Close/reopen the familiar CMD to rebuild primary. OpenSpec strict validation and git diff --check pass. No game run, commit or merge.
