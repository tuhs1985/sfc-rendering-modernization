# Unreal MCP development connection

Development only. [Connection and restart qualification](runs/2026-12-19-unreal-connection.md)
uses UE 5.8.4 CL 58902052. Epic's existing server and toolsets provide the editor operations;
there is no project-authored MCP server. SFC still owns gameplay simulation.
This does not replace packaged GPU/transport tests or live SFC qualification.

## Start and connect

From the normal repository, with SFC and other GPU qualification runs closed:

```cmd
cmd.exe /d /c call "C:\Project\SFC Modernization\SFC-Modernize Engine\tools\ue_wrapper\start_development_mcp.cmd"
```

This opens the existing project/map with command-line plugin overrides:
`ModelContextProtocol`, `EditorToolset`, `AutomationTestToolset`, and
`NiagaraToolsets`, plus optional project `SFCEditorTools`. Dependencies supply Python/Toolset Registry. Individual
toolsets are supported by Epic; the larger `AllToolsets` aggregate is unnecessary.
No `.uproject`, permanent engine preference, package or appearance setting is
rewritten. No engine upgrade or game copy is created.

Use only **sfc-unreal-dev** at `http://127.0.0.1:18058/mcp` for SFC. Epic's
bundled port 8000 belongs to another service here. Never probe it as a fallback,
change the installed plugin files or add a second alias for this project.
Check the existing registration with `codex mcp get sfc-unreal-dev --json`.
The startup command does not add or edit registrations.

Wait for BridgeMap to finish opening. From the repository root run this with
the project's Windows Python before any native editor operation and again
after a restart, connection loss or project switch.

```text
python -B tools/ue_wrapper/development_mcp.py --verify
```

Require `discovery=ready`, the intended absolute project path, build and current PID.
Then call `list_toolsets` on that registration. Discard cached discovery on reconnect.
The Python client checks the Windows owner of each new TCP connection against the
launch record, including the exact command line and fresh session ID. A matching
project filename alone is insufficient. Direct native calls go through a separate
client, so they require this explicit precheck. Use the guarded client if native
discovery is unavailable in the current chat. Do not restart Codex on the user's behalf.

## Discover SFC guidance

After the connection check, discover the agent skill toolset and read its
schema. Call `ListSkills` and look for the description covering SFC ship
previews and render validation. Pass that entry's returned path in the
`skillPaths` array to `GetSkills`. Read the returned instructions before
working on the bridge. A toolset listing alone cannot confirm skill discovery.

The [ship guide](../src/ue_wrapper/Plugins/SFCEditorTools/Content/Python/sfc_editor_tools/skills/ship_rendering.py)
belongs to the optional editor plugin. Unreal mounts its Python content and
runs `init_unreal.py` at startup. An editor that predates the change can
keep its old registry even after a client reconnects. Use a fresh development
editor when convenient. Leave a busy editor alone. No remote Python setting,
project asset or user configuration change is needed.

For a repeatable check without a desktop or listener, use the pinned
editor build with SFCEditorTools available. Run this from the checkout root
in PowerShell. The Python commandlet needs forward slashes in the script path.

```powershell
$script = (Resolve-Path 'tools/ue_wrapper/check_editor_guidance.py').Path.Replace('\','/')
$project = (Resolve-Path 'src/ue_wrapper/SFCUEWrapper.uproject').Path
& 'C:/Project/Dependencies/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' `
    $project -run=pythonscript "-script=$script" `
    '-EnablePlugins=EditorToolset,AutomationTestToolset,NiagaraToolsets,SFCEditorTools' `
    -unattended -nop4 -nosplash -nosound -NoWrite -NoLiveCoding -NoAssetRegistryCache `
    -NullRHI -NoLogWindow -NoCrashDialog -stdout
```

Require exit zero and a fresh `SFC guide retrieved` message. The
[check](../tools/ue_wrapper/check_editor_guidance.py) asks Unreal's registry
directly, discovers the path by description and checks the referenced files.
It never imports the guide itself. See [the fresh session results](runs/2026-12-19-unreal-guidance.md).

## Which tool to use

