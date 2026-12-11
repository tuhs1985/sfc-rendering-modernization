# December9 — Actual Lumen history and one-variable controls

Sponsor authorizes history-first verification, then separate control tests while
preserving settings. Existing complete-ue-ship-integration2.4; plan in design.md.
C:/Project/SFC-Modernize Engine, codex/ue-native-insertion, c96f892parent with prior
dirty work preserved. One lead implements; one bounded read-only review; serialized build/GPU reservation.

Diagnostic module LoadingPhaseNone will isolate pinned Renderer-private field
readback; normal play must not load it. No engine patch/appearance default change,
source asset edit, AA or new synchronization behavior. Results below.

Read-only verification reservation: gi_controls_review, existing gpt-6.1-sol medium helper, no writable paths. Review diagnostic-only module loading, render-thread/readback lifetime and shader packing against pinned source. Checkout C:/Project/SFC-Modernize Engine, codex/ue-native-insertion/c96f892 plus existing dirty work/new history probe. No builds/GPU/UE/game/receipt writes or nested agents; lead exclusively owns these resources and all mutations. Role brief .agents/roles/verification-specialist.md. No independent Git actions.

## Actual history accumulation

Native engine access is confined to new SFCBridgeDiagnostics module,
LoadingPhaseNone. The runtime includes only its public interface and requests
it exclusively under SFCDiagnostics + SFCStillLightingProbe +
SFCStillLightingHistory. No view extension or recurring callback registered.
The module reads the selected color capture's concrete ViewState on the render
thread, holds the pooled history reference, performs bounded PF_R8 array-slice0
readback, then FlushRenderingCommands drains it before returning stack outputs.
No engine edits or Renderer-private headers in the normal adapter source.
The diagnostic reader uses Renderer Private/Internal/shader include paths;
this is pinned instrumentation, not a public SDK promise.

Decoded actual GPU state, correctly cropped from640x360pooled history to the
observed0,0,512,288history view. Initial analysis rejected the unqualified extent
mismatch rather than guessing alignment; history-controls-01is not accepted
analysis. Packed source bytes are preserved losslessly. The shader low nibble
encodes quantized frame weight; upper nibble fast-update amount. Saturated low15
maps to effective cap, not necessarily15frames. The observer records native
update-speed1/effective cap10or20, and rejects editor use; this avoids treating a
raw CVar as the effective cap under arbitrary edited-view/update-speed conditions.

Default-cap10baseline,11,523hull pixels:
- Tick1median history weight0;tick2~1.33;tick4~4;tick8~9.33;tick16/32/127=10.
- Every warmed sample tick64..127:100%hull pixels above1and at cap10,
  0%fast-update marking. Depth/normal/diffuse history resources present.
- Temporal-off negative control:history resource absent, adjacent RGB fluctuation
  12.931instead of1.117(~11.57times). Controls were read back from native CVars.
  This establishes actual history use, not just persistent-state metadata.

These results rule out missing/repeatedly discarded history on the stationary
fixture. They do not prove every pixel in moving gameplay always keeps history.
The controlled camera-return test below exercises expected rejection/recovery.

## Individual controls (no combined preset)

Original FCA, private saved-rig clone:emission multiplier20, fill disabled,
GI Hit Lighting, quality1,512x288fixed closer view, real depth/owner passes.
Each64warmup/64chronological samples. All source arrays/images/UVs/profile bytes
unchanged; GI/reflection split explicit. Values below are display RGB, not HDR
radiometry or statistical confidence intervals.

| Isolated case | Mean adjacent fluctuation | Mean pixel temporal std | p99 pixel temporal std | Peak adjacent channel step | Mean hull RGB | GPU color median |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
|Default GI:clamp10/history10|1.11743|1.53492|7.30322|82|88.49515|2.015ms|
|Temporal off (negative)|12.93130|11.18430|48.75651|214|88.46628|2.119ms|
|GI clamp10→5only|1.05271|1.41988|5.56114|71|87.76769|1.920ms|
|GI history10→20only|0.74546|1.01968|3.96210|49|88.53882|2.144ms|
|Reflection only|0.46186|0.44330|0.69199|2|93.20876|1.791ms|
|Reflection tonemap10→5only|0.46186|0.44330|0.69199|2|93.20876|1.654ms|
|GI+reflection|1.11746|1.53497|7.30743|82|88.49517|2.182ms|
|Ray emission0reference, visible maps retained|0.74032|0.88222|2.02411|17|82.01197|1.992ms|

Clamp5reduces fluctuation5.8%, but retains only88.97%of the wanted positive
map-driven hull response on7,426receiving pixels against the ray-emission0
reference. It is a biased/dimmer improvement, not the preferred fix for a sponsor
who wants stronger hull light.

