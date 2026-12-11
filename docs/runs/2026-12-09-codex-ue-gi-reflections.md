# UE runtime-ship GI/reflection qualification — step 2.3

Sponsor parks bloom and authorizes continued ship integration. Same dirty branch
codex/ue-native-insertion at c96f892; no staging/commit/merge. Current profile
ad3d328416a188dad6c9b65650ae7783042cd0a015d3728349ec8ca087e70af3 preserved.
Fuel 49% weekly / day baseline52%, stop37%, existing daemon attached. Obsidian
CLI unavailable; deferred bloom note recorded in repository pending vault sync.

Execution outline: inspect pinned 5.8.4 runtime StaticMesh/SceneCapture prerequisites;
qualify only diagnostic native methods using retained FCA and receiver/second
object fixtures; separate direct/Sky/emission/indirect/reflected signals, camera
history and cost. No UI feature or production default until actual pixels prove
it. Source native positions/images and shared output lifetime remain unchanged.

Interface preflight: runtime fast mesh -> Lumen tracing/lighting representation;
SceneCapture -> persistent view state and actual postprocess method; native output
-> physical surface colour/depth/owner (GI/reflection inside ship surfaces, bloom
deferred). Missing cooked cards/distance fields cannot be assumed present from
successful hardware ray-traced shadows alone.

## Existing implementation reuse

Sponsor reiterates prior Remix implementation must be reused. src/assets/
scene_bundle.py, damage_mapping.py and break_scene.py, plus src/transport/
light_transport.py provide existing captured/neutral foundations. damage_materials
is explicitly Remix adapter code; retain its qualified original-resource/key
semantics without importing Remix material construction into UE. Later ship tasks
reuse existing evidence and activation/lifecycle relationships before requesting
new capture. This increment only qualifies UE-specific GI/reflection support.

Diagnostic harness RED: current accepted package runs but lacks the required
isolated indirect fixture/readback; it fails explicitly instead of accepting an
unrelated ship screenshot. Added opt-in SFCDiagnostics + SFCIndirectProbe fixture
using retained FCA and synthetic receiver. Normal profile/engine defaults remain
off. First restricted build cancelled because Unreal user log access was denied;
retry uses existing desktop build environment. First compile found class/struct
forward-declaration mismatch; corrected before rebuilding. No game started.

## Focused independent review reservation

One gpt-6.1-sol medium helper: read-only verification-specialist review of the
new optional GI/reflection profile semantics, native capture changes and bounded
diagnostic-only timestamp/fixture path. Checkout C:/Project/SFC-Modernize Engine,
codex/ue-native-insertion c96f892 plus pre-existing dirty appearance work. No
exclusive writable paths, no edits, tests, builds, GPU, game, processes, receipts,
Git or children. Lead owns all resource work and integration. Review actual
profiles/defaults/validation, capture and restoration, isolation of diagnostics,
and whether reported qualification exceeds evidence. Return concrete findings
with file/line and impact; do not review unrelated historical changes.

## Results and implementation

Pinned engine evidence: StaticMesh.cpp 8991+ fast build initializes hardware RT
geometry but does not build distance fields/cards. Lumen.cpp 250+ requires view
state and a supported tracing backend. LumenHardwareRayTracingCommon.cpp 32+
and 241+ supports full Hit Lighting for GI/reflections, with Surface Cache still
used for secondary bounces. SceneCaptureRendering.cpp 755+ uses the component
view state; current capture already persists it. Epic Lumen technical/general
documentation describes the facilities, but current web pages resolve to newer
versions; these tests/source are specifically UE 5.8.4 CL 58902052.

Actual runtime receipts confirm RT geometry exists, mesh cards/distance fields
are absent, persistent view state and hardware capture enabled, temporal AA off,
no direct fixture light, and original emissive maps used. Surface-cache GI
without screen traces produces no change; SSGI changes 2,652 pixels but is not
exposed as camera-independent lighting. Full hardware Hit Lighting produces
53,610 changed pixels, including 45,764 on the separate receiving surface.
Hardware hit-lit reflection changes 130 receiver pixels. Both survive a 30-frame
camera-away interval; the away image is black and signals resume after return.
Residual settling/noise remains measurable; no claim of instantaneous convergence.

Private 512x512 capture timestamps (150 each; synchronized diagnostic, not SFC
frame time): settled visible median/p95 GPU milliseconds are disabled 0.791/1.342,
GI 2.1735/2.9829, reflection 1.7935/2.3631. First captures are 3.612, 77.897 and
55.601 ms respectively. Do not hide the cold spikes or extrapolate these costs to
1080p/fleets. Readbacks/timestamp waits are opt-in diagnostics only; collection is
capped at 150 samples and normal capture takes its original path.

Added optional None-default Dynamic Global Illumination Method and Reflection
Method dropdowns plus native Ray Lighting Mode choices in the existing window.
Only Lumen hardware Hit Lighting is offered for GI. Reflection-only Hit Lighting
is rejected for enabled GI consistently in Python, C# and native parsing. Surface
Cache/SSGI/SSR are not exposed as qualified methods. Existing user profile is
byte-identical (ad3d328416a188dad6c9b65650ae7783042cd0a015d3728349ec8ca087e70af3);
optional defaults fill memory only. No source geometry/image/UV, shared output
wire, queue, timing policy, bloom, original client or ReShade change.