| Task | Preferred route |
| --- | --- |
| Launch, verify the project or recover a connection | Use the repository launcher and `development_mcp.py --verify`. |
| Interactive discovery, graph and actor inspection, preview start and stop | Use Epic's native tools on the verified registration. Rediscover the schemas in this session. |
| Saved responses, scripted checks or missing native tools | Use the guarded Python client with the same Epic requests. The preview shortcuts share the generic dispatcher. Keep `--name` and `--arguments` separate from shortcuts. |
| Prepared damage and original fallback with the captured camera | Use the editor extension described below. |
| Manual stamps, interactive layout changes, stage playback and stills | Use the [Model Inspector](../tools/model_inspector/README.md#prepared-gameplay-atlas). |
| Generated materials, cook, standalone checks and reproducible automation results | Keep the project build scripts and unattended runner. |

The [matched client checks](runs/2026-12-19-unreal-responsibilities.md)
cover successful and rejected operations. Prefer background queries. Ask
before taking control of the desktop or opening a floating preview while
someone is working. Leave existing play sessions alone.

## Failure and rollback

- Missing or stale receipt, wrong build, ambiguous listener or another checkout
  means stop before editing. If still starting, wait for startup and recheck.
  Otherwise close only the known development editor normally and relaunch from
  the intended checkout. Never reuse an old launch record or forcibly free a port.
- The command enables plugins for this process and uses `-NoWrite` to suppress
  configuration saves. Closing the editor removes the listener. This flag does
  not protect assets against explicit save operations.
- Phase 1 requires no global registration change here. For an authorized registration
  migration, record the old value first. If a test registration was newly added,
  remove only that registration to roll back. If the previous SFC entry was removed,
  restore its recorded options. For the verified URL-only entry the restore command
  is `codex mcp add sfc-unreal-dev --url http://127.0.0.1:18058/mcp`.
  Confirm the registration and repeat live verification before further use.

## One captured ship and source camera

The launcher prefers the recovered FCA when its cached definition matches the
capture recorded in `artifacts/ue-foundation/mcp-damage-preview/preview-input.json`.
To populate that cache, launch once with `--scene <absolute scene.json>`
pointing to the complete recovered FCA and an active prepared library.
Without this verified default, the previous Federation frigate remains
available at `artifacts/ue5-proof/second-captured-scene/input/scene.json`.
It lacks damage UVs. Explicit scene arguments always take precedence.

The launcher reads `calibration.json` or the supplied `--profile`. Prepared
playback uses a temporary copy with only the projection set to Surface stamps.
The library's preparation profile identifies its layout. It does not replace
the preview's lighting and material settings. No editor asset import is needed.

Keep each scene with its companion files. The launcher checks loose color,
roughness and emission images for size and SHA-256 before opening the editor.
For packed images it checks the pack's presence and length. UE validates
the individual ranges and hashes when loading. If a captured scene fails
this check, select a complete capture or recover verified companions into
a separate preview directory. Preserve the original run and launch receipt.

After startup, start Play-In-Editor using the toolbar or the existing MCP
`EditorToolset.EditorAppToolset.StartPIE` tool. The repository client also offers:

```text
python -B tools/ue_wrapper/development_mcp.py --preview
python -B tools/ue_wrapper/development_mcp.py --stop-preview
```

Use the README's Windows Python environment. The preview is a disposable PIE
copy of the empty BridgeMap, not a saved scratch-map asset. It runs the existing
SFC scene reader, retained mesh/material path and captured custom-projection
camera. One ship plus its calibrated lights appears in a floating preview.
Stop PIE before changing editor assets. Close the editor normally to stop its
MCP listener and free GPU resources before live SFC/GPU qualification.

## Inspection and tests

The small `development_mcp.py` client initializes a finite-timeout MCP session,
sends serial requests to Epic's endpoint and closes that session. It is a client, not a custom server. The optional editor-only damage/orbit
toolset delegates to existing production functionality; no general-purpose
execution backdoor is added.

```text
python -B tools/ue_wrapper/development_mcp.py
python -B tools/ue_wrapper/development_mcp.py --name describe_toolset --arguments <arguments.json> --output <response.json>
```

`--arguments` contains the discovered tool's JSON arguments, not shell text.
Inspect `list_toolsets` and `describe_toolset` before calling tools. The pinned
server advertises three discovery/dispatch meta-tools rather than hundreds of
top-level names. Do not infer unavailable tools from another UE version.

Initial qualification discovered 25 toolsets, inspected the live ship and source
camera, captured one preview image and executed the existing
`SFC.Appearance.ProfileValidation` automation test: one pass, zero failures.
Actual engine/content validity and visual image inspection are recorded in the
[run](runs/2026-12-10-codex-unreal-mcp.md). Test listing is not test execution.

The [capability check](runs/2026-12-19-unreal-capabilities.md) records the
additional SFC toolset, the recovered FCA input and a repeatable automation
comparison. On this build, use `SceneTools.find_actors` to identify the active
world if `get_current_level` fails. Inspect the ship through component mesh
and material overrides. The editor camera also has a mesh. Read dynamic
material properties with `ObjectTools` and verify texture sizes with
`TextureTools`. A negative LOD count during play means the query failed.

Check MCP errors and any operation-specific success field. For unattended
tests, use a fresh report directory and match the expected test names and
outcomes. A missing filter can return exit code 0 without running a test.
Live Coding remains optional and outside the normal launcher.

Development artifacts go under `artifacts/ue-foundation/mcp-development`.
The single current editor log/launch receipt is reused, not a gameplay capture
campaign. Screenshots and responses are explicit diagnostic actions; do not
add continuous capture. Saved game data, user settings and proprietary captured
inputs remain outside Git. Normal gameplay has none of these plugins enabled.

### Compare a captured ship with the inspector

Record the scene and profile hashes, damage source, tier and layout.
Use the same model transform, camera matrices, viewport and lighting.
Compare raw lit targets first. Check a displayed preview separately against
its own target with the same aspect fit and controls excluded. Keep the
original fallback sequence separate from prepared atlas playback.

The [preview colour check](runs/2026-12-19-preview-brightness.md) verifies
that the ship brush displays the target without a second gamma conversion.
Close the test editor before standalone GPU checks. From the repository
root run the following with the project's Windows Python and a fresh output
directory. Omit the profile to exercise the unlit reference path.

```text
python -B tools/ue_wrapper/qualify_inspection.py <exe> <scene.json> <output> --appearance-profile <profile.json>
```

Compare the saved `inspection.bmp` with its own `ship.bmp`. The check
matches Slate's snapped bounds and bilinear sampling, excludes the Exit
strip and measures RGB error over the ship. An editor API screenshot also
includes the surrounding windows and may be reduced to 1,280 pixels on its
longest side. Account for that extra sampling when comparing detail.
Keep gameplay calibration unchanged and report live gameplay separately.

## References

- [Epic's UE 5.8 Unreal MCP guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor?application_version=5.8).
- [Codex MCP configuration](https://developers.openai.com/codex/mcp/).
- Pinned local `ModelContextProtocolSettings.cpp`, plugin descriptors and actual
  `tools/list` / `describe_toolset` results govern version-specific behavior.
  This build returned empty serverInfo strings; its process path, engine build
  and project launch receipt identify the tested instance instead.

## Damage inspection and orbit

SFCEditorTools is editor-only and disabled by default in its descriptor.
The editor build receipt can enable it even without a runtime flag. To test
an editor without the extension, omit it from `-EnablePlugins` and pass
`-DisablePlugins=SFCEditorTools`. Keep that override local to the test.
First build SFCUEWrapperEditor normally and regenerate Bridge
content with BuildBridge (the default tools/ue_wrapper/build.ps1 workflow).
Then build the optional plugin with the pinned Build.bat using SFCUEWrapperEditor
Win64 Development -Project=<absolute SFCUEWrapper.uproject>
-EnablePlugin=SFCEditorTools -WaitMutex -MaxParallelActions=1 -NoUBA.
The historical -Plugin=<path> build can refresh dependency import libraries without updating
their DLLs. It is not evidence that SFCBridge runtime/editor code or SourceLit
content is current. A packaged material change requires the normal editor,
BuildBridge and cook sequence; use -Rebuild if incremental DLLs remain stale.
No project descriptor edit is needed.
The pinned UBT TargetRules uses singular -EnablePlugin; the editor executable's
runtime override uses plural -EnablePlugins. They are different switches.

Use `SFCEditorTools.SFCDamagePreviewToolset` with one captured ship
that retains `damage_uv`. The fallback FFF lacks this channel. For the FCA
use the [verified preview inputs](runs/2026-12-19-unreal-capabilities.md).

The default is layout 1 from the active prepared library. Append
`--layout 2` to the launcher for the second layout, or `--layout 0` to
force the original maps. Valid prepared choices are 1–4. Restart the
development editor to change the layout or reload updated sheets.
Missing, stale or incompatible layouts use the originals. Check
`damage.fallback` in the launch response for the reason. Startup only
reads prepared data. It never fits, activates or rebuilds a pack.

In a disposable single-ship PIE session, call `SetDamageLevel` with
`{"tier":2,"manifest":"auto"}` for heavy damage. The generated originals
manifest supplies the base library even for a prepared ship. An absolute
originals manifest remains supported. Never pass the selection file as the
manifest. A change of originals requires restarting PIE.

Check `success` and wait for the instance's `transition_active=false`.
For prepared art require `prepared=true`, `damage_source=sfc.ue.damage-selection.v2`,
`surface_bound=true` and a `surface_layout_key` equal to the launch receipt's
`damage.geometry_key`. A successful original fallback reports
`prepared=false` and `damage_source=sfc.damage-originals.v1`. Read the actual
source every time. A requested layout alone proves nothing about admission.

| Severity | Editor tier | Inspector stage |
| --- | --- | --- |
| Intact | -1 | 0 |
| Light | 0 | 1 |
| Medium | 1 | 2 |
| Heavy | 2 | 3 |

The editor returns `atlas_stage` as a severity index for both sources.
The inspector uses `load_atlas` and `atlas_control` for prepared layouts.
Match source, artwork, layout, camera and lighting before comparing frames.

`EnableCameraOrbit(true)` enables drag and wheel zoom in the PIE preview.
Disable it with `false` to stop orbit input at the current pose. End PIE to
remove temporary controls. The saved camera and profile stay unchanged.

For the opt-in regression, start an idle development editor with the captured
FCA. Set `SFC_MCP_TEST_ORIGINALS` to the absolute originals manifest path
in the test process and run `python -B tests/test_development_mcp.py`.
Use `artifacts/ue-foundation/mcp-development/damage-source.json` from the current
launch. This opens a temporary PIE preview, checks cold and warm rejection,
walks damage and repair against the launch identity and stops the preview.
With that variable unset, only offline tests run.
See the [prepared FCA comparison](runs/2026-12-19-editor-atlas.md),
[original preview evidence](runs/2026-12-10-codex-mcp-damage-preview.md)
and [the repeat comparison](runs/2026-12-19-unreal-responsibilities.md).
