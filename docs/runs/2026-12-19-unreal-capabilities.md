# Unreal development tools — December 19, 2026

[Phase 2 tasks](../../openspec/changes/consolidate-unreal-development-tooling/tasks.md) · [Connection procedure](../UE_MCP.md) · [Phase 1 evidence](2026-12-19-unreal-connection.md)

The primary checkout was on `codex/damage-layout-variants` at `b14cc35` with
uncommitted work. All editor sessions used UE 5.8.4 CL 58902052, the SFC
project, the existing profile and `-NoWrite`. This phase qualified development
tools. No gameplay session, player build or inspector comparison took place.

## 2.1 Discovery and the SFC extension

The [December 10 inventory](2026-12-10-codex-unreal-mcp.md) contained 25
toolsets. All 25 names remained. The only addition was
`SFCEditorTools.SFCDamagePreviewToolset`. The normal endpoint therefore exposed
26 toolsets through three operations, `list_toolsets`, `describe_toolset` and
`call_tool`. We described 12 toolsets. Discovery alone establishes availability.

This chat's tools had not refreshed. A fresh, temporary Codex app-server
client used the existing URL-only `sfc-unreal-dev` registration after an
independent process and project check. Native discovery succeeded twice.
Native dispatch disabled orbit, applied original light damage, returned
`success=false` for tier 7 and reset the preview to intact. The guarded project
client separately enabled and disabled orbit, applied original damage and
read the settled states. Verify both the MCP error flag and the extension's
own success field.

| Original tier | Settled weights | Geometry builds |
| --- | --- | --- |
| Intact, -1 | 0, 0, 0 | 1 |
| Light, 0 | 1, 0, 0 | 1 |
| Back to intact, -1 | 0, 0, 0 | 1 |

The first light response had an active transition and zero weights.
A later reading showed full light weight. Neither response proves visual
parity with prepared atlases. Actual mouse motion and full progression remain
for later checks.

### FCA input recovery

The first editor closed with exit request 2 when starting Play-in-Editor
(PIE). The bridge logged `Missing or invalid image` before a teardown ensure.
The December 10 scene retained its 19,110 damage UV entries but had none of
its 137 companion files. The later FCA pack from run
`20261217-180236-072290-in-game` had the same asset content identity and all
137 required names. Each byte range was checked against the earlier image
length and SHA-256 before use. The isolated copy retained the original
scene SHA-256 `73a25bee165fa69e4feff2ada07c4c164869fb0e9e0c5c33c7f3703432a76fbc`.
The old run and game files were left untouched.

The development launcher now checks capture image files before spawning
Unreal. Twelve failing test cases reproduced the missing guard, then all
13 client tests passed. The original incomplete capture was refused with the
prior receipt intact. The default frigate, the restored FCA and a packed FCA
passed file checks. The restored FCA and default frigate both reached
`SFC_BRIDGE_READY` in separate editor sessions.

## 2.2 What actually worked

| Question | Successful observation | Boundary |
| --- | --- | --- |
| Which map and actors are active? | `SceneTools.find_actors` returned six objects on BridgeMap before and after PIE. The play world contained the SFC inspection mode. `ActorTools.get_components` found the capture camera, sky light, two directional lights and ship. | `get_current_level` returned `UserRaisedError` twice. Confirm the world from actor paths after verifying the process. |
| Which mesh is the ship? | Object properties distinguished the camera's Matinee mesh from the transient FCA mesh. Its 58 `SourceGroup` slots matched 58 distinct material overrides and 58 source groups. Actor bounds were valid. The camera used a custom projection and `SCS_FinalColorLDR`. | The mesh subsystem returned -1 for LOD count and logged that play was active. A saved engine cube returned one LOD, 48 triangles and one slot after PIE. No FCA LOD count was established. |
| Which assets and graphs exist? | Asset search found eight materials in `/Game/Bridge`. `SourceLit` had 97 expressions and 37 parameters. `SourceLitSurface` had 119 and 42. Its color, emissive, roughness and normal inputs linked to Multiply, RayTracingQualitySwitch, Add and Custom expressions. | Graph connectivity alone cannot establish rendered appearance. |
| Which textures are bound? | `ObjectTools.get_properties` read a dynamic instance parented to `SourceLit`. `TextureTools.get_size` confirmed the three hull inputs at 512 × 128 and nine original damage inputs at 256 × 256. | One instance was sampled in depth. The constant-instance toolset was described only. No claim about every pixel or atlas normals follows from these bindings. |

