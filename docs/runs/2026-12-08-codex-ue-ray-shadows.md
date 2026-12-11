# December8 — Live ray-traced shadow calibration

Sponsor identified missing ray shadows in live calibration and requested wiring. Project already compiled hardware RT, but live camera and each manual light explicitly disabled it; existing standalone shadow fixture was the only opt-in. No unrelated renderer/material/timing change authorized.

## Implementation

Two optional false fields light0_raytraced_shadows/light1_raytraced_shadows (72total controls), labelled Cast Ray Traced Shadows. Existing Cast Shadows stays master. FSFCAppearance::RayTracedShadows requests capture RT only in Lit mode for an enabled, shadow-casting RT light. SetCastRaytracedShadows uses native Enabled/Disabled. Existing light-change mask already updates camera and lights live. No global cvar change, Lumen/reflection/AA change, asset regeneration or new IPC. Old profiles normalize false in memory without file writes. Disabled lights/shadows incur no requested capture RT.

Epic documentation: https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/USceneCaptureComponent?application_version=5.8 and https://dev.epicgames.com/documentation/unreal-engine/light-properties-in-unreal-engine . Pinned5.8.4 LightRendering.cpp confirms per-light Enabled directly opts into ray shadows on supported view/hardware; UseProjectSetting is distinct. No custom shadow algorithm.

## Verification

Red old-profile test failed before fields existed, then passed.92focused UE Python tests and staged frontend609checks/72fields pass. Shipping build succeeded into ray-shadow-stage; current settings window was preserved. Native UE automation source tests cover legacy off and enabled/disabled/master combinations; editor automation was not executed in this Shipping-only increment, so those assertions are not claimed passing.

Actual single-process live GPU ray-shadows-02 passes: ray versus raster changes1784pixels; broader source angle changes384more; master off changes406; restoring raster reproduces original within2byte levels with0changed pixels above threshold. Asset/image/material builds stay1/111/1. Launch file unchanged; normal renderer exit. Earlier ray-shadows-01 completed pixel checks but its tool omitted the existing control-stop-before-close handshake; window close timed out, only the owned renderer was terminated. Qualifier now uses that existing handshake; repeat exits normally. No discovery trace or app shutdown behavior changed to accommodate the test.

Package activated after confirming no SFC/UE renderer. Previous comparison package/receipt retained under Shipping/ray-shadow-stage/rollback. No new game copy, no user profile changes, no commits/push/merge. Key/Fill Cast Shadows plus Cast Ray Traced Shadows are the new tuning controls. Real-game appearance/performance checkout remains pending.

Native GPU prefix ray-20261208: player/cohort additive, player/cohort replacement and ray-enabled six-owner cohort each60commits,0invalid/partial. Ray cohort360suppressed submissions; colour/depth/owner/foreground checks pass. Existing source/component/native transport unchanged. Normal timed and untimed preflights, field generation, strict OpenSpec and diff checks pass. Technical task11complete; sponsor visual/performance calibration remains open. Current old settings window remains running; close/save it before same CMD rebuilds the72field frontend.
