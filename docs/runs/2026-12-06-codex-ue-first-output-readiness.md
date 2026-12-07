# UE first-output readiness - December6

Continue approved ue-multi-ship-insertion,6/11, same dirty codex/ue-native-insertion
above c9e85ca. No stage/commit/push/merge. Work inline because readiness gates
and paired fixture are coupled; GPU/build/game serialized. No game launch.

First add explicit SFCDiagnostics+SFCReadinessProbe reason transitions before
changing admission behavior. Maximum128records, no normal-play file/recording
change. Replay stationary replacement with diagnostic NoMainView, existing
two-owner lifecycle and original captured data. Distinguish pose/anchor binding,
producer allocation, export capacity, component/PSO readiness and utility images.

## Reproduced boundary

-01 instrumented immediate lifecycle passes60full frames/10pixel checks.
-02 delayed5s stalls after first colour capture/depth allocation; reason
cohort-draw-readiness, submitted0.
-05 detailed report reproduces pso=0,state=1,proxy=0 after depth allocation.
No shader compilation still pending; render proxy is absent.

Pinned UE5.8 SceneCaptureComponent.cpp:823-836 explicitly calls
World->SendAllEndOfFrameUpdates() before UpdateSceneCaptureContents, to push
deferred render-state recreations. Renderer SceneRendering.cpp:5376-5380
does the same before BeginRenderViewFamily. Our readiness check currently
runs before that engine step; removing incidental primary rendering exposes
a circular dependency. Test moving the existing public update step ahead
of readiness in both player/cohort preparation, without relaxing checks,
waiting on output, or adding speculative warm-up frames.

## Review assignment UE-FIRSTOUTPUT-REVIEW-01

Temporary gpt-6.1-sol/high read-only reviewer, justified by deferred GPU proxy
updates, viewport lifetime and native admission preservation. Fresh bounded
context; independent final correctness outcome while lead runs serial fixtures.
Exact checkout C:/Project/SFC-Modernize Engine, codex/ue-native-insertion,
extensive pre-existing dirty baseline above c9e85ca retained. No writable files,
tests, builds, GPU/game, receipt/recovery, child agents or Git actions assigned.
Lead exclusively owns sources/qualification/resources. Review focused source
and new launcher; do not duplicate the runtime campaign.

## Implemented correction and evidence

PrepareDiagnosticOwner and PrepareDiagnosticCohort now call the existing public
UWorld::SendAllEndOfFrameUpdates before proxy readiness. No PSO/proxy/source
check removed, no wait/guessed warmup added. Delayed5s lifecycle -06 passes the
independent oracle (initial99.53%, changed98.99% colour; owner/depth100%; stale
image rejects). Unprobed delayed -07 and immediate -08 pass60full/10pixel checks.

Cohort mode skips only the hidden primary 3D viewport; manual colour/depth/owner
captures and Slate remain. Scoped viewport state restores at EndPlay. Player-only
default is unchanged. Diagnostic SFCMainViewBaseline restores the comparison
path; SFCNoMainView remains available. Readiness/admission probes require explicit
SFCDiagnostics plus SFCReadinessProbe and have128-record bounds.

Independent reviewer found an old actual M1StartW rejection of additive+cohort.
Removed that clause only; gate requirement and additive/replacement conflict
remain. Actual M1StartW now reaches intentional missing-config failure1 rather
than policy rejection3. Two-owner primary/secondary callback checks commit while
leaving all original counts intact.128native component checks pass; rebuilt real
component qualification passes. This does not prove live hook installation.
Reviewer completed follow-up with no further finding/resources.

Rebuilt both GPU exchange fixture endpoints after finding stale helper binaries.
Current paired x64/x86 run passes6051 independent GPU checks, including held
leases, exact identity, passive/late activation, completion and drain.

Final matrix first pass: Shipping player additive/replacement and six mixed
additive pass60full/zero post-first misses. Six replacement first start fails
with catalog0/no admissions/no output; both probed Development/Shipping followups
and unprobed final-b repeat pass60full/zero post-first misses. This is NOT proof
that the separate intermittent catalogue/admission startup issue is fixed.

