# Damage transparency inspection and preview orbit — December 10, 2026

Sponsor reports damage passes, asks to inspect damage transparency through MCP,
then requests mouse rotation and reports horizontal drag inverted. Branch
codex/ue-native-insertion, parent c96f892; prior local edits preserved. No Git actions.

## Scope and implementation

Reuse production SetDamageFixture, original source maps and native-projected UV1.
No new mask algorithm or alpha tuning: exact black=0, other texels=255, filtered
when sampled; hull remains opaque. Add optional SFCEditorTools editor-only plugin,
disabled by default, enabled only in development MCP launch arguments. Standard
Epic UToolsetDefinition/AICallable and explicit registry module registration;
SetDamageLevel delegates to the existing helper. No project-authored MCP server.

Use latest live captured FCA with19110damage UV corners, original resource files
and a private closer camera JSON beside the existing definition. Original scene,
geometry, maps and current saved profile unchanged. No copied game or asset save.
Current user calibration changed since the earlier checkpoint; preserve new hash
aa4ac82426f74853ed1c7352269f74730fee28d0030be2bff25b3f2c7bce13ff,
not the historical bf33 hash. Project descriptor remains3bceaeab... unchanged.

Optional editor-only input preprocessor enables left/right drag orbit and wheel
zoom only over the active PIE game viewport. SFC world up is UE-X, not UE+Z.
Buttons keep native routing; EndPIE and module shutdown unregister the handler.
No game input, captured camera matrix, profile or packaged component is changed.
Sponsor's actual drag test found reversed horizontal direction; reversed only yaw
sign, rebuilt and reopened heavy-damage preview. Vertical and zoom unchanged.

## Evidence and qualification

Local artifacts: artifacts/ue-foundation/mcp-damage-preview. Build succeeds with
Build.bat SFCUEWrapperEditor Win64 Development -Project=<existing uproject>
-Plugin=<SFCEditorTools.uplugin> -WaitMutex -MaxParallelActions=1 -NoUBA.
Initial missing private include paths and JSON ref/pointer errors corrected;
explicit registry registration follows pinned Epic GASToolsets. Slate arranged
children require indexed traversal; compiled using pinned API. No driver fix.

Actual MCP tool discovery/schema, StartPIE, SetDamageLevel(-1,0,1,2) and screenshots
pass. One retained geometry build/library generation; heavy image visually
inspected. undamaged.png/light.png/medium.png/heavy.png are actual MCP editor
captures, not generated illustrations. Orbit registration and restart calls pass.
The final drag direction needs sponsor confirmation; no automated input pass
claimed. Automatic review stopped UI testing because the sky window handle
resolved to unrelated Discord; do not reuse it. No unrelated UI inputs performed.

Gameplay preflight and git diff --check pass after optional plugin addition.
Saved current profile and original captured scene hashes verified after reopen.
Normal package not rebuilt or altered. Alpha appearance remains under inspection.

## Latest gameplay evidence

Runs20261210-224743-446351 and20261210-225229-120532: error=null,
normal_game_exit=true, renderer_exit=0, original critical files/settings protected.
Latest applied damage4events/718bytes/dropped0, generation1, library load9.62ms;
owner2 goes undamaged -> light atframe5135 -> undamaged atframe8540. Thus actual
repair/removal is observed, not only offline. Other owner remains undamaged.
Medium/heavy observed in controlled GPU/MCP previews, not claimed as these live
runs. Gate controller exit8/clean_unloaded=false occurs with normal game exit;
record separately, not a visual damage failure or a clean-detach claim.

Next: sponsor inspect mask transparency and corrected orbit. Then agreed larger
multi-ship/weapon-light checkout. Preserve parked bloom/emissive/hardpoint items.
