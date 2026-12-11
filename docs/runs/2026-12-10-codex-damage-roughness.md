# Independent UE damage roughness — December 10, 2026

Sponsor approves independent launch-prepared damage roughness, colour controls based on actual original textures, and simple preview if practical. Work inline on codex/ue-native-insertion, HEAD c96f892, existing178dirty paths preserved. No agents/commits/push. Existing complete-ue-ship-integration task4.4 owns scope; live break/fleet work remains pending.

Inspected original light/medium/heavy, organic heavy and starbase heavy BMPs. Contact sheet artifacts/ue-foundation/damage-roughness/originals.png. Neutral bright torn edges, dark scorch, orange spots; organic green. These are colour heuristics, not measured roughness. Defaults dark.9 bright.35 red/orange.95 green.85 blue.8, all adjustable0..1. Derived map uses original encoded RGB; alpha is existing independent damage mask. White rough/black smooth; native upload linear and cache key distinguishes transfer function. No changes to source RGB/SI, hull settings, metallic, neutral data or timing. Nine256px maps share across owners; no damage-event work.

TDD native missing-header failure observed before helper; endpoint/neutral/ember/organic/4096colour tests pass afterward. Source/metadata/graph/preview wired. Python54pass; actual GUI self-test exit0. Current user profile changed by sponsor since prior1fb snapshot:986ebaae2d902e49790ff27c9e076f2bf4f23caeeb4048646278db0d695a1760. Preserve this and any newer tuning; never restore older hashes. Build/GPU/activation pending.

## Verified implementation and activation

Editor/BuildBridge/Shipping cook/package exit0; nine changed package/receipt files
activated with per-file SHA checks and delta rollback at
Shipping/indirect-stage/damage-roughness-activation.json. New roughness UPROPERTY
references clear on subsystem teardown; texture-cache keys distinguish linear
versus sRGB. Missing map uses matte .9 only within the existing damage mask.

Actual packaged qualifier gpu-02/qualified.json: nine linear256px maps; live
mutations rejected; retained asset/image/material counts stable; normal exit.
Changing all damage roughness .05→.95 changes1459pixels in heavy-damage images,
and0intact pixels beyond3byte threshold (intact maximum<=2SDR dither).
Actual load+mask+roughness worker16.1–17.3ms across four isolated process runs;
not end-to-end gameplay readiness. Nine maps add2.25MiB CPU derived pixels and
2.25MiB texture data, shared across all owners. No persistent disk cache.

CPU native test endpoints/neutral monotonic range/ember-organic defaults and
4096colour samples pass. Python55focused tests pass. Actual frontend5009checks,
108fields pass. Damage roughness live-lock rows pass. Alltabs and scrolled
read-only original/map preview visually inspected under ui*.png; no UE required.

Native player/cohort/additive runs each60commits; damage120. No invalid/partial;
six-owner replacement has one isolated post-first miss (streak1); all other runs
zero. Do not claim universal zero misses or live gameplay performance. Initial
native invocations used wrong evidence: IPC-only GPU fixture lacks archived
packet; then old Klingon fixture cannot match existing configured FCA selector.
Neither failed fixture changed production selection or code. Correct retained
texture-extent-20261207-input FCA packet qualifies all modes.

SI regression si-regression-02/qualified.json passes: intact maxdifference2;
heavy damage SI gain4vs0 brightens347pixels. Correct tier/mask/live-lock/duration,
no retained resource rebuild, normal exit, saved inputs unchanged. First attempt
used relative source path and was rejected; reran with absolute existing input.
New roughness diagnostic first hit read-before-writer-close on stats; bounded
reader retries existing diagnostic files to the same absolute deadline. No
production synchronization or refresh changes.

Exact untimed calibration preflight PASS/recordingOFF. Separate bounded break
preflight is storage-blocked: storage12434694570 + UE7073453503 +570425344reserve
exceeds20000000000by78573417bytes. No cap increase or unrelated evidence deletion.
This does not block untimed calibration. Record cleanup before future break run.

Sponsor's current standard appearance window is open (PID4156), so installing
tested frontend was rejected as locked; existing standard EXE unchanged. Requested
save/close asynchronously, never terminate user UI. Runtime active; install
candidate after closure. Current986ebaae... saved profile unchanged.
Pending gameplay: sponsor appearance/break/full-scale acceptance, not established
by offline/GPU checks. No Git actions, game files edited or extra copied installs.

## Installation completed after sponsor save/close

Sponsor confirms saved and closed. No settings process running at installation;
copied tested candidate to standard SFCUE-Configure.exe, identical SHA256.
Installed executable self-test PASS5009checks/108fields. Saved calibration
986ebaae2d902e49790ff27c9e076f2bf4f23caeeb4048646278db0d695a1760 unchanged
before/after installation and self-test. Same appearance launcher, new Damage
roughness sub-tab with preview. Runtime already qualified/active. No Git actions;
live appearance/break/fleet acceptance and bounded break storage blocker remain.
