# December9 — Strong emissive lighting noise

Sponsor confirms the new independent emission control works and likes the look
with fill disabled; reports mild flicker/noise at multipliers3,5,10,20. Saved
profile does not contain that live tuning. Do not overwrite it or assume all
reported live Sky/reflection states are known. Task2.4remains open for quality.
Use systematic debugging; no default/production code or engine changes.

## Evidence

Pinned UE5.8.4 CL58902052; source-matched current Shipping package. Private
copies of saved calibration use fill disabled, multiplier20 (reported maximum)
and100 (explicit stress control, not a claimed user setting). Each7case
stationary retained-FCA capture uses64warmup/16sampleframes and original geometry,
images/UVs; closer camera explicitly diagnostic. Color-only/depth/owner/both,
Sky on/off and GI off isolate layers; reflection is None in this existing tool,
so this does not quantify the additional reflection-noise component in gameplay.

| Setup | Colour only, mean adjacent RGB change | With depth + owner | GI off |
| --- | ---: | ---: | ---: |
| Multiplier20, fill off, Sky on |1.11653|1.11649|0.46194|
| Multiplier100 stress, fill off, Sky on |1.59864|1.59852|0.46194|

Numbers are display-RGB channel levels out of255, not milliseconds/FPS or HDR
radiometry. Physical coverage11,523pixels identical across all cases; no missing
frames inferred. Sky-off20color1.10039/both1.10042;100color1.84151/both1.84132.
Depth/owner passes do not amplify variability or change mean lighting; current
persistent numeric/color view separation passes verify_history in both runs.
Noise is reproduced before native export/insertion, without SFC/IPC/live slider
traffic. It therefore does not require a live wiring defect. This does not
exclude every possible moving-game artifact; no live gameplay trace needed yet.

Evidence:artifacts/ue-foundation/appearance/emissive-noise-01 and
emissive-noise-20-01/observations.json + qualified.json, verified lossless PNGs,
masks and native receipts; private profiles under emissive-noise-input.
No new binaries, game copies/ZIPs, normal-path diagnostics or GPU waits added.

## Source and documentation audit

Camera capture uses persistent rendering state. Numeric capture owns a separate
persistent state and disables GI/Sky/reflections. Live updates run only for new
accepted profile revisions; unchanged values produce no material/world update.
Emissive changes use existing bit2/MID update, not a capture-state rebuild.
No new repeating state reset or per-frame asset work found in this audit.

Epic warns that small/bright emissive sources cause Lumen noise:
https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-emissive-material-input-in-unreal-engine

Our tiny bright window/strip texels have high sampling variance; removing fill
makes their indirect contribution more visible. The reproduced GI-on/off and
multiplier comparison supports this mechanism, independently of reflections.

Pinned Scene.cpp sets LumenFinalGatherQuality=1 and LumenReflectionQuality=1;
SFCAppearance.cpp does not override either. Scene.h documents native **Final
Gather Quality** (minimum0.25, UI maximum2) as reducing noise at greater GPU
cost; **Reflection Quality** is separate. LumenScreenProbeGather.cpp scales
trace resolution with sqrt(FinalGatherQuality), rounded to a supported power of
2, clamped4..16. Quality>=6 also halves probe-downsample spacing; do not blindly
max the slider or promise proportional quality/cost. Final Gather Lighting
Update Speed increases speed AND noise/cost; it is not the first noise fix.

## Assessment and next increment

The replicated symptom is native GI sampling noise, not a repeat of the numeric
capture-history bug. No source/wire fix is justified by these observations.
Some residual native noise remains even with persistent history and AA disabled;
this is not a guarantee that all live flicker has this sole cause.

Next smallest implementation: expose native Final Gather Quality (neutral1,
optional/live) and only if needed independent Reflection Quality (neutral1),
then controlled1→2→restore comparisons using actual color/depth/owner captures.
Measure GPU medians/tails and source-to-native deadline misses as well as noise.
Keep emission, GI/Sky, manual lights, exposure, textures and timing unchanged.
Do not introduce forced TAA/TSR, hidden denoiser/bias/history CVars or extra wait.
More samples are a quality/performance tradeoff, not a promised optimization.
Not implemented/qualified by this diagnostic-only increment. Sponsor live tuning
remains intact; task2.4quality acceptance pending. Bloom remains parked. No Git
actions requested or performed.
