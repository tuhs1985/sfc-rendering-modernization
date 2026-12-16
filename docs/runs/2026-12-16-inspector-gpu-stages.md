# Four live damage stages, December 16

Branch `codex/tools-maintenance` based on 52ab378 includes the atlas and filtering work. Deployed nine changed files to C:/Project/SFC-Model-Inspector including both viewers, SourceLit, the staged runtime and five adapters. Original files verified at C:/Project/SFC-Inspector-Rollbacks/20261216-before-gpu. Restore the set together with UE and the viewer stopped. The installation receipt identifies the original base only.

## FCA Progressive-01

The [viewer and MCP](../../tools/model_inspector/README.md#prepared-gameplay-atlas) select four discrete stages. The old inspector resolved new maps and rebuilt the scene per stage. UE now holds the two lookup byte planes, three packed material maps and mesh across changes. Only the stage parameter changes for a stationary camera. The CPU sampler remains an offline reference. No renderer or game changes.

MCP seek through displayed-frame wait, milliseconds after initial load. GPU sharing was active. The baseline advanced from generation 1 to 5. All twelve final switches stayed in generation 1. This includes IPC and a 35 ms wait poll. It measures neither scanout nor cold startup or separate full-resolution renders.

| Stage | Before | Final runs |
| --- | ---: | --- |
| Light | 3144.7 | 94.7, 94.9, 94.6 |
| Medium | 3749.5 | 94.2, 94.3, 94.4 |
| Heavy | 4217.9 | 94.0, 94.4, 93.3 |
| Pristine | 1785.6 | 93.2, 94.1, 93.0 |

Local evidence in `artifacts/inspector/stage-gpu-1216` includes bench.py, frames.py, before/after manifests and stage1/1.bmp through 5.bmp. The isolated UE readback at fixed camera compared with initial Pristine had 1298, 5599, 16853 and 0 pixels differing by over 25 codes in any RGB channel for Light, Medium, Heavy and Pristine again. Returning to Pristine retained minor frame variation (maximum 17). This checks progression and removal, not numerical equivalence to gameplay.

The standalone MCP atlas check verified 32 sites, unchanged pose, viewport and light settings, live pan, four stages in one generation, manual restore with an identical fast PNG and rejection of playback and fractional stages. Matched 1430 x 1080 PNGs under C:/Project/SFC-Model-Inspector/artifacts/inspector/captures before the final label encoding correction follow.

- Light `5949a9b9d4834dada0588d5cb788e2a2.png`
- Medium `95329ee1d97844b38ee1611a4e9aa533.png`
- Heavy `761242baa0d14a5c9eca26538379f1a1.png`

Final standalone manual MCP passed placement, lighting A/B, live preview and reopen. All 54 protected file hashes matched across settings, selection, art, planes and model. The release build and 31 offline tests passed. The UE commandlet reported four optional ACL asset warnings and no errors. No game launch. Next compare against matched damaged gameplay frames when available. The earlier CPU filtering metrics do not qualify the new shader.
