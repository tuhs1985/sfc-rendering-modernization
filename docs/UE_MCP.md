# Unreal MCP development connection

Development only, qualified December 10, 2026 against installed UE 5.8.4
CL 58902052. Epic's existing server and toolsets provide the editor operations;
there is no project-authored MCP server. SFC still owns gameplay simulation.
This does not replace packaged GPU/transport tests or live SFC qualification.

## Start and connect

From the normal repository, with SFC and other GPU qualification runs closed:

```cmd
cmd.exe /d /c call "C:\Project\SFC-Modernize Engine\tools\ue_wrapper\start_development_mcp.cmd"
```

This opens the existing project/map with command-line plugin overrides:
`ModelContextProtocol`, `EditorToolset`, `AutomationTestToolset`, and
`NiagaraToolsets`, plus optional project `SFCEditorTools`. Dependencies supply Python/Toolset Registry. Individual
toolsets are supported by Epic; the larger `AllToolsets` aggregate is unnecessary.
No `.uproject`, permanent engine preference, package or appearance setting is
rewritten. No engine upgrade or game copy is created.

Server: `http://127.0.0.1:18058/mcp`. Verified listener is loopback, not LAN.
Codex registration: `sfc-unreal-dev`, added with the standard command:

```text
codex mcp add sfc-unreal-dev --url http://127.0.0.1:18058/mcp
codex mcp get sfc-unreal-dev --json
```

Registration is a local Codex setting, not a project/release dependency. The
desktop's native MCP tool roster may require MCP Restart/reconnect before a
running chat exposes a newly registered server. Actual calls in the initial
checkout used the same endpoint through the development HTTP client, not a
claim that the chat's native roster had refreshed. Never restart the whole app
or interrupt work silently. Remove the registration with
`codex mcp remove sfc-unreal-dev` if this connection is retired.

## One captured ship and source camera

Default input is the existing captured Federation frigate:
`artifacts/ue5-proof/second-captured-scene/input/scene.json`.
Its original image files remain beside it; nothing is imported or saved as
new content. `--scene <absolute scene.json>` selects another prepared input.
The default profile is the user's existing `calibration.json`; `--profile`
may select an explicit private profile without editing the original.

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

Development artifacts go under `artifacts/ue-foundation/mcp-development`.
The single current editor log/launch receipt is reused, not a gameplay capture
campaign. Screenshots and responses are explicit diagnostic actions; do not
add continuous capture. Saved game data, user settings and proprietary captured
inputs remain outside Git. Normal gameplay has none of these plugins enabled.

## References

- [Epic's UE 5.8 Unreal MCP guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor?application_version=5.8).
- [Codex MCP configuration](https://developers.openai.com/codex/mcp/).
- Pinned local `ModelContextProtocolSettings.cpp`, plugin descriptors and actual
  `tools/list` / `describe_toolset` results govern version-specific behavior.
  This build returned empty serverInfo strings; its process path, engine build
  and project launch receipt identify the tested instance instead.

## Damage inspection and orbit

Optional SFCEditorTools is disabled by default/EditorOnly; only the development
launch enables it. First build SFCUEWrapperEditor normally and regenerate Bridge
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

Epic toolset name: SFCEditorTools.SFCDamagePreviewToolset.
SetDamageLevel(tier,manifest) accepts -1 undamaged,0 light,1 medium,2 heavy and
an existing absolute damage-source.json manifest. Requires one captured ship
with damage_uv in PIE. It reuses SetDamageFixture, original maps and opaque
material layers. The current adapter feathers damage coverage from clear black
to opaque at 5% encoded RGB brightness; the tool does not rewrite this tuning. EnableCameraOrbit(enabled) installs/removes
temporary input: left/right drag background to orbit, wheel zoom. Buttons retain
native behavior. EndPIE/module unload removes controls; original camera matrices
and saved profile remain unchanged. Use the latest retained definition/manifest
from a damage run, not the default older FFF without UV1. No saved scratch asset.

[Preview evidence](runs/2026-12-10-codex-mcp-damage-preview.md). Editor UI automation
window selection was rejected as misidentified; do not reuse the old sky handle.
MCP operations and sponsor direct input are the verified interaction paths.