Final-b Development128mixed replacement passes60full, all128 members, two
single-frame misses, output age median16.10ms/p9530.44/p9937.02/max38.91. Sole
slot occupancy remains1; no invalid/partial. Shipping100shared first start also
fails catalog0; Development probed -11 passes60full/all100/zero post-first misses,
one geometry/material asset. Initial full100 setup14.4s includes synthetic
serial descriptor admission; do not confuse with frame output age or live SFC.

Final-c Shipping resize passes60full/two single transition misses; omitted owner
and receiver-disconnect each pass60full/no post-first misses. Five-stage lifecycle
passes60full/four single transition misses and independent pixel oracle.
All actual native Receiver fixtures; no SFC game launched.

Default-off cohort additive launcher reuses existing player session, recovery,
fixed world-X offset,90s tactical cue/285s ceiling and bounded recording. Native
originals stay visible. Its read-only preflight and existing player preflight pass.
Do not represent this as sponsor acceptance or completed live hook qualification.
15focused Python unittest checks pass; pytest is not installed and was not used.

Remaining intermittent catalog0 starts need an admission-stage observation. Added
bounded diagnostics around definition load/build/admission, plus failure-only
catalogue guards/checksum metadata in the standalone qualifier. Three Development
six-ship probed repeats pass, so they do not locate the separate failure yet.

## Separate pre-admission stall localized by local stack

Admission-only -3 reproduces: all six catalog guards2/checksums valid, no first
definition-load breadcrumb. Unprobed stack campaign -1 reproduces the same.
Installed WinDbg amd64 cdb -pv, local packaged PDB path only, ~*k12 and qd detach;
no dump, engine/security change or new symbols. Local stack96,190bytes retained.
GameThread waits FFrameEndSync/FRenderCommandFence. RenderThread0 waits RHI submit.
RHIThread is inside nvwgf2umx/NVIDIA driver; eighteen PSOPrecompilePool workers
include CreateComputePipelineState calls blocked on driver/D3D12 locks. This is
BEFORE first ship asset admission, not malformed/missing descriptors.

Epic primary report https://forums.unrealengine.com/t/pso-precaching-serialized-due-to-nv-driver-lock/2682256
describes driver-lock PSO hangs and reducing precompile concurrency, including
a reported pool-max4 workaround. Official PSO guide:
https://dev.epicgames.com/documentation/unreal-engine/pso-precaching-for-unreal-engine
Pinned UE5.8 Runtime/RHI/Private/PipelineStateCache.cpp:373-410,594-610 verifies
default75%hardware threads, maxINT_MAX, public r.pso.PrecompileThreadPoolSizeMax
and clamped pool size. Attribution is the observed driver-side startup block;
precise driver internals are not available from public symbols.

Testing max4 via existing ForceDPCVars only, no project-default change yet.
Keep PSO precaching/readiness enabled and all completed-image/source checks.
No cache deletion/driver update/refresh cap or custom compiler mechanism.

## Documented PSO pool experiment and selected setting

Eight consecutive max4 cases pass: Development6mixed three repeats,128mixed;
Shipping6mixed three repeats,100shared. Each60full, all requested owners,
zero invalid/partial.128case zero post-first misses, source-to-pool median13.99ms,
p9521.70,p9931.27,max37.50. Cold full128 setup11.03s; subsets already participate.
Other repeats have0or1post-first misses. This is a local controlled mitigation,
not a claim to have repaired proprietary NVIDIA driver internals.

Promoted existing r.pso.PrecompileThreadPoolSizeMax=4 in UE DefaultEngine.ini
SystemSettings. Default75%hardware-thread sizing remains but clamps at4; engine
minimum2 remains. PSO precaching and readiness retained. It limits only driver
compilation concurrency, not model count, ordinary asset preparation or render
threads. Both packages being rebuilt; final qualification must use config alone
without ForceDPCVars or either readiness/admission probe. No cache deletion,
new code path/compiler, driver/security change, timing cap or queue increase.