Real live channel: GI changes 47,308 receiver pixels, reflections 144, each
returns to zero changed pixels on disable; asset/image/material build counters
stay 1/81/1. GPU/native compositor: GI changes 3,259/3,302/2,624/3,416 physical
surface pixels in four alternating poses; depth/owners unchanged and native
near/far/text checks pass. Closer reflective private fixture shows 1,158/875/
1,151/862 reflected surface changes through the same return. This is actual GPU
export/normalization/native composition, not live SFC/ReShade gameplay.

Normal-view reflection fixture -01 fails the minimum observable-change criterion.
We did not relax it: a separately labeled closer camera/reflective private profile
-02 demonstrates the signal. Original geometry/images and user calibration stay
unchanged. Live fixture -01 also failed correctly: legacy 100-transform receipt
replay moved its synthetic scene at frame150 and its diffuse receiver was not a
mirror. Fixed only diagnostic replay isolation and used separate diffuse/mirror
live runs; GI/reflection restoration then passes. Failed evidence retained.

Qualification does not mean full Remix lighting parity: SFC-only scenery is not
in UE; cooked surface-cache secondary-bounce coverage remains absent; high native
resolution/fleet cost and live gameplay acceptance remain open. The supported
first-bounce/native reflections mode is optional, with the accepted manual rig
and Sky Light unchanged when disabled.

## Regression, activation and next action

98 focused Python tests pass, generated fields match metadata, actual Windows
settings executable passes 770 checks, and disabled-path pixels match the accepted
prior package within 2 LSB. Five existing native player/cohort/profile modes each
have 60 commits, zero invalid/partial. Recording-off untimed calibration preflight
passes. Timed diagnostic preflight remains evidence-reservation blocked from the
previous checkpoint; no new successful timed/gameplay claim.

Activated source-matched Shipping package and settings executable only after
checks; seven changed files have per-file rollback and verified hashes under
Shipping/indirect-stage/activation.json. Kept prior accepted package/receipt.
No full game copy or ZIP created. 168 new raw return arrays (348,364,800 bytes)
were replaced losslessly by verified PNG/NPZ; return-compaction.json records all
hashes, and saved source/rollback are retained. No additional trace/capture run.

Step2.3 capability qualification complete; step2.4 implemented/standalone-qualified
but remains unchecked until sponsor gameplay acceptance. Same untimed appearance
CMD; launch with existing profile, then toggle GI/Reflection Method to Lumen and
Ray Lighting Mode to Hit Lighting. Test normal camera/zoom, shields/text and
return to None; no need to retune or save existing calibration. No native scene/
weapon light, damage or live break implementation begun in this increment.
Obsidian reopened successfully; bloom parking entry written/read back in existing
vault. Final tracker/restart sync follows this checkpoint. No Git actions.

## Independent review disposition

Focused gpt-6.1-sol medium read-only review found no production-path blocker.
Confirmed optional/default-off consistency, real capture application and
restoration, diagnostic isolation, cleanup and qualification limits. No tests
were independently rerun by the reviewer; lead owns their executed evidence.
Task-specific usage unavailable; no aggregate-usage attribution.

Minor deferred: timestamp collection caps successful samples, not failed-query
attempts. An unsupported/failing query provider could cause repeated diagnostic
attempts until the harness deadline. Existing harnesses are externally bounded,
normal play never enters this branch, no failed-sample array growth occurs, and
current actual query results succeed. Track an unconditional attempt counter or
disable-on-failure for the next diagnostic-harness change; do not claim failure-
path attempt bounding. No extra production rebuild for this diagnostic-only minor.
Process-local Lumen CVars remain set after method disable, but methods/show flags
are off and restored pixels are independently checked; no system setting changes.
Historical GI report interior_bloom_pixels means changed interior RGB; bloom was
false. Future shared helper reports use interior_changed_pixels for GI/reflection.

## Final checkpoint

Obsidian Parking Lot, Status Tracker and Project Parking Note updated/read back
through the official CLI; restart brief verified exactly two paragraphs. Prior
unavailable/pending entries are historical and resolved. Latest shared meter is
48% weekly versus existing52% daily baseline/37% stop; shared decline4 points,
no task-cost attribution or extra authorization. All owned SFC/UE/probe/settings
processes exited; Obsidian remains available. OpenSpec strict validation and Git
diff check pass. Step2.3 is checked,2.4 still open for sponsor acceptance. No Git
stage/commit/push/merge. Next command is the unchanged untimed appearance CMD.

## Sponsor follow-up: visible emission versus hull illumination

After correcting the invalid GI/reflection-only-mode combination, sponsor notices
additional intersection/corner shadowing but sees mapped surfaces glow without
obvious light falling onto the ship. Do not equate visible self-emission or
occlusion with demonstrated map-driven hull illumination. Current saved profile
has Emissive Strength1, diffuse modulation true, Sky0.15, key3/fill0.8enabled.
The original receiver proof used Strength20 and all three rig lights disabled.
It establishes capability, not perceptible spill at the calibrated rig.

Next is a matched-profile stationary comparison separating direct map emission
from non-emissive hull response, GI on/off and mapped emission on/off. Preserve
current settings, geometry and images; report zero or weak contribution honestly.
No further live-control failure is established from this observation. Task2.4
remains open; earlier launch/runtime differences are not a diagnosed new defect.