History20reduces fluctuation33.3%, mean std33.6%, p99std45.7%, and peak step40.2%.
Wanted positive hull-light response100.54%of baseline (finite-sample display
estimate), preserving the intended appearance far better than the clamp. Actual
GPU history saturates at20with no fast-update marking in warmed stationary data.
Repeat after response-probe build:baseline fluctuation1.11741/GPU1.997ms;
history20fluctuation0.74551/GPU2.047ms. Timing difference is small/run-dependent;
no free-speedup or precise per-feature GPU overhead claim. GPU queries bracket
color capture only; diagnostic readbacks serialize CPU work. Not live game FPS.

Reflection on/off and tonemap5/10do not materially change THIS retained view;
there is insufficient reflected bright content here to validate a reflection
firefly remedy. Do not claim reflection denoising never matters at other angles.
No reflection UI/default change justified by this fixture.

## Response and camera-return tradeoff

Deterministic diagnostic uses the existing validated MID update path in memory:
ray-emission20→0at tick72,0→20at88; visible map emission remains unchanged.
Camera turns away at104and returns to the original pose at108. No source file,
image/geometry edit, new material build or timing cap; fixture exits at128.
Compare default history10versus20, changing only that cap. The response figures
are normalized receiving-region display RGB, not measured real-time seconds.

| Metric | History10 | History20 |
| --- | ---: | ---: |
|First off-step capture index below25%of prior indirect light|14|Not reached within16captures|
|Residual indirect light after16off-step captures|23.8%|48.3%|
|First on-step index above75%|9|11|
|Old hull-region max RGB while camera points away|1|1|
|History weight at return / next capture|0 /1.33|0 /1|
|Median at return+8captures|10|8|
|Median at final127|10|20|

History20is smoother but visibly slower to relinquish old lighting. No lingering
ship silhouette in the camera-away fixture; correct disocclusion/history reset
and recovery observed. This does not establish imperceptible lighting lag or a
live gameplay cure. Do not silently promote20to the baseline or add a whole-frame
buffer. Future weapon-light indirect response is an important acceptance case.

## Verification, review and containment

- Shader decoder regression first failed for missing implementation, then passed;
  added invalid-cap regression failed then passed.103UE Python checks pass.
- Read-only verifier gi_controls_review(gpt6.1-sol medium) found no source blocker
  for module/lifetime/PF_R8/packing. Its effective-cap qualification was addressed;
  view-rectangle mapping added after actual GPU evidence. Roughly4minutes,
  task-specific usage unavailable; no helper writes/builds/GPU/children/Git work.
- First build lacked Renderer/Internal include; corrected before qualification.
  Response fixture's SharedRef call typo corrected before accepted build.
- Probe-disabled packaged check:history module unloaded, no history readback
  files, zero color pixels differing beyond2levels versus observer-on data;
  max difference2. Observer does not introduce the measured flicker.
- Source-matched Shipping build succeeds. Five native baseline fixtures each
  60commits/0invalid/partial; normal untimed recording-off preflight passes.
  No SFC gameplay or discovery trace by Codex.
- Source-matched package active with9changed files and verified rollback under
  Shipping/indirect-stage/history-controls-rollback and activation.json. Existing
  GUI/profile/defaults unchanged. No new game copy/ZIP.

## Evidence and recommendation

artifacts/ue-foundation/appearance/history-controls-02holds accepted history,
negative/control/static comparisons;history-controls-03holds repeated baseline,
response/camera tests and no-reader proof. -01contains rejected layout analysis
with valid preserved raw readback. brightness-comparison.json and
response-comparison.json own their explicitly derived ROI/response measures.
Engine-private header/shader SHA256pins recorded in history-controls-engine-
provenance.json.840packed readbacks losslessly compacted193,536,000→934,230bytes
with exact recovered-byte hashes in history-controls-storage.json; decoder handles
raw or compressed evidence. Screens remain lossless PNG, physical masks retained.

Saved calibration SHA256 matches the original snapshot:
13b5c8b504b292b94ed1c9e58d3efdf88de47b709c7dcae97a8966bb17fe022f.
All trial overrides are process-local diagnostic arguments; defaults/profile
remain untouched. Normal play does not load the observer or apply any trial.

Additional justified middle-value test:history15reduces adjacent fluctuation
22.51%, retains100.31%of wanted positive hull light, peak step62versus82,
GPU color median1.947ms(run-dependent). It still retains38.04%of old light
after16off-step captures, never reaches25%within that window, and crosses75%
after re-enable at index11. Camera-return weight resets0and reaches15by127;
all camera-away pixels across the whole images are<=1for10/15/20. These trials
are stored under history-controls-03/gi-history15 and response-history15.15is
a middle-ground candidate, not an automatically accepted/default remedy.

Best tested direction:optional native history control, with an explicit
stability-versus-lighting-response choice.20is a useful static candidate, not an
accepted universal remedy. Clamp5loses too much wanted light for its modest gain;
reflection tonemap change is unsupported as a fix in this view. No candidate
applied to sponsor settings or exposed silently. Task2.4remains open for an
explicit tuning/visual acceptance decision; bloom parked. No Git actions.