## Final config-only qualification and checkout handoff

Both Shipping/Development builds succeed with config max4. Engine log confirms
SystemSettings applies it; final commands contain no ForceDPCVars, render-readiness
or admission probe. Native synthetic outputs retain original captured arrays.

| Current fixture | Full frames | Post-first misses / longest |
| --- | ---: | ---: |
| Shipping player additive |60|0/0|
| Shipping player replacement |60|0/0|
| Shipping6mixed additive |60|2/1|
| Shipping6mixed replacement |60|0/0|
| Development128mixed replacement |60|0/0|
| Shipping100shared replacement |60|0/0|
| Shipping native resize |60|3/1|
| Shipping omitted member |60|0/0|
| Shipping disconnect |60|1/1|
| Shipping five-stage lifetime + oracle |60|4/1|

All zero invalid/partial, maximum occupied pool slots1.128mixed completed output
age median14.54ms,p9524.87,p9935.93,max37.98; not final SFC frame time. Cold full
set13.73s for128/15.05s for100 includes synthetic admission and is NOT resolved
by frame-age improvement. Ready subsets participate while the set grows.
Successful18controlled cases (eight override, ten config-only) establish local
mitigation after directly attributed failures; not all driver/cold-cache systems.

Source lifetime cancellation/parent death/immediate fresh session relaunch, four
mode-conflict rejections and generic slow receiver pass. Current24Python checks,
OpenSpec strict validation and diff check pass. Default-off cohort additive and
existing player replacement read-only preflights pass against current receipts.
No live SFC launch performed by agent. No game/dependency copies or public-alpha
change, and no files staged/committed/pushed.

Tasks3.2/3.3 now close;8/11. Next requires sponsor gameplay: use
tools/ue_wrapper/start_cohort_additive_session.cmd from the usual elevated
terminal, mixed/shared models and a late shuttle/fighter, camera movement,
then normal exit at cue. Originals stay visible beside the offset UE cohort.
Only after additive acceptance proceed to zero-offset cohort replacement.

## First live cohort additive checkout - not accepted

Sponsor saw both ships in UE preview, no offset copies in SFC. Run
20261206-180031-324831-in-game confirms two assets/two definitions and688source
frames, normal game/UE exit, accepted files and launcher settings unchanged.
Native gate706records but requests0,commits0,slot occupancy0. Recovery reports
361SubmissionChanged rejections, lastframe181/owner2, no invalid/partial/terminal.
This is a failure before wait-request accounting, not proof of no exported dispatch, not proof of an
offset/depth or late-presentation fault. Exact rejected predicate is not yet
established; do not remove matching checks or report live return success.

Controller exit8 means game exited before controlled DLL removal; no helper left
running, proxy restored. This is separate from the absent insertion. Existing
standalone fixtures exercise actual receiver and synthetic prequalified tickets;
they did not establish live owner-wrapper qualification. Task4.1 remains open.
Next inspect/instrument actual CoordinateAfterCapture selection/qualification
against live original wrapper arguments, current registry and sealed cohort.
Reuse bounded diagnostic facilities; no renderer/material changes required.

## Assignment UE-LIVE-GATE-01

One temporary gpt-6.1-sol/medium interface reader: independently identify the
native live-hook eligibility/control-flow mismatch behind zero Acquire calls,
using current source and retained first gameplay evidence. Exact dirty checkout
C:/Project/SFC-Modernize Engine, codex/ue-native-insertion above c9e85ca; all
pre-existing edits preserved. No writes, tests/build/GPU/game/receipt changes,
Git actions or child agents authorized. Lead owns tests/fix/resources/docs.
Useful separate outcome is a source-grounded causal audit while lead builds a
real-hook reproduction; avoid duplicate runtime campaigns. Follow interface brief.

Counter interpretation corrected in [live admission follow-up](2026-12-06-codex-ue-live-gate-admission.md).
Requests0 alone cannot distinguish coordinator eligibility from receiver prefilters.
