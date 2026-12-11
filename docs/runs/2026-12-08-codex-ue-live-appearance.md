# December 8 — Live UE appearance tuning

Branch codex/ue-native-insertion, backed-up parent c96f892; current work remains unstaged/uncommitted. Sponsor requested real-time tuning with generated maps retained at launch time and existing settings preserved. No SFC gameplay was launched during implementation.

## Implementation

[Control contract](../contracts/UE_APPEARANCE_LIVE.md) separates backend appearance from neutral assets/scene/output. Native WinForms window publishes validated session-owned shared memory; explicit CMD/UAC arguments reach existing UE service. Game-thread updates change existing lighting, material instances, grading and filtering. No per-frame file polling, map regeneration, scene reconstruction or native timing change. Saved profiles/startup snapshots remain unchanged. Shading and map inputs are launch-only; Roughness locks only when baked into enabled maps. Last-good retained for invalid/stale/disconnected input. GUI re-enables fixed fields after child exit.

Pinned UE5.8.4 CL58902052 source and Epic public APIs informed filtering: RefreshSamplerStates does not replace the construction-time filter. Public FTextureResource sampler fields plus RHICreateSamplerState and RecacheUniformExpressions(false) update existing single-mip textures without upload. No engine patch. References: https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FTexture and https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInterface/RecacheUniformExpressions .

## Verification

- Shipping package rebuilt successfully.146 focused Python checks rerun at final qualification (prior wider suite also passed), native x86/x64 wire5checks each, frontend576assertions/68fields pass. Frontend rerun after final text change passes.
- appearance/live-04/qualified.json and live-maps-01/qualified.json: one persistent UE process per fixture, actual changed GPU pixels for lighting, materials, exposure and filtering, locked/invalid updates retain last good, stale ignored, disconnect preserves renderer, normal exit, launch file unchanged. Map-off resource counts remain1asset/56images/1material; map-on1/111/1. Filtering changes1440pixels; no asset/image/material rebuild on tuning.
- Five actual GPU native gates under native-insertion/live-20261208-* each60commits,0invalid/partial. Player/cohort additive and replacement plus live cohort pass. Live publication during admission acknowledged revision2; not claimed as post-first-output timing proof.
- Diagnostic probe bounded to16images, explicit flags only. Early live-01 failed on fixture bitmap filename assumption; live-02 exposed ineffective cached filtering and was corrected. live-03 passed pixel checks but sandbox blocked ordinary WM_CLOSE; desktop live-04 exited normally. Rejected-image comparison permits measured2-byte-level SDR dither, not claimed bit-exact.

## Storage and next action

Launcher preflight identified accumulated evidence allowance, not runtime failure. Removed only exact SHA256/size-matched historical definition copies while retaining current equivalents; superseded live-01/02/03 BMPs converted to PNG with byte-identical decoded pixels. Inventories live-redundant-definition-cleanup.json, live-historical-duplicate-cleanup.json and appearance/live-lossless-cleanup.json retain provenance. No user profiles or source captures removed.

Close old settings window after saving any desired edits, then run the same tools/ue_wrapper/start_appearance_session.cmd. Old running EXE was preserved rather than killed; alternate Configure-live.exe qualified. Sliders/dropdowns apply automatically about100ms after edits; Save persists separately. Sponsor actual gameplay tuning remains open (OpenSpec task5). Task8 technical implementation complete after launcher/diff/spec checks. Next separate approved plan remains add-direct-scene-producer; not started. No commit/push/merge.

Final read-only preflights pass: cohort replacement, cohort additive, player replacement and saved calibration profile plus live-channel argument. No game/renderer started. Generated-field check, OpenSpec strict validation and git diff --check pass. Cleanup reclaimed1713805403bytes (~1.71GB). Current native definition originals and maps-enabled qualification inputs remain.