Guidance discovery returned 11 entries. Retrieval of Epic's material guidance
succeeded. Project-specific guidance remains in phase 4.

## 2.3 Automation and optional Live Coding

The editor discovered and executed `SFC.Appearance.ProfileValidation` and
all seven `SFC.Preparation` cases. With the editor closed, the same tests ran
under `UnrealEditor-Cmd.exe` with NullRHI. The comparison used full unique
test names, per-test states, errors and warnings, independent of ordering.

| Run | Actual result | Reported test time |
| --- | --- | --- |
| Editor MCP | 8 passed, 0 failed, 0 skipped, 0 warnings | 0.217 s |
| Unattended | Same 8 passed, 0 failed, 0 unrun, 0 warnings | 0.068 s |
| Editor missing filter | MCP returned an explicit error for `SFC.Phase2.NoSuchTest` | No test |
| Unattended missing filter | Logged an error, ran zero tests, exited 0 and produced no report | No test |

Reported test durations exclude startup. Require a fresh report and the
expected test names even if the process exits successfully. The existing
[preparation script](../../tools/ue_wrapper/test_preparation.ps1) already
checks report freshness and totals. Retain the unattended path.

A separate process enabled `LiveCodingToolset` temporarily. It added only
`LiveCodingToolset.LiveCodingToolset` for a total of 27. Epic's
`Subsystem_IsAvailable` and `Subsystem_RegistersToolsetByDefault` tests both
passed. The only exposed operation, `CompileLiveCoding`, can rebuild and
patch the running editor. We left it uncalled with local work in progress.
Its provided compile test accepts any nonempty result, including an error.
Keep it optional and use the existing clean builds for qualification.

Engine initialization was 7.91 s on the regular FCA launch, 7.88 s with the
optional toolset and 7.87 s after normal relaunch. One already-connected
discovery call took 331 ms with the optional toolset and 333 ms after rollback.
These observations do not establish a performance difference. The final
ordinary launch returned exactly the original 26 names. The editor closed
and no listener remained on 18058.

## Repeat and resume

Local evidence is under `artifacts/ue-foundation/mcp-development/phase2-dec19`.
From the primary checkout, use the project's Windows Python with `-B` to run
`tests/test_development_mcp.py` and the local `verify_phase2.py` in that evidence
folder. The latter checks recorded results without an editor. Use
`preview/scene.json` there for the next live FCA preview. The original damage
manifest is identified by `artifacts/ue-foundation/mcp-damage-preview/preview-input.json`.
Use its manifest field only. Its scene field points to the incomplete capture.
Keep private receipts and restored images out of Git.

For a repeat automation run, use a fresh report directory per invocation.
With the editor closed, pass the project path and these arguments to the
pinned editor command executable.

```text
"-ExecCmds=Automation RunTests SFC.Appearance.ProfileValidation+SFC.Preparation"
"-TestExit=Automation Test Queue Empty" "-ReportExportPath=<fresh absolute directory>"
"-abslog=<separate absolute log>" -unattended -NullRHI -nosplash -nop4 -NoWrite
```

All 30 protected files matched their starting SHA-256 values. These included
eight profiles, the project, engine and editor configuration, the map, eight
materials, capture inputs and Codex connection files. The temporary Codex
home was removed. Phase 3.1 is next. Compare native and guarded client
operations on identical inputs before retiring any duplicate.
